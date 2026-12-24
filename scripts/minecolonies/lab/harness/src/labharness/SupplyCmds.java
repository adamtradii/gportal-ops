package labharness;

import com.ldtteam.structurize.api.RotationMirror;
import com.ldtteam.structurize.blocks.ModBlocks;
import com.ldtteam.structurize.blueprints.v1.Blueprint;
import com.ldtteam.structurize.blueprints.v1.BlueprintTagUtils;
import com.ldtteam.structurize.placement.handlers.placement.PlacementError;
import com.ldtteam.structurize.util.BlockUtils;
import com.minecolonies.api.items.ModItems;
import com.minecolonies.core.items.ItemSupplyChestDeployer;
import com.minecolonies.core.placementhandlers.main.SuppliesHandler;
import com.mojang.brigadier.context.CommandContext;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameType;
import net.neoforged.neoforge.common.util.FakePlayer;

/** lab supplies: the starter camp and ship, placed the way a new player places them. */
final class SupplyCmds {
    private SupplyCmds() {
    }

    /**
     * lab supplies "&lt;pack&gt;" "&lt;path&gt;" x y z &lt;rotmir&gt; &lt;owner&gt;
     * 1. the window's test of the spot: ItemSupplyChestDeployer.canShipBePlaced for a path with "supplyship"; for a camp the rule of
     *    ItemSupplyCampDeployer.canCampBePlaced (repeated here, because the original reads the client's preview);
     * 2. SuppliesHandler.handle with the deployer item in a survival player's inventory.
     */
    static String supplies(CommandContext<CommandSourceStack> c) throws Exception {
        ServerLevel world = c.getSource().getLevel();
        String pack = LabCommands.s(c, "pack");
        String bpPath = PackCmds.blueprintPath(LabCommands.s(c, "path"));
        BlockPos pos = LabCommands.p(c, "x", "y", "z");
        RotationMirror rotMir = PlaceCmds.rotMir(LabCommands.s(c, "rotmir"));
        String ownerName = LabCommands.s(c, "owner");
        Blueprint bp = PlaceCmds.load(world, pack, bpPath);
        bp.setRotationMirror(rotMir, world);
        BlockPos min = pos.subtract(bp.getPrimaryBlockOffset());
        BlockPos max = min.offset(bp.getSizeX() - 1, bp.getSizeY() - 1, bp.getSizeZ() - 1);
        Util.forceChunks(world, min, max, 0);
        FakePlayer silent = Util.ownerAt(world, pos, ownerName);
        BuildCmds.LabPlayer player = new BuildCmds.LabPlayer(world.getServer(), world, silent.getGameProfile(), silent);
        player.gameMode.changeGameModeForPlayer(GameType.SURVIVAL);
        player.setPos(pos.getX() + 0.5, pos.getY(), pos.getZ() + 0.5);

        boolean ship = bpPath.contains("supplyship") || bpPath.contains("nethership");
        String check;
        if (ship) {
            List<PlacementError> errors = new ArrayList<>();
            boolean ok = ItemSupplyChestDeployer.canShipBePlaced(world, pos, bp, errors, player);
            Map<String, Integer> kinds = new TreeMap<>();
            errors.forEach(e -> kinds.merge(String.valueOf(e.getType()), 1, Integer::sum));
            check = "allowed=" + ok + " water_layers=" + BlueprintTagUtils.getNumberOfGroundLevels(bp, 3) + " errors=" + kinds.toString().replace(" ", "")
                + " limit=" + bp.getSizeX() * bp.getSizeZ() / 3;
        } else {
            int sizeX = bp.getSizeX();
            int sizeZ = bp.getSizeZ();
            int ground = BlueprintTagUtils.getNumberOfGroundLevels(bp, 1) - 1;
            int air = 0;
            int solid = 0;
            for (int z = 0; z < sizeZ; z++) {
                for (int x = 0; x < sizeX; x++) {
                    BlockPos w = min.offset(x, ground, z);
                    if (bp.getBlockState(new BlockPos(x, ground, z)).getBlock() != ModBlocks.blockSubstitution.get() && !BlockUtils.isAnySolid(world.getBlockState(w))) {
                        solid++;
                    }
                    if (BlockUtils.isAnySolid(world.getBlockState(w.above()))) {
                        air++;
                    }
                }
            }
            double limit = sizeX * sizeZ / 3.0;
            check = "allowed=" + (air <= limit && solid <= limit) + " ground_layer=" + ground + " not_solid=" + solid + " needs_air_above=" + air + " limit=" + (int) limit;
        }
        // One supply camp or ship per player: the lab starts every time as a new player.
        player.getStats().setValue(player, net.minecraft.stats.Stats.ITEM_USED.get(ModItems.supplyChest), 0);
        player.getInventory().add(new ItemStack(ship ? ModItems.supplyChest : ModItems.supplyCamp));
        new SuppliesHandler().handle(PlaceCmds.load(world, pack, bpPath), pack, bpPath, false, world, player, pos, rotMir);
        final boolean used = player.getInventory().isEmpty();
        final String text = "pack=\"" + pack + "\" path=" + bpPath.replace(".blueprint", "") + " pos=" + Util.posStr(pos) + " rotmir=" + rotMir + " " + check
            + " item_used=" + used + " box=" + Util.posStr(min) + ".." + Util.posStr(max);
        Pending.poll("supplies", c.getSource().getServer(), 12000, waited -> Pending.managerQueueSize() == 0 && waited > 2 ? text : null);
        return null;
    }
}

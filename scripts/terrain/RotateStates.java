import java.nio.file.Path;
import java.util.Map;
import java.util.TreeMap;
import net.minecraft.SharedConstants;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.NbtAccounter;
import net.minecraft.nbt.NbtIo;
import net.minecraft.nbt.NbtUtils;
import net.minecraft.server.Bootstrap;
import net.minecraft.world.level.EmptyBlockGetter;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.Property;

/**
 * Runs the game's own code on every palette entry of a structure file (no world, no server):
 *   - BlockState.rotate(rotation): the call StructureTemplate.placeInWorld makes for every block before setBlock;
 *   - the group StructureTemplate.addToLists puts a block without nbt into: "full" (placed first) when
 *     !hasDynamicShape() and isCollisionShapeFullBlock(EmptyBlockGetter, ZERO), otherwise "special" (placed after).
 * Output: tab separated lines  STATE <index> <state as read> <state after rotate> <group> <group after rotate>.
 *
 * Compile and run with the Minecraft server jar and its libraries on the class path, e.g.
 *   javac -cp "$CP" -d out RotateStates.java
 *   java -Xmx400m -cp "out:$CP" RotateStates <structure.nbt> CLOCKWISE_90 > rotate_cw90.tsv
 * (the game's logger prefixes every line; rotate_template.py reads the lines that contain "STATE\t").
 */
public class RotateStates {
    @SuppressWarnings({"rawtypes", "unchecked"})
    static String text(BlockState s) {
        StringBuilder b = new StringBuilder(BuiltInRegistries.BLOCK.getKey(s.getBlock()).toString());
        Map<String, String> m = new TreeMap<>();
        for (Property p : s.getProperties()) m.put(p.getName(), p.getName(s.getValue(p)));
        if (!m.isEmpty()) {
            b.append('{');
            boolean first = true;
            for (Map.Entry<String, String> e : m.entrySet()) {
                if (!first) b.append(',');
                first = false;
                b.append(e.getKey()).append('=').append(e.getValue());
            }
            b.append('}');
        }
        return b.toString();
    }

    static String group(BlockState s) {
        boolean full = !s.getBlock().hasDynamicShape() && s.isCollisionShapeFullBlock(EmptyBlockGetter.INSTANCE, BlockPos.ZERO);
        return full ? "full" : "special";
    }

    public static void main(String[] a) throws Exception {
        SharedConstants.tryDetectVersion();
        Bootstrap.bootStrap();
        Rotation rot = Rotation.valueOf(a[1]);
        CompoundTag root = NbtIo.readCompressed(Path.of(a[0]), NbtAccounter.unlimitedHeap());
        ListTag pal = root.getList("palette", 10);
        System.out.println("ROTATION\t" + rot + "\tpalette\t" + pal.size() + "\tDataVersion\t" + root.getInt("DataVersion")
            + "\tgame\t" + SharedConstants.getCurrentVersion().getName() + "\t" + SharedConstants.getCurrentVersion().getDataVersion().getVersion());
        for (int i = 0; i < pal.size(); i++) {
            BlockState s = NbtUtils.readBlockState(BuiltInRegistries.BLOCK.asLookup(), pal.getCompound(i));
            BlockState r = s.rotate(rot);
            System.out.println("STATE\t" + i + "\t" + text(s) + "\t" + text(r) + "\t" + group(s) + "\t" + group(r));
        }
    }
}

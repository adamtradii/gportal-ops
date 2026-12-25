// rsq.js : TEST ONLY, never for the real server. Reads the storage network that holds the block at x y z:  /rsq net x y z   /rsq has x y z   /rsq put x y z item n   /rsq take x y z item n
ServerEvents.commandRegistry(event => {
  let Commands = event.commands, BlockPos = Java.loadClass('net.minecraft.core.BlockPos')
  let IntArg = Java.loadClass('com.mojang.brigadier.arguments.IntegerArgumentType'), StrArg = Java.loadClass('com.mojang.brigadier.arguments.StringArgumentType')
  let Storage = Java.loadClass('com.refinedmods.refinedstorage.api.network.storage.StorageNetworkComponent'), Energy = Java.loadClass('com.refinedmods.refinedstorage.api.network.energy.EnergyNetworkComponent')
  let Graph = Java.loadClass('com.refinedmods.refinedstorage.api.network.node.GraphNetworkComponent'), Action = Java.loadClass('com.refinedmods.refinedstorage.api.core.Action'), Actor = Java.loadClass('com.refinedmods.refinedstorage.api.storage.Actor')
  let ItemResource = Java.loadClass('com.refinedmods.refinedstorage.common.support.resource.ItemResource')
  let say = t => console.info('RSQ ' + t)
  let netAt = (level, x, y, z) => { let b = level.getBlockEntity(new BlockPos(x, y, z)); return b == null ? null : b.getNetworkForItem() }
  let num = v => Number(v)
  let base = f => Commands.argument('x', IntArg.integer()).then(Commands.argument('y', IntArg.integer()).then(f(Commands.argument('z', IntArg.integer()))))
  let I = (c, n) => IntArg.getInteger(c, n)
  let doNet = c => { try {
      let level = c.source.server.overworld(), n = netAt(level, I(c, 'x'), I(c, 'y'), I(c, 'z')); if (n == null) { say('net none'); return 0 }
      let e = n.getComponent(Energy), g = n.getComponent(Graph), kinds = {}, off = [], use = 0, imp = [], det = []
      g.getContainers().forEach(k => { let node = k.getNode(), nm = String(node); nm = nm.substring(nm.lastIndexOf('.') + 1).replace(/@.*/, ''); let p = ''; try { p = String(k.getLocalPosition().toShortString()).replace(/, /g, ' ') } catch (x) { p = '?' }
        kinds[nm] = (kinds[nm] || 0) + 1; use += num(node.getEnergyUsage()); if (!node.isActive()) off.push(nm + '@' + p)
        if (nm == 'ImporterNetworkNode') imp.push(p); if (nm == 'DetectorNetworkNode') det.push(p + (node.isActivated() ? '=ON' : '=off') + '>' + num(node.getAmount())) })
      say('net ' + JSON.stringify({ stored: num(e.getStored()), capacity: num(e.getCapacity()), usage: use, kinds: kinds, off: off, importers: imp, detectors: det }))
    } catch (x) { say('net failed ' + x + ' line ' + x.lineNumber) } return 1 }
  let doHas = c => { try {
      let level = c.source.server.overworld(), n = netAt(level, I(c, 'x'), I(c, 'y'), I(c, 'z')); if (n == null) { say('has none'); return 0 }
      let s = n.getComponent(Storage), o = {}; s.getAll().forEach(r => { let k; try { k = String(r.resource().item()).replace('minecraft:', '') } catch (x) { try { k = 'fluid ' + String(Reg.FLUID.getKey(r.resource().fluid())) } catch (y) { k = 'fluid' } } ; o[k] = num(r.amount()) }); say('has ' + JSON.stringify({ stored: num(s.getStored()), items: o }))
    } catch (x) { say('has failed ' + x + ' line ' + x.lineNumber) } return 1 }
  let move = (c, put) => { try {
      let level = c.source.server.overworld(), n = netAt(level, I(c, 'x'), I(c, 'y'), I(c, 'z')), s = n.getComponent(Storage), it = StrArg.getString(c, 'item'), a = I(c, 'n')
      let r = new ItemResource(Item.of(it).getItem()), d = put ? s.insert(r, a, Action.EXECUTE, Actor.EMPTY) : s.extract(r, a, Action.EXECUTE, Actor.EMPTY); say((put ? 'put ' : 'take ') + it + ' asked ' + a + ' moved ' + num(d) + ' now ' + num(s.get(r)))
    } catch (x) { say('move failed ' + x + ' line ' + x.lineNumber) } return 1 }
  let FluidResource = Java.loadClass('com.refinedmods.refinedstorage.common.support.resource.FluidResource'), Reg = Java.loadClass('net.minecraft.core.registries.BuiltInRegistries'), RL = Java.loadClass('net.minecraft.resources.ResourceLocation')
  let fluid = t => new FluidResource(Reg.FLUID.get(RL.parse(t)))
  let moveF = (c, put) => { try {
      let level = c.source.server.overworld(), n = netAt(level, I(c, 'x'), I(c, 'y'), I(c, 'z')), s = n.getComponent(Storage), it = StrArg.getString(c, 'item'), a = I(c, 'n')
      let r = fluid(it), d = put ? s.insert(r, a, Action.EXECUTE, Actor.EMPTY) : s.extract(r, a, Action.EXECUTE, Actor.EMPTY); say((put ? 'put ' : 'take ') + it + ' asked ' + a + ' moved ' + num(d) + ' now ' + num(s.get(r)))
    } catch (x) { say('move failed ' + x + ' line ' + x.lineNumber) } return 1 }
  let bucket = c => { try {      // what a click on the liquid in the grid does: x y z = the grid block, item = the liquid
      let Strat = Java.loadClass('com.refinedmods.refinedstorage.neoforge.grid.strategy.FluidGridExtractionStrategy'), Mode = Java.loadClass('com.refinedmods.refinedstorage.api.network.node.grid.GridExtractMode')
      let p = c.source.server.getPlayerList().getPlayerByName('Tester'), g = c.source.server.overworld().getBlockEntity(new BlockPos(I(c, 'x'), I(c, 'y'), I(c, 'z')))
      let before = p.inventory.countItem(Item.of('createdieselgenerators:biodiesel_bucket').getItem()); new Strat(p.inventoryMenu, p, g).onExtract(fluid(StrArg.getString(c, 'item')), Mode.ENTIRE_RESOURCE, false)
      say('bucket of biodiesel in the pack: ' + before + ' -> ' + p.inventory.countItem(Item.of('createdieselgenerators:biodiesel_bucket').getItem()) + ', empty buckets ' + p.inventory.countItem(Item.of('minecraft:bucket').getItem()))
    } catch (x) { say('bucket failed ' + x + ' line ' + x.lineNumber) } return 1 }
  let withItem = (z, put) => z.then(Commands.argument('item', StrArg.string()).then(Commands.argument('n', IntArg.integer()).executes(c => move(c, put))))
  event.register(Commands.literal('rsq').requires(s => s.hasPermission(2))
    .then(Commands.literal('net').then(base(z => z.executes(doNet)))).then(Commands.literal('has').then(base(z => z.executes(doHas))))
    .then(Commands.literal('putf').then(base(z => z.then(Commands.argument('item', StrArg.string()).then(Commands.argument('n', IntArg.integer()).executes(c => moveF(c, true)))))))
    .then(Commands.literal('takef').then(base(z => z.then(Commands.argument('item', StrArg.string()).then(Commands.argument('n', IntArg.integer()).executes(c => moveF(c, false)))))))
    .then(Commands.literal('bucket').then(base(z => z.then(Commands.argument('item', StrArg.string()).executes(bucket)))))
    .then(Commands.literal('put').then(base(z => withItem(z, true)))).then(Commands.literal('take').then(base(z => withItem(z, false)))))
})

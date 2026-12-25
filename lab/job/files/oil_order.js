// oil_order.js : TEST ONLY, never for the real server. /oilorder <x> <y> <z> <rotation> <path>   gives the colony's builders the order a player gives with the build tool;   /oilneeds   what the builders still need
ServerEvents.commandRegistry(event => {
  let Commands = event.getCommands(), Arguments = event.getArguments()
  let cls = name => Java.loadClass(name)
  let say = t => console.info('OILORDER ' + t)
  let mgr = () => cls('com.minecolonies.api.colony.IColonyManager').getInstance()
  let wrap = (what, job) => { try { return job() } catch (e) { say(what + ' FAILED: ' + e); return 0 } }
  event.register(Commands.literal('oilorder').requires(s => s.hasPermission(2)).then(Commands.argument('what', Arguments.GREEDY_STRING.create(event)).executes(ctx => wrap('order', () => {
    let q = String(Arguments.GREEDY_STRING.getResult(ctx, 'what')).trim().split(/\s+/), level = ctx.source.getServer().overworld()
    let P = cls('net.minecraft.core.BlockPos'), pos = new P(parseInt(q[0]), parseInt(q[1]), parseInt(q[2])), pack = 'US Military Base', path = q[4] + '.blueprint'
    let rm = cls('com.ldtteam.structurize.api.RotationMirror').valueOf(q[3])
    let c = mgr().getColonyByPosFromWorld(level, pos)
    if (!c) { say('no colony there'); return 0 }
    let bp = cls('com.ldtteam.structurize.storage.StructurePacks').getBlueprint(pack, path, level.registryAccess())
    if (!bp) { say('no such blueprint'); return 0 }
    bp.setRotationMirror(rm, level)
    let o = cls('com.minecolonies.core.colony.workorders.WorkOrderDecoration').create(cls('com.minecolonies.api.colony.workorders.WorkOrderType').BUILD, pack, path, q[4].split('/').pop(), pos, rm, 0)
    o.setBlueprint(bp, level)
    c.getWorkManager().addWorkOrder(o, false)
    say('order given: ' + path + ' at ' + pos.toShortString() + ' ' + q[3] + ', order number ' + o.getID())
    return 1
  }))))
  event.register(Commands.literal('oilneeds').requires(s => s.hasPermission(2)).executes(ctx => wrap('needs', () => {
    let level = ctx.source.getServer().overworld()
    mgr().getColonies(level).forEach(c => c.getServerBuildingManager().getBuildings().values().forEach(b => {
      if (String(b.getBuildingType().getRegistryName().getPath()) != 'builder') return
      let n = [], w = b.getWorkOrder ? b.getWorkOrder() : null
      b.getNeededResources().values().forEach(r => { n.push(r.getAmount() + ' ' + String(r.getItemStack().getItem())) })
      say('builder ' + b.getPosition().toShortString() + ' works on ' + (w ? w.getStructurePath() : 'nothing') + ' stage ' + (b.getProgress() ? b.getProgress().getB() + ' ' + b.getProgress().getA().toShortString() : '-') + ' needs ' + n.length + ' kinds: ' + n.join(', '))
    }))
    return 1
  })))
})

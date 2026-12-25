// floorlab.js : TEST ONLY, never for the real server. "floorlab x y z" (or "floorlab here") moves the lever of a physics assembler (block entity at x y z), the same call as the packet of a player's hand: AssemblePacket -> assembleOrDisassemble()
ServerEvents.commandRegistry(event => {
  let Commands = event.commands, Arguments = event.arguments
  event.register(Commands.literal('floorlab').requires(s => s.hasPermission(2)).then(Commands.argument('at', Arguments.GREEDY_STRING.create(event)).executes(ctx => {
    let at = String(Arguments.GREEDY_STRING.getResult(ctx, 'at')), n = at.trim().split(' ').map(q => parseInt(q))
    try {
      if (at.trim() == 'here') { let p = ctx.source.getPosition(); n = [Math.floor(p.x()), Math.floor(p.y()), Math.floor(p.z())]; at = n.join(' ') }
      let BlockPos = Java.loadClass('net.minecraft.core.BlockPos'), e = ctx.source.level.getBlockEntity(new BlockPos(n[0], n[1], n[2]))
      if (e == null) { console.info('FLOORLAB no block entity at ' + at); return 0 }
      e.assembleOrDisassemble(); let x = e.getLastAssemblyException(); console.info('FLOORLAB lever moved, trouble: ' + (x == null ? 'none' : String(x.getMessage()))); return 1
    } catch (x) { console.info('FLOORLAB failed: ' + x); return 0 }
  })))
})

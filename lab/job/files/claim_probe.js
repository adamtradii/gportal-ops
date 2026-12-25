// claim_probe.js : TEST ONLY, never for the real server. Which chunks belong to the colony: /oilclaim x0 x1 z0 z1 (chunk numbers)
ServerEvents.commandRegistry(event => {
  let Commands = event.commands, Arguments = event.arguments
  let num = (ctx, n) => Number(Arguments.INTEGER.getResult(ctx, n))
  event.register(Commands.literal('oilclaim').requires(s => s.hasPermission(2))
    .then(Commands.argument('x0', Arguments.INTEGER.create(event)).then(Commands.argument('x1', Arguments.INTEGER.create(event)).then(Commands.argument('z0', Arguments.INTEGER.create(event)).then(Commands.argument('z1', Arguments.INTEGER.create(event)).executes(ctx => {
      let level = ctx.source.level
      let man = Java.loadClass('com.minecolonies.api.IMinecoloniesAPI').getInstance().getColonyManager()
      let ChunkPos = Java.loadClass('net.minecraft.world.level.ChunkPos'), BlockPos = Java.loadClass('net.minecraft.core.BlockPos')
      try {
        for (let z = num(ctx, 'z0'); z <= num(ctx, 'z1'); z++) {
          let a = '', b = ''
          for (let x = num(ctx, 'x0'); x <= num(ctx, 'x1'); x++) {
            let d = man.getClaimData(level.dimension(), new ChunkPos(x, z)), o = d ? Number(d.getOwningColony()) : 0
            a += o > 0 ? String(o) : '.'
            let c = man.getColonyByPosFromWorld(level, new BlockPos(x * 16 + 8, 70, z * 16 + 8)); b += c ? String(c.getID()) : '.'
          }
          console.info('OILCLAIM z ' + z + ' x ' + num(ctx, 'x0') + ' ' + a + ' ' + b)
        }
        console.info('OILCLAIM finished')
      } catch (err) { console.error('OILCLAIM failed: ' + err + ' line ' + err.lineNumber) }
      return 1
    }))))))
})

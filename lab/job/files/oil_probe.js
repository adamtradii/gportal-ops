// oil_probe.js : TEST ONLY, never for the real server. Asks the mod Create: Diesel Generators itself how much oil the chunks hold: /oilmap x0 x1 z0 z1 (chunk numbers)
ServerEvents.commandRegistry(event => {
  let Commands = event.commands, Arguments = event.arguments
  let Oil = Java.loadClass('com.jesz.createdieselgenerators.world.OilChunksSavedData')
  let ChunkPos = Java.loadClass('net.minecraft.world.level.ChunkPos')
  let Status = Java.loadClass('net.minecraft.world.level.chunk.status.ChunkStatus')
  let num = (ctx, n) => Number(Arguments.INTEGER.getResult(ctx, n))
  let names = {}, list = []
  let code = n => { if (names[n] === undefined) { names[n] = list.length; list.push(n) } return names[n] }
  let row = (level, z, x0, x1) => {
    let a = [], b = [], t = []
    for (let x = x0; x <= x1; x++) {
      for (let dx = -1; dx <= 1; dx++) for (let dz = -1; dz <= 1; dz++) level.getChunk(x + dx, z + dz, Status.BIOMES, true)
      let p = new ChunkPos(x, z)
      a.push(Number(Oil.getChunkOilAmount(level, p)))
      b.push(Number(Oil.getBaseOilAmount(level, p)))
      let q = []
      Oil.getBiomesInChunk(level, p).forEach(h => { q.push(code(String(h.getRegisteredName()))) })
      t.push(q.join('+'))
    }
    console.info('OILMAP z ' + z + ' x ' + x0 + ' now ' + a.join(',') + ' base ' + b.join(',') + ' biomes ' + t.join(','))
  }
  event.register(Commands.literal('oilmap').requires(s => s.hasPermission(2))
    .then(Commands.argument('x0', Arguments.INTEGER.create(event)).then(Commands.argument('x1', Arguments.INTEGER.create(event)).then(Commands.argument('z0', Arguments.INTEGER.create(event)).then(Commands.argument('z1', Arguments.INTEGER.create(event)).executes(ctx => {
      let x0 = num(ctx, 'x0'), x1 = num(ctx, 'x1'), z0 = num(ctx, 'z0'), z1 = num(ctx, 'z1'), level = ctx.source.level, server = ctx.source.server
      let z = z0, x = x0
      let step = () => {
        try {
          let e = Math.min(x + 5, x1); row(level, z, x, e); x = e + 1
          if (x > x1) { x = x0; z++ }
          if (z <= z1) server.scheduleInTicks(1, step)
          else { console.info('OILMAP names ' + list.join(' ')); server.tell(Text.of('[Oil] Done')); console.info('OILMAP finished') }
        } catch (err) { console.error('OILMAP failed at ' + x + ' ' + z + ': ' + err + ' line ' + err.lineNumber) }
      }
      step(); return 1
    }))))))
})

// well_probe.js : TEST ONLY, never for the real server. Sets a small working pumpjack (driven by a creative motor) with its hole at each planned place and looks whether oil comes: /oilwells
ServerEvents.commandRegistry(event => {
  let Commands = event.commands
  let Oil = Java.loadClass('com.jesz.createdieselgenerators.world.OilChunksSavedData'), ChunkPos = Java.loadClass('net.minecraft.world.level.ChunkPos'), BlockPos = Java.loadClass('net.minecraft.core.BlockPos')
  // name, hole x y z, side: 1 = the pump stands north of the hole, -1 = south of it. All holes = the final ones of SITES.md version 3
  let W = [['1 airfield north', -1112, 70, 4728, 1], ['2 south gate', -1067, 71, 5060, 1], ['3 rear gate', -1137, 70, 4832, 1], ['3 other way round', -1137, 70, 4813, 1], ['4 beside the towers', -1067, 70, 4910, -1], ['5 hilltop', -1305, 95, 4917, 1]]
  let amount = (level, w) => { let a = Number(Oil.getChunkOilAmount(level, new ChunkPos(w[1] >> 4, w[3] >> 4))); return a == 2147483647 ? 'ENDLESS' : a }
  event.register(Commands.literal('oilwells').requires(s => s.hasPermission(2)).executes(ctx => {
    let level = ctx.source.level, server = ctx.source.server, run = c => server.runCommandSilent('execute in minecraft:overworld run ' + c)
    let say = t => console.info('OILWELL ' + t)
    let set = (x, y, z, b) => run('setblock ' + x + ' ' + y + ' ' + z + ' ' + b)
    let before = {}
    W.forEach(w => { run('forceload add ' + (w[1] - 8) + ' ' + (w[3] - 16) + ' ' + (w[1] + 8) + ' ' + (w[3] + 16)) })
    server.scheduleInTicks(100, () => { try {
      W.forEach(w => {
        let x = w[1], y = w[2], s = w[4], o = w[3] - 4 * s, to = s == 1 ? 'south' : 'north'; before[w[0]] = amount(level, w)
        run('fill ' + (x - 2) + ' ' + y + ' ' + (o - 6) + ' ' + (x + 2) + ' ' + (y + 7) + ' ' + (o + 6) + ' minecraft:air')
        set(x, y - 1, w[3], 'create:fluid_pipe[down=true,east=false,north=false,south=false,up=true,west=false]'); set(x, y - 2, w[3], 'minecraft:bedrock')
        set(x, y, w[3], 'createdieselgenerators:pumpjack_hole[down=true,east=true,north=true,south=true,up=true,west=true]')
        for (let k = 0; k < 3; k++) set(x - 1, y + k, o, 'minecraft:polished_deepslate')
        set(x - 1, y + 3, o, 'createdieselgenerators:pumpjack_bearing[facing=east]')
        for (let z = -3; z <= 3; z++) set(x, y + 3, o + z, 'create:linear_chassis[axis=z,sticky_bottom=' + (z == -3) + ',sticky_top=' + (z == 3) + ']')
        set(x, y + 3, o - 4 * s, 'createdieselgenerators:pumpjack_bearing_b[facing=' + to + ']'); set(x, y + 3, w[3], 'createdieselgenerators:pumpjack_head[facing=' + to + ']')
        set(x, y, o - 4 * s, 'createdieselgenerators:pumpjack_crank[facing=' + to + ']'); set(x, y, o - 5 * s, 'create:creative_motor[facing=' + to + ']{ScrollValue:64}')
      })
      say('built') } catch (e) { say('failed: ' + e + ' line ' + e.lineNumber) } })
    server.scheduleInTicks(160, () => { W.forEach(w => { try { level.getBlockEntity(new BlockPos(w[1] - 1, w[2] + 3, w[3] - 4 * w[4])).assembleNextTick(); } catch (e) { say('start failed at ' + w[0] + ': ' + e) } }); say('started') })
    let look = t => W.forEach(w => { try {
      let n = String(level.getBlockEntity(new BlockPos(w[1], w[2], w[3])).saveWithoutMetadata(level.registryAccess()))
      let p = String(level.getBlockEntity(new BlockPos(w[1] - 1, w[2] + 3, w[3] - 4 * w[4])).saveWithoutMetadata(level.registryAccess()))
      say(t + ' | ' + w[0] + ' | hole ' + w[1] + ' ' + w[2] + ' ' + w[3] + ' | before ' + before[w[0]] + ' | now ' + amount(level, w) + ' | ' + n.replace(/\s+/g, '') + ' | ' + (p.match(/Running:[^,}]*/) || ['?'])[0]) } catch (e) { say('look failed at ' + w[0] + ': ' + e) } })
    ;[400, 800, 1400].forEach(t => server.scheduleInTicks(t, () => look('tick ' + t)))
    server.scheduleInTicks(1410, () => { W.forEach(w => run('forceload remove ' + (w[1] - 8) + ' ' + (w[3] - 16) + ' ' + (w[1] + 8) + ' ' + (w[3] + 16))); say('finished') })
    return 1
  }))
})

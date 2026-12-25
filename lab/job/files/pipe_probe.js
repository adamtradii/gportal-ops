// pipe_probe.js : TEST ONLY, never for the real server. Lays the two buried fuel pipes from each planned place into the real tanks of the white towers (cells of w/pipe_plan.py) and measures: /oilpipes , afterwards /oiljoin
ServerEvents.commandRegistry(event => {
  let Commands = event.commands, BlockPos = Java.loadClass('net.minecraft.core.BlockPos')
  let L = {"1":{"diesel":{"first":[-1119,69,4732],"runs":[[[-1119,68,4732],[-1119,67,4732]],[[-1119,67,4733],[-1119,67,4880]],[[-1118,67,4880],[-1100,67,4880]],[[-1100,67,4881],[-1100,67,4891]],[[-1100,68,4891],[-1096,68,4891]],[[-1096,69,4891],[-1096,69,4891]],[[-1100,68,4892],[-1100,68,4901]],[[-1099,68,4901],[-1096,68,4901]],[[-1096,69,4901],[-1096,69,4901]]],"n":202},"gasoline":{"first":[-1116,69,4732],"runs":[[[-1116,68,4732],[-1116,65,4732]],[[-1117,65,4732],[-1119,65,4732]],[[-1119,65,4733],[-1119,65,4880]],[[-1118,65,4880],[-1087,65,4880]],[[-1087,65,4881],[-1087,65,4891]],[[-1087,66,4891],[-1087,69,4891]],[[-1087,65,4892],[-1087,65,4899]],[[-1087,66,4899],[-1087,69,4899]]],"n":215}},"2":{"diesel":{"first":[-1060,70,5056],"runs":[[[-1060,69,5056],[-1060,67,5056]],[[-1060,67,5055],[-1060,67,5047]],[[-1059,67,5047],[-1049,67,5047]],[[-1049,67,5046],[-1049,67,4909]],[[-1050,67,4909],[-1096,67,4909]],[[-1096,67,4908],[-1096,67,4901]],[[-1096,68,4901],[-1096,69,4901]]],"n":219},"gasoline":{"first":[-1063,70,5056],"runs":[[[-1063,69,5056],[-1063,65,5056]],[[-1063,65,5055],[-1063,65,5047]],[[-1062,65,5047],[-1049,65,5047]],[[-1049,65,5046],[-1049,65,4909]],[[-1050,65,4909],[-1087,65,4909]],[[-1087,65,4908],[-1087,65,4901]],[[-1087,66,4901],[-1087,69,4901]]],"n":217}},"3":{"diesel":{"first":[-1132,69,4812],"runs":[[[-1132,68,4812],[-1132,67,4812]],[[-1131,67,4812],[-1119,67,4812]],[[-1119,67,4813],[-1119,67,4880]],[[-1118,67,4880],[-1100,67,4880]],[[-1100,67,4881],[-1100,67,4891]],[[-1100,68,4891],[-1096,68,4891]],[[-1096,69,4891],[-1096,69,4891]]],"n":120},"gasoline":{"first":[-1132,69,4814],"runs":[[[-1132,68,4814],[-1132,65,4814]],[[-1131,65,4814],[-1119,65,4814]],[[-1119,65,4815],[-1119,65,4880]],[[-1118,65,4880],[-1087,65,4880]],[[-1087,65,4881],[-1087,65,4891]],[[-1087,66,4891],[-1087,69,4891]]],"n":131}}}
  let TOWER = [['tower 1', -1096, 4889], ['tower 2', -1088, 4889], ['tower 3', -1096, 4899], ['tower 4', -1088, 4899]], AREA = '-1136 4720 -1040 5071', PIPE = 'mekanism:basic_mechanical_pipe'
  let say = t => console.info('OILPIPE ' + t)
  let mb = (level, x, y, z) => { let b = level.getBlockEntity(new BlockPos(x, y, z)); if (b == null) return 'no tank'
    let s = String(b.saveWithoutMetadata(level.registryAccess())).replace(/\s+/g, ''), m = s.match(/TankContent:\{Fluid:\{([^}]*)\}/); if (m == null) return 0
    return (m[1].match(/amount:(\d+)/) || [0, '?'])[1] + ' ' + (m[1].match(/createdieselgenerators:(\w+)/) || [0, m[1]])[1] }
  let net = (level, x, y, z) => { try { let n = level.getBlockEntity(new BlockPos(x, y, z)).getTransmitter().getTransmitterNetwork(), f = n.getBuffer()
    return { id: String(n.getUUID()).substring(0, 8), pipes: Number(n.transmittersSize()), tanks: Number(n.getAcceptorCount()), inside: Number(f.getAmount()), fluid: String(f).replace(/^\d+ /, '') } } catch (e) { return { failed: String(e).substring(0, 120) } } }
  event.register(Commands.literal('oilpipes').requires(s => s.hasPermission(2)).executes(ctx => {
    let level = ctx.source.level, server = ctx.source.server, run = c => server.runCommandSilent('execute in minecraft:overworld run ' + c)
    let fluids = ['diesel', 'gasoline'], out = (p, f) => L[p][f].first, tk = (p, f) => { let a = out(p, f); return a[0] + ' ' + (a[1] + 1) + ' ' + a[2] }
    let lay = (p, b) => fluids.forEach(f => { L[p][f].runs.forEach(r => run('fill ' + r[0].join(' ') + ' ' + r[1].join(' ') + ' ' + b)); run('setblock ' + out(p, f).join(' ') + ' ' + (b == PIPE ? PIPE + '{connection:[I;0,2,0,0,0,0]}' : b)) })
    let fill = (p, n) => fluids.forEach(f => run('data merge block ' + tk(p, f) + ' {TankContent:{Fluid:{id:"createdieselgenerators:' + f + '",amount:' + n + '}}}'))
    let look = (p, t) => { let s = 'place ' + p + ' | ' + t; fluids.forEach(f => { let a = out(p, f); s += ' | outlet ' + f + ' ' + mb(level, a[0], a[1] + 1, a[2]) }); TOWER.forEach(w => { s += ' | ' + w[0] + ' ' + mb(level, w[1], 70, w[2]) }); say(s) }
    let nets = p => fluids.forEach(f => { let r = L[p][f].runs, a = r[1][0]; say('place ' + p + ' | the ' + f + ' line: ' + JSON.stringify(net(level, a[0], a[1], a[2])) + ', laid ' + L[p][f].n + ' pipes') })
    let empty = () => TOWER.forEach(w => run('data modify block ' + w[1] + ' 70 ' + w[2] + ' TankContent set value {}'))
    let at = (t, f) => server.scheduleInTicks(t, () => { try { f() } catch (e) { say('failed: ' + e + ' line ' + e.lineNumber) } })
    run('forceload add ' + AREA); say('chunks asked for')
    let phase = (p, T, last) => {
      at(T, () => { lay(p, PIPE); fluids.forEach(f => run('setblock ' + tk(p, f) + ' create:fluid_tank')); say('place ' + p + ' | pipes laid') })
      at(T + 20, () => { fill(p, 8000); look(p, '8 buckets put into each outlet, tick 0') })
      ;[2, 5, 20, 40, 60].forEach(k => at(T + 20 + k, () => look(p, 'tick ' + k)))
      at(T + 85, () => nets(p))
      at(T + 90, () => { fluids.forEach(f => run('setblock ' + tk(p, f) + ' create:creative_fluid_tank')) })
      at(T + 95, () => fill(p, 8000))
      at(T + 120, () => look(p, 'endless outlet, tick 0')); at(T + 220, () => look(p, 'endless outlet, tick 100'))
      at(T + 225, () => fluids.forEach(f => run('setblock ' + tk(p, f) + ' minecraft:dirt')))
      at(T + 235, () => { look(p, 'outlet gone'); nets(p); if (!last) { lay(p, 'minecraft:dirt'); empty() } })
      at(T + 245, () => { if (!last) look(p, 'pipes away, towers emptied') })
    }
    phase('3', 200, false); phase('2', 460, false); phase('1', 720, true)
    at(980, () => { run('forceload remove ' + AREA); say('finished') })
    return 1
  }))
  event.register(Commands.literal('oiljoin').requires(s => s.hasPermission(2)).executes(ctx => {
    let level = ctx.source.level, server = ctx.source.server
    say('ours diesel ' + JSON.stringify(net(level, -1119, 67, 4860))); say('ours gasoline ' + JSON.stringify(net(level, -1119, 65, 4860))); say('dock pipe ' + JSON.stringify(net(level, -1080, 67, 4889)))
    say('towers' + TOWER.map(w => ' | ' + w[0] + ' ' + mb(level, w[1], 70, w[2])).join('') + ' | small tank of the dock ' + mb(level, -1066, 70, 4889)); say('join finished')
    return 1
  }))
})

// sleep_probe.js : TEST ONLY, never for the real server. After /oilwells: which pumps go on when no player is near? The tanks of the holes are emptied, 30 seconds later we look again; then place 1 is kept awake with forceload: /oilsleep
ServerEvents.commandRegistry(event => {
  let Commands = event.commands, BlockPos = Java.loadClass('net.minecraft.core.BlockPos')
  let W = [['1 airfield north', -1112, 70, 4728], ['2 south gate', -1067, 71, 5060], ['3 rear gate', -1137, 70, 4832], ['3 other way round', -1137, 70, 4813], ['4 beside the towers', -1067, 70, 4910], ['5 hilltop', -1305, 95, 4917]]
  let say = t => console.info('OILSLEEP ' + t), LOT1 = '-1124 4717 -1101 4740'
  event.register(Commands.literal('oilsleep').requires(s => s.hasPermission(2)).executes(ctx => {
    let level = ctx.source.level, server = ctx.source.server, run = c => server.runCommandSilent('execute in minecraft:overworld run ' + c)
    let held = w => { let b = level.getBlockEntity(new BlockPos(w[1], w[2], w[3])); if (b == null) return 'no hole'
      let m = String(b.saveWithoutMetadata(level.registryAccess())).replace(/\s+/g, '').match(/TankContent:\{Fluid:\{amount:(\d+)/); return m == null ? 0 : Number(m[1]) }
    let awake = w => { let p = new BlockPos(w[1], w[2], w[3]); try { return 'things that move: ' + (level.isPositionEntityTicking(p) ? 'yes' : 'no') } catch (e) { return 'asked in vain: ' + e } }
    let who = () => { let s = ''; let it = server.getPlayerList().getPlayers().iterator(); while (it.hasNext()) { let p = it.next(); s += ' ' + Math.round(p.getX()) + ' ' + Math.round(p.getY()) + ' ' + Math.round(p.getZ()) } return s }
    let round = (T, t) => {
      server.scheduleInTicks(T, () => { try { say(t + ' | players at' + who()); W.forEach(w => say(t + ' | ' + w[0] + ' | ' + awake(w))); W.forEach(w => { held(w); run('data modify block ' + w[1] + ' ' + w[2] + ' ' + w[3] + ' Tanks[0].TankContent set value {}') }); say(t + ' | emptied: ' + W.map(w => w[0] + ' ' + held(w)).join(' | ')) } catch (e) { say('failed: ' + e + ' line ' + e.lineNumber) } })
      server.scheduleInTicks(T + 600, () => { try { say(t + ' | after 600 ticks: ' + W.map(w => w[0] + ' ' + held(w)).join(' | ')) } catch (e) { say('failed: ' + e + ' line ' + e.lineNumber) } })
    }
    round(1, 'nobody near')
    server.scheduleInTicks(610, () => { run('forceload add ' + LOT1); say('forceload on for lot 1') })
    round(660, 'lot 1 kept by forceload')
    server.scheduleInTicks(1270, () => { run('forceload remove ' + LOT1); say('finished') })
    return 1
  }))
})

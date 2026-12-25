// ticklog.js : TEST ONLY. Writes down every tick that takes more than 60 ms, with the step of the oil pack that was reached
{
  let System = Java.loadClass('java.lang.System'), Holder = Java.loadClass('net.minecraft.world.scores.ScoreHolder'), t = { a: 0 }
  let step = server => { try { let sb = server.getScoreboard(), ob = sb.getObjective('oil'); if (ob == null) return 'none'; let i = sb.getPlayerScoreInfo(Holder.forNameOnly('step'), ob); return i == null ? '?' : String(i.value()) } catch (e) { return 'x' + e } }
  ServerEvents.tick(event => {
    let n = System.nanoTime() / 1000000, d = n - t.a, mean = 0; t.a = n
    let s = step(event.server); if (s != 'none' && d > 60) console.info('TICKLOG ' + Math.round(d) + ' ms from tick to tick, step now ' + s + ' at tick ' + event.server.getTickCount())
  })
}

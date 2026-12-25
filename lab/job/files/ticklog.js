// ticklog.js : TEST ONLY. Writes down every tick that takes more than 70 ms while the factory pack runs, with the step it had reached
let FACTICK = { a: 0, holder: Java.loadClass('net.minecraft.world.scores.ScoreHolder') }
ServerEvents.tick(event => {
  let n = Date.now(), d = n - FACTICK.a; FACTICK.a = n
  if (d < 70) return
  let s = 'none', sb = event.server.getScoreboard(), ob = sb.getObjective('factory')
  if (ob != null) { let i = sb.getPlayerScoreInfo(FACTICK.holder.forNameOnly('step'), ob); s = i == null ? '?' : String(i.value()) }
  if (s != 'none') console.info('TICKLOG ' + d + ' ms, step ' + s + ' at tick ' + event.server.getTickCount())
})

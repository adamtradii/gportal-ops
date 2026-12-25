// ticklog.js : TEST ONLY. Writes down every tick that takes more than 60 ms while the oil pack runs, with the step it had reached
let OILTICK = { a: 0, holder: Java.loadClass('net.minecraft.world.scores.ScoreHolder') }
ServerEvents.tick(event => {
  let n = Date.now(), d = n - OILTICK.a; OILTICK.a = n
  if (d < 60) return
  let s = 'none', sb = event.server.getScoreboard(), ob = sb.getObjective('oil')
  if (ob != null) { let i = sb.getPlayerScoreInfo(OILTICK.holder.forNameOnly('step'), ob); s = i == null ? '?' : String(i.value()) }
  if (s != 'none') console.info('TICKLOG ' + d + ' ms, step ' + s + ' at tick ' + event.server.getTickCount())
})

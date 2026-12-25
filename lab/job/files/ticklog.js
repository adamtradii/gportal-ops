// ticklog.js : TEST ONLY. Writes down every long tick together with the step at which the pack `power` was (scoreboard `power`, holder `step`).
let TLG = 0, TLN = 0
ServerEvents.tick(event => {
  let now = Date.now(), d = now - TLG; TLG = now
  if (d > 110 && TLN++ < 400) {
    let t = ''
    try {
      let sb = event.server.getScoreboard(), o = sb.getObjective('power')
      if (o) { let H = Java.loadClass('net.minecraft.world.scores.ScoreHolder'), i = sb.getPlayerScoreInfo(H.forNameOnly('step'), o); t = i ? ' step ' + i.value() : ' no step' }
    } catch (e) { t = ' ' + e }
    console.info('TICKLOG ' + d + ' ms' + t)
  }
})

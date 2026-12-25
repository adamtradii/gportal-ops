// lag study: writes down how long every tick took (the 100 values that the game keeps itself), once every 100 ticks; `lagtick` tells the number of the tick
ServerEvents.tick(event => {
  const s = event.server
  const t = s.tickCount
  if (t % 100 != 99) return
  const a = s.tickTimesNanos
  const o = []
  for (let i = 0; i < 100; i++) o.push((Number(a[i]) / 1000000).toFixed(2))
  console.info('LAGT ' + t + ' ' + o.join(' '))
})
ServerEvents.commandRegistry(event => {
  const { commands: Commands } = event
  event.register(Commands.literal('lagtick').requires(q => q.hasPermission(4)).executes(ctx => { console.info('LAGN ' + ctx.source.server.tickCount); return 1 }))
})

// oil_start.js : KubeJS server script. Starts a pasted or built pumpjack by itself.
// The blueprint holds an invisible marker (entity minecraft:marker, tag "usmb_oil") inside the pivot bearing. As soon as it appears (the build tool and the hired builder set entities last) this script
// sets the beam in motion, once, and takes the marker away. Nothing is searched and nothing runs in between. If it does not succeed the marker stays and the next loading of the chunk tries again.
ServerEvents.tags('fluid', event => { event.add('tfmg:flammable', 'createdieselgenerators:gasoline') })          // the flare stack burns gasoline too
EntityEvents.spawned('minecraft:marker', event => {
  let e = event.entity
  if (!e.getTags().contains('usmb_oil')) return
  let level = event.level, server = event.server, tries = 0
  let log = t => console.info('[Oil] ' + t)
  let start = () => {
    if (!e.isAlive()) return
    let p = e.blockPosition(), be = level.getBlockEntity(p), where = p.getX() + ' ' + p.getY() + ' ' + p.getZ()
    if (String(level.getBlock(p).getId()) != 'createdieselgenerators:pumpjack_bearing' || !be) { if (++tries < 30) server.scheduleInTicks(40, start); else log('no pivot bearing at ' + where); return }
    if (be.isRunning()) { log('pumpjack at ' + where + ' runs'); e.discard(); return }
    be.assembleNextTick()
    if (++tries < 30) server.scheduleInTicks(tries < 5 ? 10 : 100, start); else log('pumpjack at ' + where + ' does not start: ' + be.getLastAssemblyException())
  }
  server.scheduleInTicks(20, start)
})

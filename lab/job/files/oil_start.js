// oil_start.js : KubeJS server script. Starts a pasted or built pumpjack by itself and mends the looks of the refinery tower.
// The blueprint holds invisible markers (entity minecraft:marker): tag "usmb_oil" inside the pivot bearing of a pumpjack, tag "usmb_oil_tower" in the middle of the top level of a tower.
// As soon as a marker appears (the build tool and the hired builder set entities last) this script does its work there once and takes the marker away. Nothing is searched and nothing runs in between.
ServerEvents.tags('fluid', event => { event.add('tfmg:flammable', 'createdieselgenerators:gasoline') })          // the flare stack burns gasoline too
EntityEvents.spawned('minecraft:marker', event => {
  let e = event.entity, tags = e.getTags(), jack = tags.contains('usmb_oil')
  if (!jack && !tags.contains('usmb_oil_tower')) return
  let level = event.level, server = event.server, tries = 0
  let log = t => console.info('[Oil] ' + t)
  let id = p => String(level.getBlock(p).getId())
  let place = p => p.getX() + ' ' + p.getY() + ' ' + p.getZ()
  let tower = () => {
    if (!e.isAlive()) return
    let p = e.blockPosition(), n = 0
    for (let dx = -1; dx <= 1; dx++) for (let dz = -1; dz <= 1; dz++) {
      let q = p.offset(dx, 0, dz)
      if (id(q) == 'createdieselgenerators:distillation_tank') { level.getBlockEntity(q).updateVerticalMulti(); n++ }
    }
    if (n || ++tries >= 30) { log('tower at ' + place(p) + ': ' + n + ' columns looked at'); e.discard() } else server.scheduleInTicks(40, tower)
  }
  let start = () => {
    if (!e.isAlive()) return
    let p = e.blockPosition(), be = level.getBlockEntity(p)
    if (id(p) != 'createdieselgenerators:pumpjack_bearing' || !be) { if (++tries < 30) server.scheduleInTicks(40, start); else log('no pivot bearing at ' + place(p)); return }
    if (be.isRunning()) { log('pumpjack at ' + place(p) + ' runs'); e.discard(); return }
    be.assembleNextTick()
    if (++tries < 30) server.scheduleInTicks(tries < 5 ? 10 : 100, start); else log('pumpjack at ' + place(p) + ' does not start: ' + be.getLastAssemblyException())
  }
  server.scheduleInTicks(20, jack ? start : tower)
})

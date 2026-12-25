// oil_start.js : KubeJS server script. Starts a pasted or built pumpjack by itself, and looks after the lift of the factory.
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
// The lifts. The marker of each (tag "usmb_lift"; further lifts have "usmb_lift_more", so that the factory pack, which takes away every "usmb_lift", never touches them) stands inside the elevator pulley and STAYS there. When the lift has just been built, and each time this land is loaded again, the script looks at it for a few seconds:
// is the cabin not on its rope yet, it is hung on (the same as a click with an empty hand on the pulley) and makes one ride past all stops (before its first ride a cabin does not open its door); then the marker
// gets the tag "usmb_lift_ok": the data pack waits for it. Is the cabin lost (a power cut), the data pack is asked once to set a new one. Nothing runs in between.
EntityEvents.spawned('minecraft:marker', event => {
  let e = event.entity
  if (!e.getTags().contains('usmb_lift') && !e.getTags().contains('usmb_lift_more')) return
  let level = event.level, server = event.server, tries = 0, empty = 0
  let p = e.blockPosition(), where = p.getX() + ' ' + p.getY() + ' ' + p.getZ()
  let log = t => console.info('[Lift] ' + t)
  let again = 'factory:lift/again'; e.getTags().forEach(t => { if (String(t).startsWith('again ')) again = String(t).slice(6) })      // a further lift names the function of its own pack: tag "again <function>"
  let tour = (stops, i, waited) => {                                                 // from stop to stop, from below; the last one is the hall
    let be = level.getBlockEntity(p), c = be ? be.movedContraption : null
    if (!e.isAlive() || !c) { log('the first ride of the lift at ' + where + ' was cut off'); return }
    let q = stops[i], there = Math.abs(c.getY() - q.getY() + c.getContraption().getContactYOffset()) < 0.01
    if (!there && waited % 15 == 0) { let b = level.getBlockState(q); b.getBlock().callToContactAndUpdate(column(c), b, level, q, false) }
    if (!there) { if (waited < 60) server.scheduleInTicks(20, () => tour(stops, i, waited + 1)); else log('the lift at ' + where + ' does not reach the stop at height ' + q.getY()); return }
    if (i + 1 < stops.length) { server.scheduleInTicks(20, () => tour(stops, i + 1, 0)); return }
    e.addTag('usmb_lift_ok'); remember(stops); log('the lift at ' + where + ' runs, ' + stops.length + ' stops')
  }
  let column = c => Java.loadClass('com.simibubi.create.content.contraptions.elevator.ElevatorColumn').get(level, c.getContraption().getGlobalColumn())
  let remember = stops => {                                                          // for PlayerEvents.loggedIn below: where the doors of this lift are
    let all = level.persistentData.contains('usmb_lifts') ? JSON.parse('' + level.persistentData.getString('usmb_lifts')) : {}
    all[where] = stops.map(q => [p.getX() + 0.5 + (q.getX() > p.getX() ? 4 : -4), q.getY() - 1, p.getZ() + 0.5]); level.persistentData.putString('usmb_lifts', JSON.stringify(all))      // the doors look east or west
  }
  let look = () => {
    if (!e.isAlive()) return
    let be = level.getBlockEntity(p), why = ''
    let later = t => { if (++tries < 40) server.scheduleInTicks(t, look); else log('the lift at ' + where + ' does not start' + why) }
    if (String(level.getBlock(p).getId()) != 'create:elevator_pulley' || !be) { why = ': no pulley there'; later(40); return }
    if (be.running) {
      if (be.movedContraption != null) {
        let stops = []; column(be.movedContraption).getContacts().forEach(q => stops.push(q))
        if (e.getTags().contains('usmb_lift_ok')) { if (stops.length) remember(stops); log('the lift at ' + where + ' runs') } else tour(stops, 0, 0)
        return
      }
      if (++empty < 10) { later(20); return }                                      // the cabin is an entity: it can come a moment later than the pulley
      log('the lift at ' + where + ' has lost its cabin: a new one is set'); server.runCommandSilent('function ' + again); return
    }
    if (be.getSpeed() == 0) { why = ': the motor does not turn'; later(20); return }
    let x = be.getLastAssemblyException(); why = x ? ': ' + x.component.getString() : ''
    be.assembleNextTick = true; later(tries < 5 ? 10 : 60)
  }
  server.scheduleInTicks(20, look)
})
// Who left the game inside a lift comes back in front of its nearest door: the cabin may have gone since, and he would fall.
PlayerEvents.loggedIn(event => {
  let p = event.player, bag = p.level.persistentData
  if (!bag.contains('usmb_lifts')) return
  let all = JSON.parse('' + bag.getString('usmb_lifts'))
  Object.keys(all).forEach(k => {
    let c = k.split(' ').map(q => parseInt(q)), doors = all[k], best = doors[0]
    if (Math.abs(p.getX() - c[0] - 0.5) > 1.5 || Math.abs(p.getZ() - c[2] - 0.5) > 1.5 || p.getY() < best[1] - 3 || p.getY() > c[1]) return
    if (String(p.level.getBlock(c[0], c[1], c[2]).getId()) != 'create:elevator_pulley') return      // the lift has been taken away
    doors.forEach(q => { if (Math.abs(q[1] - p.getY()) < Math.abs(best[1] - p.getY())) best = q })
    event.server.runCommandSilent('tp ' + p.getGameProfile().getName() + ' ' + best.join(' ')); console.info('[Lift] somebody came back inside the lift at ' + k + ': put in front of the door at height ' + best[1])
  })
})

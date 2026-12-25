// lift_test.js : TEST ONLY, never for the real server. /lt <word> ...   rides of a test player through the real elevator: he clicks the button and chooses the floor with the game's own packets; his body is a villager without a will
// that the game (Create's own collision) carries, and he sends that place as a client does, 20 times a second.
let LTS = { stops: [], cab: null, job: null, log: [], n: 0, bad: 0, wrong: 0, sent: 0, watch: {} }
ServerEvents.commandRegistry(event => {
  let Commands = event.getCommands(), Arguments = event.getArguments()
  event.register(Commands.literal('lt').requires(s => s.hasPermission(2)).then(Commands.argument('what', Arguments.GREEDY_STRING.create(event)).executes(ctx => {
    let w = String(Arguments.GREEDY_STRING.getResult(ctx, 'what')).trim().split(/\s+/), level = ctx.source.getServer().overworld()
    try { return ltDo(level, w) } catch (e) { console.info('LT FAILED ' + w.join(' ') + ': ' + e + ' ' + (e.stack || '')); return 0 }
  })))
})
let LTC = name => Java.loadClass(name)
let ltSay = t => { console.info('LT ' + t); return 1 }
let ltPos = (x, y, z) => new (LTC('net.minecraft.core.BlockPos'))(x, y, z)
let ltPlayer = level => level.getServer().getPlayerList().getPlayerByName('Tester')
let ltPulley = level => level.getBlockEntity(ltPos(LTS.p[0], LTS.p[1], LTS.p[2]))
function ltDo(level, w) {
  let k = w[0]
  if (k == 'setup') {            // setup <pulley x y z> <1 = doors east, -1 = doors west> <floor block y> ...
    LTS.p = [parseInt(w[1]), parseInt(w[2]), parseInt(w[3])]; LTS.d = parseInt(w[4]); LTS.stops = w.slice(5).map(q => parseInt(q)); LTS.log = []; LTS.n = 0; LTS.bad = 0; LTS.wrong = 0; LTS.sent = 0; return ltSay('setup ' + LTS.p + ' stops ' + LTS.stops)
  }
  if (k == 'status') {
    let be = ltPulley(level), c = be && be.movedContraption, s = { running: be ? be.running : null, offset: be ? be.offset : null, speed: be ? be.getSpeed() : null, cabin: c ? [c.getX(), c.getY(), c.getZ()] : null, stops: [] }
    if (be && be.getLastAssemblyException()) s.why = String(be.getLastAssemblyException().component.getString())
    if (c) { let ec = c.getContraption(); s.blocks = ec.getBlocks().size(); s.arrived = ec.arrived; s.passengers = c.getPassengers().size() }
    LTS.stops.forEach(f => { let q = ltPos(LTS.p[0] + 2 * LTS.d, f + 2, LTS.p[2] + 1), b = level.getBlockEntity(q), n = b ? b.getNames() : null; s.stops.push({ y: f, contact: '' + level.getBlockState(q), name: n ? String(n.getFirst()) + '/' + String(n.getSecond()) : null, door: ('' + level.getBlockState(ltPos(LTS.p[0] + 2 * LTS.d, f + 1, LTS.p[2]))).indexOf('open=true') >= 0 }) })
    return ltSay('status ' + JSON.stringify(s))
  }
  if (k == 'rides') { LTS.queue = w.slice(1).map(q => q.split('-').map(n => parseInt(n))); LTS.job = null; return ltSay('rides ' + LTS.queue.length) }   // rides 0-2 2-1 ...
  if (k == 'watch') { LTS.watch = {}; LTS.watching = w[1] != 'off'; return ltSay('watch ' + LTS.watching) }                                              // everything that is alive or lies in the shaft and its lobbies
  if (k == 'watched') { Object.keys(LTS.watch).forEach(q => ltSay('watched ' + q + ' ' + JSON.stringify(LTS.watch[q]))); return ltSay('watched end') }
  if (k == 'go') { ltGo(level, parseInt(w[1])); return ltSay('go ' + w[1]) }
  if (k == 'press') { ltPress(level, parseInt(w[1])); return ltSay('press ' + w[1]) }
  if (k == 'path') {             // path <x y z> <x y z> : a colonist's own path search between two places: does it arrive, does it step on the sill or into the shaft
    let list = level.getEntities(null, new (LTC('net.minecraft.world.phys.AABB'))(-1500, 40, 4600, -900, 130, 5100)), who = null
    list.forEach(q => { if (!who && /minecolonies.citizen/.test('' + q.getType())) who = q })
    let a = ltPos(parseInt(w[1]), parseInt(w[2]), parseInt(w[3])), b = ltPos(parseInt(w[4]), parseInt(w[5]), parseInt(w[6])), nav = who.getNavigation()
    let J = LTC('com.minecolonies.core.entity.pathfinding.pathjobs.PathJobMoveToLocation'), job = new J(level, a, b, 200, who); job.setPathingOptions(nav.getPathingOptions()); let path = job.call(), n = path ? path.getNodeCount() : 0, e = n ? path.getNode(n - 1) : null, inside = 0
    for (let i = 0; i < n; i++) { let q = path.getNode(i); let e = (q.x - LTS.p[0]) * LTS.d; if (e >= -1 && e <= 2 && q.z >= LTS.p[2] - 2 && q.z <= LTS.p[2] + 1 && q.y < LTS.p[1]) inside++ }
    return ltSay('path ' + w.slice(1).join(' ') + ': nodes ' + n + ', reaches ' + (path ? path.canReach() : null) + ', ends ' + (e ? [e.x, e.y, e.z] : null) + ', nodes in shaft, sill or ladder ' + inside)
  }
  if (k == 'report') { LTS.log.forEach(q => ltSay('ride ' + JSON.stringify(q))); return ltSay('report rides ' + LTS.n + ' bad ' + LTS.bad + ' places sent ' + LTS.sent + ' refused by the server ' + LTS.wrong) }
  return ltSay('unknown word ' + k)
}
function ltPress(level, i) {     // the player clicks the call button with an empty hand: the packet a client sends, with the server's own check of the distance
  let p = ltPlayer(level), f = LTS.stops[i], q = ltPos(LTS.p[0] + 3 * LTS.d, f + 2, LTS.p[2] + 1), V = LTC('net.minecraft.world.phys.Vec3'), D = LTC('net.minecraft.core.Direction'), H = LTC('net.minecraft.world.InteractionHand')
  let hit = new (LTC('net.minecraft.world.phys.BlockHitResult'))(new V(q.getX() + 0.5 - LTS.d * 0.38, q.getY() + 0.5, q.getZ() + 0.5), LTS.d > 0 ? D.EAST : D.WEST, q, false)
  p.connection.handleUseItemOn(new (LTC('net.minecraft.network.protocol.game.ServerboundUseItemOnPacket'))(H.MAIN_HAND, hit, ++LTS.seq || (LTS.seq = 1)))
}
function ltGo(level, i) {        // the panel in the cabin: Create's own packet
  let c = ltPulley(level).movedContraption, K = LTC('com.simibubi.create.content.contraptions.elevator.ElevatorTargetFloorPacket')
  new K(c, LTS.stops[i] + 2).handle(ltPlayer(level))
}
function ltBody(level) { let b = null; level.getEntities(null, new (LTC('net.minecraft.world.phys.AABB'))(LTS.p[0] - 60, 30, LTS.p[2] - 60, LTS.p[0] + 60, 120, LTS.p[2] + 60)).forEach(q => { if (q.getTags().contains('lt_body')) b = q }); return b }
ServerEvents.tick(event => {
  let level = event.server.overworld()
  if (!LTS.p) return
  if (LTS.watching && event.server.getTickCount() % 5 == 0) {
    let A = LTC('net.minecraft.world.phys.AABB')
    level.getEntities(null, new A(LTS.p[0] - 6, LTS.stops[0] - 3, LTS.p[2] - 1.5, LTS.p[0] + 7, LTS.p[1] + 1, LTS.p[2] + 2.5)).forEach(q => {
      let t = '' + q.getType(); if (/marker|glue|contraption|entity.minecraft.player/.test(t) || q.getTags().contains('lt_body')) return
      let id = t + ' ' + q.getId(), r = LTS.watch[id] || (LTS.watch[id] = { min: 999, max: -999, hp0: q.getHealth ? q.getHealth() : null }); r.min = Math.min(r.min, q.getY()); r.max = Math.max(r.max, q.getY()); r.at = [q.getX(), q.getY(), q.getZ()].map(v => Math.round(v * 100) / 100); r.hp = q.getHealth ? q.getHealth() : null; r.tag = String(q.getTags())
    })
  }
  if (!LTS.queue || (!LTS.job && LTS.queue.length == 0)) return
  try { ltStep(event.server, level) } catch (e) { console.info('LT FAILED step: ' + e + ' ' + (e.stack || '')); LTS.queue = null; LTS.job = null }
})
function ltStep(server, level) {
  let X = e => LTS.p[0] + 0.5 + LTS.d * e, t = server.getTickCount(), p = ltPlayer(level), P = LTS.p, be = ltPulley(level), c = be && be.movedContraption
  if (!LTS.job) {                // a new ride: the body stands in the lobby of the first floor
    let q = LTS.queue.shift(); LTS.job = { a: q[0], b: q[1], s: 'place', t: t, t0: t, r: { from: q[0], to: q[1] } }
    let old = ltBody(level); if (old) old.discard()
    let f = LTS.stops[q[0]], spot = [[X(3 + Math.random()), P[2] + 0.2 + Math.random() * 0.6]][0]
    server.runCommandSilent('summon minecraft:villager ' + spot[0].toFixed(2) + ' ' + (f + 1) + ' ' + spot[1].toFixed(2) + ' {Tags:["lt_body"],PersistenceRequired:1b,Silent:1b,Offers:{Recipes:[]}}')
    server.runCommandSilent('team add lt'); server.runCommandSilent('team modify lt collisionRule never'); server.runCommandSilent('team join lt Tester'); server.runCommandSilent('team join lt @e[tag=lt_body]')
    server.runCommandSilent('tp Tester ' + spot[0].toFixed(2) + ' ' + (f + 1) + ' ' + spot[1].toFixed(2) + (LTS.d > 0 ? ' 90 20' : ' -90 20')); return
  }
  let j = LTS.job, b = ltBody(level); if (!b) { if (t - j.t > 40) { ltEnd(j, false, 'the body is gone'); } return }
  try { b.getBrain().removeAllBehaviors() } catch (e) { } b.getNavigation().stop()
  let fa = LTS.stops[j.a], fb = LTS.stops[j.b], next = s => { j.s = s; j.t = t }, walk = (x, z) => {
    let dx = x - b.getX(), dz = z - b.getZ(), d = Math.sqrt(dx * dx + dz * dz); if (d < 0.12) return true
    let v = Math.min(0.13, d); b.setDeltaMovement(new (LTC('net.minecraft.world.phys.Vec3'))(dx / d * v, b.getDeltaMovement().y(), dz / d * v)); return false }
  // what a client does: tells the server where he is
  if (t - j.t0 > 4) {
    let y0 = p.getY(), K = LTC('net.minecraft.network.protocol.game.ServerboundMovePlayerPacket$Pos'); p.connection.handleMovePlayer(new K(b.getX(), b.getY(), b.getZ(), b.onGround())); LTS.sent++
    if (Math.abs(p.getX() - b.getX()) + Math.abs(p.getY() - b.getY()) + Math.abs(p.getZ() - b.getZ()) > 0.07) { LTS.wrong++; j.r.refused = (j.r.refused || 0) + 1 }
  }
  let door = f => ('' + level.getBlockState(ltPos(P[0] + 2 * LTS.d, f + 1, P[2]))).indexOf('open=true') >= 0
  let floor = c ? c.getY() - 3 : null       // the top of the cabin's floor: the anchor is the roof block (floor + 4), the floor's top is floor + 1
  if (j.s == 'place') { if (t - j.t0 < 20) return; j.r.hp0 = b.getHealth(); j.r.cabin_at = c ? Math.round(c.getY() * 100) / 100 : null; if (door(fa) && Math.abs(floor - fa - 1) < 0.01) next('in'); else { ltPress(level, j.a); j.called = t; next('wait') } return }
  if (j.s == 'wait') { if (door(fa) && Math.abs(floor - fa - 1) < 0.01) { j.r.call_ticks = t - j.called; next('in') } else if (t - j.t > 400) ltEnd(j, false, 'the cabin does not come'); return }
  if (j.s == 'in') { if (!j.spot) j.spot = [[X(0), P[2] + 0.5], [X(-0.95), P[2] - 0.45], [X(0.9), P[2] - 0.4], [X(-0.9), P[2] + 1.3]][LTS.n % 4]; if (!j.front) { if (walk(X(2.9), P[2] + 0.6)) j.front = true } else if (!j.mid) { if (walk(X(0), P[2] + 0.6)) j.mid = true } else if (walk(j.spot[0], j.spot[1])) { j.y = b.getY(); ltGo(level, j.b); j.go = t; j.lo = 9; j.hi = -9; next('ride') } if (j.s == 'in' && t - j.t > 300) ltEnd(j, false, 'cannot walk in'); return }
  if (j.s == 'ride') {
    if (c) { let r = b.getY() - floor; j.lo = Math.min(j.lo, r); j.hi = Math.max(j.hi, r) }
    if (door(fb) && Math.abs(floor - fb - 1) < 0.01 && t - j.go > 5) { j.r.ride_ticks = t - j.go; j.r.above_floor = [Math.round(j.lo * 1000) / 1000, Math.round(j.hi * 1000) / 1000]; next('out') } else if (t - j.t > 600) ltEnd(j, false, 'does not arrive'); return }
  if (j.s == 'out') { if (!j.mid2) { if (walk(X(0), P[2] + 0.6)) j.mid2 = true } else if (walk(X(3.5), P[2] + 0.6)) { ltEnd(j, Math.abs(b.getY() - fb - 1) < 0.1 && b.getHealth() == j.r.hp0, ''); return } if (t - j.t > 300) ltEnd(j, false, 'cannot walk out'); return }
  function ltEnd(j, ok, why) { j.r.ok = ok; if (why) j.r.why = why; if (b) { j.r.end = [b.getX(), b.getY(), b.getZ()].map(v => Math.round(v * 100) / 100); j.r.hp = b.getHealth() } j.r.player = [p.getX(), p.getY(), p.getZ()].map(v => Math.round(v * 100) / 100); LTS.n++; if (!ok) LTS.bad++; LTS.log.push(j.r); ltSay('ride ' + LTS.n + ' ' + JSON.stringify(j.r)); LTS.job = null; if (LTS.queue.length == 0) { if (b) b.discard(); ltSay('all rides done, bad ' + LTS.bad) } }
}

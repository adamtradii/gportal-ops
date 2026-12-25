// turbo_test.js : TEST ONLY, never for the real server. /tt <word> ...   test players walk, click, look and ride with the game's own packets, so the server checks every step as it does for a real player.
let TTS = { st: [{"n": 1, "name": "Great Hall", "at": [-1258, 68, 4946], "t": 0, "col": 0, "row": 0, "door": [[-1258, 69, 4944], [-1257, 71, 4944], [-1258, 71, 4944], [-1259, 71, 4944], [-1257, 70, 4944], [-1258, 70, 4944], [-1259, 70, 4944], [-1257, 69, 4944], [-1259, 69, 4944]]}, {"n": 2, "name": "Machine hall", "at": [-1260, 68, 4782], "t": 0, "col": 0, "row": 1, "door": [[-1260, 69, 4780], [-1259, 71, 4780], [-1260, 71, 4780], [-1261, 71, 4780], [-1259, 70, 4780], [-1260, 70, 4780], [-1261, 70, 4780], [-1259, 69, 4780], [-1261, 69, 4780]]}, {"n": 3, "name": "Supply depot", "at": [-1235, 68, 4848], "t": 2, "col": 0, "row": 2, "door": [[-1235, 69, 4850], [-1236, 71, 4850], [-1235, 71, 4850], [-1234, 71, 4850], [-1236, 70, 4850], [-1235, 70, 4850], [-1234, 70, 4850], [-1236, 69, 4850], [-1234, 69, 4850]]}, {"n": 4, "name": "Hilltop", "at": [-1247, 103, 4908], "t": 3, "col": 0, "row": 3, "door": [[-1249, 104, 4908], [-1249, 106, 4907], [-1249, 106, 4908], [-1249, 106, 4909], [-1249, 105, 4907], [-1249, 105, 4908], [-1249, 105, 4909], [-1249, 104, 4907], [-1249, 104, 4909]]}, {"n": 5, "name": "Factory", "at": [-1252, 43, 4922], "t": 1, "col": 0, "row": 4, "door": [[-1250, 44, 4922], [-1250, 46, 4923], [-1250, 46, 4922], [-1250, 46, 4921], [-1250, 45, 4923], [-1250, 45, 4922], [-1250, 45, 4921], [-1250, 44, 4923], [-1250, 44, 4921]]}, {"n": 6, "name": "Headquarters", "at": [-1166, 69, 4913], "t": 2, "col": 1, "row": 0, "door": [[-1166, 70, 4915], [-1167, 72, 4915], [-1166, 72, 4915], [-1165, 72, 4915], [-1167, 71, 4915], [-1166, 71, 4915], [-1165, 71, 4915], [-1167, 70, 4915], [-1165, 70, 4915]]}, {"n": 7, "name": "Hangars", "at": [-1127, 69, 4789], "t": 1, "col": 1, "row": 1, "door": [[-1125, 70, 4789], [-1125, 72, 4790], [-1125, 72, 4789], [-1125, 72, 4788], [-1125, 71, 4790], [-1125, 71, 4789], [-1125, 71, 4788], [-1125, 70, 4790], [-1125, 70, 4788]]}, {"n": 8, "name": "Fuel towers", "at": [-1079, 69, 4909], "t": 0, "col": 1, "row": 2, "door": [[-1079, 70, 4907], [-1078, 72, 4907], [-1079, 72, 4907], [-1080, 72, 4907], [-1078, 71, 4907], [-1079, 71, 4907], [-1080, 71, 4907], [-1078, 70, 4907], [-1080, 70, 4907]]}, {"n": 9, "name": "South gate", "at": [-1096, 69, 5021], "t": 0, "col": 1, "row": 3, "door": [[-1096, 70, 5019], [-1095, 72, 5019], [-1096, 72, 5019], [-1097, 72, 5019], [-1095, 71, 5019], [-1096, 71, 5019], [-1097, 71, 5019], [-1095, 70, 5019], [-1097, 70, 5019]]}, {"n": 10, "name": "Oil station", "at": [-1109, 69, 4746], "t": 1, "col": 1, "row": 4, "door": [[-1107, 70, 4746], [-1107, 72, 4747], [-1107, 72, 4746], [-1107, 72, 4745], [-1107, 71, 4747], [-1107, 71, 4746], [-1107, 71, 4745], [-1107, 70, 4747], [-1107, 70, 4745]]}], jobs: {}, later: [], rec: {}, n: 0, bad: 0, alarm: 0, seq: 1, dog: {} }
ServerEvents.commandRegistry(event => {
  let Commands = event.getCommands(), Arguments = event.getArguments()
  event.register(Commands.literal('tt').requires(s => s.hasPermission(2)).then(Commands.argument('what', Arguments.GREEDY_STRING.create(event)).executes(ctx => {
    let w = String(Arguments.GREEDY_STRING.getResult(ctx, 'what')).trim().split(/\s+/), server = ctx.source.getServer()
    if (w[0] == 'aims' || w[0] == 'lead' || w[0] == 'citizen') { TTS.later.push(w); return 1 }          // a command inside a command waits for the end of the outer one: these words run in the next tick, where commands work at once
    try { return ttDo(server, server.overworld(), w) } catch (e) { console.info('TT FAILED ' + w.join(' ') + ': ' + e + ' ' + (e.stack || '')); return 0 }
  })))
})
let TTC = name => Java.loadClass(name)
let ttSay = t => { console.info('TT ' + t); return 1 }
let ttPos = (x, y, z) => new (TTC('net.minecraft.core.BlockPos'))(x, y, z)
let ttP = (server, name) => server.getPlayerList().getPlayerByName(name)
let ttSt = n => TTS.st.filter(q => q.n == n)[0]
let ttTurn = (x, z, t) => { for (let i = 0; i < ((t % 4) + 4) % 4; i++) { let a = -z; z = x; x = a } return [x, z] }
let ttW = (s, x, y, z) => { let q = ttTurn(x, z, s.t); return [s.at[0] + 0.5 + q[0], s.at[1] + 1 + y, s.at[2] + 0.5 + q[1]] }                       // local -> world
let ttL = (s, p) => { let q = ttTurn(p.getX() - s.at[0] - 0.5, p.getZ() - s.at[2] - 0.5, 4 - s.t); return [q[0], p.getY() - s.at[1] - 1, q[1]] }  // world -> local
let ttR = v => Math.round(v * 1000) / 1000
let ttScore = (server, k) => { let b = server.getScoreboard(), o = b.getObjective('turbolift'); if (!o) return null; let i = b.getPlayerScoreInfo(TTC('net.minecraft.world.scores.ScoreHolder').forNameOnly('#' + k), o); return i ? i.value() : null }
let ttDoor = (level, s) => { let o = ''; s.door.forEach(c => { let b = '' + level.getBlockState(ttPos(c[0], c[1], c[2])); o += b.indexOf('sliding_door') < 0 ? '-' : (b.indexOf('open=true') >= 0 ? 'O' : 'S') + (b.indexOf('locked=true') >= 0 ? 'l' : '') + (b.indexOf('powered=true') >= 0 ? 'p' : '') }); return o }
let ttOpen = (level, s) => { let b = '' + level.getBlockState(ttPos(s.door[0][0], s.door[0][1], s.door[0][2])); return b.indexOf('open=true') >= 0 }
let ttAABB = () => TTC('net.minecraft.world.phys.AABB')
let ttMine = (level, s) => { let o = []; let A = ttAABB(); level.getEntities(null, new A(s.at[0] - 5, s.at[1] - 2, s.at[2] - 5, s.at[0] + 6, s.at[1] + 6, s.at[2] + 6)).forEach(e => { if (e.getTags().contains('tl_s' + s.n)) o.push(e) }); return o }
function ttField(level, n, m) { let r = null; ttMine(level, ttSt(n)).forEach(e => { if (e.getTags().contains('tl_go' + m)) r = e }); return r }
function ttMove(p, x, y, z, yaw, pitch, ground) { let K = TTC('net.minecraft.network.protocol.game.ServerboundMovePlayerPacket$PosRot'); p.connection.handleMovePlayer(new K(x, y, z, yaw, pitch, ground)) }
function ttAim(p, x, y, z) { let dx = x - p.getX(), dy = y - p.getEyeY(), dz = z - p.getZ(), h = Math.sqrt(dx * dx + dz * dz); return [Math.atan2(-dx, dz) * 180 / Math.PI, -Math.atan2(dy, h) * 180 / Math.PI] }
function ttPlate(n, m) { let s = ttSt(n), k = ttSt(m); return ttW(s, k.col == 0 ? 0.775 : -0.775, [2.36, 2.08, 1.80, 1.52, 1.24][k.row], 1.44) }
function ttClick(server, level, who, n, m, left) {
  let p = ttP(server, who), e = ttField(level, n, m); if (!e) return 'no touch field ' + m + ' in cabin ' + n
  let c = ttPlate(n, m), a = ttAim(p, c[0], c[1], c[2]); ttMove(p, p.getX(), p.getY(), p.getZ(), a[0], a[1], true)
  let K = TTC('net.minecraft.network.protocol.game.ServerboundInteractPacket'), H = TTC('net.minecraft.world.InteractionHand')
  p.connection.handleInteract(left ? K.createAttackPacket(e, p.isShiftKeyDown()) : K.createInteractionPacket(e, p.isShiftKeyDown(), H.MAIN_HAND)); return 'clicked ' + m
}
function ttSneak(p, on) { let K = TTC('net.minecraft.network.protocol.game.ServerboundPlayerCommandPacket'), A = TTC('net.minecraft.network.protocol.game.ServerboundPlayerCommandPacket$Action'); p.connection.handlePlayerCommand(new K(p, on ? A.PRESS_SHIFT_KEY : A.RELEASE_SHIFT_KEY)) }
function ttDo(server, level, w) {
  let k = w[0]
  if (k == 'state') {            // state [n ...]
    let o = { run: ttScore(server, 'run'), watch: ttScore(server, 'watch'), time: level.getLevelData().getGameTime(), st: {} }, only = w.slice(1).map(q => parseInt(q))
    TTS.st.forEach(s => { if (only.length && only.indexOf(s.n) < 0) return; let r = {}; ['ok', 'd', 'c', 'r', 'to', 'w', 't', 'a', 'p', 'u', 'q', 'f' ].forEach(q => { let v = ttScore(server, q == 'f' ? 'f' + s.n + '_0' : q + s.n); if (v) r[q] = v }); r.door = ttDoor(level, s); let e = ttMine(level, s), c = {}; e.forEach(q => { let t = ('' + q.getType()).split('.').pop(); c[t] = (c[t] || 0) + 1 }); if (e.length) r.drawn = c; o.st[s.n] = r })
    return ttSay('state ' + JSON.stringify(o))
  }
  if (k == 'texts') { let o = []; ttMine(level, ttSt(parseInt(w[1]))).forEach(e => { if (('' + e.getType()).indexOf('text_display') >= 0) { let N = new (TTC('net.minecraft.nbt.CompoundTag'))(); e.saveWithoutId(N); let q = JSON.parse(String(N.getString('text'))); o.push(typeof q == 'string' ? q : String(q.text)) } }); return ttSay('texts ' + JSON.stringify(o)) }
  if (k == 'place') { let p = ttP(server, w[1]), s = ttSt(parseInt(w[2])), q = ttW(s, parseFloat(w[3] || '0'), 0, parseFloat(w[4] || '-5')); server.runCommandSilent('tp ' + w[1] + ' ' + q[0] + ' ' + q[1] + ' ' + q[2]); return ttSay('placed ' + w[1]) }      // place <who> <n> <local x> <local z>
  if (k == 'at') { let p = ttP(server, w[1]); if (!p) return ttSay('at ' + JSON.stringify({ who: w[1], gone: true })); let near = null; TTS.st.forEach(s => { let l = ttL(s, p); if (Math.abs(l[0]) < 12 && l[2] > -20 && l[2] < 12 && Math.abs(l[1]) < 12) near = { n: s.n, l: l.map(ttR) } }); return ttSay('at ' + JSON.stringify({ who: w[1], pos: [ttR(p.getX()), ttR(p.getY()), ttR(p.getZ())], yaw: ttR(p.getYaw()), pitch: ttR(p.getPitch()), hp: p.getHealth(), wall: p.isInWall(), fall: ttR(p.fallDistance), riding: p.getVehicle() ? '' + p.getVehicle().getType() : null, station: near })) }
  if (k == 'click' && TTS.dog.hold) TTS.dog.hold = server.getTickCount() + 12
  if (k == 'click') return ttSay('click ' + w[1] + ': ' + ttClick(server, level, w[1], parseInt(w[2]), parseInt(w[3]), w[4] == 'left'))                                 // click <who> <in cabin> <to> [left]
  if (k == 'look') { let p = ttP(server, w[1]), c = ttPlate(parseInt(w[2]), parseInt(w[3])), a = ttAim(p, c[0], c[1], c[2]); ttMove(p, p.getX(), p.getY(), p.getZ(), a[0], a[1], true); return ttSay('look ' + w[1]) }
  if (k == 'sneak') { ttSneak(ttP(server, w[1]), w[2] == '1'); return ttSay('sneak ' + w[1] + ' ' + w[2]) }
  if (k == 'walk') { let p = ttP(server, w[1]); TTS.jobs[w[1]] = { kind: 'walk', who: w[1], s: ttSt(parseInt(w[2])), to: [parseFloat(w[3]), parseFloat(w[4])], t0: server.getTickCount(), refused: 0 }; return ttSay('walks ' + w[1]) }   // walk <who> <n> <local x> <local z>
  if (k == 'rides') { TTS.jobs[w[1]] = { kind: 'rides', who: w[1], q: w.slice(2).map(q => q.split('-').map(n => parseInt(n))), done: 0 }; return ttSay('rides ' + w[1] + ' ' + (w.length - 2)) }                               // rides <who> 1-2 2-3 ...
  if (k == 'rec') { TTS.rec = {}; w.slice(1).forEach(q => { TTS.rec[q] = { last: null } }); return ttSay('rec ' + w.slice(1)) }
  if (k == 'lead') { let p = ttP(server, w[1]); server.runCommandSilent('execute at ' + w[1] + ' run summon minecraft:' + w[2] + ' ~ ~ ~ {Tags:["tt_pet"],PersistenceRequired:1b,Silent:1b}'); let A = ttAABB(); level.getEntities(null, p.getBoundingBox().inflate(3)).forEach(e => { if (e.getTags().contains('tt_pet')) e.setLeashedTo(p, true) }); return ttSay('lead ' + w[1]) }
  if (k == 'pets') { let o = []; let A = ttAABB(); level.getEntities(null, new A(-1330, 30, 4690, -990, 130, 5050)).forEach(e => { if (e.getTags().contains('tt_pet')) o.push({ type: ('' + e.getType()).split('.').pop(), at: [ttR(e.getX()), ttR(e.getY()), ttR(e.getZ())], hp: e.getHealth ? e.getHealth() : null, wall: e.isInWall(), lead: e.getLeashHolder ? (e.getLeashHolder() ? String(e.getLeashHolder().getName().getString()) : null) : 'no such question' }) }); return ttSay('pets ' + JSON.stringify(o)) }
  if (k == 'near') { let s = ttSt(parseInt(w[1])), o = []; let A = ttAABB(); level.getEntities(null, new A(s.at[0] - 9, s.at[1] - 2, s.at[2] - 9, s.at[0] + 10, s.at[1] + 7, s.at[2] + 10)).forEach(e => { if (!/display|interaction/.test('' + e.getType())) o.push([('' + e.getType()).split('.').pop(), String(e.getName().getString()), ttL(s, e).map(ttR), e.getHealth ? e.getHealth() : null]) }); return ttSay('near ' + JSON.stringify(o)) }
  if (k == 'carry') {            // carry <who> <n> <m> : he sneaks with empty hands and the key of Carry On pressed, and right-clicks a touch field and the door
    let p = ttP(server, w[1]), D = TTC('tschipp.carryon.common.carry.CarryOnDataManager'), c = D.getCarryData(p); c.setKeyPressed(true); D.setCarryData(p, c); ttSneak(p, true); ttClick(server, level, w[1], parseInt(w[2]), parseInt(w[3]), false); let a = D.getCarryData(p).isCarrying(), s = ttSt(parseInt(w[2])), left = !!ttField(level, s.n, parseInt(w[3]))
    let b = s.door[0], q = ttPos(b[0], b[1], b[2]), V = TTC('net.minecraft.world.phys.Vec3'), hit = new (TTC('net.minecraft.world.phys.BlockHitResult'))(new V(b[0] + 0.5, b[1] + 0.5, b[2] + 0.5), TTC('net.minecraft.core.Direction').NORTH, q, false); p.connection.handleUseItemOn(new (TTC('net.minecraft.network.protocol.game.ServerboundUseItemOnPacket'))(TTC('net.minecraft.world.InteractionHand').MAIN_HAND, hit, ++TTS.seq))
    let d = D.getCarryData(p).isCarrying(); let g = ttDoor(level, s); let e = D.getCarryData(p); e.setKeyPressed(false); D.setCarryData(p, e); ttSneak(p, false); return ttSay('carry ' + JSON.stringify({ took_field: a, field_there: left, took_door: d, door: g }))
  }
  if (k == 'placed') {           // placed <who> : the mod itself places a door high above him, looking to every side: which part stands where?
    let o = {}, p = ttP(server, w[1]), E = TTC('net.minecraft.world.item.ItemStack').EMPTY, x = Math.floor(p.getX()), y = 200, z = Math.floor(p.getZ()), c = TTS.st[0].door[0], D = TTC('net.minecraft.core.Direction'), H = TTC('net.minecraft.world.level.block.HorizontalDirectionalBlock').FACING, B = level.getBlockState(ttPos(c[0], c[1], c[2])).getBlock(), A = TTC('net.minecraft.world.level.block.Blocks').AIR.defaultBlockState()
    let dirs = { north: D.NORTH, east: D.EAST, south: D.SOUTH, west: D.WEST }; ['north', 'east', 'south', 'west'].forEach(f => {
      let b = ttPos(x, y, z), q = B.defaultBlockState().setValue(H, dirs[f]), r = []; level.setBlock(b, q, 2); B.setPlacedBy(level, b, q, null, E)
      for (let a = -2; a <= 2; a++) { for (let u = 0; u < 3; u++) { for (let e = -2; e <= 2; e++) { let g = ttPos(x + a, y + u, z + e), v = '' + level.getBlockState(g); if (v.indexOf('sliding_door') >= 0) { r.push([a, u, e, v.split('part=')[1].split(',')[0].split(']')[0]]); level.setBlock(g, A, 2) } } } }
      o[f] = r }); return ttSay('placed ' + JSON.stringify(o))
  }
  if (k == 'solid') { let s = ttSt(parseInt(w[1])); return ttSay('solid ' + JSON.stringify(s.door.map(c => { let q = ttPos(c[0], c[1], c[2]); return level.getBlockState(q).getCollisionShape(level, q, TTC('net.minecraft.world.phys.shapes.CollisionContext').empty()).isEmpty() ? 0 : 1 }))) }          // which of the nine parts stop a body
  if (k == 'part') {             // part <who> <n> <0..8> [break] : a right click on one part of the door (or he breaks it)
    let p = ttP(server, w[1]), s = ttSt(parseInt(w[2])), b = s.door[parseInt(w[3])], q = ttPos(b[0], b[1], b[2]); if (w[4] == 'break') { let r = p.gameMode.destroyBlock(q); return ttSay('part broken ' + r + ' ' + ttDoor(level, s)) }
    let V = TTC('net.minecraft.world.phys.Vec3'), hit = new (TTC('net.minecraft.world.phys.BlockHitResult'))(new V(b[0] + 0.5, b[1] + 0.5, b[2] + 0.5), TTC('net.minecraft.core.Direction').NORTH, q, false), a = ttDoor(level, s)
    p.connection.handleUseItemOn(new (TTC('net.minecraft.network.protocol.game.ServerboundUseItemOnPacket'))(TTC('net.minecraft.world.InteractionHand').MAIN_HAND, hit, ++TTS.seq)); return ttSay('part ' + JSON.stringify({ before: a, after: ttDoor(level, s) }))
  }
  if (k == 'dig') { let p = ttP(server, w[1]); return ttSay('dig ' + p.gameMode.destroyBlock(ttPos(parseInt(w[2]), parseInt(w[3]), parseInt(w[4])))) }          // dig <who> <x y z> : a player breaks this block
  if (k == 'aims') {             // aims <who> <n> : from 30 places in cabin n he looks at the middle of every name. Which touch field does the game client's search meet first (3 blocks), and which one the pack's own ray?
    let s = ttSt(parseInt(w[2])), p = ttP(server, w[1]), f = ttMine(level, s).filter(e => /interaction/.test('' + e.getType())), V = TTC('net.minecraft.world.phys.Vec3'), CC = TTC('net.minecraft.world.level.ClipContext'), CB = TTC('net.minecraft.world.level.ClipContext$Block'), CF = TTC('net.minecraft.world.level.ClipContext$Fluid'), bad = [], all = 0, far = 0
    for (let i = 0; i < 5; i++) for (let j = 0; j < 6; j++) { let x = -1.1 + 0.55 * i, z = -1.4 + 0.5 * j, q = ttW(s, x, 1.62, z), eye = new V(q[0], q[1], q[2]); TTS.st.forEach(m => {
      let mine = null; f.forEach(e => { if (e.getTags().contains('tl_go' + m.n)) mine = e }); if (!mine) return; all++
      let c = ttPlate(s.n, m.n), d = [c[0] - q[0], c[1] - q[1], c[2] - q[2]], l = Math.sqrt(d[0] * d[0] + d[1] * d[1] + d[2] * d[2]), to = new V(q[0] + d[0] / l * 3, q[1] + d[1] / l * 3, q[2] + d[2] / l * 3), hit = null, best = 1e9
      if (l > 2.95) far++; else { f.forEach(e => { let r = e.getBoundingBox().clip(eye, to); if (r.isPresent()) { let a = eye.distanceTo(r.get()); if (a < best) { best = a; hit = e } } }); let b = level.clip(new CC(eye, to, CB.OUTLINE, CF.NONE, p)), wall = ('' + b.getType()) == 'MISS' ? 1e9 : eye.distanceTo(b.getLocation()); if (!hit || !hit.getTags().contains('tl_go' + m.n) || wall < best) bad.push(['click', ttR(x), ttR(z), m.n, hit ? '' + hit.getTags() : null, ttR(best), ttR(wall)]) }
      let yaw = Math.atan2(-d[0], d[2]) * 180 / Math.PI, pitch = -Math.atan2(d[1], Math.sqrt(d[0] * d[0] + d[2] * d[2])) * 180 / Math.PI; server.runCommandSilent('scoreboard players set #m turbolift 0'); server.runCommandSilent('scoreboard players set #ray turbolift 0'); server.runCommandSilent('execute positioned ' + q.map(v => v.toFixed(4)).join(' ') + ' rotated ' + yaw.toFixed(3) + ' ' + pitch.toFixed(3) + ' run function turbolift:ray'); let g = ttScore(server, 'm'); if (g != m.n) bad.push(['ray', ttR(x), ttR(z), m.n, g])
    }) } return ttSay('aims ' + JSON.stringify({ n: s.n, looks: all, too_far_for_a_click: far, bad: bad.length, first: bad.slice(0, 4) }))
  }
  if (k == 'path') {             // path <x y z> <x y z> : a colonist's own path search
    let list = level.getEntities(null, new (ttAABB())(-1500, 40, 4600, -900, 130, 5100)), who = null; list.forEach(q => { if (!who && /minecolonies.citizen/.test('' + q.getType())) who = q })
    let a = ttPos(parseInt(w[1]), parseInt(w[2]), parseInt(w[3])), b = ttPos(parseInt(w[4]), parseInt(w[5]), parseInt(w[6])), J = TTC('com.minecolonies.core.entity.pathfinding.pathjobs.PathJobMoveToLocation'), job = new J(level, a, b, 200, who); job.setPathingOptions(who.getNavigation().getPathingOptions())
    let path = job.call(), n = path ? path.getNodeCount() : 0, o = []; for (let i = 0; i < n; i++) { let q = path.getNode(i); o.push([q.x, q.y, q.z]) } return ttSay('path ' + JSON.stringify({ reaches: path ? path.canReach() : null, nodes: o }))
  }
  if (k == 'ways') {             // ways <n> : how long are a colonist's ways between eight places round the place of cabin n?
    let s = ttSt(parseInt(w[1])), pts = [], who = null, o = []; level.getEntities(null, new (ttAABB())(-1500, 40, 4600, -900, 130, 5100)).forEach(q => { if (!who && /minecolonies.citizen/.test('' + q.getType())) who = q })
    let free = (x, y, z) => { let q = ttPos(x, y, z); return level.getBlockState(q).getCollisionShape(level, q).isEmpty() && level.getFluidState(q).isEmpty() }
    for (let i = 0; i < 8; i++) { let x = Math.round(s.at[0] + 8 * Math.cos(i * Math.PI / 4)), z = Math.round(s.at[2] + 8 * Math.sin(i * Math.PI / 4)), got = null; [0, 1, -1, 2, -2, 3, -3].forEach(d => { let y = s.at[1] + 1 + d; if (!got && free(x, y, z) && free(x, y + 1, z) && !free(x, y - 1, z)) got = [x, y, z] }); pts.push(got) }
    let J = TTC('com.minecolonies.core.entity.pathfinding.pathjobs.PathJobMoveToLocation')
    for (let i = 0; i < 8; i++) for (let j = i + 1; j < 8; j++) { if (!pts[i] || !pts[j]) continue; let job = new J(level, ttPos(pts[i][0], pts[i][1], pts[i][2]), ttPos(pts[j][0], pts[j][1], pts[j][2]), 150, who); job.setPathingOptions(who.getNavigation().getPathingOptions()); let q = job.call(); o.push([i, j, q && q.canReach() ? q.getNodeCount() : -1]) }
    return ttSay('ways ' + JSON.stringify({ n: s.n, points: pts, ways: o }))
  }
  if (k == 'citizen') {          // citizen <n> <local x> <local z> : the nearest colonist is put there
    let s = ttSt(parseInt(w[1])) || TTS.st[0], q = ttW(s, parseFloat(w[2] || '0'), 0, parseFloat(w[3] || '0')), who = null, best = 1e9; level.getEntities(null, new (ttAABB())(-1500, 40, 4600, -900, 130, 5100)).forEach(e => { if (/minecolonies.citizen/.test('' + e.getType())) { let d = e.distanceToSqr(q[0], q[1], q[2]); if (d < best) { best = d; who = e } } })
    if (w[1] == 'home') { let g = TTS.dog; if (g.cit) { g.hold = 0; g.cit.setPos(g.home[0], g.home[1], g.home[2]) } return ttSay('citizen home') }
    if (!who) return ttSay('citizen none'); TTS.dog = { home: [who.getX(), who.getY(), who.getZ()], cit: who, at: q, hold: 1e12 }; who.stopRiding(); who.setPos(q[0], q[1], q[2]); return ttSay('citizen ' + who.getName().getString() + ' hp ' + who.getHealth())
  }
  if (k == 'citizen?') { let e = TTS.dog.cit, o = null; TTS.st.forEach(s => { let l = ttL(s, e); if (Math.abs(l[0]) < 12 && Math.abs(l[2]) < 12 && Math.abs(l[1]) < 12) o = { n: s.n, l: l.map(ttR) } }); return ttSay('citizen? ' + JSON.stringify({ hp: e.getHealth(), alive: e.isAlive(), wall: e.isInWall(), held: !!TTS.dog.hold, station: o, pos: [ttR(e.getX()), ttR(e.getY()), ttR(e.getZ())] })) }
  if (k == 'report') { let o = ttSay('report ' + JSON.stringify({ rides: TTS.n, bad: TTS.bad, alarms: TTS.alarm })); return o }
  if (k == 'zero') { TTS.n = 0; TTS.bad = 0; TTS.alarm = 0; return ttSay('zero') }
  return ttSay('unknown word ' + k)
}
ServerEvents.tick(event => {
  let server = event.server, level = server.overworld()
  while (TTS.later.length) { let w = TTS.later.shift(); try { ttDo(server, level, w) } catch (e) { console.info('TT FAILED ' + w.join(' ') + ': ' + e + ' ' + (e.stack || '')) } }
  if (TTS.dog.hold) { if (server.getTickCount() < TTS.dog.hold) { TTS.dog.cit.stopRiding(); TTS.dog.cit.setPos(TTS.dog.at[0], TTS.dog.at[1], TTS.dog.at[2]) } else TTS.dog.hold = 0 }          // a colonist is held on his spot until the door shuts
  Object.keys(TTS.rec).forEach(who => {          // jumps and alarms of the players that are watched
    let p = ttP(server, who), r = TTS.rec[who]; if (!p) { r.last = null; return }
    let now = { x: p.getX(), y: p.getY(), z: p.getZ(), yaw: p.getYaw(), pitch: p.getPitch(), hp: p.getHealth(), t: server.getTickCount() }, l = r.last
    if (l) {
      let d = Math.abs(now.x - l.x) + Math.abs(now.y - l.y) + Math.abs(now.z - l.z)
      if (d > 8) { let a = null, b = null; TTS.st.forEach(s => { let q = { getX: () => l.x, getY: () => l.y, getZ: () => l.z }, u = ttL(s, q), v = ttL(s, p); if (Math.abs(u[0]) < 2 && Math.abs(u[1]) < 3 && Math.abs(u[2]) < 3.4) a = [s.n, u, s.t]; if (Math.abs(v[0]) < 2 && Math.abs(v[1]) < 3 && Math.abs(v[2]) < 3.4) b = [s.n, v, s.t] })
        ttSay('jump ' + who + ' ' + JSON.stringify({ t: now.t, from: a ? a[0] : null, to: b ? b[0] : null, before: a ? a[1].map(ttR) : null, after: b ? b[1].map(ttR) : null, off: a && b ? ttR(Math.abs(a[1][0] - b[1][0]) + Math.abs(a[1][1] - b[1][1]) + Math.abs(a[1][2] - b[1][2])) : null, turned: ttR((((now.yaw - l.yaw) % 360) + 360) % 360), should: a && b ? (((b[2] - a[2]) % 4 + 4) % 4) * 90 : null, pitch: ttR(now.pitch - l.pitch) })) }
      if (p.isInWall() && !r.wall) { TTS.alarm++; ttSay('ALARM ' + who + ' is in a block at ' + [ttR(now.x), ttR(now.y), ttR(now.z)]) } r.wall = p.isInWall()
      if (p.fallDistance > 1.2 && !r.fell) { TTS.alarm++; ttSay('ALARM ' + who + ' falls at ' + [ttR(now.x), ttR(now.y), ttR(now.z)]) } r.fell = p.fallDistance > 1.2
      if (now.hp < l.hp) { TTS.alarm++; ttSay('ALARM ' + who + ' is hurt: ' + l.hp + ' -> ' + now.hp) }
    }
    r.last = now
  })
  Object.keys(TTS.jobs).forEach(who => { let j = TTS.jobs[who]; try { if (j.kind == 'walk') ttWalkJob(server, level, j); else ttRideJob(server, level, j) } catch (e) { console.info('TT FAILED step of ' + who + ': ' + e + ' ' + (e.stack || '')); delete TTS.jobs[who] } })
})
function ttStepTo(level, p, s, lx, lz, j) {      // one step of 0.2 blocks; true = there. The server moves him itself and refuses a step into something solid
  let q = ttW(s, lx, 0, lz), dx = q[0] - p.getX(), dz = q[2] - p.getZ(), d = Math.sqrt(dx * dx + dz * dz); if (d < 0.02) return true
  let v = Math.min(0.2, d), x = p.getX() + dx / d * v, z = p.getZ() + dz / d * v, y = p.getY(), yaw = Math.atan2(-dx, dz) * 180 / Math.PI; ttMove(p, x, y, z, yaw, 0, true)
  if (Math.abs(p.getX() - x) + Math.abs(p.getZ() - z) > 0.03) j.refused = (j.refused || 0) + 1
  return false
}
function ttWay(level, p, s, points, j) { if (ttStepTo(level, p, s, points[j.k][0], points[j.k][1], j)) j.k++; if (j.k < points.length) return false; j.k = 0; return true }
function ttWalkJob(server, level, j) {
  let p = ttP(server, j.who), t = server.getTickCount(); if (!p) { delete TTS.jobs[j.who]; return ttSay('walked ' + j.who + ' {"gone":true}') }
  let there = ttStepTo(level, p, j.s, j.to[0], j.to[1], j); if (there || t - j.t0 > 120) { delete TTS.jobs[j.who]; ttSay('walked ' + j.who + ' ' + JSON.stringify({ there: there, refused: j.refused || 0, ticks: t - j.t0, l: ttL(j.s, p).map(ttR) })) }
}
function ttRideJob(server, level, j) {
  let t = server.getTickCount(), p = ttP(server, j.who); if (!p) { delete TTS.jobs[j.who]; return ttSay('rides ' + j.who + ' stopped: he is gone') }
  if (!j.a) {
    if (!j.q.length) { delete TTS.jobs[j.who]; return ttSay('all rides done ' + j.who + ' ' + j.done) }
    let q = j.q.shift(); j.a = ttSt(q[0]); j.b = ttSt(q[1]); j.t0 = t; j.s = 'place'; j.refused = 0; j.r = { who: j.who, from: q[0], to: q[1] }; j.spot = [[0, 0.3], [0.9, 0.9], [-1, -0.4], [0.6, -1], [-0.8, 0.8]][(TTS.n + j.done) % 5]; j.k = 0; j.lane = [1.15, -1.15, 0, 0.6, -0.6][(TTS.n + j.done) % 5]; j.back = [-1.15, 0.6, 1.15, -0.6, 0][(TTS.n + j.done) % 5]; j.r.lanes = [j.lane, j.back]
    let c = ttW(j.a, 0, 0, -5.2), l = ttL(j.a, p); if (Math.abs(l[0]) > 1 || Math.abs(l[1]) > 0.2 || l[2] > -4 || l[2] < -5.5) server.runCommandSilent('tp ' + j.who + ' ' + c[0] + ' ' + c[1] + ' ' + c[2]); return
  }
  let end = (ok, why) => { j.r.ok = ok; if (why) j.r.why = why; j.r.refused = j.refused; j.r.hp = p.getHealth(); j.r.end = [ttR(p.getX()), ttR(p.getY()), ttR(p.getZ())]; j.r.all = t - j.t0; TTS.n++; j.done++; if (!ok) TTS.bad++; ttSay('ride ' + TTS.n + ' ' + JSON.stringify(j.r)); j.a = null }
  let next = s => { j.s = s; j.t = t }
  if (j.s == 'place') { if (t - j.t0 < 6) return; j.r.hp0 = p.getHealth(); if (ttOpen(level, j.a)) { j.r.door_ticks = t - j.t0; next('in') } else if (t - j.t0 > 80) end(false, 'the door does not open: ' + ttDoor(level, j.a)); return }
  if (j.s == 'in') { if (ttWay(level, p, j.a, [[0, -4], [j.lane, -2.9], [j.lane, -1], j.spot], j)) { j.r.click = ttClick(server, level, j.who, j.a.n, j.b.n, TTS.n % 3 == 2); j.go = t; j.last = [ttL(j.a, p), p.getYaw(), p.getPitch()]; next('ride') } else if (t - j.t > 100) end(false, 'cannot walk in: ' + ttL(j.a, p).map(ttR)); return }
  if (j.s == 'ride') {
    let l = ttL(j.a, p); if (Math.abs(l[0]) < 2 && Math.abs(l[1]) < 2 && Math.abs(l[2]) < 3) { j.last = [l, p.getYaw(), p.getPitch()]; if (t - j.go > 500) end(false, 'no jump: ' + JSON.stringify({ door: ttDoor(level, j.a) })); return }
    let m = ttL(j.b, p); j.r.jump = t - j.go; j.r.off = ttR(Math.abs(m[0] - j.last[0][0]) + Math.abs(m[1] - j.last[0][1]) + Math.abs(m[2] - j.last[0][2])); j.r.turned = ttR((((p.getYaw() - j.last[1]) % 360) + 360) % 360); j.r.should = (((j.b.t - j.a.t) % 4 + 4) % 4) * 90; j.r.pitch = ttR(p.getPitch() - j.last[2]); if (j.r.off > 0.05 || Math.abs(((j.r.turned - j.r.should) % 360 + 540) % 360 - 180) > 0.1) { end(false, 'the place or the view is not the same'); return } next('open'); return
  }
  if (j.s == 'open') { let m = ttL(j.b, p); if (Math.abs(m[0]) > 1.5 || Math.abs(m[1]) > 0.2) { end(false, 'he is not in the other cabin any more'); return } if (ttOpen(level, j.b)) { j.r.open = t - j.go; next('out') } else if (t - j.t > 100) end(false, 'the door there does not open'); return }
  if (j.s == 'out') { if (ttWay(level, p, j.b, [[j.back, -1], [j.back, -2.9], [0, -4], [0, -5.2]], j)) { end(j.refused == 0 && p.getHealth() == j.r.hp0, j.refused ? 'steps refused' : '') } else if (t - j.t > 120) end(false, 'cannot walk out: ' + ttL(j.b, p).map(ttR)) }
}

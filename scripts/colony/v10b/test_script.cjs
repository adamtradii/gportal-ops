// test_script.cjs: runs colony_base.js outside the game with small stand-ins for the game's classes; checks answers and texts of the commands
const fs = require('fs'), vm = require('vm'), file = process.argv[2] || [__dirname + '/kubejs/colony_base.js', __dirname + '/colony_base.js'].find(q => fs.existsSync(q))
let bad = 0, chat = [], log = [], calls = []
const check = (name, ok, more) => { if (!ok) bad++; console.log((ok ? 'PASS  ' : 'FAIL  ') + name + (more ? '  | ' + more : '')) }
const pos = (x, y, z) => ({ getX: () => x, getY: () => y, getZ: () => z, key: x + ' ' + y + ' ' + z, toShortString: () => x + ', ' + y + ', ' + z, below: () => pos(x, y - 1, z), above: () => pos(x, y + 1, z) })
const world = {}, buildings = {}; let colony = null, owned = null, saveOk = true
const level = { getBlock: p => ({ getId: () => world[p.key] || 'minecraft:air' }), getBlockEntity: p => (world[p.key] || '').includes('blockhut') ? { at: p } : null, getServer: () => ({ saveEverything: (a1, a2, a3) => { calls.push(['save', a1, a2, a3]); if (saveOk === 'boom') throw new Error('disk full'); return saveOk } }), dimension: 'minecraft:overworld', getChunk: () => ({ getBlockEntities: () => ({ keySet: () => ({ toArray: () => [] }) }) }) }
const mix = (a, b) => { for (const k in b) a[k] = b[k]; return a }
const mk = () => ({ getID: () => 1, getName: () => 'US Military Base', getCenter: () => pos(0, 0, 0), getServerBuildingManager: () => ({ getBuilding: p => buildings[p.key] || null, addNewBuilding: (te) => (buildings[te.at.key] = { getBuildingLevel: () => 5, getCorners: () => ({ getA: () => pos(0, 0, 0), getB: () => pos(1, 1, 1) }), getContainers: () => ({ size: () => 1 }), markDirty: function () {}, registerBlockPosition: function () {} }) }) })
const manager = { getColonyByPosFromWorld: () => colony, getIColonyByOwner: () => owned, isFarEnoughFromColonies: () => true, createColony: () => { calls.push(['create']); return colony = owned = mk() } }
const classes = { 'net.minecraft.core.BlockPos': function (x, y, z) { return pos(x, y, z) }, 'com.minecolonies.api.colony.IColonyManager': { getInstance: () => manager } }
const lit = name => { const n = { name: name, kids: {}, requires: f => { n.req = f; return n }, then: k => { if (k.name) n.kids[k.name] = k; else n.arg = k; return n }, executes: f => { n.run = f; return n } }; return n }
let root = null
const ctx = { console: { info: t => log.push(t), warn: t => log.push(t), error: t => log.push('ERROR ' + t), log: t => log.push(t) }, Java: { tryLoadClass: n => classes[n] || null, loadClass: n => classes[n] || (() => { throw new Error('class ' + n) })() }, Text: { of: t => ({ t: t, green: function () { return this }, gold: function () { return this }, red: function () { return this } }) }, Item: { of: () => ({}) }, Date, Math, String, Number, parseInt, isNaN, JSON, Object, Array, RegExp, Error,
  ServerEvents: { commandRegistry: f => f({ getCommands: () => ({ literal: lit, argument: () => { const a = { executes: f => { a.run = f; return a } }; return a } }), getArguments: () => ({ GREEDY_STRING: { create: () => 0, getResult: c => c.text } }), register: r => { root = r } }) } }
vm.runInNewContext(fs.readFileSync(file, 'utf8'), ctx)
const player = { uuid: 'u', level: level, tell: t => chat.push(t.t) }
const type = cmd => { const who = player; chat = []; log = []; calls = []; const w = cmd.split(' '), n = root.kids[w[0]], c = { text: w.slice(1).join(' '), source: { getPlayer: () => who, getLevel: () => level, getServer: () => null } }; if (!n) return 'unknown'; const f = w.length > 1 ? n.arg && n.arg.run : n.run; return f ? f(c) : 'unknown' }
check('only operators', root.req({ hasPermission: n => n <= 2 }) && !root.req({ hasPermission: n => n <= 1 }))
check('all commands are there', ['start', 'stop', 'go', 'status', 'found', 'look', 'known', 'may', 'save', 'firstday', 'supply', 'round', 'raids', 'people', 'friends', 'report'].every(q => root.kids[q]), Object.keys(root.kids).join(' '))
let r = type('save'); check('save: the same call as /save-all flush, says so', r === 1 && JSON.stringify(calls) === '[["save",true,true,true]]' && /^\[Base\] Saved the game \(\d+\.\d seconds\)\.$/.test(chat[0]) && chat.length === 1, chat[0])
r = type('save last'); check('save after the last building: also says that only a clean stop writes everything', r === 1 && chat.length === 2 && /stop the server in the panel, make a backup/.test(chat[1]), chat[1])
saveOk = false; r = type('save'); check('save fails: asks for /save-all flush, answers 0', r === 0 && /save-all flush/.test(chat[0]), chat[0])
saveOk = 'boom'; r = type('save'); check('save throws: caught, answers 0', r === 0 && /disk full/.test(chat[0]), chat[0]); saveOk = true
const HQ = '-1184 70 4904', K = '-1155 70 4895'
check('may: free land = 1, no words', type('may ' + HQ) === 1 && !chat.length)
owned = mk(); r = type('may ' + HQ); check('may: he owns a colony elsewhere = 2', r === 2 && /Nothing was built.*already own.*Send this line to Claude/.test(chat[0]), chat[0]); owned = null
let far = true; manager.isFarEnoughFromColonies = () => far; far = false; r = type('may ' + HQ); check('may: another colony too close = 2', r === 2 && /too close/.test(chat[0]), chat[0]); far = true
colony = mk(); r = type('may ' + HQ); check('may: inside somebody else\'s colony = 2', r === 2 && /inside the colony/.test(chat[0]), chat[0]); colony = null
check('known: nothing there = 0', type('known ' + K) === 0 && !chat.length); world[K] = 'minecolonies:blockhuthospital'
check('known: hut block, no colony = 2', type('known ' + K) === 2 && !chat.length)
check('found: no headquarters block = 0 and a line', type('found ' + HQ + ' US Military Base') === 0 && /no headquarters block/.test(chat[0])); world[HQ] = 'minecolonies:blockhuttownhall'
r = type('found ' + HQ + ' US Military Base'); check('found: founds the colony', r === 1 && calls.some(q => q[0] === 'create') && /is founded/.test(chat[0]), chat[0])
r = type('found ' + HQ + ' US Military Base'); check('found again: answers 1, says nothing, makes nothing', r === 1 && !chat.length && !calls.length)
check('known: hut block, colony does not know it = 2', type('known ' + K) === 2); buildings[K] = {}; check('known: 1', type('known ' + K) === 1 && !chat.length)
delete buildings[HQ]; r = type('found ' + HQ + ' US Military Base'); check('found: the player owns a colony that lost its headquarters: no second colony', r === 0 && !calls.length && /already own/.test(chat[0]), chat[0])
check('may: his own headquarters stands there = 1', (buildings[HQ] = {}, type('may ' + HQ)) === 1 && !chat.length); delete buildings[HQ]
// ---- looking into a box
let things = [], blocksIn = []
classes['net.minecraft.world.phys.AABB'] = function () {}; level.getEntities = () => things; level.getBlockState = () => null
level.getChunk = (cx, cz) => ({ getBlockEntities: () => ({ keySet: () => ({ toArray: () => blocksIn.filter(p => p.getX() >> 4 == cx && p.getZ() >> 4 == cz) }) }) })
const thing = (type_, name, p, living) => ({ isLiving: () => !!living, getType: () => 'entity.' + type_, getName: () => ({ getString: () => name }), blockPosition: () => p })
const LOTS = [[-1200, 68, 4884, -1169, 102, 4915], [-1166, 68, 4886, -1143, 82, 4909], [-1152, 67, 4863, -1145, 91, 4870], [-1250, 67, 4873, -1235, 79, 4888], [-1164, 68, 4814, -1157, 92, 4821], [-1283, 67, 4873, -1252, 85, 4912], [-1237, 67, 4805, -1214, 79, 4828], [-1302, 67, 4852, -1279, 79, 4867], [-1300, 67, 4873, -1285, 79, 4888], [-1237, 67, 4781, -1214, 81, 4804], [-1236, 67, 4739, -1221, 79, 4754], [-1236, 67, 4722, -1221, 79, 4737], [-1236, 67, 4706, -1221, 79, 4721]]
const BOX = '-1237 67 4781 -1214 81 4804 tavern'
check('look: empty box = 1', type('look ' + BOX) === 1 && !chat.length)
things = [thing('create.super_glue', 'Super Glue', pos(-1226, 69, 4790)), thing('minecraft.cow', 'Cow', pos(-1226, 69, 4790), true)]; check('look: glue in the air and animals do not matter = 1', type('look ' + BOX) === 1 && !chat.length)
things = [thing('simulated.honey_glue', 'Honey Glue', pos(20481033, 128, 20481035))]; r = type('look ' + BOX); check('look: a parked vehicle = 2, said in plain words', r === 2 && chat[0] === '[Base] A vehicle is parked where the tavern goes. Please drive it away, I look again every few seconds.', chat[0])
r = type('look ' + BOX); check('look: asked again at once = 2, not said twice', r === 2 && !chat.length)
things = []; world['-1220 69 4790'] = 'minecraft:chest'; blocksIn = [pos(-1220, 69, 4790)]; r = type('look ' + BOX + ' again'); check('look: a chest = 2, named with its place', r === 2 && /where the tavern again goes: chest at -1220, 69, 4790/.test(chat[0]), chat[0])
world['-1220 69 4790'] = 'minecraft:oak_sign'; world['-1220 68 4790'] = 'minecraft:yellow_concrete'; check('look: the hill pack\'s sign does not matter = 1', type('look ' + BOX) === 1)
// ---- vehicles without any entity (like the Humvee on the pad): only the vehicle mod knows their box. Real numbers of the two Humvees from the saved world, moved onto the tavern lot
things = []; blocksIn = []; let cars = []
classes['dev.ryanhcode.sable.companion.math.BoundingBox3d'] = function (x0, y0, z0, x1, y1, z1) { this.b = [x0, y0, z0, x1, y1, z1] }
classes['dev.ryanhcode.sable.companion.SableCompanion'] = { INSTANCE: { getAllIntersecting: (l, q) => { const b = q.b, hit = cars.filter(c => c[0] < b[3] && c[3] > b[0] && c[1] < b[4] && c[4] > b[1] && c[2] < b[5] && c[5] > b[2]); return { iterator: () => ({ hasNext: () => hit.length > 0 }) } } } }
check('look: vehicle mod there, nothing parked = 1', type('look ' + BOX + ' a') === 1 && !chat.length)
cars = [[-1184.01, 69.21, 4852.99, -1171.99, 74.23, 4860.01], [-1206.17, 69.21, 4853.19, -1192.35, 74.22, 4864.53]]; check('look: both Humvees where they stand today are no reason to wait = 1, for all 13 lots', LOTS.every((q, i) => type('look ' + q.join(' ') + ' lot ' + i) === 1 && !chat.length))
cars = [[-1230, 69.21, 4788, -1218, 74.23, 4795]]; r = type('look ' + BOX + ' b'); check('look: a vehicle without entities = 2, said in plain words', r === 2 && chat[0] === '[Base] A vehicle is parked where the tavern b goes. Please drive it away, I look again every few seconds.' && chat.length === 1, chat[0])
cars = [[-1213.4, 69.21, 4788, -1201, 74.23, 4795]]; check('look: a vehicle close beside the lot = 1', type('look ' + BOX + ' c') === 1 && !chat.length)
classes['dev.ryanhcode.sable.companion.SableCompanion'].INSTANCE.getAllIntersecting = () => { throw new Error('changed') }; r = type('look ' + BOX + ' d'); check('look: the vehicle mod answers with an error = 1, one line in the log', r === 1 && !chat.length && log.length === 1 && /cannot ask for vehicles/.test(log[0]), log[0])
delete classes['dev.ryanhcode.sable.companion.SableCompanion']
// ---- the first day: a small colony of stand-ins
const bag = {}; level.persistentData = { getBoolean: k => !!bag[k], putBoolean: (k, v) => { bag[k] = v } }; level.getDayTime = () => 24000 * 3 + 5000
const stack = (id, n0) => { const n = n0 === undefined ? 1 : n0; return { id: id, n: n, getMaxStackSize: () => /sword|shield|bow$|axe|shovel|hoe|shears|helmet|chestplate|leggings|boots/.test(id) ? 1 : 64, getCount: () => n, getId: () => id, isEmpty: () => n < 1 } }
ctx.Item.of = stack; classes['com.minecolonies.api.util.InventoryUtils'] = { addItemStackToItemHandlerWithResult: (h, q) => { h.push(q); return { getCount: () => 0 } } }
classes['java.util.ArrayList'] = function () {}; const list = []
const hut = (kind, x, lvl0) => { const lvl = lvl0 || 5, inv = [], menu = []; const b = { kind: kind, inv: inv, menu: menu, isBuilt: () => true, getBuildingType: () => ({ getRegistryName: () => ({ getPath: () => kind }) }), getBlueprintPath: () => 'a/' + kind + lvl + '.blueprint', getPosition: () => pos(x, 70, 0), getBuildingLevel: () => lvl, getContainers: () => ({ size: () => 9 }), getItemHandlerCap: () => inv,
  getModules: () => kind == 'cook' ? [{}, { addMenuItem: q => menu.push(q.id), getMenu: () => ({ size: () => menu.length }) }] : [{}] }; list.push(b); return b }
let folk = 2, raiding = true
colony = owned = mix(mk(), { getServerBuildingManager: () => ({ getBuildings: () => ({ values: () => list }) }), getCitizenManager: () => ({ calculateMaxCitizens: function () {}, getCurrentCitizenCount: () => folk, getMaxCitizens: () => 21, spawnOrCreateCivilian: () => { folk++ } }), getRaiderManager: () => ({ setCanHaveRaiderEvents: v => { raiding = v }, canHaveRaiderEvents: () => raiding }), markDirty: function () {} })
const sum = b => b.inv.reduce((n, q) => n + q.n, 0)
const hq = hut('townhall', 1), clinic = hut('hospital', 2), t1 = hut('guardtower', 3, 4), depot = hut('warehouse', 5), shop = hut('builder', 6)
r = type('firstday 14 noraids'); check('first day without a mess hall yet', r === 1 && folk === 14 && raiding === false && sum(clinic) > 0 && sum(t1) === 67 && sum(depot) > 1024 && sum(shop) === 5, chat.join(' / '))
check('  tells about friends, by day nothing about the night', chat.some(t => /colony friends/.test(t)) && !chat.some(t => /night/.test(t)))
const before = [clinic, t1, depot, shop].map(sum), cook = hut('cook', 7), t2 = hut('guardtower', 8); level.getDayTime = () => 24000 * 3 + 14000
r = type('firstday 14 noraids'); check('  mess hall and a second tower come later: they get their goods, the others nothing twice', cook.menu.length === 8 && sum(cook) === 8 * 320 + 128 && sum(t2) === 67 && [clinic, t1, depot, shop].map(sum).join() === before.join() && folk === 14, chat.join(' / '))
check('  at night it says so, friends line only once', chat.some(t => /It is night/.test(t)) && !chat.some(t => /colony friends/.test(t)))
const all = list.map(sum).join(); r = type('firstday 14 noraids'); check('  third time: nothing at all is given', list.map(sum).join() === all && cook.menu.length === 8 && !chat.some(t => /Ready/.test(t)))
raiding = true; type('firstday 14 noraids'); check('  raids switched on by the owner stay on', raiding === true)
console.log(bad ? bad + ' FAILED' : 'all good'); process.exit(bad ? 1 : 0)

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
const ctx = { console: { info: t => log.push(t), warn: t => log.push(t), error: t => log.push('ERROR ' + t), log: t => log.push(t) }, Java: { loadClass: n => classes[n] || (() => { throw new Error('class ' + n) })() }, Text: { of: t => ({ t: t, green: function () { return this }, gold: function () { return this }, red: function () { return this } }) }, Item: { of: () => ({}) }, Date, Math, String, Number, parseInt, isNaN, JSON, Object, Array, RegExp, Error,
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
const BOX = '-1237 67 4781 -1214 81 4804 tavern'
check('look: empty box = 1', type('look ' + BOX) === 1 && !chat.length)
things = [thing('create.super_glue', 'Super Glue', pos(-1226, 69, 4790)), thing('minecraft.cow', 'Cow', pos(-1226, 69, 4790), true)]; check('look: glue in the air and animals do not matter = 1', type('look ' + BOX) === 1 && !chat.length)
things = [thing('simulated.honey_glue', 'Honey Glue', pos(20481033, 128, 20481035))]; r = type('look ' + BOX); check('look: a parked vehicle = 2, said in plain words', r === 2 && chat[0] === '[Base] A vehicle is parked where the tavern goes. Please drive it away, I look again every few seconds.', chat[0])
r = type('look ' + BOX); check('look: asked again at once = 2, not said twice', r === 2 && !chat.length)
things = []; world['-1220 69 4790'] = 'minecraft:chest'; blocksIn = [pos(-1220, 69, 4790)]; r = type('look ' + BOX + ' again'); check('look: a chest = 2, named with its place', r === 2 && /where the tavern again goes: chest at -1220, 69, 4790/.test(chat[0]), chat[0])
world['-1220 69 4790'] = 'minecraft:oak_sign'; world['-1220 68 4790'] = 'minecraft:yellow_concrete'; check('look: the hill pack\'s sign does not matter = 1', type('look ' + BOX) === 1)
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

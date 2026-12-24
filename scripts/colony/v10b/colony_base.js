// colony_base.js : KubeJS server script, goes to <server>/kubejs/server_scripts/ (loaded by a restart or by /reload).
// It only adds the command /colony ... for operators. Delete the file and /reload, and everything it adds is gone.
//   /colony start | stop | go | status      short names for the functions of the data pack "colony"
//   /colony found <x> <y> <z> <name>        founds the colony at a placed headquarters: the same two server calls as the button "Sign Covenant and Found Colony"
//   /colony may <x y z>                     may the player found a colony there? 1 = yes, 2 = no (owns one already, or another one is too close)
//   /colony look <x0 y0 z0 x1 y1 z1> [name]  looks into a building box before it is overwritten: answers 1 = free, 2 = something of a player or a vehicle is in there (named in the chat)
//   /colony known <x y z>                   does the colony know the building there: 1 yes, 2 the hut block stands but the colony does not know it, 0 nothing there
//   /colony save [last]                     the same as /save-all flush; the data pack calls it before the first and after the last building
//   /colony firstday                        menu, first food, fuel, tools and people (each part only once per building)
//   /colony supply                          puts into the depot what the people ask for right now (building material, tools, medicine)
//   /colony round <x y z> [id:count,...]    called by the data pack a few times in the first minutes: supply, and the engineer's first job
//   /colony raids on|off                    attacks on the colony allowed or not (kept in the world)
//   /colony people <n>                      brings colonists until n live there
//   /colony friends                         everybody who is online now may build, break and open things inside the border (rank Officer of the colony)
//   /colony report                          what stands, who works where, what is asked for
// Every part is wrapped: an error is told to the player and written to the log, nothing else stops.
ServerEvents.commandRegistry(event => {
  let Commands = event.getCommands(), Arguments = event.getArguments()
  let PACK = 'US Military Base'

  let cls = name => Java.loadClass(name)
  let manager = () => cls('com.minecolonies.api.colony.IColonyManager').getInstance()
  let nums = text => String(text).trim().split(/\s+/).map(q => parseInt(q))
  let at = (x, y, z) => { let P = cls('net.minecraft.core.BlockPos'); return new P(x, y, z) }
  let say = (player, text) => { if (player) player.tell(Text.of('[Base] ' + text).green()); else console.info('[Base] ' + text) }
  let warn = (player, text) => { if (player) player.tell(Text.of('[Base] ' + text).gold()); console.info('[Base] ' + text) }
  let nice = b => String(b.getBuildingType().getRegistryName().getPath())


  // the id of a block without touching the block object itself (hut blocks pull client classes into the script engine and fill the log)
  let idAt = (level, p) => String(level.getBlock(p).getId())
  let told = {}
  // things without a body that may stay where a building goes (glue of old contraptions, dropped items, marks, flying things); vehicles, item frames and the like are reported
  let HARMLESS = /(^|:)(item|experience_orb|marker|interaction|super_glue|[a-z]*_display|[a-z_]*arrow|area_effect_cloud|falling_block|fishing_bobber|lightning_bolt)$/

  let NAMES = { townhall: 'Headquarters', hospital: 'Clinic', guardtower: 'Guard tower', deliveryman: 'Courier', warehouse: 'Supply depot', cook: 'Mess hall', builder: 'Engineer shop', tavern: 'Tavern', residence: 'Crew quarters' }

  // KubeJS shows player.level as a property, not as a method
  let ctxLevelName = player => String(player.level.dimension)

  // the colony of the player who types, or the only colony there is
  let mine = (level, player) => {
    let c = player ? manager().getIColonyByOwner(level, player.uuid) : null
    if (!c) { let all = manager().getColonies(level); if (all.size() == 1) c = all.get(0) }
    return c
  }

  // racks, beds and furnaces of a building whose blocks stood there before the building existed (only the headquarters): all of them are block entities
  let inBox = (level, n, job) => {
    for (let cx = n[0] >> 4; cx <= n[3] >> 4; cx++) for (let cz = n[2] >> 4; cz <= n[5] >> 4; cz++) level.getChunk(cx, cz).getBlockEntities().keySet().toArray().forEach(p => {
      if (p.getX() >= n[0] && p.getX() <= n[3] && p.getY() >= n[1] && p.getY() <= n[4] && p.getZ() >= n[2] && p.getZ() <= n[5]) job(p, level.getBlockState(p))
    })
  }
  let register = (level, b) => {
    let c = b.getCorners(), a = c.getA(), z = c.getB(), n = b.getContainers().size()
    inBox(level, [Math.min(a.getX(), z.getX()), Math.min(a.getY(), z.getY()), Math.min(a.getZ(), z.getZ()), Math.max(a.getX(), z.getX()), Math.max(a.getY(), z.getY()), Math.max(a.getZ(), z.getZ())], (p, s) => b.registerBlockPosition(s, p, level))
    b.markDirty()
    return b.getContainers().size() - n
  }

  let run = (ctx, what, job) => {
    let player = ctx.source.getPlayer()
    try { let r = job(player, ctx.source.getLevel()); return r === undefined ? 1 : r } catch (e) {
      console.error('/colony ' + what + ': ' + e)
      warn(player, 'The helper command "' + what + '" failed: ' + e + '. Nothing else is affected. Tell Claude.')
      return 0
    }
  }

  let found = (player, level, text) => {
    let part = String(text).trim().split(/\s+/), pos = at(parseInt(part[0]), parseInt(part[1]), parseInt(part[2])), name = part.slice(3).join(' ') || 'US Military Base'
    if (!player) { console.warn('/colony found: a logged-in player must run it'); return 0 }
    if (String(ctxLevelName(player)) != 'minecraft:overworld') { warn(player, 'Please come back to the overworld first.'); return 0 }
    let te = level.getBlockEntity(pos)
    if (!te || idAt(level, pos) != 'minecolonies:blockhuttownhall') { warn(player, 'There is no headquarters block at ' + pos.toShortString() + '.'); return 0 }
    let mgr = manager(), here = mgr.getColonyByPosFromWorld(level, pos)
    if (here && here.getServerBuildingManager().getBuilding(pos)) return 1                                               // founded already: nothing to do, nothing to say
    let own = mgr.getIColonyByOwner(level, player.uuid)
    if (own) { warn(player, 'You already own the colony "' + own.getName() + '" at ' + own.getCenter().toShortString() + '. Only one colony per player: nothing was changed.'); return 0 }
    if (!mgr.isFarEnoughFromColonies(level, pos)) { warn(player, 'Another colony is too close. Nothing was changed.'); return 0 }
    let colony = mgr.createColony(level, pos, player, name, PACK)
    let b = colony.getServerBuildingManager().addNewBuilding(te, level)
    let more = register(level, b)
    say(player, 'Colony "' + name + '" is founded. You are its owner. Headquarters level ' + b.getBuildingLevel() + '.')
    console.info('[Base] colony ' + colony.getID() + ' founded at ' + pos.toShortString() + ', headquarters level ' + b.getBuildingLevel() + ', racks registered ' + more)
    return 1
  }

  // does the colony know the building whose hut block stands there? 1 = yes, 2 = the block stands but the colony has no such building (can happen when the server crashed), 0 = no hut block there
  let known = (player, level, text) => {
    let n = nums(text), pos = at(n[0], n[1], n[2])
    if (!idAt(level, pos).startsWith('minecolonies:blockhut')) return 0
    let c = manager().getColonyByPosFromWorld(level, pos)
    return c && c.getServerBuildingManager().getBuilding(pos) ? 1 : 2
  }

  // the same server call as /save-all flush, before the first building and after the last one. It writes much, but with the saving mods of this pack not everything:
  // only a clean stop of the server does that (measured in the lab), so after the last building it says what to do
  let save = (player, level, text) => {
    let t = Date.now()
    if (!level.getServer().saveEverything(true, true, true)) { warn(player, 'The game could not be saved. Please type /save-all flush'); return 0 }
    say(player, 'Saved the game (' + Math.max(0.1, (Date.now() - t) / 1000).toFixed(1) + ' seconds).')
    if (String(text).trim() == 'last') say(player, 'Make your base safe tonight: stop the server in the panel, make a backup, start it again. Only a clean stop writes everything to the disk.')
    return 1
  }

  // may this player found a colony at the headquarters' place? Asked before anything is built: 1 = yes (or it is his already), 2 = no, and the chat says why
  let may = (player, level, text) => {
    let n = nums(text), pos = at(n[0], n[1], n[2]), mgr = manager(), here = mgr.getColonyByPosFromWorld(level, pos)
    if (here && here.getServerBuildingManager().getBuilding(pos)) return 1
    let own = player ? mgr.getIColonyByOwner(level, player.uuid) : null, why = null
    if (own) why = 'You already own the colony "' + own.getName() + '" at ' + own.getCenter().toShortString() + ', and only one colony per player is allowed.'
    else if (here) why = 'The headquarters would stand inside the colony "' + here.getName() + '".'
    else if (!mgr.isFarEnoughFromColonies(level, pos)) why = 'Another colony is too close to the place of the headquarters.'
    if (!why) return 1
    warn(player, 'Nothing was built. ' + why + ' Send this line to Claude.')
    return 2
  }

  // Is an assembled vehicle (mod Sable) in the box? Its blocks live far outside the world and it need not have a single entity here, but the mod knows the box each one takes up.
  // One block less on the four sides: a vehicle that stands close beside a house is no reason to wait. Without the mod: no
  let parked = (level, n) => {
    try {
      let sable = Java.tryLoadClass('dev.ryanhcode.sable.companion.SableCompanion'); if (!sable) return false
      let Box = cls('dev.ryanhcode.sable.companion.math.BoundingBox3d')
      return sable.INSTANCE.getAllIntersecting(level, new Box(n[0] + 1, n[1], n[2] + 1, n[3], n[4] + 1, n[5])).iterator().hasNext() == true
    } catch (e) { if (!told.sable) { told.sable = 1; console.warn('[colony] cannot ask for vehicles: ' + e) }; return false }
  }

  // is the box of a building free? 1 = yes, 2 = no, and the chat says what is there. The words behind the six numbers are the building's name
  let look = (player, level, text) => {
    let n = nums(text), goes = String(text).trim().split(/\s+/).slice(6).join(' ') || 'next building', hits = [], count = 0, vehicle = parked(level, n)
    inBox(level, n, (p, s) => {
      if (idAt(level, p).endsWith('_sign') && idAt(level, p.below()) == 'minecraft:yellow_concrete') return                 // the hill pack's mark for this lot
      count++; if (hits.length < 3) hits.push(idAt(level, p).split(':')[1].replace(/_/g, ' ') + ' at ' + p.toShortString()) })
    let AABB = cls('net.minecraft.world.phys.AABB'), box = new AABB(n[0], n[1], n[2], n[3] + 1, n[4] + 1, n[5] + 1)
    level.getEntities(null, box).forEach(q => {
      if (q.isLiving() || HARMLESS.test(String(q.getType()).replace(/^entity\./, '').replace(/\./g, ':'))) return
      let w = q.blockPosition()
      if (Math.abs(w.getX()) > 1000000 || Math.abs(w.getZ()) > 1000000) { vehicle = true; return }                          // the parts of an assembled vehicle live far outside the world, only their picture is here
      count++; if (hits.length < 3) hits.push(String(q.getName().getString()) + ' at ' + w.toShortString())
    })
    if (count == 0 && !vehicle) return 1
    let now = Date.now(); if (told[text] && now - told[text] < 30000) return 2
    told[text] = now
    if (vehicle) warn(player, 'A vehicle is parked where the ' + goes + ' goes. Please drive it away, I look again every few seconds.')
    if (count) warn(player, 'Something stands where the ' + goes + ' goes: ' + hits.join(', ') + (count > hits.length ? ' and ' + (count - hits.length) + ' more' : '') + '. Please move it away, I look again every few seconds.')
    return 2
  }

  let report = (player, level) => {
    let c = mine(level, player)
    if (!c) { warn(player, 'No colony found.'); return 0 }
    let m = c.getCitizenManager()
    say(player, c.getName() + ': ' + m.getCurrentCitizenCount() + ' people, beds for ' + m.getMaxCitizens() + '.')
    c.getServerBuildingManager().getBuildings().values().forEach(b => {
      let who = [], k = nice(b); b.getAllAssignedCitizen().forEach(q => who.push(String(q.getName())))
      let home = k == 'residence' || k == 'tavern', line = (NAMES[k] || k) + ', level ' + b.getBuildingLevel() + (b.isBuilt() ? '' : ' NOT BUILT YET')
      if (k == 'warehouse') line += ', ' + who.length + ' couriers'; else if (home) line += ', ' + who.length + ' people live there'; else if (k != 'townhall') line += who.length ? ', works there: ' + who.join(', ') : ', NOBODY works there yet'
      say(player, '- ' + line)
    })
    return 1
  }

  let people = (player, level, want) => {
    let c = mine(level, player); if (!c) { warn(player, 'No colony found.'); return 0 }
    let m = c.getCitizenManager(), n = 0; m.calculateMaxCitizens()
    if (!(want > 0)) { say(player, m.getCurrentCitizenCount() + ' people live here, there are beds for ' + m.getMaxCitizens() + '. With a number behind it (/colony people 18) new ones come until so many live here.'); return 1 }
    want = Math.min(want, 25)
    let List = cls('java.util.ArrayList')
    while (m.getCurrentCitizenCount() < want && n < 25) { m.spawnOrCreateCivilian(null, level, new List(), true); n++ }      // the same call as /minecolonies citizens spawnNew
    if (n) say(player, n + (n == 1 ? ' colonist' : ' colonists') + ' moved in. ' + m.getCurrentCitizenCount() + ' people live here now, there are beds for ' + m.getMaxCitizens() + '.')
    return Math.max(1, n)
  }

  // what the first day needs: menu and food for the mess hall (homes of level 5 only accept filling dishes: 6 or more food points), fuel for the stove, gear for the first workers
  // (people from level 5 homes also want 5 different dishes, 3 of them from the colony mod itself; the stove keeps up to 64 x its level of each dish)
  let DISHES = ['minecraft:cooked_beef', 'minecraft:cooked_chicken', 'minecraft:cooked_salmon', 'minecolonies:steak_dinner', 'minecolonies:cheese_pizza', 'minecolonies:tacos', 'minecolonies:fish_n_chips', 'minecolonies:apple_pie']
  let WEAPONS = [['minecraft:iron_sword', 1], ['minecraft:shield', 1], ['minecraft:bow', 1], ['minecraft:arrow', 64]]                  // straight into each guard tower: armed at once
  let TOOLS = [['minecraft:iron_pickaxe', 1], ['minecraft:iron_axe', 1], ['minecraft:iron_shovel', 1], ['minecraft:iron_hoe', 1], ['minecraft:shears', 1]]     // straight into the engineer shop
  let GEAR = [['minecraft:iron_helmet', 2], ['minecraft:iron_chestplate', 2], ['minecraft:iron_leggings', 2], ['minecraft:iron_boots', 2], ['minecraft:iron_sword', 1], ['minecraft:iron_pickaxe', 1], ['minecraft:iron_axe', 1]]   // into the depot: the couriers' first trips
  let MEDICINE = [['minecraft:carrot', 64], ['minecraft:potato', 64], ['minecraft:poppy', 16], ['minecraft:dandelion', 16], ['minecraft:kelp', 16], ['minecraft:honey_bottle', 8], ['minecraft:golden_apple', 8]]   // influenza, measles, smallpox
  let put = (b, id, n) => {
    let U = cls('com.minecolonies.api.util.InventoryUtils'), size = Item.of(id).getMaxStackSize(), lost = 0
    while (n > 0) { let k = Math.min(n, size); n -= k; let rest = U.addItemStackToItemHandlerWithResult(b.getItemHandlerCap(), Item.of(id, k)); lost += rest.getCount() }
    return lost
  }
  let stock = (b, id) => { let h = b.getItemHandlerCap(), n = 0; for (let i = 0; i < h.getSlots(); i++) { let q = h.getStackInSlot(i); if (!q.isEmpty() && String(q.getId()) == id) n += q.getCount() } return n }

  let firstday = (player, level, text) => {
    let c = mine(level, player); if (!c) { warn(player, 'No colony found.'); return 0 }
    let kinds = {}, done = [], v = String(text).trim().split(/\s+/)
    c.getServerBuildingManager().getBuildings().values().forEach(b => {
      if (!b.isBuilt()) return
      let k = nice(b); if (!kinds[k]) kinds[k] = []; kinds[k].push(b)
      let path = String(b.getBlueprintPath()); if (path.indexOf('.blueprint') < 0) b.setBlueprintPath(path + '.blueprint')   // the paste command leaves the ending away; only a log line, but it repeats
    })
    if (kinds.townhall && kinds.townhall[0].getContainers().size() <= 1) register(level, kinds.townhall[0])
    // every building gets its first goods once, also one that comes later (refused at first, or a later phase); the mark is set after the goods are in
    let bag = level.persistentData, first = !bag.getBoolean('colony_base_firstday'), given = {}
    let each = (kind, job) => (kinds[kind] || []).forEach(b => { let key = 'colony_base_first_' + String(b.getPosition().toShortString()).replace(/[ ,]+/g, '_'); if (bag.getBoolean(key)) return; job(b); bag.putBoolean(key, true); given[kind] = b })
    ;(kinds.cook || []).forEach(b => {
      let menu = null
      b.getModules().forEach(m => { if (m.addMenuItem && m.getMenu) menu = m })
      if (menu && menu.getMenu().size() == 0) { DISHES.forEach(d => menu.addMenuItem(Item.of(d))); done.push('the mess hall has a menu of ' + menu.getMenu().size() + ' dishes') }
    })
    each('cook', b => { let n = 64 * b.getBuildingLevel(); DISHES.forEach(d => put(b, d, n)); put(b, 'minecraft:charcoal', 128); done.push('its racks hold ' + DISHES.length * n + ' meals') })
    each('hospital', b => MEDICINE.forEach(g => put(b, g[0], g[1])))
    each('guardtower', b => WEAPONS.forEach(g => put(b, g[0], g[1])))
    each('builder', b => TOOLS.forEach(g => put(b, g[0], g[1])))
    each('warehouse', b => { GEAR.forEach(g => put(b, g[0], g[1])); DISHES.forEach(d => put(b, d, 128)) })
    if (given.hospital) done.push('the clinic holds medicine')
    if (given.guardtower) done.push('the guard towers hold weapons')
    if (given.warehouse) done.push('the depot holds armour, tools and more food')
    if (first && v[1] == 'noraids') raids(player, level, 'off')
    bag.putBoolean('colony_base_firstday', true)
    people(player, level, parseInt(v[0]) || 14)
    if (done.length) say(player, 'Ready: ' + done.join('; ') + '.')
    say(player, 'Jobs and homes are given out by themselves within a minute. The couriers bring the gear from the depot.')
    if (first) say(player, 'Friends cannot build or open chests inside your border until you type /colony friends (they must be online then).')
    let hour = Number(level.getDayTime()) % 24000
    if (hour > 12000 && hour < 23500) say(player, 'It is night in the game: your people go to bed first and start work in the morning. The guards are on duty.')
    return 1
  }

  // whatever the people ask for right now and the depot does not have goes into the depot; the couriers do the rest (what a player does by hand with the page "Required Resources")
  let supply = (player, level, text) => {
    let c = mine(level, player); if (!c) { warn(player, 'No colony found.'); return 0 }
    let R = c.getRequestManager(), all = c.getServerBuildingManager().getBuildings().values(), depot = null, seen = {}, n = 0, kinds = 0, full = 0
    all.forEach(b => { if (!depot && b.isBuilt() && nice(b) == 'warehouse') depot = b })
    if (!depot) { warn(player, 'There is no supply depot yet.'); return 0 }
    all.forEach(b => b.getOpenRequestsByRequestableType().values().forEach(list => list.forEach(t => {
      if (seen[String(t)]) return; seen[String(t)] = true
      let q = R.getRequestForToken(t); if (!q || String(q.getState()) != 'IN_PROGRESS' && String(q.getState()) != 'ASSIGNED') return      // others are on their way already
      let want = q.getRequest(); if (!want.getCount) return
      let pick = null; q.getDisplayStacks().forEach(i => { if (!pick || String(pick.getId()).indexOf('iron') < 0 && (String(i.getId()).indexOf('iron_') >= 0 || String(i.getId()) == 'minecraft:charcoal')) pick = i })
      if (!pick || pick.isEmpty()) return
      let k = want.getCount(), have = stock(depot, String(pick.getId())); if (have >= k) return
      full += put(depot, String(pick.getId()), k - have); n += k - have; kinds++
    })))
    if (n && !text) say(player, 'The depot got ' + n + ' pieces (' + kinds + ' kinds) your people asked for. Couriers carry them out.')
    else if (!text) say(player, 'Nobody asks for anything the depot does not have.')
    if (full) warn(player, full + ' pieces did not fit into the depot.')
    return Math.max(1, n)
  }

  // a round during the first minutes: medicine, supply, and the first building job for the engineer (raise the hut named in the text by one level)
  let round = (player, level, text) => {
    let c = mine(level, player); if (!c) return 0
    supply(player, level, 'quiet')
    let v = String(text).trim().split(/\s+/), bag = level.persistentData
    if (v.length >= 3 && !bag.getBoolean('colony_base_firstjob')) {
      let h = c.getServerBuildingManager().getBuilding(at(parseInt(v[0]), parseInt(v[1]), parseInt(v[2]))), e = null
      c.getServerBuildingManager().getBuildings().values().forEach(b => { if (!e && nice(b) == 'builder' && b.isBuilt() && b.getAllAssignedCitizen().size() > 0) e = b })
      if (h && e && h.getBuildingLevel() < h.getMaxBuildingLevel()) {
        if (v[3]) v[3].split(',').forEach(q => { let i = q.lastIndexOf(':'), k = parseInt(q.substring(i + 1)); put(e, q.substring(0, i), k) })      // the material for this job lies ready in his shop
        h.requestUpgrade(player, e.getPosition()); bag.putBoolean('colony_base_firstjob', true); say(player, 'The engineer got his first job: ' + (NAMES[nice(h)] || nice(h)) + ' to level ' + (h.getBuildingLevel() + 1) + '. Watch him at ' + h.getPosition().toShortString() + '.') }
    }
    return 1
  }

  // raids: a switch of the colony itself, kept in the world (the same as /minecolonies colony canSpawnRaiders <id> true|false)
  let raids = (player, level, text) => {
    let c = mine(level, player); if (!c) { warn(player, 'No colony found.'); return 0 }
    let on = String(text).trim() == 'on', R = c.getRaiderManager()
    if (on || String(text).trim() == 'off') { R.setCanHaveRaiderEvents(on); c.markDirty() }
    say(player, 'Raids are ' + (R.canHaveRaiderEvents() ? 'ON. The first one can come after the tenth night.' : 'OFF. Switch them on with /colony raids on, best when more guards stand.'))
    return 1
  }

  // inside the border only members of the colony may break, place or open anything ("You do not have permission to do this in this colony!"); operators always may
  let friends = (player, level) => {
    let c = mine(level, player); if (!c) { warn(player, 'No colony found.'); return 0 }
    let server = level.getServer(), names = [], owner = String(c.getPermissions().getOwner())
    server.getPlayerList().getPlayers().forEach(p => {
      if (String(p.uuid) == owner) return
      server.getCommands().performPrefixedCommand(server.createCommandSourceStack().withSuppressedOutput(), 'minecolonies colony addOfficer ' + c.getID() + ' ' + p.getScoreboardName()); names.push(p.getScoreboardName())
    })
    say(player, names.length ? names.join(', ') + ' may now build and open things inside your border.' : 'Nobody else is online. Type it again when your friends are here.')
    return 1
  }

  let named = (name, job) => Commands.literal(name).executes(ctx => run(ctx, name, (p, l) => job(p, l, '')))
  let withText = (name, job, bare) => (bare ? named(name, job) : Commands.literal(name)).then(Commands.argument('rest', Arguments.GREEDY_STRING.create(event)).executes(ctx => run(ctx, name, (p, l) => job(p, l, Arguments.GREEDY_STRING.getResult(ctx, 'rest')))))
  let pack = f => Commands.literal(f).executes(ctx => run(ctx, f, () => { ctx.source.getServer().getCommands().performPrefixedCommand(ctx.source, 'function colony:' + f); return 1 }))
  let root = Commands.literal('colony').requires(s => s.hasPermission(2))
  root.then(withText('found', found)).then(withText('look', look)).then(withText('may', may)).then(withText('known', known)).then(withText('save', save, true)).then(named('report', report)).then(withText('firstday', firstday, true)).then(withText('round', round)).then(named('supply', supply)).then(named('friends', friends)).then(withText('raids', raids, true)).then(withText('people', (p, l, t) => people(p, l, parseInt(t)), true))
  root.then(pack('start')).then(pack('stop')).then(pack('go')).then(pack('status'))
  event.register(root)
})

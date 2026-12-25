// colony_base.js, version 11 : KubeJS server script, goes to <server>/kubejs/server_scripts/ (loaded by a restart or by /reload).
// It only adds the command /colony ... for operators. Delete the file and /reload, and everything it adds is gone.
//   typed by the owner:
//   /colony start | stop | go | status      short names for the functions of the data pack "colony": start = ground and buildings of all phases, one after the other
//   /colony report [all]                    the base in a few lines: people, beds, empty places of work, what is asked for. With "all": every building
//   /colony people <n>                      brings colonists until n live there (never more than the colony may have: 25, after the research "Outpost" 50)
//   /colony jobs                            gives everybody without work a place, the important ones first, and beds near the work
//   /colony supply                          puts into the depot what nobody in the colony can provide right now (building material, tools, medicine)
//   /colony raids on|off                    attacks on the colony allowed or not (kept in the world)
//   /colony friends                         everybody who is online now may build, break and open things inside the border (rank Officer of the colony)
//   typed by the data pack:
//   /colony may <x y z>                     may the player found a colony there? 1 = yes, 2 = no (owns one already, or another one is too close)
//   /colony owner <x y z>                   does the colony at the headquarters belong to the player who types? 1 = yes, 2 = no
//   /colony found <x> <y> <z> <name>        founds the colony at a placed headquarters: the same two server calls as the button "Sign Covenant and Found Colony"
//   /colony has <pack:function>             is this function on the server (= is that data pack installed)? 1 = yes, 2 = no
//   /colony look <x0 y0 z0 x1 y1 z1> [name]  looks into a building box before it is overwritten: answers 1 = free, 2 = something of a player or a vehicle is in there (named in the chat)
//   /colony known <x y z>                   does the colony know the building there: 1 yes, 2 the hut block stands but the colony does not know it, 0 nothing there
//   /colony save [last]                     the same as /save-all flush
//   /colony life <phase> <people> [noraids]  after the buildings of a phase: menus, first goods, seeds, animals, research, people, jobs, beds (every building gets its goods only once)
//   /colony round -                         a few times in the first minutes: supply, jobs, beds
//   /colony watch                           every minute: the next step of the research "Outpost", then more people. Answers 1 = nothing left to do
//   /colony firstday [n] [noraids]          the name of "life 1" in older versions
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
  let NAMES = { townhall: 'Headquarters', hospital: 'Clinic', guardtower: 'Guard tower', deliveryman: 'Courier', warehouse: 'Supply depot', cook: 'Mess hall', builder: 'Engineer shop', tavern: 'Tavern', residence: 'Crew quarters',
    school: 'School', baker: 'Bakery', kitchen: 'Kitchen', university: 'Laboratory', farmer: 'Farm', lumberjack: 'Forester', gatehouse: 'Gate', concretemixer: 'Concrete plant', sawmill: 'Carpentry shop', library: 'Library', smeltery: 'Foundry', miner: 'Mine',
    stonemason: 'Masonry shop', crusher: 'Rock crusher', blacksmith: 'Armory', mechanic: 'Vehicle workshop', combatacademy: 'Training center', barracks: 'Barracks', barrackstower: 'Barracks tower', archery: 'Firing range', cowboy: 'Cattle pen', chickenherder: 'Poultry yard', mysticalsite: 'Memorial' }
  let title = b => NAMES[nice(b)] || nice(b)
  let list = j => { let a = []; if (j) j.forEach(q => { a.push(q) }); return a }
  let huts = c => list(c.getServerBuildingManager().getBuildings().values())
  let spot = p => p.getX() + '_' + p.getY() + '_' + p.getZ()

  // places that only this base has (plan.json): the four scarecrows with their seeds, the wood of the forester (two corners), the middle of the two animal pens with the number of animals
  let FIELDS = [[-1189, 66, 4994, 'minecraft:wheat_seeds'], [-1178, 66, 4994, 'minecraft:potato'], [-1189, 66, 5005, 'minecolonies:garlic'], [-1178, 66, 5005, 'minecolonies:onion']]
  let WOOD = [-1214, 58, 5017, -1150, 105, 5070]
  let PENS = [['cowboy', 'minecraft:cow', -1075, 70, 4935, 4], ['chickenherder', 'minecraft:chicken', -1059, 70, 4939, 6]]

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
  // is the box of a building free? 1 = yes, 2 = no, and the chat says what is there. The words behind the six numbers are the building's name.
  // Monsters on the site go away. An animal that belongs to somebody (tame, named, on a lead) and an armor stand are a reason to wait, any other animal is not
  let look = (player, level, text) => {
    let n = nums(text), goes = String(text).trim().split(/\s+/).slice(6).join(' ') || 'next building', hits = [], count = 0, vehicle = parked(level, n)
    inBox(level, n, (p, s) => {
      if (idAt(level, p).endsWith('_sign') && idAt(level, p.below()) == 'minecraft:yellow_concrete') return                 // the ground pack's mark for this lot
      count++; if (hits.length < 3) hits.push(idAt(level, p).split(':')[1].replace(/_/g, ' ') + ' at ' + p.toShortString()) })
    let AABB = cls('net.minecraft.world.phys.AABB'), box = new AABB(n[0], n[1], n[2], n[3] + 1, n[4] + 1, n[5] + 1)
    level.getEntities(null, box).forEach(q => {
      let type = String(q.getType()).replace(/^entity\./, '').replace(/\./g, ':')
      if (q.isLiving()) {
        if (q.isPlayer() || type.indexOf('minecolonies:') == 0) return                                                      // the data pack asks players to step off and sends colonists into the headquarters
        if (q.isMonster && q.isMonster()) { q.discard(); return }
        if (q.getTarget && !(q.hasCustomName() || q.isTame && q.isTame() || q.isTamed && q.isTamed() || q.isLeashed && q.isLeashed())) return      // no getTarget: not an animal but an armor stand or a training dummy, somebody has put it there
      } else if (HARMLESS.test(type)) return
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

  // does the colony at the headquarters belong to the player who types? 1 = yes, 2 = no (or there is no colony)
  let owner = (player, level, text) => { let n = nums(text), c = manager().getColonyByPosFromWorld(level, at(n[0], n[1], n[2])); return player && c && String(c.getPermissions().getOwner()) == String(player.uuid) ? 1 : 2 }

  // is a function on the server? 1 = yes, 2 = no
  let has = (player, level, text) => level.getServer().getFunctions().get(cls('net.minecraft.resources.ResourceLocation').parse(String(text).trim())).isPresent() ? 1 : 2

  // ---- what the buildings get once, when they are new. Everything here is a gift for the first day, nothing is repeated
  // menu and food for the mess halls: homes of level 5 only accept filling dishes (6 or more food points), and people from there want 5 different dishes, 3 of them from the colony mod itself.
  // A mess hall keeps 64 x its level of every dish on its menu: what is missing is ordered from the depot, then from kitchen and bakery
  let DISHES = ['minecraft:cooked_beef', 'minecraft:cooked_chicken', 'minecraft:cooked_salmon', 'minecolonies:steak_dinner', 'minecolonies:cheese_pizza', 'minecolonies:tacos', 'minecolonies:fish_n_chips', 'minecolonies:apple_pie']
  // the second mess hall (the canteen): the last four are cooked in our own kitchen and bakery, so it starts with a little less of them, and the cooks have work from the first minute
  let CANTEEN = [['minecraft:cooked_beef', 320], ['minecraft:cooked_chicken', 320], ['minecraft:cooked_porkchop', 320], ['minecolonies:steak_dinner', 256], ['minecolonies:hand_pie', 256], ['minecolonies:tacos', 256], ['minecraft:pumpkin_pie', 256]]
  let SUIT = [['minecraft:iron_helmet', 1], ['minecraft:iron_chestplate', 1], ['minecraft:iron_leggings', 1], ['minecraft:iron_boots', 1]]
  let times = (n, a) => a.map(q => [q[0], q[1] * n])
  let WEAPONS = [['minecraft:iron_sword', 1], ['minecraft:shield', 1], ['minecraft:bow', 1], ['minecraft:arrow', 64]]                  // straight into each guard tower: armed at once
  let TOOLS = [['minecraft:iron_pickaxe', 1], ['minecraft:iron_axe', 1], ['minecraft:iron_shovel', 1], ['minecraft:iron_hoe', 1], ['minecraft:shears', 1]]     // straight into the engineer shop
  let GEAR = [['minecraft:iron_helmet', 2], ['minecraft:iron_chestplate', 2], ['minecraft:iron_leggings', 2], ['minecraft:iron_boots', 2], ['minecraft:iron_sword', 1], ['minecraft:iron_pickaxe', 1], ['minecraft:iron_axe', 1]]   // into the depot: the couriers' first trips
  let GOODS = {
    hospital: [['minecraft:carrot', 64], ['minecraft:potato', 64], ['minecraft:poppy', 16], ['minecraft:dandelion', 16], ['minecraft:kelp', 16], ['minecraft:honey_bottle', 8], ['minecraft:golden_apple', 8]],   // influenza, measles, smallpox
    guardtower: WEAPONS.concat(SUIT), gatehouse: times(2, WEAPONS).concat(times(2, SUIT)), barrackstower: times(3, WEAPONS).concat(times(3, SUIT)),
    combatacademy: [['minecraft:iron_sword', 5], ['minecraft:shield', 5]], archery: [['minecraft:bow', 5], ['minecraft:arrow', 128]],
    builder: TOOLS,
    baker: [['minecraft:wheat', 128], ['minecraft:pumpkin', 64], ['minecraft:sugar', 64], ['minecraft:egg', 64], ['minecolonies:durum', 128], ['minecolonies:butter', 64], ['minecolonies:large_empty_bottle', 16], ['minecraft:charcoal', 64]],
    kitchen: [['minecolonies:garlic', 256], ['minecolonies:onion', 128], ['minecolonies:manchet_bread', 64], ['minecraft:beef', 128], ['minecraft:potato', 128], ['minecolonies:durum', 128], ['minecraft:brown_mushroom', 64], ['minecraft:mutton', 64], ['minecolonies:nether_pepper', 64], ['minecolonies:tortillas', 64], ['minecolonies:tomato', 64], ['minecraft:charcoal', 64]],
    school: [['minecraft:paper', 128]], library: [['minecraft:paper', 64], ['minecraft:book', 32]],
    farmer: [['minecraft:iron_hoe', 3], ['minecraft:iron_axe', 1], ['minecraft:wheat_seeds', 128], ['minecraft:potato', 128], ['minecolonies:garlic', 128], ['minecolonies:onion', 128], ['minecraft:bone_meal', 128]],            // one field takes about 120 seeds, a hoe is worn out after two fields
    lumberjack: [['minecraft:iron_axe', 1], ['minecraft:iron_hoe', 1], ['minecraft:shears', 1]],
    miner: [['minecraft:iron_pickaxe', 2], ['minecraft:iron_shovel', 1], ['minecraft:iron_axe', 1], ['minecraft:ladder', 64], ['minecraft:torch', 64], ['minecraft:cobblestone', 128]],
    concretemixer: [['minecraft:iron_pickaxe', 1], ['minecraft:sand', 128], ['minecraft:gravel', 128], ['minecraft:gray_dye', 16], ['minecraft:yellow_dye', 16], ['minecraft:black_dye', 16], ['minecraft:white_dye', 16]],
    sawmill: [['minecraft:oak_log', 128], ['minecraft:spruce_log', 64]], stonemason: [['minecraft:stone', 128], ['minecraft:cobblestone', 64], ['minecraft:sand', 64]],
    smeltery: [['minecraft:raw_iron', 128], ['minecraft:raw_copper', 64], ['minecraft:raw_gold', 32], ['minecraft:charcoal', 64]],
    crusher: [['minecraft:cobblestone', 256]], blacksmith: [['minecraft:iron_ingot', 128], ['minecraft:stick', 64], ['minecraft:oak_planks', 64]],
    mechanic: [['minecraft:iron_nugget', 192], ['minecraft:glass_bottle', 64], ['minecraft:torch', 64], ['minecraft:iron_ingot', 32], ['minecraft:stick', 64]],
    cowboy: [['minecraft:wheat', 128], ['minecraft:bucket', 2], ['minecolonies:large_empty_bottle', 8], ['minecraft:iron_axe', 1]], chickenherder: [['minecraft:wheat_seeds', 128], ['minecraft:iron_axe', 1]]
  }
  let WORDS = { hospital: 'the clinic holds medicine', guardtower: 'the guard towers hold weapons and armor', gatehouse: 'the gate holds weapons', barrackstower: 'the barracks hold weapons and armor', combatacademy: 'swords for the training', archery: 'bows for the firing range', baker: 'flour, eggs and pumpkins for the bakery',
    kitchen: 'the kitchen has its first food', school: 'paper for the school', farmer: 'seeds and tools for the farm', lumberjack: 'an axe for the forester', miner: 'tools for the mine', concretemixer: 'sand, gravel and colors for the concrete plant', smeltery: 'ore for the foundry', crusher: 'stone for the crusher',
    warehouse: 'the depot holds armor, tools and more food', cowboy: 'wheat for the cattle', chickenherder: 'seeds for the poultry' }
  // recipes a player would teach by hand on the page "Recipes" of the shop: [result, number, what goes in]
  let LEARN = {
    sawmill: [['oak_planks', 4, { oak_log: 1 }], ['spruce_planks', 4, { spruce_log: 1 }], ['stick', 4, { oak_planks: 2 }], ['oak_slab', 6, { oak_planks: 3 }], ['oak_stairs', 4, { oak_planks: 6 }], ['oak_fence', 3, { oak_planks: 4, stick: 2 }], ['ladder', 3, { stick: 7 }], ['chest', 1, { oak_planks: 8 }], ['barrel', 1, { oak_planks: 6, oak_slab: 2 }]],
    stonemason: [['stone_bricks', 4, { stone: 4 }], ['stone_brick_slab', 6, { stone_bricks: 3 }], ['stone_brick_stairs', 4, { stone_bricks: 6 }], ['stone_brick_wall', 6, { stone_bricks: 6 }], ['polished_deepslate', 4, { cobbled_deepslate: 4 }], ['polished_andesite', 4, { andesite: 4 }]],
    blacksmith: [['iron_pickaxe', 1, { iron_ingot: 3, stick: 2 }], ['iron_axe', 1, { iron_ingot: 3, stick: 2 }], ['iron_shovel', 1, { iron_ingot: 1, stick: 2 }], ['iron_hoe', 1, { iron_ingot: 2, stick: 2 }], ['iron_sword', 1, { iron_ingot: 2, stick: 1 }], ['shears', 1, { iron_ingot: 2 }], ['iron_helmet', 1, { iron_ingot: 5 }],
      ['iron_chestplate', 1, { iron_ingot: 8 }], ['iron_leggings', 1, { iron_ingot: 7 }], ['iron_boots', 1, { iron_ingot: 4 }], ['shield', 1, { oak_planks: 6, iron_ingot: 1 }]]
  }
  // what the depot always keeps (page "Minimum Stock"): [thing, stacks]. It gives the shops of the hill steady work, and the engineers find the material at once
  let KEEP = { crusher: [['gravel', 2], ['sand', 2]], concretemixer: [['gray_concrete', 1], ['yellow_concrete', 1], ['black_concrete', 1], ['white_concrete', 1]], sawmill: [['oak_planks', 2], ['ladder', 1]], stonemason: [['stone_bricks', 2]], blacksmith: [['iron_pickaxe', 1], ['iron_sword', 1]], mechanic: [['lantern', 1]] }

  let put = (b, id, n) => {
    let U = cls('com.minecolonies.api.util.InventoryUtils'), size = Item.of(id).getMaxStackSize(), lost = 0
    while (n > 0) { let k = Math.min(n, size); n -= k; let rest = U.addItemStackToItemHandlerWithResult(b.getItemHandlerCap(), Item.of(id, k)); lost += rest.getCount() }
    return lost
  }
  let stock = (b, id) => { let h = b.getItemHandlerCap(), n = 0; for (let i = 0; i < h.getSlots(); i++) { let q = h.getStackInSlot(i); if (!q.isEmpty() && String(q.getId()) == id) n += q.getCount() } return n }

  // teaches a shop its recipes: the same calls as the button "Done" on the recipe page
  let learn = b => {
    let R = cls('com.minecolonies.api.crafting.RecipeStorage'), S = cls('com.minecolonies.api.crafting.ItemStorage'), L = cls('java.util.ArrayList'), M = manager().getRecipeManager(), n = 0, no = []
    let mod = null; b.getModules().forEach(m => { if (!mod && m.canRecipeBeAdded && m.addRecipe && String(m.getId()).indexOf('crafting') >= 0) mod = m })
    LEARN[nice(b)].forEach(q => {
      let inputs = new L(); Object.keys(q[2]).forEach(k => { inputs.add(new S(Item.of('minecraft:' + k, 1), q[2][k], false)) })
      let token = M.checkOrAddRecipe(R.builder().withInputs(inputs).withPrimaryOutput(Item.of('minecraft:' + q[0], q[1])).withGridSize(3).build())
      if (mod && mod.canRecipeBeAdded(token) && mod.addRecipe(token)) n++; else no.push(q[0])
    })
    b.markDirty(); if (no.length) console.info('[Base] ' + title(b) + ' does not take these recipes: ' + no.join(', '))
    return n
  }

  // whatever nobody in the colony can provide right now goes into the depot; the couriers do the rest (what a player does by hand with the page "Required Resources").
  // Only the requests that wait for a player count: what a shop of the colony is making already is left to the shop
  let supply = (player, level, text) => {
    let c = mine(level, player); if (!c) { warn(player, 'No colony found.'); return 0 }
    let R = c.getRequestManager(), depot = null, seen = {}, n = 0, kinds = 0, full = 0
    huts(c).forEach(b => { if (!depot && b.isBuilt() && nice(b) == 'warehouse') depot = b })
    if (!depot) { warn(player, 'There is no supply depot yet.'); return 0 }
    list(R.getPlayerResolver().getAllAssignedRequests()).concat(list(R.getRetryingRequestResolver().getAllAssignedRequests())).forEach(t => {
      if (seen[String(t)]) return; seen[String(t)] = true
      let q = R.getRequestForToken(t); if (!q) return
      let want = q.getRequest(); if (!want.getCount) return
      let pick = null; q.getDisplayStacks().forEach(i => { if (!pick || String(pick.getId()).indexOf('iron') < 0 && (String(i.getId()).indexOf('iron_') >= 0 || String(i.getId()) == 'minecraft:charcoal')) pick = i })
      if (!pick || pick.isEmpty()) return
      let k = want.getCount(), have = stock(depot, String(pick.getId())); if (have >= k) return
      full += put(depot, String(pick.getId()), k - have); n += k - have; kinds++
    })
    if (n && !text) say(player, 'The depot got ' + n + ' pieces (' + kinds + ' kinds) your people asked for. Couriers carry them out.')
    else if (!text) say(player, 'Nobody asks for anything the colony cannot provide itself.')
    if (full) warn(player, full + ' pieces did not fit into the depot.')
    return Math.max(1, n)
  }
  // ---- jobs. The game gives a free place to the first person without work, building after building; a library alone would take ten people. So the buildings with many places are filled by this script
  // (hiring mode "manual"), all others stay as they are. Each word below is one more person for that kind of building, the important ones first
  let ORDER = ('builder deliveryman cook hospital guardtower guardtower deliveryman farmer university cook baker kitchen lumberjack school gatehouse builder miner deliveryman smeltery concretemixer crusher cowboy chickenherder mechanic stonemason sawmill blacksmith ' +
    'guardtower gatehouse guardtower guardtower guardtower deliveryman barrackstower barrackstower barrackstower barrackstower combatacademy archery university library combatacademy archery barrackstower barrackstower university library barrackstower barrackstower ' +
    'combatacademy archery university library university library combatacademy archery barrackstower barrackstower barrackstower barrackstower').split(' ')
  let MANY = { university: 1, library: 1, archery: 1, combatacademy: 1, barrackstower: 1 }
  let GUARDS = { guardtower: 1, gatehouse: 1, barrackstower: 1 }
  let OTHER = { pupil: 1, quarrier: 1, marksman: 1, huscarl: 1, cavalry: 1, druid: 1 }                                         // places this script never fills
  let mode = m => String(m.getHiringMode())
  let places = b => {
    let r = [], k = nice(b); if (k == 'warehouse' || !b.isBuilt()) return r
    b.getModules().forEach(m => { if (!m.getJobEntry || !m.getHiringMode || !m.assignCitizen) return; let j = String(m.getJobEntry().getKey().getPath()); if (!OTHER[j]) r.push({ m: m, job: j }) })
    return r
  }
  let grown = c => list(c.getCitizenManager().getCitizens()).filter(q => !q.isChild())
  // when enough people live here the game may fill the big buildings by itself again (new people, trainees that become guards)
  let letGo = (level, c) => {
    let bag = level.persistentData, M = cls('com.minecolonies.api.colony.buildings.HiringMode')
    huts(c).forEach(b => places(b).forEach(q => { let mark = 'colony_base_manual_' + spot(b.getPosition()) + '_' + q.job; if (bag.getBoolean(mark)) { bag.putBoolean(mark, false); if (mode(q.m) == 'MANUAL') q.m.setHiringMode(M.DEFAULT) } }))
  }

  // pull = people may be taken away from a place that is less important than an empty one (only right after a new phase; later the owner's own choice stays)
  let jobs = (level, c, pull) => {
    let bag = level.persistentData, M = cls('com.minecolonies.api.colony.buildings.HiringMode'), kinds = {}, want = {}, out = { hired: 0, moved: 0, open: [] }
    huts(c).forEach(b => {
      let p = places(b), k = nice(b); if (!p.length) return
      if (MANY[k]) p.forEach(q => { let mark = 'colony_base_manual_' + spot(b.getPosition()) + '_' + q.job; if (mode(q.m) == 'DEFAULT' && !bag.getBoolean(mark)) { q.m.setHiringMode(M.MANUAL); bag.putBoolean(mark, true) } })
      if (!kinds[k]) kinds[k] = []; kinds[k].push({ b: b, p: p, i: kinds[k].length })
    })
    let there = e => { let n = 0; e.p.forEach(q => { n += q.m.getAssignedCitizen().size() }); return n }
    // the owner's own settings count: a place he has locked, or switched to manual himself, is not touched
    let mayFill = (e, q) => !q.m.isFull() && mode(q.m) != 'LOCKED' && (mode(q.m) != 'MANUAL' || bag.getBoolean('colony_base_manual_' + spot(e.b.getPosition()) + '_' + q.job))
    let idle = grown(c).filter(q => q.getWorkBuilding() == null)
    let best = m => {                                                                                                       // the one who learned it best
      let a = m.getPrimarySkill(), z = m.getSecondarySkill(), at = -1, top = -1
      idle.forEach((q, i) => { let h = q.getCitizenSkillHandler(), v = 2 * h.getLevel(a) + h.getLevel(z); if (v > top) { top = v; at = i } })
      return at < 0 ? null : idle.splice(at, 1)[0]
    }
    let sum = k => { let n = 0; kinds[k].forEach(e => { n += there(e) }); return n }
    ORDER.forEach(k => {
      if (!kinds[k]) return
      want[k] = (want[k] || 0) + 1; if (sum(k) >= want[k]) return
      let e = null, open = null
      kinds[k].forEach(f => { let o = f.p.filter(q => mayFill(f, q)); if (o.length && (!e || there(f) < there(e))) { e = f; open = o } })
      if (!e) return
      let place = open[0]
      if (GUARDS[k]) { let like = (there(e) + e.i) % 2 ? 'ranger' : 'knight'; open.forEach(q => { if (q.job == like) place = q }) }
      if (!idle.length && pull) {
        for (let i = ORDER.length - 1; i >= 0 && !idle.length; i--) {                                                        // from the end of the list: who sits on a place that nobody has asked for yet?
          let g = ORDER[i]; if (!kinds[g] || sum(g) <= (want[g] || 0)) continue
          kinds[g].slice().reverse().forEach(f => f.p.forEach(q => { if (idle.length || !q.m.getAssignedCitizen().size() || mode(q.m) == 'LOCKED') return; let who = list(q.m.getAssignedCitizen()).pop(); q.m.removeCitizen(who); if (who.getWorkBuilding() == null) { idle.push(who); out.moved++ } }))
        }
      }
      let who = best(place.m); if (!who) { out.open.push(title(e.b)); return }
      if (place.m.assignCitizen(who)) out.hired++; else idle.push(who)
    })
    return out
  }

  // ---- beds. The game hands out beds without looking at the way; over 160 blocks people complain. This finds the arrangement with the shortest ways for all together (squares of the distances, the same
  // method as in the plan) and moves people only when it is clearly better than what is there, or when fewer of them have a long way. Guards sleep where they work. Children keep their bed, a home the owner has set to manual or locked stays as it is
  let shortest = a => {
    let n = a.length, m = n ? a[0].length : 0, INF = 1e18, u = [], v = [], p = [], way = [], i, j
    for (i = 0; i <= n; i++) u.push(0)
    for (j = 0; j <= m; j++) { v.push(0); p.push(0); way.push(0) }
    for (i = 1; i <= n; i++) {
      p[0] = i; let j0 = 0, low = [], used = []
      for (j = 0; j <= m; j++) { low.push(INF); used.push(false) }
      do {
        used[j0] = true; let i0 = p[j0], d = INF, j1 = 0
        for (j = 1; j <= m; j++) if (!used[j]) { let c = a[i0 - 1][j - 1] - u[i0] - v[j]; if (c < low[j]) { low[j] = c; way[j] = j0 } if (low[j] < d) { d = low[j]; j1 = j } }
        for (j = 0; j <= m; j++) if (used[j]) { u[p[j]] += d; v[j] -= d } else low[j] -= d
        j0 = j1
      } while (p[j0] != 0)
      do { let j2 = way[j0]; p[j0] = p[j2]; j0 = j2 } while (j0)
    }
    let r = []; for (i = 0; i < n; i++) r.push(-1)
    for (j = 1; j <= m; j++) if (p[j]) r[p[j] - 1] = j - 1
    return r
  }
  let homes = c => {
    let H = [], byId = {}, who = [], beds = [], NONE = 250000
    huts(c).forEach(b => {
      let k = nice(b); if (k != 'residence' && k != 'tavern' || !b.isBuilt()) return
      let m = null; b.getModules().forEach(q => { if (q.assignCitizen && q.getHiringMode && !q.getJobEntry) m = q })
      if (!m || mode(m) == 'MANUAL' || mode(m) == 'LOCKED') return
      byId[spot(b.getPosition())] = H.length; H.push({ b: b, m: m, p: b.getPosition(), free: m.getModuleMax() })
    })
    if (!H.length) return 0
    list(c.getCitizenManager().getCitizens()).forEach(q => {
      let h = q.getHomeBuilding(), w = q.getWorkBuilding(), i = h == null ? -1 : byId[spot(h.getPosition())]
      if (i === undefined) return                                                                                            // lives at work, or in a home that is the owner's own choice
      if (q.isChild()) { if (i >= 0) H[i].free--; return }
      who.push({ q: q, w: w == null ? null : w.getPosition(), now: i })
    })
    H.forEach((h, i) => { for (let k = 0; k < h.free; k++) beds.push(i) })
    let far = (w, i) => { let p = H[i].p, x = w.getX() - p.getX(), y = w.getY() - p.getY(), z = w.getZ() - p.getZ(), d = x * x + y * y + z * z; return d > 22500 ? d * 4 : d }     // more than 150 blocks: only when there is nothing else
    let cost = (o, i) => o.w == null ? (i == o.now ? 0 : 1) : far(o.w, i), before = 0, after = 0, moved = 0
    who.forEach(o => { before += o.now < 0 ? NONE : cost(o, o.now) })
    if (!who.length) return 0
    let row = who.map(o => beds.map(i => cost(o, i)).concat(who.map(() => NONE))), r = shortest(row)
    who.forEach((o, i) => { o.next = r[i] < beds.length ? beds[r[i]] : -1; after += row[i][r[i]] })
    let longWays = of => who.filter(o => o.w != null && (of(o) < 0 || cost(o, of(o)) > 90000)).length                         // how many have more than 150 blocks to go (or no bed)
    if (after > before * 0.8 && longWays(o => o.next) >= longWays(o => o.now)) return 0
    who.forEach(o => { if (o.next != o.now && o.now >= 0) H[o.now].m.removeCitizen(o.q) })
    who.forEach(o => { if (o.next != o.now && o.next >= 0 && H[o.next].m.assignCitizen(o.q)) moved++ })
    return moved
  }
  // ---- people
  let limit = c => Math.floor(Number(c.getCitizenManager().maxCitizensFromResearch()))                                        // 25, with the research "Outpost" 50 (and never more than the server's own setting)
  let people = (player, level, want, quiet) => {
    let c = mine(level, player); if (!c) { warn(player, 'No colony found.'); return 0 }
    let m = c.getCitizenManager(), n = 0, most = limit(c); m.calculateMaxCitizens()
    if (!(want > 0)) { say(player, m.getCurrentCitizenCount() + ' people live here, and at most ' + most + ' may live here now. With a number behind it (/colony people ' + Math.min(most, 25) + ') new ones come until so many live here.'); return 1 }
    if (want > most && !quiet) say(player, 'At most ' + most + ' people may live here now. More come after the research "Outpost" in the laboratory.')
    want = Math.min(want, most)
    let List = cls('java.util.ArrayList')
    while (m.getCurrentCitizenCount() < want && n < 25) { m.spawnOrCreateCivilian(null, level, new List(), true); n++ }      // the same call as /minecolonies citizens spawnNew
    if (n) say(player, n + (n == 1 ? ' colonist' : ' colonists') + ' moved in. ' + m.getCurrentCitizenCount() + ' people live here now.')
    return Math.max(1, n)
  }

  // jobs and beds for everybody. how: 'pull' right after a new phase (see jobs), 'quiet' says nothing, 'told' says what happened
  let work = (player, level, how) => {
    let c = mine(level, player); if (!c) { warn(player, 'No colony found.'); return 0 }
    let j = jobs(level, c, how == 'pull'), h = homes(c), open = {}, words = []
    j.open.forEach(t => { open[t] = (open[t] || 0) + 1 })
    Object.keys(open).forEach(t => { words.push(t + (open[t] > 1 ? ' (' + open[t] + ')' : '')) })
    if (how != 'quiet' && (j.hired || h || how == 'told')) say(player, j.hired + (j.hired == 1 ? ' person has' : ' people have') + ' a new job' + (h ? ', ' + h + ' moved to a bed nearer to the work' : '') + '.')
    if (how == 'told' && words.length) say(player, 'Not enough people yet for: ' + words.join(', ') + '.')
    return 1
  }

  // ---- the research "Outpost" lets 50 people live here instead of 25. The laboratory needs one person, two researches one after the other (Keen: 3 books, 30 minutes; Outpost: 64 steaks, 60 minutes) and time.
  // The script puts the price into the laboratory and presses the button of the research page; the work itself is done by the people. Answers 'done', 'running', 'started' or 'waits'
  let STEPS = ['minecolonies:civilian/keen', 'minecolonies:civilian/outpost']
  let research = (player, level, c) => {
    let RL = cls('net.minecraft.resources.ResourceLocation'), branch = RL.parse('minecolonies:civilian'), T = c.getResearchManager().getResearchTree(), G = cls('com.minecolonies.api.research.IGlobalResearchTree').getInstance(), lab = null
    huts(c).forEach(b => { if (nice(b) == 'university' && b.isBuilt() && (!lab || b.getBuildingLevel() > lab.getBuildingLevel())) lab = b })
    for (let i = 0; i < STEPS.length; i++) {
      let id = RL.parse(STEPS[i]), have = T.getResearch(branch, id)
      if (have && String(have.getState()) == 'FINISHED') continue
      if (have) return 'running'
      let g = G.getResearch(branch, id)
      if (!lab || !player || !g || !g.canResearch(lab, T)) return 'waits'
      // the price goes in at the moment it is paid: food that lies in the laboratory would be the researcher's lunch (seen in the farm: 54 of the 64 steaks in his pocket)
      g.getCostList().forEach(q => { let item = String(q.getItems()[0].getId()), n = q.count() - stock(lab, item); if (n > 0) put(lab, item, n) })
      T.attemptBeginResearch(player, c, lab, g)
      return T.getResearch(branch, id) ? 'started' : 'waits'
    }
    return 'done'
  }

  // ---- fields, forester, animals: things of this one base (positions from the plan). Each is done once, what the owner changes later stays
  let seeds = (level, c, once) => {
    let B = c.getServerBuildingManager(), F = cls('com.minecolonies.core.colony.buildingextensions.FarmField'), n = 0
    FIELDS.forEach(f => {
      let p = at(f[0], f[1], f[2]); if (idAt(level, p) != 'minecolonies:blockhutfield') return
      let found = list(B.getBuildingExtensions(q => q.getPosition().equals(p)))[0]
      if (!found) { found = F.create(p, level); B.addBuildingExtension(found) }                                             // the scarecrow came before its ground belonged to the colony
      if (!found.getSeed || !found.getSeed().isEmpty()) return
      once('seed_' + spot(p), () => { found.setSeed(Item.of(f[3])); n++ })
    })
    if (n) B.markBuildingExtensionsDirty()
    return n
  }
  let wood = b => { b.setRestrictedArea(at(WOOD[0], WOOD[1], WOOD[2]), at(WOOD[3], WOOD[4], WOOD[5])); return 1 }
  let herd = (level, b, pen) => {
    let z = b.getCorners(), A = z.getA(), Z = z.getB(), AABB = cls('net.minecraft.world.phys.AABB'), n = 0
    level.getEntities(null, new AABB(Math.min(A.getX(), Z.getX()), pen[3] - 3, Math.min(A.getZ(), Z.getZ()), Math.max(A.getX(), Z.getX()) + 1, pen[3] + 6, Math.max(A.getZ(), Z.getZ()) + 1)).forEach(q => { if (String(q.getType()).replace(/^entity\./, '').replace(/\./g, ':') == pen[1]) n++ })
    let S = level.getServer(), more = pen[5] - n
    for (let i = 0; i < more; i++) S.getCommands().performPrefixedCommand(S.createCommandSourceStack().withSuppressedOutput(), 'execute in minecraft:overworld run summon ' + pen[1] + ' ' + (pen[2] + 0.5) + ' ' + pen[3] + ' ' + (pen[4] + 0.5) + ' {PersistenceRequired:1b}')
    return Math.max(0, more)
  }

  // ---- after the buildings of a phase: everything a new building needs to come alive. Each part stands alone: when one fails, the others still run
  let life = (player, level, text) => {
    let c = mine(level, player); if (!c) { warn(player, 'No colony found.'); return 0 }
    let v = String(text).trim().split(/\s+/), phase = parseInt(v[0]) || 1, want = parseInt(v[1]) || 14, bag = level.persistentData, first = !bag.getBoolean('colony_base_firstday'), kinds = {}, given = {}, done = []
    let part = (name, job) => { try { job() } catch (e) { console.error('/colony life ' + phase + ', ' + name + ': ' + e); warn(player, 'One step did not work (' + name + '): ' + e + '. Everything else goes on. Send this line to Claude.') } }
    // the mark is set after the thing is done, so a crash in between only means that it is done again
    let once = (name, job) => { let k = 'colony_base_first_' + name; if (bag.getBoolean(k)) return false; job(); bag.putBoolean(k, true); return true }
    huts(c).forEach(b => {
      if (!b.isBuilt()) return
      let k = nice(b); if (!kinds[k]) kinds[k] = []; kinds[k].push(b)
      let path = String(b.getBlueprintPath()); if (path.indexOf('.blueprint') < 0) b.setBlueprintPath(path + '.blueprint')   // the paste command leaves the ending away; only a log line, but it repeats
    })
    let each = (kind, job) => (kinds[kind] || []).forEach(b => { if (once(spot(b.getPosition()), () => job(b))) given[kind] = b })
    part('headquarters', () => { if (kinds.townhall && kinds.townhall[0].getContainers().size() <= 1) register(level, kinds.townhall[0]) })
    part('menu', () => (kinds.cook || []).forEach((b, i) => {
      let menu = null, D = i ? CANTEEN.map(q => q[0]) : DISHES; b.getModules().forEach(m => { if (m.addMenuItem && m.getMenu) menu = m })
      if (menu && menu.getMenu().size() == 0) { D.forEach(d => menu.addMenuItem(Item.of(d))); done.push('the ' + (i ? 'canteen' : 'mess hall') + ' has a menu of ' + menu.getMenu().size() + ' dishes') }
    }))
    part('food', () => each('cook', b => { let n = 0; (b == kinds.cook[0] ? DISHES.map(d => [d, 64 * b.getBuildingLevel()]) : CANTEEN).forEach(g => { put(b, g[0], g[1]); n += g[1] }); put(b, 'minecraft:charcoal', 128); done.push('its racks hold ' + n + ' meals') }))
    part('depot', () => each('warehouse', b => { GEAR.forEach(g => put(b, g[0], g[1])); DISHES.forEach(d => put(b, d, 128)) }))
    Object.keys(GOODS).forEach(k => part('first goods, ' + k, () => each(k, b => { let lost = 0; GOODS[k].forEach(g => { lost += put(b, g[0], g[1]) }); if (lost) console.info('[Base] ' + title(b) + ': ' + lost + ' pieces did not fit') })))
    Object.keys(WORDS).forEach(k => { if (given[k]) done.push(WORDS[k]) })
    let learned = 0; Object.keys(LEARN).forEach(k => part('recipes, ' + k, () => (kinds[k] || []).forEach(b => once('learn_' + spot(b.getPosition()), () => { learned += learn(b) }))))
    if (learned) done.push('the shops know ' + learned + ' recipes')
    part('fields', () => { let n = kinds.farmer ? seeds(level, c, once) : 0; if (n) done.push(n + ' fields are ready to be sown') })
    part('forester', () => (kinds.lumberjack || []).forEach(b => { if (once('wood_' + spot(b.getPosition()), () => wood(b))) done.push('the forester works only in the wood south of the fence') }))
    PENS.forEach(p => part('animals', () => (kinds[p[0]] || []).slice(0, 1).forEach(b => { let n = 0; if (once('herd_' + spot(b.getPosition()), () => { n = herd(level, b, p) }) && n) done.push(n + (p[0] == 'cowboy' ? ' cows' : ' chickens') + ' are in the pen') })))
    part('stock', () => (kinds.warehouse || []).slice(0, 1).forEach(b => {
      let M = null; b.getModules().forEach(m => { if (m.addMinimumStock && !M) M = m }); if (!M) return
      Object.keys(KEEP).forEach(k => { if (kinds[k]) once('keep_' + k, () => KEEP[k].forEach(g => M.addMinimumStock(Item.of('minecraft:' + g[0]), g[1]))) })
    }))
    if (first && v.indexOf('noraids') > 0) raids(player, level, 'off')
    bag.putBoolean('colony_base_firstday', true); bag.putInt('colony_base_goal', Math.max(want, bag.getInt('colony_base_goal')))
    if (done.length) say(player, 'Ready: ' + done.join('; ') + '.')
    part('people', () => people(player, level, want, true))
    part('jobs', () => work(player, level, 'pull'))
    part('research', () => { let r = research(player, level, c); if (r == 'started') say(player, 'The laboratory has started a research. When both parts are done (about 90 minutes of play), 50 people may live here instead of 25. You do not have to do anything.') })
    if (first) say(player, 'Friends cannot build or open chests inside your border until you type /colony friends (they must be online then).')
    let hour = Number(level.getDayTime()) % 24000
    if (hour > 12000 && hour < 23500 && !(told.night && Date.now() - told.night < 1800000)) { told.night = Date.now(); say(player, 'It is night in the game: your people go to bed first and start work in the morning. The guards are on duty.') }
    return 1
  }
  let firstday = (player, level, text) => life(player, level, '1 ' + text)

  // a round during the first minutes: what is asked for, jobs, beds
  let round = (player, level) => { let c = mine(level, player); if (!c) return 0; supply(player, level, 'quiet'); work(player, level, 'quiet'); research(player, level, c); return 1 }

  // every minute until nothing is left to do: the next research, then more grown-ups (as many as the finished phases have work for), ten at a time, as long as the server is fast enough.
  // It has to be quick: as soon as more people may live here, a child is born every 25 seconds until the colony is full (ReproductionManager), and children do not work for the first hour
  let watch = (player, level) => {
    let c = mine(level, player); if (!c) return 1
    let r = research(player, level, c), bag = level.persistentData, m = c.getCitizenManager(), goal = bag.getInt('colony_base_goal'), now = m.getCurrentCitizenCount()
    if (r != 'done') return r == 'waits' && !huts(c).some(b => nice(b) == 'university') ? 1 : 0
    m.calculateMaxCitizens(); goal = Math.min(goal, limit(c), m.getPotentialMaxCitizens())
    if (now < goal) {
      let ms = Number(level.getServer().getAverageTickTimeNanos()) / 1e6
      if (ms > 40) { if (!told.slow) { told.slow = 1; say(player, 'The server is busy (' + ms.toFixed(0) + ' of 50 milliseconds for each tick), so nobody moves in by my doing now. I look again every minute.') } return 0 }
      people(player, level, Math.min(goal, now + 10), true)
    }
    work(player, level, 'quiet')
    if (m.getCurrentCitizenCount() < goal) return 0
    letGo(level, c); return 1
  }

  let report = (player, level, text) => {
    let c = mine(level, player); if (!c) { warn(player, 'No colony found.'); return 0 }
    let m = c.getCitizenManager(), all = huts(c), empty = {}, raw = [], bed = 0, off = 0; m.calculateMaxCitizens()
    let sleep = 0; all.forEach(b => { let k = nice(b); if ((k == 'residence' || k == 'tavern') && b.isBuilt()) b.getModules().forEach(q => { if (q.assignCitizen && q.getModuleMax && !q.getJobEntry) sleep += q.getModuleMax() }) })
    say(player, c.getName() + ': ' + m.getCurrentCitizenCount() + ' people (at most ' + limit(c) + ' may live here now), ' + sleep + ' beds in the crew quarters and the tavern, ' + all.length + ' buildings with a hut block.')
    if (String(text).trim() == 'all') all.forEach(b => {
      let who = [], k = nice(b); b.getAllAssignedCitizen().forEach(q => who.push(String(q.getName())))
      let home = k == 'residence' || k == 'tavern', line = title(b) + ', level ' + b.getBuildingLevel() + (b.isBuilt() ? '' : ' NOT BUILT YET')
      if (k == 'warehouse') line += ', ' + who.length + ' couriers'; else if (home) line += ', ' + who.length + ' people live there'; else if (places(b).length) line += who.length ? ', works there: ' + who.join(', ') : ', NOBODY works there yet'
      say(player, '- ' + line)
    })
    all.forEach(b => { if (!b.isBuilt()) raw.push(title(b)); else if (places(b).length && !b.getAllAssignedCitizen().size()) empty[title(b)] = (empty[title(b)] || 0) + 1 })
    list(m.getCitizens()).forEach(q => { if (q.getHomeBuilding() == null) bed++; if (!q.isChild() && q.getWorkBuilding() == null) off++ })
    let names = Object.keys(empty).map(t => t + (empty[t] > 1 ? ' (' + empty[t] + ')' : ''))
    if (raw.length) say(player, 'Not built yet: ' + raw.join(', ') + '.')
    say(player, names.length ? 'Nobody works there yet: ' + names.join(', ') + '.' : 'Every place of work has somebody.')
    say(player, off + ' grown-ups without work, ' + bed + ' people without a bed.')
    let R = c.getRequestManager(), asks = list(R.getPlayerResolver().getAllAssignedRequests()).length + list(R.getRetryingRequestResolver().getAllAssignedRequests()).length
    say(player, asks ? 'They ask for ' + asks + (asks == 1 ? ' thing' : ' things') + ' nobody here can provide. /colony supply puts ' + (asks == 1 ? 'it' : 'them') + ' into the depot.' : 'Nobody asks for anything the colony cannot provide itself.')
    if (String(text).trim() != 'all') say(player, 'Every single building: /colony report all')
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
  root.then(withText('found', found)).then(withText('look', look)).then(withText('may', may)).then(withText('owner', owner)).then(withText('known', known)).then(withText('has', has)).then(withText('save', save, true)).then(withText('report', report, true)).then(withText('firstday', firstday, true)).then(withText('life', life))
  root.then(withText('round', round)).then(named('watch', watch)).then(named('jobs', (p, l) => work(p, l, 'told'))).then(named('supply', supply)).then(named('friends', friends)).then(withText('raids', raids, true)).then(withText('people', (p, l, t) => people(p, l, parseInt(t)), true))
  root.then(pack('start')).then(pack('stop')).then(pack('go')).then(pack('status'))
  event.register(root)
})

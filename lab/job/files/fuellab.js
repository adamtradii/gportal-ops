// fuellab.js : TEST ONLY, never for the real server. Looks into Create's pipes (which network, is its source alive), presses keys of a Linked Typewriter, one line with all levels.
const fuellabWatch = []
ServerEvents.commandRegistry(event => {
  const Commands = event.commands, Arguments = event.arguments
  const BlockPos = Java.loadClass('net.minecraft.core.BlockPos')
  const Prop = Java.loadClass('com.simibubi.create.content.fluids.FluidPropagator')
  const FU = Java.loadClass('org.apache.commons.lang3.reflect.FieldUtils')
  const rd = (o, n) => FU.readField(o, n, true)
  const opt = o => (o != null && o.isPresent()) ? o.get() : null
  const tail = o => { let s = String(o), i = s.lastIndexOf('.'); return i < 0 ? s : s.substring(i + 1) }
  const out = s => console.info('FUELLAB ' + s)
  const at = a => new BlockPos(a[0], a[1], a[2])
  const nums = t => String(t).trim().split(/[ ,]+/).map(q => parseInt(q))
  const each = (it, f) => { while (it.hasNext()) f(it.next()) }                      // a loop with a function: "const" inside a while loop keeps its first value here
  const clock = ctx => Number(ctx.source.server.getTickCount())
  const alive = h => h == null ? 'none' : h.getCapability() == null ? 'DEAD' : 'alive'
  const netInfo = nw => ({ id: tail(nw), source: alive(rd(nw, 'source')), targets: rd(nw, 'targets').size(), frontier: rd(nw, 'frontier').size(), queued: rd(nw, 'queued').size(), pause: Number(rd(nw, 'pauseBeforePropagation')), speed: Number(rd(nw, 'transferSpeed')), fluid: String(rd(nw, 'fluid')) })
  const side = c => {
    let pr = rd(c, 'pressure'), fl = opt(rd(c, 'flow')), src = opt(rd(c, 'source')), nw = opt(rd(c, 'network')), q = { p: Math.round(Number(pr.getFirst())) + '/' + Math.round(Number(pr.getSecond())) }
    if (fl != null) q.flow = (rd(fl, 'inbound') ? 'in' : 'out') + (rd(fl, 'complete') ? '' : ' INCOMPLETE') + ' ' + String(rd(fl, 'fluid'))
    if (src != null) { q.src = tail(src); if (q.src.indexOf('FluidHandler') >= 0) q.handler = alive(src.provideHandler()) }
    if (nw != null) q.net = netInfo(nw)
    return q
  }
  const pipe = (level, p) => {
    let b = Prop.getPipe(level, p); if (b == null) return null
    let r = { phase: String(b.phase) }; if (b.interfaces == null) return r
    each(b.interfaces.entrySet().iterator(), e => { r[String(e.getKey().getName())] = side(e.getValue()) }); return r
  }
  const T = (x, y, z) => new BlockPos(20481000 + x, y, 20487100 + z)
  const PORT = T(30, 128, 82), TANK = T(23, 130, 78), DOCK = new BlockPos(-1066, 73, 4894), SMALL = new BlockPos(-1066, 70, 4889), ENGINE = new BlockPos(-1064, 72, 4891)
  const TOW = [new BlockPos(-1096, 70, 4889), new BlockPos(-1088, 70, 4889), new BlockPos(-1096, 70, 4899), new BlockPos(-1088, 70, 4899)]      // Create keeps the content in the lowest north-west block
  const save = f => { try { return f() } catch (x) { return 'x: ' + String(x).substring(0, 90) } }
  const tank = (level, p) => save(() => { let b = level.getBlockEntity(p); return b == null ? null : Number(b.getTankInventory().getFluidAmount()) })
  const con = (level, p) => save(() => { let b = level.getBlockEntity(p); return b == null ? null : { mb: Number(b.tank.amount), docked: b.otherConnectorPosition != null, state: String(rd(b, 'state')), out: !!b.isExtended(), id: tail(b) } })
  const speed = (level, p) => save(() => { let b = level.getBlockEntity(p); return b == null ? null : Number(b.getSpeed()) })
  const state = ctx => {
    let level = ctx.source.level, s = { t: clock(ctx), port: con(level, PORT), dock: con(level, DOCK), truck: tank(level, TANK), small: tank(level, SMALL), towers: TOW.map(p => tank(level, p)), pump1: speed(level, T(29, 129, 81)), pump2: speed(level, T(26, 129, 81)), dpump: speed(level, new BlockPos(-1066, 71, 4892)) }
    s.valve = String(level.getBlockState(T(25, 129, 81))).indexOf('enabled=true') >= 0
    s.engine = save(() => { let e = level.getBlockEntity(ENGINE); return e == null ? null : { burn: Number(e.getCurrentBurnTime()), coal: Number(e.inventory.slot.getStack().getCount()), speed: Number(e.getSpeed()) } })
    s.pipe = save(() => { let b = pipe(level, T(30, 128, 81)); return b == null ? null : b.south })
    return s
  }
  const run = (name, f) => event.register(Commands.literal('fuellab').requires(q => q.hasPermission(4)).then(Commands.literal(name).then(Commands.argument('a', Arguments.GREEDY_STRING.create(event)).executes(ctx => {
    try { f(ctx, String(Arguments.GREEDY_STRING.getResult(ctx, 'a')).trim()) } catch (x) { out('failed ' + name + ': ' + x) } return 1 }))))
  run('net', (ctx, a) => { let p = nums(a); out('net ' + p.join(' ') + ' ' + JSON.stringify(pipe(ctx.source.level, at(p)))) })
  run('truck', (ctx, a) => { let p = nums(a); out('truck ' + p.join(' ') + ' ' + JSON.stringify(pipe(ctx.source.level, T(p[0], p[1], p[2])))) })
  run('state', (ctx, a) => { out('state ' + a + ' ' + JSON.stringify(state(ctx))) })
  run('key', (ctx, a) => { let b = ctx.source.level.getBlockEntity(T(14, 127, 81)), k = parseInt(a); b.pressKey(k); ctx.source.server.scheduleInTicks(4, () => { b.releaseKey(k); out('key ' + k + ' released') }); out('key ' + k + ' pressed') })
  // a player's right click on a place of one side of a block: hand <x y z> <side> [u v]  (u v = where on that side, 0..1; not in the middle: there many Create blocks have a box for their settings)
  const Hit = Java.loadClass('net.minecraft.world.phys.BlockHitResult'), Vec3 = Java.loadClass('net.minecraft.world.phys.Vec3'), Hand = Java.loadClass('net.minecraft.world.InteractionHand'), Dirs = Java.loadClass('net.minecraft.core.Direction')
  run('hand', (ctx, a) => {
    let w = a.split(' '), p = at(w.slice(0, 3).map(q => parseInt(q))), d = Dirs.byName(w[3]), u = w.length > 4 ? parseFloat(w[4]) : 0.12, v = w.length > 5 ? parseFloat(w[5]) : 0.12, level = ctx.source.level
    let P = null; each(ctx.source.server.getPlayerList().getPlayers().iterator(), q => { if (String(q.getScoreboardName()) == 'Tester') P = q })
    let ax = String(d.getAxis().getName()), pos = String(d.getAxisDirection()).toLowerCase().indexOf('pos') >= 0 ? 1 : 0, x = p.getX() + (ax == 'x' ? pos : u), y = p.getY() + (ax == 'y' ? pos : v), z = p.getZ() + (ax == 'z' ? pos : ax == 'x' ? u : v)
    let was = String(level.getBlockState(p)), r = rd(P, 'gameMode').useItemOn(P, level, P.getMainHandItem(), Hand.MAIN_HAND, new Hit(new Vec3(x, y, z), d, p, false))
    out('hand on ' + was + ' ' + w[3] + ': ' + String(r) + ', in the hand now ' + String(P.getMainHandItem()) + ', block now ' + String(level.getBlockState(p)))
  })
  // where <name>: the middle of the vehicle with this name; where ANY: all vehicles and the places of their assemblers
  run('where', (ctx, a) => {
    let l = rd(ctx.source.level.sable$getPlotContainer(), 'subLevels'), s = '', i = 0                 // (the class itself cannot be asked by a script: one of its methods names a class that only a client has)
    let one = v => { if (v == null) return; let p = v.logicalPose().position(), n = String(v.getName()), at_ = p.x().toFixed(2) + ' ' + p.y().toFixed(2) + ' ' + p.z().toFixed(2)
      if (n == a) s += ' ' + at_
      if (a == 'ANY') each(v.getPlot().getLoadedChunks().iterator(), h => each(h.getChunk().getBlockEntities().values().iterator(), b => { if (String(b).indexOf('PhysicsAssembler') >= 0) { let q = b.getBlockPos(); s += ' | assembler ' + q.getX() + ' ' + q.getY() + ' ' + q.getZ() + ' of the vehicle at ' + at_ } })) }
    for (i = 0; i < l.length; i++) one(l[i])
    out('where ' + a + s)
  })
  run('asm', (ctx, a) => { let b = ctx.source.level.getBlockEntity(at(nums(a))); if (b == null) { out('asm nothing there'); return } b.assembleOrDisassemble(); let x = b.getLastAssemblyException(); out('asm lever moved, trouble: ' + (x == null ? 'none' : String(x.getMessage()))) })
  // says who takes away the "door" to the tank of a block (NeoForge calls this when a remembered capability is no longer valid)
  const Loc = Java.loadClass('org.apache.logging.log4j.util.StackLocatorUtil'), Cache = Java.loadClass('net.neoforged.neoforge.capabilities.BlockCapabilityCache'), Cap = Java.loadClass('net.neoforged.neoforge.capabilities.Capabilities$FluidHandler').BLOCK, Dir = Java.loadClass('net.minecraft.core.Direction')
  const who = () => { let names = [], n = 0; try { each(Loc.getCurrentStackTrace().iterator(), c => { let s = String(c).replace('class ', ''); n++; if (n < 90 && s.indexOf('rhino') < 0 && s.indexOf('kubejs') < 0 && s.indexOf('log4j') < 0 && names.indexOf(s) < 0) names.push(s) }) } catch (x) { names.push(String(x)) } return names.join(' < ') }
  run('watch', (ctx, a) => {
    let p = nums(a), level = ctx.source.level, server = ctx.source.server, cell = {}
    cell.c = Cache.create(Cap, level, at(p), Dir.NORTH, () => true, () => { out('invalidated ' + p.join(' ') + ' at tick ' + Number(server.getTickCount()) + ' by ' + who()); server.scheduleInTicks(1, () => { try { cell.c.getCapability() } catch (x) { out('watch: ' + x) } }) })
    out('watching ' + p.join(' ') + ', now ' + (cell.c.getCapability() == null ? 'nothing there' : 'a tank is there')); fuellabWatch.push(cell)
  })
})

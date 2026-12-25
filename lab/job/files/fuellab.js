// fuellab.js : TEST ONLY, never for the real server. Looks into Create's pipes (which network, is its source alive), presses keys of a Linked Typewriter, one line with all levels.
ServerEvents.commandRegistry(event => {
  const Commands = event.commands, Arguments = event.arguments
  const BlockPos = Java.loadClass('net.minecraft.core.BlockPos')
  const Prop = Java.loadClass('com.simibubi.create.content.fluids.FluidPropagator')
  const FU = Java.loadClass('org.apache.commons.lang3.reflect.FieldUtils')
  const rd = (o, n) => FU.readField(o, n, true)
  const opt = o => (o != null && o.isPresent()) ? o.get() : null
  const tail = o => { const s = String(o); const i = s.lastIndexOf('.'); return i < 0 ? s : s.substring(i + 1) }
  const out = s => console.info('FUELLAB ' + s)
  const at = a => new BlockPos(a[0], a[1], a[2])
  const nums = t => String(t).trim().split(/[ ,]+/).map(q => parseInt(q))
  const netInfo = nw => {
    const cap = rd(nw, 'source'); let alive = 'none'
    if (cap != null) { const c = cap.getCapability(); alive = c == null ? 'DEAD' : 'alive' }
    return { id: tail(nw), source: alive, targets: rd(nw, 'targets').size(), frontier: rd(nw, 'frontier').size(), queued: rd(nw, 'queued').size(), pause: Number(rd(nw, 'pauseBeforePropagation')), speed: Number(rd(nw, 'transferSpeed')), fluid: String(rd(nw, 'fluid')) }
  }
  const pipe = (level, p) => {
    const b = Prop.getPipe(level, p); if (b == null) return null
    const r = { phase: String(b.phase) }; const m = b.interfaces; if (m == null) return r
    const it = m.entrySet().iterator()
    while (it.hasNext()) {
      const e = it.next(), c = e.getValue(), pr = rd(c, 'pressure'), fl = opt(rd(c, 'flow')), src = opt(rd(c, 'source')), nw = opt(rd(c, 'network'))
      const q = { p: Number(pr.getFirst()) + '/' + Number(pr.getSecond()) }
      if (fl != null) q.flow = (rd(fl, 'inbound') ? 'in' : 'out') + (rd(fl, 'complete') ? '' : ' INCOMPLETE') + ' ' + String(rd(fl, 'fluid'))
      if (src != null) { q.src = tail(src); if (q.src.indexOf('FluidHandler') >= 0) { const h = src.provideHandler(); q.handler = h == null ? 'none' : (h.getCapability() == null ? 'DEAD' : 'alive') } }
      if (nw != null) q.net = netInfo(nw)
      r[String(e.getKey().getName())] = q
    }
    return r
  }
  const T = (x, y, z) => new BlockPos(20481000 + x, y, 20487100 + z)
  const PORT = T(30, 128, 82), TANK = T(23, 130, 78), DOCK = new BlockPos(-1066, 73, 4894), SMALL = new BlockPos(-1066, 70, 4889), ENGINE = new BlockPos(-1064, 72, 4891)
  const TOW = [new BlockPos(-1096, 70, 4889), new BlockPos(-1086, 70, 4889), new BlockPos(-1096, 70, 4899), new BlockPos(-1086, 70, 4899)]
  const tank = (level, p) => { const b = level.getBlockEntity(p); try { return b == null ? null : Number(b.getTankInventory().getFluidAmount()) } catch (x) { return 'not a tank' } }
  const con = (level, p) => { const b = level.getBlockEntity(p); if (b == null) return null; try { return { mb: Number(b.tank.amount), docked: b.otherConnectorPosition != null, state: String(rd(b, 'state')), out: b.isExtended(), on: b.powered, id: tail(b) } } catch (x) { return 'no connector' } }
  const speed = (level, p) => { const b = level.getBlockEntity(p); try { return b == null ? null : Number(b.getSpeed()) } catch (x) { return 'no speed' } }
  const state = level => {
    const s = { t: Number(level.getGameTime()), port: con(level, PORT), dock: con(level, DOCK), truck: tank(level, TANK), small: tank(level, SMALL), towers: TOW.map(p => tank(level, p)), pump1: speed(level, T(29, 129, 81)), pump2: speed(level, T(26, 129, 81)) }
    const v = level.getBlockState(T(25, 129, 81)); s.valve = String(v).indexOf('enabled=true') >= 0
    const e = level.getBlockEntity(ENGINE); try { s.engine = e == null ? null : { burn: Number(e.getCurrentBurnTime()), coal: Number(e.inventory.slot.getStack().getCount()), speed: Number(e.getSpeed()) } } catch (x) { s.engine = String(x) }
    const b = Prop.getPipe(level, T(30, 128, 81))
    if (b != null && b.interfaces != null) { const it = b.interfaces.entrySet().iterator(); while (it.hasNext()) { const q = it.next(); if (String(q.getKey().getName()) == 'south') { const c = q.getValue(); const n = opt(rd(c, 'network')); s.net = n == null ? null : netInfo(n); const h = opt(rd(c, 'source')); s.flow = rd(c, 'flow').isPresent(); const g = h == null ? null : h.provideHandler(); s.handler = h == null ? 'no source' : g == null ? 'none' : g.getCapability() == null ? 'DEAD' : 'alive' } } }
    return s
  }
  const run = (name, f) => event.register(Commands.literal('fuellab').requires(q => q.hasPermission(4)).then(Commands.literal(name).then(Commands.argument('a', Arguments.GREEDY_STRING.create(event)).executes(ctx => {
    try { f(ctx, String(Arguments.GREEDY_STRING.getResult(ctx, 'a')).trim()) } catch (x) { out('failed ' + name + ': ' + x) } return 1 }))))
  run('net', (ctx, a) => { const p = nums(a), o = pipe(ctx.source.level, at(p)); out('net ' + p.join(' ') + ' ' + JSON.stringify(o)) })
  run('truck', (ctx, a) => { const p = nums(a), o = pipe(ctx.source.level, T(p[0], p[1], p[2])); out('truck ' + p.join(' ') + ' ' + JSON.stringify(o)) })
  run('state', (ctx, a) => { out('state ' + a + ' ' + JSON.stringify(state(ctx.source.level))) })
  run('key', (ctx, a) => { const w = a.split(' '), b = ctx.source.level.getBlockEntity(T(14, 127, 81)), k = parseInt(w[0]); b.pressKey(k); ctx.source.server.scheduleInTicks(4, () => { b.releaseKey(k); out('key ' + k + ' released') }); out('key ' + k + ' pressed') })
  // says who takes away the "door" to the tank of a block (NeoForge calls this when a remembered capability is no longer valid)
  const Loc = Java.loadClass('org.apache.logging.log4j.util.StackLocatorUtil')
  run('watch', (ctx, a) => {
    const p = nums(a), level = ctx.source.level, q = at(p); if (!global.fuelwatch) global.fuelwatch = []
    const L = () => { const names = []; try { const d = Loc.getCurrentStackTrace().iterator(); let n = 0; while (d.hasNext() && n < 60) { const s = String(d.next()).replace('class ', ''); n++; if (s.indexOf('rhino') < 0 && s.indexOf('kubejs') < 0 && s.indexOf('log4j') < 0 && names.indexOf(s) < 0) names.push(s) } } catch (x) { names.push(String(x)) } out('invalidated ' + p.join(' ') + ' at tick ' + Number(level.getGameTime()) + ' by ' + names.join(' < ')); return true }
    const Cache = Java.loadClass('net.neoforged.neoforge.capabilities.BlockCapabilityCache'), Cap = Java.loadClass('net.neoforged.neoforge.capabilities.Capabilities$FluidHandler').BLOCK, Dir = Java.loadClass('net.minecraft.core.Direction')
    const cell = {}; cell.c = Cache.create(Cap, level, q, Dir.NORTH, () => true, () => { L(); ctx.source.server.scheduleInTicks(1, () => { try { cell.c.getCapability() } catch (x) { out('watch: ' + x) } }) })
    cell.c.getCapability(); global.fuelwatch.push(cell); out('watching ' + p.join(' '))
  })
})

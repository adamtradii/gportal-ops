// lag study, test servers only: `lagveh` lists every loaded vehicle (place, blocks that matter), `lagasm <x> <y> <z>` presses the Physics Assembler at this place (in the vehicle's own coordinates or in the world)
ServerEvents.commandRegistry(event => {
  const { commands: Commands, arguments: Arguments } = event
  const Cont = Java.loadClass('dev.ryanhcode.sable.api.sublevel.SubLevelContainer')
  const list = level => { const r = []; const c = Cont.getContainer(level); const a = c.getAllSubLevels(); for (let i = 0; i < a.size(); i++) r.push(a.get(i)); return r }
  const parts = sl => { const o = []; const it = sl.getPlot().getLoadedChunks().iterator(); while (it.hasNext()) { const m = it.next().getChunk().getBlockEntities().values().iterator(); while (m.hasNext()) o.push(m.next()) } return o }
  const count = q => { let n = 0; const i = q.iterator(); while (i.hasNext()) { i.next(); n++ } return n }
  const id = be => String(be.getBlockState().getBlock().getDescriptionId()).replace('block.', '')
  event.register(Commands.literal('lagveh').requires(q => q.hasPermission(4)).executes(ctx => {
    const level = ctx.source.level; let n = 0
    list(level).forEach(sl => {
      const p = sl.logicalPose().position(); const c = {}; let asm = ''
      parts(sl).forEach(be => { const k = id(be); c[k] = (c[k] || 0) + 1; if (k.indexOf('physics_assembler') >= 0) { const q = be.getBlockPos(); asm += ' ' + q.getX() + ',' + q.getY() + ',' + q.getZ() } })
      let parts_ = 0; for (const k in c) parts_ += c[k]
      console.info('LAGV ' + (n++) + ' at ' + p.x().toFixed(1) + ' ' + p.y().toFixed(1) + ' ' + p.z().toFixed(1) + ' parts ' + parts_ + ' wheels ' + (c['offroad.wheel_mount'] || 0) + ' assembler' + asm + ' actors ' + count(sl.getPlot().getBlockEntityActors()) + ' lift ' + count(sl.getPlot().getLiftProviders()))
    })
    console.info('LAGV end ' + n); return 1
  }))
  event.register(Commands.literal('lagasm').requires(q => q.hasPermission(4)).then(Commands.argument('pos', Arguments.BLOCK_POS.create(event)).executes(ctx => {
    const pos = Arguments.BLOCK_POS.getResult(ctx, 'pos'); const be = ctx.source.level.getBlockEntity(pos)
    if (be == null) { console.info('LAGA nothing at ' + pos); return 0 }
    const t = Date.now(); be.assembleOrDisassemble(); console.info('LAGA pressed ' + id(be) + ' at ' + pos + ' in ' + (Date.now() - t) + ' ms, message: ' + be.getLastAssemblyException()); return 1
  })))
  // `lagsch <file> <pos>`: loads a schematic for printing as the Schematicannon and the creative print do (only into Create's virtual copy, nothing is placed); `lagprint` also places it, as the creative print does
  const Printer = Java.loadClass('com.simibubi.create.content.schematics.SchematicPrinter')
  const load = (ctx) => { const p = new Printer(); const st = ctx.source.playerOrException.mainHandItem; const t = Date.now(); p.loadSchematic(st, ctx.source.level, true); console.info('LAGS loaded ' + p.isLoaded() + ' error ' + p.isErrored() + ' in ' + (Date.now() - t) + ' ms'); return p }
  event.register(Commands.literal('lagsch').requires(q => q.hasPermission(4)).executes(ctx => { load(ctx); return 1 }))
  // `lagtpl <from> <to>`: takes the blocks of an area with all their contents, as "Schematic and Quill" does, and puts them into Create's virtual copy at the same place, as loading for printing does; nothing in the world changes
  const Tpl = Java.loadClass('net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate')
  const Set_ = Java.loadClass('net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings')
  const SL = Java.loadClass('net.createmod.catnip.levelWrappers.SchematicLevel')
  const Pos = Java.loadClass('net.minecraft.core.BlockPos'); const Blocks_ = Java.loadClass('net.minecraft.world.level.block.Blocks')
  event.register(Commands.literal('lagtpl').requires(q => q.hasPermission(4)).then(Commands.argument('from', Arguments.BLOCK_POS.create(event)).then(Commands.argument('to', Arguments.BLOCK_POS.create(event)).executes(ctx => {
    const a = Arguments.BLOCK_POS.getResult(ctx, 'from'); const b = Arguments.BLOCK_POS.getResult(ctx, 'to'); const level = ctx.source.level
    const size = new Pos(b.getX() - a.getX() + 1, b.getY() - a.getY() + 1, b.getZ() - a.getZ() + 1); const tpl = new Tpl(); tpl.fillFromWorld(level, a, size, true, Blocks_.AIR)
    const sl = new SL(a, level); const t = Date.now(); console.info('LAGP start'); const ok = tpl.placeInWorld(sl, a, a, new Set_(), sl.getRandom(), 2); console.info('LAGP loaded ' + ok + ' in ' + (Date.now() - t) + ' ms'); return 1
  }))))
  // `lagsave <from> <to> <name>`: what "Schematic and Quill" does: the area with all contents as schematic file of the test player
  const NbtIo = Java.loadClass('net.minecraft.nbt.NbtIo'); const Tag_ = Java.loadClass('net.minecraft.nbt.CompoundTag')
  event.register(Commands.literal('lagsave').requires(q => q.hasPermission(4)).then(Commands.argument('from', Arguments.BLOCK_POS.create(event)).then(Commands.argument('to', Arguments.BLOCK_POS.create(event)).executes(ctx => {
    const a = Arguments.BLOCK_POS.getResult(ctx, 'from'); const b = Arguments.BLOCK_POS.getResult(ctx, 'to'); const level = ctx.source.level
    const size = new Pos(b.getX() - a.getX() + 1, b.getY() - a.getY() + 1, b.getZ() - a.getZ() + 1); const tpl = new Tpl(); tpl.fillFromWorld(level, a, size, true, Blocks_.AIR)
    const f = ctx.source.server.getServerDirectory().resolve('schematics/uploaded/Tester/saved.nbt'); NbtIo.writeCompressed(tpl.save(new Tag_()), f); console.info('LAGQ saved ' + size + ' to ' + f.getFileName()); return 1
  }))))
})

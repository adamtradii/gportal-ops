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
})

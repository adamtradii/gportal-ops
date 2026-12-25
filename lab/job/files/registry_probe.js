// registry_probe.js : TEST ONLY, never for the real server. Writes every block of some mods into the log: properties with their values, default state, light, block entity, collision of the default state
ServerEvents.loaded(event => {
  let want = ['create', 'createdieselgenerators', 'tfmg', 'createcasing', 'create_connected', 'createdeco', 'mekanism', 'createaddition', 'design_decor', 'dndecor', 'supplementaries', 'structurize', 'minecolonies']
  let BIR = Java.loadClass('net.minecraft.core.registries.BuiltInRegistries')
  let BlockPos = Java.loadClass('net.minecraft.core.BlockPos')
  let level = event.server.overworld(), at = new BlockPos(0, 300, 0), n = 0, spaces = {}
  BIR.BLOCK.forEach(b => {
    let id = String(BIR.BLOCK.getKey(b)), ns = id.split(':')[0]
    spaces[ns] = (spaces[ns] || 0) + 1
    if (want.indexOf(ns) < 0) return
    try {
      let st = b.defaultBlockState(), props = {}, def = {}
      st.getProperties().forEach(p => {
        let vals = []
        p.getPossibleValues().forEach(v => { vals.push(String(p.getName(v))) })
        props[String(p.getName())] = vals
        def[String(p.getName())] = String(p.getName(st.getValue(p)))
      })
      let be = ''
      if (st.hasBlockEntity()) BIR.BLOCK_ENTITY_TYPE.forEach(t => { if (!be && t.isValid(st)) be = String(BIR.BLOCK_ENTITY_TYPE.getKey(t)) })
      let full = false, sh = []
      try {
        let s = st.getCollisionShape(level, at); full = st.isCollisionShapeFullBlock(level, at)
        s.toAabbs().forEach(q => { sh.push([q.minX, q.minY, q.minZ, q.maxX, q.maxY, q.maxZ].map(v => Math.round(v * 1000) / 1000)) })
      } catch (e2) { sh = 'error ' + e2 }
      console.info('REG ' + JSON.stringify({ id: id, p: props, d: def, light: st.getLightEmission(), be: be, full: full, shape: sh, hard: b.defaultDestroyTime() }))
      n++
    } catch (err) { console.info('REGBAD ' + id + ' ' + err) }
  })
  console.info('REGSPACES ' + JSON.stringify(spaces))
  console.info('REGDONE ' + n)
})

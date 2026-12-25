// ownertest.js : TEST ONLY, never for the real server. Does by command what the owner can do by hand in the colony's own screens, and prints the state, to see what /colony start makes of it
ServerEvents.commandRegistry(event => {
  let Commands = event.commands, Arguments = event.arguments
  let cls = n => Java.loadClass(n), list = q => { let r = []; q.forEach(x => { r.push(x) }); return r }
  let col = level => cls('com.minecolonies.api.IMinecoloniesAPI').getInstance().getColonyManager().getColonies(level).get(0)
  let huts = c => list(c.getServerBuildingManager().getBuildings().values())
  let kind = b => String(b.getBuildingType().getRegistryName().getPath())
  let jobs = b => { let r = []; b.getModules().forEach(m => { if (m.getJobEntry && m.getHiringMode && m.assignCitizen) r.push(m) }); return r }
  let spot = p => p.getX() + ' ' + p.getY() + ' ' + p.getZ()
  let M = () => cls('com.minecolonies.api.colony.buildings.HiringMode')
  let out = t => console.info('OWNERTEST ' + t)
  let idle = c => list(c.getCitizenManager().getCitizens()).filter(q => !q.isChild() && q.getWorkBuilding() == null)
  let steps = {
    change: (level, player, c) => {
      c.setName('Fort Berta')
      let couriers = huts(c).filter(b => kind(b) == 'deliveryman'), k2 = couriers[1], m = jobs(k2)[0], who = list(m.getAssignedCitizen())[0]
      if (who) m.removeCitizen(who); m.setHiringMode(M().MANUAL); out('fired from the courier hut ' + spot(k2.getPosition()) + ': ' + (who ? who.getName() : 'nobody') + ', set to manual')
      let mess = huts(c).filter(b => kind(b) == 'cook')[0], f = jobs(mess)[0], old = list(f.getAssignedCitizen())[0], neu = idle(c).filter(q => q != who).pop()
      if (old) f.removeCitizen(old); f.setHiringMode(M().MANUAL); out('mess hall by hand: ' + (old ? old.getName() : 'nobody') + ' out, ' + neu.getName() + ' in: ' + f.assignCitizen(neu))
      let K = cls('com.minecolonies.core.colony.buildings.workerbuildings.BuildingTownHall').AUTO_HIRING_MODE, B = cls('com.minecolonies.core.colony.buildings.modules.settings.BoolSetting'); c.getSettings().updateSetting(K, new B(false, true), player); out('automatic hiring of the whole colony is now ' + c.getSettings().getSetting(K).getValue())
    },
    own: (level, player, c) => {
      huts(c).filter(b => b.getPosition().getY() > 115).forEach(b => {
        let m = jobs(b)[0], neu = idle(c).pop(); out('own hut ' + kind(b) + ' at ' + spot(b.getPosition()) + ', level ' + b.getBuildingLevel() + ', worker by hand ' + (neu ? neu.getName() : 'nobody left') + ': ' + (m && neu ? m.assignCitizen(neu) : '-'))
        if (kind(b) == 'builder') { let shop = huts(c).filter(q => kind(q) == 'builder' && q.getPosition().getY() < 115)[0]; b.requestUpgrade(player, shop.getPosition()); out('upgrade ordered from the engineer shop at ' + spot(shop.getPosition())) }
      })
    },
    state: (level, player, c) => {
      out('STATE name "' + c.getName() + '", people ' + c.getCitizenManager().getCurrentCitizenCount() + ', without work ' + idle(c).length + ', raided now ' + c.getRaiderManager().isRaided() + ', raids allowed ' + c.getRaiderManager().canHaveRaiderEvents())
      huts(c).forEach(b => jobs(b).forEach(m => { let y = b.getPosition().getY(); if (y > 115 || ['deliveryman', 'cook', 'builder', 'hospital', 'guardtower', 'farmer'].indexOf(kind(b)) >= 0) out('  ' + kind(b) + ' ' + spot(b.getPosition()) + ' ' + m.getHiringMode() + ': ' + list(m.getAssignedCitizen()).map(q => String(q.getName())).join(', ')) }))
      list(c.getWorkManager().getWorkOrders().values()).forEach(o => out('  order ' + o.getID() + ' ' + o.getWorkOrderType() + ' at ' + spot(o.getLocation()) + ' to level ' + o.getTargetLevel() + ', builder at ' + (o.getClaimedBy() ? spot(o.getClaimedBy()) : 'none')))
    }
  }
  event.register(Commands.literal('ownertest').requires(s => s.hasPermission(2)).then(Commands.argument('what', Arguments.STRING.create(event)).executes(ctx => {
    let what = String(Arguments.STRING.getResult(ctx, 'what')), player = ctx.source.player, level = ctx.source.level
    try { steps[what](level, player, col(level)); return 1 } catch (e) { console.error('OWNERTEST ' + what + ' failed: ' + e + ' at line ' + e.lineNumber); return 0 }
  })))
})

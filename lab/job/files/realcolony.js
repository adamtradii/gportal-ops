// realcolony.js : TEST ONLY, never for the real server. Makes the rehearsal colony (20 grown-ups) like the real one of 25 Dec 01:50 UTC: 21 people, two of them children, one of the two guards a ranger, nine visitors
// in the tavern, food from 0 (three people) with 27 in the middle. "state" prints facts only, no names
ServerEvents.commandRegistry(event => {
  let Commands = event.commands, Arguments = event.arguments
  let cls = n => Java.loadClass(n), list = q => { let r = []; q.forEach(x => { r.push(x) }); return r }
  let col = level => cls('com.minecolonies.api.IMinecoloniesAPI').getInstance().getColonyManager().getColonies(level).get(0)
  let huts = c => list(c.getServerBuildingManager().getBuildings().values()), kind = b => String(b.getBuildingType().getRegistryName().getPath()), spot = p => p.getX() + ' ' + p.getY() + ' ' + p.getZ()
  let jobs = b => { let r = []; b.getModules().forEach(m => { if (m.getJobEntry && m.getHiringMode && m.assignCitizen) r.push(m) }); return r }
  let word = m => String(m.getJobEntry().getKey().getPath()), out = t => console.info('REALCOLONY ' + t), all = c => list(c.getCitizenManager().getCitizens())
  let inn = c => { let r = null; huts(c).forEach(b => b.getModules().forEach(m => { if (m.getExternalCitizens) r = m })); return r }
  let val = f => { try { return f() } catch (x) { return '?' } }
  let body = q => { let e = q.getEntity(); return e.isPresent() ? e.get() : null }
  let steps = {
    change: (level, player, c) => {
      let tower = huts(c).filter(b => kind(b) == 'guardtower')[1], k = jobs(tower).filter(m => word(m) == 'knight')[0], r = jobs(tower).filter(m => word(m) == 'ranger')[0], who = list(k.getAssignedCitizen())[0]
      k.removeCitizen(who); out('the guard of the tower ' + spot(tower.getPosition()) + ' is a ranger now: ' + r.assignCitizen(who))
      let free = all(c).filter(q => !q.isChild() && q.getWorkBuilding() == null), kid = free.pop(); kid.setIsChild(true); let e = body(kid); if (e) e.setIsChild(true); out('number ' + kid.getId() + ' is a child now, body there: ' + (e != null))
      let n = c.getCitizenManager().getCurrentCitizenCount(); c.getCitizenManager().calculateMaxCitizens(); c.getReproductionManager().trySpawnChild(); out('people before the birth ' + n + ', after it ' + c.getCitizenManager().getCurrentCitizenCount())
      let t = inn(c), was = t.getExternalCitizens().size(); for (let i = 0; i < 30 && t.getExternalCitizens().size() < 9; i++) t.spawnVisitor(); out('visitors before ' + was + ', now ' + t.getExternalCitizens().size())
      let P = all(c), work = P.filter(q => q.getWorkBuilding() != null), rest = P.filter(q => q.getWorkBuilding() == null), S = work.concat(rest); S.forEach((q, i) => { q.setSaturation(i < 3 ? 0 : i * 2.7) }); out('food set')
    },
    state: (level, player, c) => {
      let P = all(c), kids = P.filter(q => q.isChild()), F = P.map(q => Number(q.getSaturation())).sort((a, b) => a - b), t = inn(c), J = {}
      P.forEach(q => { let j = q.getJob() ? String(q.getJob().getJobRegistryEntry().getKey().getPath()) : 'no job'; J[j] = (J[j] || 0) + 1 })
      out('STATE people ' + P.length + ', children ' + kids.length + ', without a bed ' + P.filter(q => q.getHomeBuilding() == null).length + ', without a body ' + P.filter(q => body(q) == null).length + ', visitors ' + t.getExternalCitizens().size() + ', food lowest ' + F[0].toFixed(0) + ' middle ' + F[P.length >> 1].toFixed(0) + ', day ' + c.getDay())
      out('  jobs ' + Object.keys(J).sort().map(j => j + ' ' + J[j]).join(', '))
      kids.forEach(q => { let e = body(q), h = q.getHomeBuilding(), w = q.getWorkBuilding(); out('  child ' + q.getId() + ': body ' + (e ? 'alive ' + val(() => e.isAlive()) + ', small ' + val(() => e.isBaby()) + ', health ' + val(() => e.getHealth()) : 'none') + ', bed in ' + (h ? kind(h) + ' ' + spot(h.getPosition()) : 'NONE') + ', belongs to ' + (w ? kind(w) + ' as ' + String(q.getJob().getJobRegistryEntry().getKey().getPath()) : 'no work') + ', food ' + Number(q.getSaturation()).toFixed(0)) })
      let empty = huts(c).filter(b => { let m = jobs(b); return m.length && m.every(q => !q.getAssignedCitizen().size()) }); out('  nobody works in: ' + (empty.map(b => kind(b) + ' ' + spot(b.getPosition())).join('; ') || 'every place has somebody'))
    }
  }
  event.register(Commands.literal('realcolony').requires(s => s.hasPermission(2)).then(Commands.argument('what', Arguments.STRING.create(event)).executes(ctx => {
    let what = String(Arguments.STRING.getResult(ctx, 'what')), player = ctx.source.player, level = ctx.source.level
    try { steps[what](level, player, col(level)); return 1 } catch (e) { console.error('REALCOLONY ' + what + ' failed: ' + e + ' at line ' + e.lineNumber); return 0 }
  })))
})

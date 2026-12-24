#!/usr/bin/env python3
"""Adapter for the independent replay (wf/side_effects/r2/py/replay2.py, not changed): writes a copy of the pack in the shape that script reads
(functions a0 .. road chained by schedule lines, tags without the ab_ prefix).  Only names change; the fill lines are passed through as they are.
The order of the steps is read from the pack's own driver function.   python3 mk_replay_zip.py <pack zip> <out zip> [--gap6]
--gap6: the steps of this pack are 6 ticks apart, so water that is woken by a step (+5 ticks) flows BEFORE the next step; the replay lets it see the world
after the next step (made for 3 ticks).  With --gap6 a dummy step that only changes one far away cell stands between any two steps, so the replay looks at the
world the water really sees."""
import sys,re,zipfile,collections
src,dst=sys.argv[1],sys.argv[2]; GAP6='--gap6' in sys.argv; z=zipfile.ZipFile(src); o=zipfile.ZipFile(dst,'w',zipfile.ZIP_DEFLATED)
rd=lambda n: z.read('data/terra/function/%s.mcfunction'%n).decode().split('\n')
order=[]
for l in rd('ab_tick'):
    m=re.fullmatch(r'execute if score step abt matches (\d+) run return run function terra:ab_(\w+)',l)
    if m: order.append((int(m.group(1)),m.group(2)))
order=[n for _,n in sorted(order)]; ter=[n for n in order if re.fullmatch(r'[abc]\d+|road',n)]
i=[order.index(n) for n in ter]; assert i==list(range(i[0],i[0]+len(ter))),'terrain steps are not consecutive'
assert ter[0]=='a0' and ter[-1]=='road'
other=collections.Counter(); nf=0
for k,n in enumerate(ter):
    out=[]
    for l in rd('ab_'+n):
        if l.startswith('fill '): out.append(l.replace('#terra:ab_rest','#terra:ab_old').replace('#terra:ab_','#terra:')); nf+=1       # `rest` is `old` without air (air -> air changes nothing)
        elif l: other[re.sub(r'-?\d+','N',l)[:70]]+=1
    if k+1<len(ter): out.append('schedule function terra:%s 3t replace'%('d%d'%k if GAP6 else ter[k+1]))
    o.writestr('data/terra/function/%s.mcfunction'%n,'\n'.join(out)+'\n')
    if GAP6 and k+1<len(ter): o.writestr('data/terra/function/d%d.mcfunction'%k,'fill -1260 105 4540 -1260 105 4540 minecraft:%s replace #terra:old\nschedule function terra:%s 3t replace\n'%('stone' if k%2==0 else 'air',ter[k+1]))
for t in sorted(f[len('data/terra/tags/block/ab_'):-5] for f in z.namelist() if f.startswith('data/terra/tags/block/ab_')): o.writestr('data/terra/tags/block/%s.json'%t,z.read('data/terra/tags/block/ab_%s.json'%t))
o.close(); print('terrain steps',len(ter),'fills passed through',nf,'| other lines left out:',dict(other)); print('all steps in order:',' '.join(order[:3]),'..',len(order))

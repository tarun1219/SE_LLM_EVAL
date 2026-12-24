"""Fixed-instrument resampling and constrained pilot analysis."""
import random,json
from .reanalyse import (ROOT,load_human,mean,QUESTIONS,Counter,entropy,distances,
                       save,MULTI,matched,csv,QUESTIONNAIRE)
H=load_human()
def simulate(n=5000):
    rng=random.Random(2026)
    rows=[]
    for q,c in H.items():
        pool=list(c.elements())
        h,t=[],[]
        for _ in range(n):
            sample=rng.sample(pool,20)
            a,b=Counter(sample[:10]),Counter(sample[10:])
            h.append(entropy(a))
            t.append(distances(a,b)[0])
        def stats(v):
            v.sort()
            return [mean(v),v[int(.025*n)],v[int(.975*n)-1]]
        x,y,z=stats(h)
        u,v,w=stats(t)
        rows.append(dict(q=q,n=len(pool),matched=matched(c),mean_H=x,H_low=y,H_high=z,
                         split_TV=u,TV_low=v,TV_high=w))
    save('reference_ranges.csv',rows)
    plot=[r'\begin{tikzpicture}[x=10cm,y=.42cm,font=\scriptsize]']
    for j in range(6):
        plot.append(fr'\draw[black!15] ({j/5},0) -- ({j/5},12.5); \node at ({j/5},-.55) {{{j/5:.1f}}};')
    for r in rows:
        y=13-r['q']
        plot.append(fr"\node[anchor=east] at (0,{y}) {{Q{r['q']}}};")
        plot.append(fr"\draw[teal!55,line width=2pt] ({r['TV_low']},{y}) -- ({r['TV_high']},{y});")
        plot.append(fr"\fill[black] ({r['split_TV']:.6f},{y}) circle (2pt);")
    (ROOT/'paper/ranges.tex').write_text('\n'.join(plot+[r'\end{tikzpicture}']))
    print('split TV',mean(r['split_TV'] for r in rows),'max entropy error',max(abs(r['matched']-r['mean_H']) for r in rows))
    with (ROOT/'results/survey_items.csv').open() as f:
        data=list(csv.DictReader(f))
    labels=list(dict.fromkeys(r['model'] for r in data))[1:6]
    tex=[r'\begin{tikzpicture}[x=.47cm,y=.56cm,font=\scriptsize]']
    for q in QUESTIONS:
        tex.append(fr'\node at ({q},1) {{{q}}};')
    effects=[]
    for i,label in enumerate(labels):
        group=[r for r in data if r['model']==label]
        tex.append(fr'\node[anchor=east] at (.5,{-i}) {{{label}}};')
        for r in group:
            q=int(r['q'])
            x=float(r['tv'])
            color='white' if x>.61 else 'black'
            tex.append(fr'\node[fill=teal!{round(100*x)}!white,text={color},minimum width=.46cm,minimum height=.54cm,inner sep=0pt] at ({q},{-i}) {{{round(100*x)}}};')
        effects.append(dict(model=label,retained=mean(float(r['entropy']) for r in group)/mean(matched(c) for c in H.values()),invalid_rate=sum(int(r['invalid']) for r in group)/90,full_items=sum(int(r['invalid'])==0 for r in group),excess_vs_split=mean(float(r['tv'])-ref['split_TV'] for r,ref in zip(group,rows))))
    save('effects.csv',effects)
    (ROOT/'paper/heat.tex').write_text('\n'.join(tex+[r'\end{tikzpicture}']))
def pilot():
    groups={}
    seen=set()
    for line in (ROOT/'results/persona.jsonl').read_text().splitlines():
        d=json.loads(line)
        q,p=d['q'],d['persona']
        key=q,p,d['request']['options']['seed']
        assert key not in seen
        seen.add(key)
        a=int(d['output']['response'])
        assert 1<=a<=len(QUESTIONNAIRE[q-1]['answers'])
        groups.setdefault((q,p),Counter())[(a,)]+=1
    assert len(seen)==180
    rows=[]
    for p in ['child','professional software engineer']:
        for q in sorted(set(QUESTIONS)-MULTI):
            c=groups[q,p]
            assert sum(c.values())==10
            rows.append(dict(persona=p,q=q,counts=' '.join(str(c[(a,)]) for a in range(1,len(QUESTIONNAIRE[q-1]['answers'])+1)),H=entropy(c),TV=distances(c,H[q])[0],human_H=matched(H[q])))
        print(p,[mean(r[k] for r in rows if r['persona']==p) for k in ['H','TV','human_H']])
    save('pilot_summary.csv',rows)
    cells=[]
    for a,b in zip(rows[:9],rows[9:]):
        assert a['q']==b['q']
        cells.append([a['human_H'],a['H'],b['H'],a['TV'],b['TV']])
    labels=[str(r['q']) for r in rows[:9]]+['Mean']
    cells.append([mean(col) for col in zip(*cells)])
    lines=[label+' & '+' & '.join(f'{x:.3f}' for x in row)+r' \\' for label,row in zip(labels,cells)]
    (ROOT/'paper/pilot_rows.tex').write_text('\n'.join(lines)+'\n')
if __name__=='__main__':
    simulate()
    pilot()

"""Local single-choice pilot. Only questionnaire text goes to localhost."""
from .reanalyse import QUESTIONNAIRE, MULTI, ROOT
import json, urllib.request, random, sys
def call(route,data=None):
    body=None if data is None else json.dumps(data).encode()
    with urllib.request.urlopen('http://127.0.0.1:11434/api/'+route,body,timeout=120) as f:
        return json.load(f)
def main():
    model='mistral:7b-instruct-q4_K_M'
    tasks=[(q,p,seed) for q in range(1,13) if q not in MULTI for p in ['child','professional software engineer'] for seed in range(101,111)]
    random.Random(42).shuffle(tasks)
    dest=ROOT/'results/persona.jsonl'
    if '--run' not in sys.argv:
        print(len(tasks),'local requests planned. Specify --run to generate a new file.')
        return
    info=next(x for x in call('tags')['models'] if x['name']==model)
    version=call('version')['version']
    with dest.open('x') as f:
        for q,p,seed in tasks:
            item=QUESTIONNAIRE[q-1]
            opts=list(item['answers'].values())
            prompt=f"Answer as a {p}. Select exactly one option. Return only its number.\n"+item['question']+'\n'+'\n'.join(f'{i}. {v}' for i,v in enumerate(opts,1))
            req=dict(model=model,prompt=prompt,stream=False,format={'type':'integer','enum':list(range(1,len(opts)+1))},options=dict(seed=seed,temperature=0.7,num_predict=8))
            out=call('generate',req)
            print(json.dumps(dict(q=q,persona=p,request=req,digest=info['digest'],version=version,output=out)),file=f,flush=True)
if __name__=='__main__': main()

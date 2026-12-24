import unittest,json,csv
from .reanalyse import ROOT, MULTI, QUESTIONS, QUESTIONNAIRE, load_human
class ExtensionTests(unittest.TestCase):
    def test_reference(self):
        h=load_human()
        self.assertEqual([sum(h[q].values()) for q in QUESTIONS],[45 if q==6 else 46 for q in QUESTIONS])
        with (ROOT/'results/reference_ranges.csv').open() as f:
            rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),12)
        for r in rows:
            self.assertLess(abs(float(r['matched'])-float(r['mean_H'])),.04)
            self.assertTrue(0<=float(r['TV_low'])<=float(r['split_TV'])<=float(r['TV_high'])<=1)
    def test_pairing(self):
        pairs={}
        digests=set()
        for line in (ROOT/'results/persona.jsonl').read_text().splitlines():
            d=json.loads(line)
            req=d['request']
            q=d['q']
            digests.add(d['digest'])
            key=q,req['options']['seed']
            self.assertTrue(d['output']['done'])
            self.assertIn(d['output']['response'].strip(),[str(i) for i in range(1,len(QUESTIONNAIRE[q-1]['answers'])+1)])
            self.assertIn(QUESTIONNAIRE[q-1]['question'],req['prompt'])
            self.assertTrue(req['prompt'].startswith('Answer as a '+d['persona']+'.'))
            req['prompt']=req['prompt'].replace(d['persona'],'ROLE',1)
            group=pairs.setdefault(key,{})
            self.assertNotIn(d['persona'],group)
            group[d['persona']]=req
        self.assertEqual(len(digests),1)
        self.assertEqual(set(pairs),{(q,i) for q in QUESTIONS if q not in MULTI for i in range(101,111)})
        for roles in pairs.values():
            self.assertEqual(roles['child'],roles['professional software engineer'])
    def test_effects(self):
        with (ROOT/'results/effects.csv').open() as f:
            rows=list(csv.DictReader(f))
        self.assertEqual([int(r['full_items']) for r in rows],[7,10,6,11,5])
        self.assertEqual([round(float(r['invalid_rate'])*90) for r in rows],[21,6,28,7,70])

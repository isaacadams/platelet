import json,statistics as s
def load(name):return [json.loads(l) for l in open(name+'.jsonl')]
vs=load('vision')
for r in vs:
 if r['trial']!=-1:continue
 t=[sum(a['ms'][1:])/len(a['ms'][1:]) for a in vs if a['trial']>=0 and a['tool']==r['tool'] and a['case']==r['case']]
 print(r['case'],r['tool'],round(100*(1-r['pixels']/r['full_pixels']),2),r['errors'],r['PNG'],r['text'],round(s.median(t),2))

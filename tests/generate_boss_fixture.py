"""Synthetic only; never use as the deployed question bank."""
from pathlib import Path
import json, copy
root=Path(__file__).parent
base=json.loads((root/'SYNTHETIC_ONLY_weekend_challenge.json').read_text())
for week in ('2026-12-21','2026-12-28'):
    day=next(d for d in base['days'] if d['id']==week)
    rows=[
        {'type':'grammar','prompt':'The pretend lantern ___ brightly at night.','options':['shines','shine','shining','to shine'],'answer':'shines'},
        {'type':'vocab','prompt':'Which word means a small river?','options':['stream','stone','cloud','shelf'],'answer':'stream'},
        {'type':'reading','prompt':'What does the fictional gardener carry?','passage':'Mira walks past the gate with a wooden basket. She will pick apples.','options':['a basket','a kite','a cup','a pen'],'answer':'a basket'},
        {'type':'listening','prompt':'Which object is on the imaginary desk?','text':'There is a yellow pencil on the desk.','options':['a pencil','a bowl','a coat','a leaf'],'answer':'a pencil'},
        {'type':'order','prompt':'組成合成測試句子。','text':'A small bird visits our garden.'},
        {'type':'grammar','prompt':'The fictional travelers ___ at the inn every winter.','options':['stay','stays','staying','to stay'],'answer':'stay'}
    ]
    for i,r in enumerate(rows):
        r.update(id=week.replace('-','')+f'-wb{i+1:02}',sourceDate=week,sourceIds=[day['questions'][i]['id']],explanation=f'SYNTHETIC ONLY 測試解析 {i+1}')
    base['weeks'][week]['boss']={'schema':1,'questions':rows}
studio=copy.deepcopy(base);studio.pop('test_only')
ids={}
for d in studio['days']:
    for i,q in enumerate(d['questions']):
        new='studio-'+d['id'].replace('-','')+f'-q{i+1:02}'
        ids[q['id']]=new;q['id']=new
for w,s in studio['weeks'].items():
    for field in ('challenge','boss'):
        for q in s.get(field,{}).get('questions',[]):
            q['id']='studio-'+q['id'];q['sourceIds']=[ids.get(x,x) for x in q['sourceIds']]
    for r in s.get('summary',[]):r['sourceIds']=[ids.get(x,x) for x in r.get('sourceIds',[])]
base['tracks']={'studio':studio}
(root/'SYNTHETIC_ONLY_weekend_boss.json').write_text(json.dumps(base,ensure_ascii=False,indent=2)+'\n')

"""Synthetic only. No textbook content. Never publish this file."""
from pathlib import Path
import json
r=Path(__file__).parent
data=json.loads((r/'SYNTHETIC_ONLY_week.json').read_text())
def make(monday, first_date):
    prefix=monday.replace('-','')
    def q(i,t,prompt,opts=None,answer=None,**kwargs):
        obj=dict(id=f'{prefix}-wc{i:02}',type=t,sourceDate=first_date,sourceIds=[f"TEST-{first_date.replace('-','')}-q{(i-1)%10+1:02}"],prompt=prompt,explanation=f"合成測試解析 {i}，非正式教材。")
        if opts:obj.update(options=opts,answer=answer)
        obj.update(kwargs)
        return obj
    return dict(schema=1,questions=[
        q(1,'grammar','The toy robot ___ each morning.',['works','work','working','to work'],'works'),
        q(2,'grammar','My imaginary cat ___ a blue hat.',['wears','wear','wearing','to wear'],'wears'),
        q(3,'grammar','A paper dragon ___ on the desk.',['sits','sit','sitting','to sit'],'sits'),
        q(4,'grammar','The pretend fox ___ a tiny cart.',['pulls','pull','pulling','to pull'],'pulls'),
        q(5,'vocab','Which word means a very small size?',['tiny','giant','slow','red'],'tiny'),
        q(6,'vocab','Which word means an object for play?',['toy','cloud','mountain','cup'],'toy'),
        q(7,'reading','What does Timo carry?',['a blue box','a red bag','a green book','a yellow hat'],'a blue box',passage='Timo is a make-believe robot. He carries a blue box.'),
        q(8,'listening','Listen and select the color.',['purple','green','black','orange'],'purple',text='The pretend kite is purple.'),
        q(9,'order','Arrange the words into a complete sentence.',text='The paper bird flies slowly.'),
        q(10,'dictation','Listen and type the complete sentence.',text='A toy train rolls home.'),
    ])
for monday in ['2026-12-21','2026-12-28']:
    data['weeks'][monday]['challenge']=make(monday,monday)
(r/'SYNTHETIC_ONLY_weekend_challenge.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')

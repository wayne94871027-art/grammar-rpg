"""Generate synthetic, NOT actual textbook data. Only for local tests."""
import json
from pathlib import Path
here=Path(__file__).resolve().parent
days=[]
for day in ['2026-12-18','2026-12-21','2026-12-22','2026-12-23','2026-12-24','2026-12-25','2026-12-26','2026-12-28','2027-01-01']:
    qs=[]
    for i in range(1,11):
        qs.append(dict(id=f"TEST-{day.replace('-','')}-q{i:02}",subject="English",grammar=f"TEST {day} present tense",prompt=f"Synthetic learner {i} ______ a book.",options=["reads","read","reading","to reads"],answer="reads",hint="TEST only",explanation="TEST: use the third-person singular.",twin=dict(prompt=f"Synthetic teacher {i} ______ a notebook.",options=["has","have","having","to have"],answer="has")))
    days.append(dict(id=day,title=f"【合成測試・非正式教材】 {day}",questions=qs))
def entry(date,tag,source_date=None):
    return dict(sourceDate=source_date or date,sourceIds=[f"TEST-{date.replace('-','')}-q01"],grammar=[dict(title=tag,explanation="Synthetic test only",correct="A synthetic pupil reads.",incorrect="A synthetic pupil read.")],vocabulary=[dict(term="test",meaning="合成資料（非教材）",example="This is a test.")],sentences=[dict(text="A synthetic learner reads.",meaning="只做功能測試")])
weeks={
 "2026-12-21":{"summary":[entry("2026-12-21","VALID WEEK NOTE"),entry("2026-12-28","CROSS WEEK LEAK"),entry("2026-12-26","WEEKEND LEAK"),entry("2026-12-22","WRONG SOURCE DATE","2026-12-23"),dict(sourceDate="2026-12-21",sourceIds=["UNKNOWN"],grammar=[dict(title="UNKNOWN REF",explanation="invalid")]),entry("2026-12-23","<img src=x onerror=alert(1)>")],"challenge":[{"secret":"UNSUPPORTED CHALLENGE LEAK"}]},
 "2026-12-28":{"summary":[entry("2026-12-28","NEXT WEEK NOTE")]},
 "2026-12-14":{"summary":[entry("2026-12-18","PREVIOUS WEEK NOTE")]}
}
(here/"SYNTHETIC_ONLY_week.json").write_text(json.dumps(dict(test_only=True,days=days,weeks=weeks),ensure_ascii=False,indent=2)+"\n")

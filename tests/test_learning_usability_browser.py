"""v3.12: isolated desktop/mobile role/lesson completion and spelling; no production writes."""
from pathlib import Path
from datetime import datetime,timezone
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
from playwright.sync_api import sync_playwright
import os,json
root=Path(__file__).resolve().parent.parent
bank=json.loads((root/'questions.json').read_text())
date='2026-12-28'
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
origin=f'http://127.0.0.1:{server.server_port}/'
a='ha_qiu_you';b='dong_dong_fei_long';key='ink-quest-local-v2'
def stored(p):return p.evaluate('(k)=>JSON.parse(localStorage.getItem(k)||"{}")',key)
def battle(p):p.locator('[data-tab=battle]').click()
def choose(p,day='12/28'):p.locator('#daySelect').select_option(p.locator('#daySelect option').filter(has_text=day).first.get_attribute('value'))
def login(p,role):
 p.locator(f'[data-local-player="{role}"]').click();p.locator('#mainTabs').wait_for(state='visible');battle(p)
def mode(p,m):return p.locator(f'[data-act=start][data-key={m}]')
def read(p):
 gate=p.locator('#answerReview');gate.wait_for()
 before=stored(p);gate.locator('[data-act=review_next]').click();assert before==stored(p)
def check_done(p,m,progress):
 label=mode(p,m).inner_text();assert '已完成' in label and progress in label,label
def do_run(p,m,questions):
 mode(p,m).click()
 for i,q in enumerate(questions):
  card=p.locator('.question-card');card.wait_for()
  if m=='listening':
   assert card.locator('.spell-clue').count()==0
   src=q.get('listening') or q
   card.locator('[data-act=answer]').nth((src['options'].index(src['answer'])+int(i==1))%len(src['options'])).click()
  else:
   if m=='spell':
    hint=card.locator('.spell-clue');assert hint.is_visible() and '中文：' in hint.inner_text() and '字母數' in hint.inner_text()
    assert q['answer'].casefold() not in hint.inner_text().casefold() or len(q['answer'])<=1,(q['answer'],hint.inner_text())
    answer=q['answer']
   else:
    assert card.locator('.spell-clue').count()==0
    answer=(q.get('dictation') or {}).get('text') or (q.get('listening') or {}).get('text') or q['prompt'].replace('______',q['answer'])
    assert answer not in card.inner_text()
   card.locator('#spellAnswer').fill(answer if i!=1 else 'wrong synthetic answer')
   card.locator('#spellForm button').click()
  read(p)
try:
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH'),args=['--no-sandbox','--disable-dev-shm-usage','--disable-background-networking','--mute-audio'])
  qs=next(d['questions'] for d in bank['days'] if d['id']==date)
  for width,height in [(1366,900),(390,844)]:
   ctx=browser.new_context(viewport={'width':width,'height':height},timezone_id='Asia/Taipei')
   blocked=[];errors=[]
   def route(r):
    if r.request.url.startswith(origin):r.continue_()
    else:blocked.append(r.request.url);r.abort()
   ctx.route('**/*',route);p=ctx.new_page();p.on('pageerror',lambda e:errors.append(str(e)))
   p.clock.set_fixed_time(datetime(2026,12,28,9,tzinfo=timezone.utc))
   p.goto(origin+'index.html?demo=1');p.wait_for_function("document.getElementById('bankLabel').textContent.includes('已載入題庫')")
   login(p,a);choose(p)
   legacy=stored(p)[a]
   mode(p,'spell').click();card=p.locator('.question-card');card.wait_for()
   initial=stored(p)[a] # first run initializes/saves the unchanged migrated adventure
   assert initial['score']==legacy['score'] and initial['gold']==legacy['gold']
   assert card.locator('.spell-clue').is_visible() and '中文：' in card.locator('.spell-clue').inner_text()
   assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
   p.screenshot(path=str(root/'tests'/f'spelling_hints_{width}.png'),full_page=True)
   # Continue the same run, including one wrong answer.
   do_run(p,'spell',qs[:5]);check_done(p,'spell','5/10')
   do_run(p,'listening',qs[:5]);check_done(p,'listening','5/10')
   do_run(p,'dictation',qs[:5]);check_done(p,'dictation','5/10')
   assert '可續練' in mode(p,'listening').inner_text()
   final=stored(p)[a];assert final['score']==initial['score'] and final['gold']==initial['gold']
   assert final['v3']['hunt']==initial['v3']['hunt']
   p.screenshot(path=str(root/'tests'/f'optional_completion_{width}.png'),full_page=True)
   print(f'PASS {width}px spelling clue + correct/wrong five-item listening/dictation completion, unchanged economy and no answer leak',flush=True)
   p.reload();p.wait_for_function("document.getElementById('bankLabel').textContent.includes('已載入題庫')")
   if not p.locator('#mainTabs').is_visible():login(p,a)
   battle(p);choose(p)
   for m in ['spell','listening','dictation']:check_done(p,m,'5/10')
   # Second optional run only contains the remaining five.
   do_run(p,'listening',qs[5:]);check_done(p,'listening','10/10')
   previous=stored(p);mode(p,'listening').click()
   assert p.locator('.question-card').count()==0
   assert stored(p)==previous
   p.locator('[data-act=practice][data-key=listening]').click()
   card=p.locator('.question-card');card.wait_for();card.locator('[data-act=answer]').first.click();read(p)
   assert stored(p)==previous
   print(f'PASS {width}px persisted completion, remaining five only, completed run locking and pure practice does not save',flush=True)
   # Course and other-role separation; original 3-question lesson completes at 3.
   p.locator('#courseSelect').select_option('studio');choose(p)
   assert '已完成' not in mode(p,'listening').inner_text()
   p.locator('#courseSelect').select_option('lets_talk');choose(p,'12/24')
   old=next(d['questions'] for d in bank['days'] if len(d['questions'])==3)
   do_run(p,'listening',old);check_done(p,'listening','3/3')
   p.locator('#logoutBtn').click();login(p,b);choose(p)
   for m in ['spell','listening','dictation']:assert '已完成' not in mode(p,m).inner_text()
   assert not blocked and not errors,(blocked,errors)
   print(f'PASS {width}px 3-question lesson completion and sibling/course/date isolation; no external requests',flush=True)
   ctx.close()
  browser.close()
finally:server.shutdown()

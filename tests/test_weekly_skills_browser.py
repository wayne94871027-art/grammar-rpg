"""v3.14: real Chromium, localhost isolated roles only; course/week skill report acceptance."""
from pathlib import Path
from datetime import datetime,timezone
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
from playwright.sync_api import sync_playwright
import json,os,re
root=Path(__file__).resolve().parent.parent
bank=json.loads((root/'questions.json').read_text())
day='2026-12-28'; key='ink-quest-local-v2'; a='ha_qiu_you'; b='dong_dong_fei_long'
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start();origin=f'http://127.0.0.1:{server.server_port}/'
def stored(p):return p.evaluate('(k)=>JSON.parse(localStorage.getItem(k)||"{}")',key)
def load(p):
 p.goto(origin+'index.html?demo=1');p.wait_for_function("document.getElementById('bankLabel').textContent.includes('已載入題庫')")
def login(p,role):
 p.locator(f'[data-local-player="{role}"]').click();p.locator('#mainTabs').wait_for(state='visible');p.locator('[data-tab=battle]').click()
def select(p,course):
 if course=='studio':p.locator('#courseSelect').select_option(course)
 p.locator('#daySelect').select_option(p.locator('#daySelect option').filter(has_text='12/28').first.get_attribute('value'))
def mode(p,m):return p.locator(f'[data-act=start][data-key={m}]')
def sentence(q):return re.sub(r'_{2,}',lambda _:q['answer'],q['prompt'],count=1)
def one(p,q,m,correct):
 card=p.locator('.question-card');card.wait_for()
 if m in ['vocab','reading','listening']:
  source=q.get(m) or q
  ix=source['options'].index(source['answer'])
  button=card.locator('[data-act=answer]').nth(ix if correct else (ix+1)%len(source['options']))
  old=button.get_attribute('data-key');button.click()
 elif m in ['spell','dictation']:
  target=q['answer'] if m=='spell' else q.get('dictation',{}).get('text') or q.get('listening',{}).get('text') or sentence(q)
  p.locator('#spellAnswer').fill(target if correct else 'wrong synthetic answer')
  p.locator('#spellForm button').click();old=None
 else:
  target=q.get('order',{}).get('text') or sentence(q);words=target.split()
  if not correct:words.reverse()
  for w in words:card.locator('.order-pool').get_by_role('button',name=w,exact=True).first.click()
  card.get_by_role('button',name='送出句子',exact=True).click();old=None
 gate=p.locator('#answerReview');gate.wait_for()
 before=stored(p);gate.locator('[data-act=review_next]').click();assert stored(p)==before
 if old:
  p.evaluate("""key=>{const b=document.createElement('button');b.dataset.act='answer';b.dataset.key=key;document.body.append(b);b.click();b.remove()}""",old)
  assert stored(p)==before
def done(p,m,qs,nwrong=1):
 mode(p,m).click()
 for i,q in enumerate(qs):one(p,q,m,i>=nwrong)
 assert '已完成' in mode(p,m).inner_text()
def stat(panel,mode):return panel.locator(f'[data-mode={mode}] strong').inner_text()
def panel(p,course,week=day,container='#reportContent'):
 return p.locator(f'{container} .weekly-skill-panel[data-course="{course}"][data-week="{week}"]')
def no_overflow(p):assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
try:
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],args=['--no-sandbox','--disable-dev-shm-usage','--disable-background-networking','--mute-audio'])
  for width in [1366,390]:
   ctx=browser.new_context(viewport={'width':width,'height':900},timezone_id='America/Los_Angeles')
   blocked=[];errors=[]
   def route(r):
    if r.request.url.startswith(origin):r.continue_()
    else:blocked.append(r.request.url);r.abort()
   ctx.route('**/*',route);p=ctx.new_page();p.on('pageerror',lambda e:errors.append(str(e)))
   p.clock.set_fixed_time(datetime(2026,12,28,9,tzinfo=timezone.utc));load(p);login(p,a);select(p,'lets_talk')
   qs=next(d['questions'] for d in bank['days'] if d['id']==day)
   for m in ['vocab','reading','listening','spell','order','dictation']:
    vals=[q for q in qs if m in q][:5] if m in ['vocab','reading'] else qs[:5]
    done(p,m,vals,3 if m=='spell' else 2 if m=='listening' else 1)
   x=stored(p)[a];s=x['v3']['weeklySkillDays'][day]['lets_talk'];assert {k:(v['correct'],v['attempts']) for k,v in s.items()}=={'vocab':(2,3),'reading':(2,3),'listening':(3,5),'spell':(2,5),'order':(4,5),'dictation':(4,5)},s
   assert x['score']==0 and x['gold']==100
   # Complete remaining spell items, then pure practice must not change stats/profile.
   done(p,'spell',qs[5:],0);snapshot=stored(p);mode(p,'spell').click();p.locator('[data-act=practice][data-key=spell]').click()
   one(p,qs[0],'spell',False);assert stored(p)==snapshot
   p.locator('[data-tab=report]').click();ref=panel(p,'lets_talk');assert ref.is_visible()
   assert stat(ref,'spell')=='7/10' and stat(ref,'listening')=='3/5' and stat(ref,'vocab')=='2/3'
   assert not ref.locator('[data-mode=listening]').get_attribute('class').endswith('skill-focus')
   assert ref.locator('[data-mode=vocab]').get_attribute('class').endswith('skill-focus')
   assert stat(panel(p,'studio'),'spell')=='尚無紀錄'
   assert stored(p)==snapshot
   no_overflow(p);p.screenshot(path=str(root/'tests'/f'weekly-skills-child-{width}.png'),full_page=True)
   print(f'PASS {width}px all six recorded skills, correct/wrong, stale replay and pure practice no changes, actual weak flags and no economy changes',flush=True)
   # Different textbook and independent sibling.
   p.locator('[data-tab=battle]').click();select(p,'studio')
   sq=next(d['questions'] for d in bank['tracks']['studio']['days'] if d['id']==day)
   done(p,'vocab',[q for q in sq if 'vocab'in q],0)
   p.locator('[data-tab=report]').click();assert stat(panel(p,'studio'),'vocab')=='3/3' and stat(panel(p,'lets_talk'),'vocab')=='2/3'
   p.locator('#logoutBtn').click();login(p,b);select(p,'lets_talk')
   done(p,'vocab',[q for q in qs if 'vocab'in q],3)
   p.locator('[data-tab=report]').click();assert stat(panel(p,'lets_talk'),'vocab')=='0/3'
   assert panel(p,'studio').count()==0
   print(f'PASS {width}px course and sibling isolation; missing records not false zero',flush=True)
   # After a new week, prior week remains and no new activity is inferred.
   p.locator('#logoutBtn').click();p.clock.set_fixed_time(datetime(2027,1,4,9,tzinfo=timezone.utc));load(p);login(p,a);p.locator('[data-tab=report]').click()
   assert stat(panel(p,'lets_talk','2027-01-04'),'spell')=='尚無紀錄'
   prev=panel(p,'lets_talk');prev.locator('xpath=ancestor::details[1]/summary').click();assert stat(prev,'spell')=='7/10'
   p.locator('#logoutBtn').click();p.locator('#parentOpenBtn').click();p.locator('#parentPinInput').wait_for()
   assert not p.locator('#parentControls').is_visible()
   p.on('dialog',lambda d:d.accept());p.locator('#parentPinInput').fill('7391');before=stored(p)
   p.locator('#parentUnlockBtn').click();p.locator('#parentControls').wait_for(state='visible')
   cards=p.locator('#parentChildren > article');assert cards.count()==2
   for c,expected in [(cards.nth(0),'2/3'),(cards.nth(1),'0/3')]:
    prev=c.locator(f'.weekly-skill-panel[data-course="lets_talk"][data-week="{day}"]')
    prev.locator('xpath=ancestor::details[1]/summary').click();assert stat(prev,'vocab')==expected
   assert cards.nth(1).locator('.weekly-skill-panel[data-course=studio]').count()==0
   assert stored(p)==before;no_overflow(p);assert not errors and not blocked,(errors,blocked)
   p.screenshot(path=str(root/'tests'/f'weekly-skills-parent-{width}.png'),full_page=True)
   print(f'PASS {width}px跨年週報、獨立家長驗證、個別兩教材唯讀報告、無外部請求與水平溢出',flush=True)
   ctx.close()
  browser.close()
finally:server.shutdown()

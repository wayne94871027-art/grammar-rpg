"""Exact candidate, real Chromium isolated demo: bilingual ordering and dictation."""
from pathlib import Path
from datetime import datetime,timezone
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
from playwright.sync_api import sync_playwright
import os,json,re
root=Path(__file__).resolve().parent.parent
bank=json.loads((root/'questions.json').read_text())
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
origin=f'http://127.0.0.1:{server.server_port}/'
def sentence(q):return re.sub(r'_{2,}',lambda _:q['answer'],q['prompt'],count=1)
def source(q,m):
 if m=='order':return q.get('order',{}).get('text') or sentence(q)
 return q.get('dictation',{}).get('text') or q.get('listening',{}).get('text') or sentence(q)
def gate(p,translation):
 el=p.locator('#answerReview');el.wait_for()
 assert translation in el.inner_text()
 el.locator('[data-act=review_next]').click()
try:
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],args=['--no-sandbox','--disable-dev-shm-usage','--disable-background-networking','--mute-audio'])
  for role,course,width,expected in [
   ('dong_dong_fei_long','lets_talk',390,'狐狸請求進到裡面。'),
   ('ha_qiu_you','studio',1366,'她閱讀數位漫畫，而不是帶著一本沉重的書。')]:
   ctx=browser.new_context(viewport={'width':width,'height':844},timezone_id='Asia/Taipei')
   bad=[];errors=[]
   def route(r):
    if r.request.url.startswith(origin):r.continue_()
    else:bad.append(r.request.url);r.abort()
   ctx.route('**/*',route);p=ctx.new_page();p.on('pageerror',lambda e:errors.append(str(e)))
   p.clock.set_fixed_time(datetime(2026,12,30,4,tzinfo=timezone.utc))
   p.goto(origin+'index.html?demo=1');p.wait_for_function("document.getElementById('bankLabel').textContent.includes('已載入題庫')")
   p.locator(f'[data-local-player="{role}"]').click();p.locator('#mainTabs').wait_for();p.locator('[data-tab=battle]').click()
   if course=='studio':p.locator('#courseSelect').select_option(course)
   p.locator('#daySelect').select_option(p.locator('#daySelect option').filter(has_text='12/30').first.get_attribute('value'))
   assert not p.locator('#daySelect option').filter(has_text='12/31').count()
   data=bank if course=='lets_talk' else bank['tracks']['studio'];qs=next(d['questions'] for d in data['days'] if d['id']=='2026-12-30')
   for m in ['order','dictation']:
    p.locator(f'[data-act=start][data-key={m}]').click()
    for i,q in enumerate(qs[:5]):
     card=p.locator('.question-card');card.wait_for()
     clue=card.locator('.sentence-clue');assert clue.is_visible();translation=clue.locator('div').inner_text()
     answer=source(q,m)
     assert re.search(r'[\u3400-\u9fff]',translation) and '尚未收錄' not in translation
     assert answer not in translation and q['grammar'] not in clue.inner_text(),(q['id'],m,translation)
     if m=='dictation':
      assert answer not in card.inner_text() and card.get_by_text('慢速聆聽').is_visible()
      if (course=='lets_talk' and i==0) or (course=='studio' and i==2):
       assert translation==expected,(translation,expected)
      p.locator('#spellAnswer').fill(answer if i!=1 else 'synthetic wrong answer')
      p.locator('#spellForm button').click()
     else:
      if i==0:p.screenshot(path=str(root/'tests'/f'order_chinese_{width}.png'),full_page=True)
      for w in answer.split():card.locator('.order-pool').get_by_role('button',name=w,exact=True).first.click()
      card.get_by_role('button',name='送出句子',exact=True).click()
     gate(p,translation)
    assert '已完成' in p.locator(f'[data-act=start][data-key={m}]').inner_text()
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
   p.locator('[data-act=start][data-key=daily]').click()
   assert p.locator('.question-card .sentence-clue').count()==0
   assert not bad and not errors,(bad,errors)
   print(f'PASS {course} {width}px today/date isolation, 5 order+5 dictation clues, exact per-variant Chinese, correct/wrong review, completion and no daily clue',flush=True)
   ctx.close()
  browser.close()
finally:server.shutdown()

"""Actual Chromium, real existing question-bank data, synthetic local demo only."""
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
key='ink-quest-local-v2';a='ha_qiu_you';b='dong_dong_fei_long'
count=0
def passed(s):
 global count;count+=1;print('PASS '+s,flush=True)
def stored(page):return page.evaluate('(k)=>JSON.parse(localStorage.getItem(k)||"{}")',key)
try:
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None,args=['--no-sandbox','--disable-dev-shm-usage','--disable-background-networking'])
  for width,height in [(1366,900),(390,844)]:
   ctx=browser.new_context(viewport={'width':width,'height':height},timezone_id='Asia/Taipei')
   blocked=[];errors=[]
   def route(r):
    if r.request.url.startswith(origin):r.continue_()
    else:blocked.append(r.request.url);r.abort()
   ctx.route('**/*',route)
   page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)))
   page.clock.install(time=datetime(2026,12,28,9,tzinfo=timezone.utc))
   page.add_init_script("""Object.defineProperty(window,'speechSynthesis',{value:{getVoices:()=>[{lang:'en-US',localService:false},{lang:'en-GB',localService:true}],cancel(){},speak(u){window.__reviewSpeech={text:u.text,rate:u.rate,local:u.voice.localService}}},configurable:true});Object.defineProperty(window,'SpeechSynthesisUtterance',{value:function(t){this.text=t},configurable:true});window.__reviewClips=[];const RealAudio=window.Audio;window.Audio=function(src){const a=new RealAudio(src);a.addEventListener("playing",()=>window.__reviewClips.push(src.slice(0,22)));return a};""")
   page.goto(origin+'index.html?demo=1')
   page.wait_for_function("document.getElementById('bankLabel').textContent.includes('已載入題庫')")
   page.locator(f'[data-local-player="{a}"]').click();page.locator('#mainTabs').wait_for(state='visible')
   page.locator('[data-tab=battle]').click()
   select=page.locator('#daySelect option').filter(has_text="12/28");page.locator('#daySelect').select_option(select.get_attribute('value'))
   page.locator('#startDayBtn').click()
   qs=next(d['questions'] for d in bank['days'] if d['id']==date)
   for i,q in enumerate(qs):
    card=page.locator('.question-card');card.wait_for()
    assert q['prompt'] in card.inner_text()
    assert card.locator('.question-label').inner_text()=='今日十題'
    assert q['grammar'] not in card.locator('.question-label').inner_text()
    idx=q['options'].index(q['answer']) if i!=1 else next(j for j,x in enumerate(q['options']) if x!=q['answer'])
    card.locator('[data-act=answer]').nth(idx).click()
    gate=page.locator('#answerReview');gate.wait_for()
    assert page.locator('.question-card').count()==0
    original=gate.locator('.ar-card').first
    assert q['prompt'] in original.locator('.ar-prompt').inner_text()
    assert q['grammar'] in original.locator('.ar-head').inner_text()
    assert original.locator('.ar-option').count()==4
    assert all(q['options'][j] in original.locator('.ar-option').nth(j).inner_text() for j in range(4))
    assert q['answer'] in original.locator('.ar-good').inner_text()
    assert '你的答案' in original.locator('.ar-option').nth(idx).inner_text()
    assert original.locator('.ar-translation').count()==1 and original.locator('.ar-explain li').count()>=2
    assert '尚未提供專屬原因' not in original.inner_text()
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
    rec=stored(page)[a]['dailyProgress'][date]['answers'][q['id']]
    assert rec['review']['selected']==q['options'][idx] and rec['review']['options']==q['options']
    assert rec['firstCorrect']==(i!=1)
    before=stored(page)
    if i==0:
     original.locator('[data-act=review_speak]').first.click()
     page.wait_for_function('window.__reviewClips.length>0 || window.__reviewSpeech?.local===true')
     assert page.evaluate('window.__reviewClips.length>0 && !window.__reviewSpeech') # matching natural clip takes precedence
     assert before==stored(page)
    if i==len(qs)-1:
     assert gate.locator('.ar-summary details').count()==10
    gate.locator('[data-act=review_next]').click()
    assert stored(page)==before
   passed(f'{width}px 10 daily answers correct+wrong: exact original options, selected, translation, detailed reasons, examples, static natural speech, explicit read gate, no duplicate save')
   page.locator('[data-tab=report]').click();history=page.locator('#answerHistory');history.wait_for()
   history.locator('details').first.locator('summary').first.click()
   assert history.locator('.ar-summary details').count()==10
   page.reload();page.wait_for_function("document.getElementById('bankLabel').textContent.includes('已載入題庫')")
   if not page.locator('#mainTabs').is_visible():page.locator(f'[data-local-player="{a}"]').click()
   page.locator('[data-tab=report]').click();history=page.locator('#answerHistory');history.wait_for()
   assert date in history.inner_text()
   assert len(stored(page)[a]['dailyProgress'][date]['answers'])==10
   page.locator('[data-tab=battle]').click();page.locator('#courseSelect').select_option('studio')
   page.locator('#daySelect').select_option(page.locator('#daySelect option').filter(has_text="12/28").get_attribute('value'))
   page.locator('#startDayBtn').click()
   advanced=next(d['questions'] for d in bank['tracks']['studio']['days'] if d['id']==date)
   for q in advanced:
    card=page.locator('.question-card');card.wait_for()
    assert q['prompt'] in card.inner_text()
    assert card.locator('.question-label').inner_text()=='今日十題'
    assert q['grammar'] not in card.locator('.question-label').inner_text()
    card.locator('[data-act=answer]').nth(q['options'].index(q['answer'])).click()
    gate=page.locator('#answerReview');gate.wait_for()
    assert '空中英語教室' in gate.inner_text() and q['prompt'] in gate.inner_text()
    assert q['grammar'] in gate.locator('.ar-card').first.locator('.ar-head').inner_text()
    assert gate.locator('.ar-card').first.locator('.ar-translation').count()==1
    gate.locator('[data-act=review_next]').click()
   passed(f'{width}px both courses: all 20 question headers contain only mode; specific grammar revealed only after answer')
   page.locator('#logoutBtn').click();page.locator(f'[data-local-player="{b}"]').click()
   page.locator('[data-tab=report]').click()
   assert '尚無每日首答紀錄' in page.locator('#answerHistory').inner_text()
   assert not page.locator('#courseSelect option[value=studio]').count()
   assert not errors and not blocked,(errors,blocked)
   passed(f'{width}px persisted daily history after reload; advanced explanation; sister cannot access brother history or advanced course; no external requests or page errors')
   ctx.close()
  browser.close()
finally:server.shutdown()
print(f'RESULT {count} detailed review browser checks passed')

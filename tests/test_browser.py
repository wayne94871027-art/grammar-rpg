"""Only localhost, synthetic profiles and fixture data in isolated browser contexts."""
from pathlib import Path
from datetime import datetime, timezone
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
from playwright.sync_api import sync_playwright
import json, os
root=Path(__file__).resolve().parent.parent
synthetic=(root/'tests/SYNTHETIC_ONLY_week.json').read_bytes()
actual=(root/'tests/legacy_questions.json').read_bytes()
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/index.html?demo=1'
key='ink-quest-local-v2'
a='ha_qiu_you'; b='dong_dong_fei_long'
count=0
def ok(name):
    global count; count+=1; print('PASS '+name,flush=True)
def tdate(y,m,d,h=0,mi=0,sec=0):
    return datetime(y,m,d,h,mi,sec,tzinfo=timezone.utc)
def stored(page):
    return page.evaluate('(k)=>JSON.parse(localStorage.getItem(k)||"{}")',key)
def open_role(page,role):
    page.locator(f'[data-local-player="{role}"]').click()
    page.locator('#mainTabs').wait_for(state="visible")
def academy(page):
    page.locator('[data-tab=academy]').click()
    page.locator('#tab-academy').wait_for(state='visible')
    return page.locator('#academyContent')
def shot(page,name):
    page.screenshot(path=str(root/'tests'/name),full_page=True)
def make(browser,fixture,clock,viewport,voices=None):
    ctx=browser.new_context(viewport=viewport,timezone_id='America/Los_Angeles')
    blocked=[]; errors=[]
    def route(r):
        if r.request.url.startswith(f'http://127.0.0.1:{server.server_port}/questions.json'):
            r.fulfill(status=200,body=fixture,content_type='application/json')
        elif r.request.url.startswith(f'http://127.0.0.1:{server.server_port}/'):
            r.continue_()
        else:
            blocked.append(r.request.url);r.abort()
    ctx.route('**/*',route)
    page=ctx.new_page()
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.clock.install(time=clock)
    if voices is not None:
        page.add_init_script("""(function(){
         window.__voiceCalls=[];
         Object.defineProperty(window,'speechSynthesis',{value:{
             getVoices:()=>VOICE_LIST,
             cancel:()=>{},speak:u=>{window.__voiceCalls.push({text:u.text,lang:u.lang,rate:u.rate,local:u.voice.localService});u.onend?.();}
         },configurable:true});
         Object.defineProperty(window,'SpeechSynthesisUtterance',{value:function(text){this.text=text},configurable:true});
        })();""".replace("VOICE_LIST",json.dumps(voices)))
    page.goto(url);page.wait_for_function("document.getElementById('bankLabel').textContent.includes('已載入題庫')")
    return ctx,page,blocked,errors
with sync_playwright() as p:
  browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None,args=['--no-sandbox','--disable-dev-shm-usage','--disable-background-networking'])
  # Actual current bank, but only local trial roles: Sunday Taiwan even with US browser timezone.
  ctx,page,blocked,errors=make(browser,actual,tdate(2026,12,26,20,30),{'width':1366,'height':900},[])
  open_role(page,a)
  initial=stored(page)
  ui=academy(page)
  assert ui.get_by_text('1/5 日',exact=True).count()==1
  assert ui.get_by_text('3/50',exact=True).count()==1
  assert ui.get_by_text('未收錄',exact=True).count()==4
  assert ui.get_by_text('have to + V',exact=True).count()==1
  assert ui.get_by_text('winter',exact=True).count()==1
  assert ui.get_by_text('You don\'t have to get up early tomorrow.',exact=True).count()==1
  assert len(ui.locator('.academy-lesson').all())==1
  ok('actual legacy bank: 1/5 days, 3/50 questions and 4 missing; known grammar/vocabulary/twin visible')
  ui.get_by_role('button',name='▶ 朗讀').first.click()
  page.wait_for_function("/正在播放教材音檔|播放完成/.test(document.querySelector('#academySpeechStatus').textContent)")
  assert page.evaluate('window.__voiceCalls.length')==0
  ok('no local English voice: static MP3 fallback, no paid or remote voice')
  assert stored(page)==initial
  ok('opening and voice attempts never change local profile/rewards')
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
  shot(page,'desktop_real_bank.png')
  assert not errors and not blocked,(errors,blocked)
  ctx.close()
  # Full synthetic bank. Friday Taiwan 23:59:59 (UTC 15:59:59), even though browser timezone differs.
  voices=[{'lang':'en-US','localService':False,'name':'remote English'}, {'lang':'zh-TW','localService':True,'name':'local Chinese'}, {'lang':'en-GB','localService':True,'name':'local English'}]
  ctx,page,blocked,errors=make(browser,synthetic,tdate(2026,12,25,15,59,55),{'width':390,'height':844},voices)
  open_role(page,a)
  ui=academy(page)
  assert '尚未開課' in ui.inner_text()
  assert 'VALID WEEK NOTE' not in ui.inner_text()
  assert page.locator('#daySelect option').filter(has_text='2026-12-28').count()==0
  ok('Taiwan Friday gating and daily future exclusion despite US device timezone')
  page.clock.fast_forward(35000)
  assert '本週書院' in ui.inner_text() and ui.get_by_text('50/50',exact=True).count()==1
  assert ui.get_by_text('VALID WEEK NOTE',exact=True).count()==1
  for phrase in ['CROSS WEEK LEAK','WEEKEND LEAK','WRONG SOURCE DATE','UNKNOWN REF','NEXT WEEK NOTE','PREVIOUS WEEK NOTE','UNSUPPORTED CHALLENGE LEAK']:
    assert phrase not in ui.inner_text() and phrase not in ui.inner_html()
  ok('Taiwan Saturday auto-unlock and current-week isolation, compatible optional metadata')
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
  shot(page,'mobile_synthetic.png')
  ok('390px mobile and 1366px desktop: no horizontal overflow')
  ui.get_by_role('button',name='▶ 朗讀').first.click()
  ui.get_by_role('button',name='慢速').first.click()
  calls=page.evaluate('window.__voiceCalls')
  assert len(calls)==2 and all(c['local'] and c['lang']=='en-GB' for c in calls) and [c['rate'] for c in calls]==[.95,.75]
  ok('mock local English voice only, normal and slow; remote English voice rejected')
  # Check HTML injection on metadata, open the third available day.
  ui.locator('.academy-lesson').nth(2).locator('summary').click()
  assert ui.get_by_text('<img src=x onerror=alert(1)>',exact=True).count()==1
  assert ui.locator('img[src=x]').count()==0
  ok('untrusted summary text escaped, not executed')
  # Use only synthetic local demo; choose Monday and actually answer one incorrect, then correct.
  page.locator('[data-tab=battle]').click()
  selected=page.locator('#daySelect option').filter(has_text='2026-12-21')
  page.locator('#daySelect').select_option(selected.get_attribute('value'))
  page.locator('#startDayBtn').click()
  page.locator('.question-card').wait_for()
  assert 'Synthetic learner 1' in page.locator('.question-text').inner_text()
  # old button token captured; wrong answer then try replay via same stale token.
  old=page.locator('[data-act=answer]').filter(has_text='reading').first.get_attribute('data-key')
  page.locator('[data-act=answer]').filter(has_text='reading').first.click()
  gate=page.locator('#answerReview');gate.wait_for()
  assert 'Synthetic learner 1' in gate.inner_text() and gate.locator('.ar-option').count()==4
  assert 'reading' in gate.locator('.ar-bad').inner_text() and 'reads' in gate.locator('.ar-good').inner_text()
  assert page.locator('.question-card').count()==0
  before_gate=stored(page);gate.locator('[data-act=review_next]').click();assert stored(page)==before_gate
  page.wait_for_function("document.querySelector('.question-text')?.textContent.includes('Synthetic learner 2')")
  first=stored(page)
  assert first[a]['dailyProgress']['2026-12-21']['answers']['TEST-20261221-q01']['firstCorrect'] is False
  page.evaluate("""key=>{const btn=document.createElement('button');btn.dataset.act='answer';btn.dataset.key=key;document.body.append(btn);btn.click();btn.remove()}""",old)
  assert stored(page)==first
  ok('duplicate stale answer produces no extra damage, reward, or profile revision')
  ui=academy(page)
  assert ui.get_by_text('1/50',exact=True).count()==1
  assert ui.get_by_text('1 題',exact=True).count()==1
  assert ui.get_by_text('TEST-20261221-q01 · 首答錯誤',exact=False).count()==1
  prev=stored(page); assert prev==first
  page.locator('#logoutBtn').click()
  open_role(page,b);ui=academy(page)
  assert ui.get_by_text('0 題',exact=True).count()==1
  assert ui.get_by_text('0/50',exact=True).count()==1
  assert not ui.get_by_text('TEST-20261221-q01 · 首答錯誤',exact=False).count()
  assert stored(page)[a]==prev[a]
  ok('brother/sister independent personal first-answer and error records; no other-role modification')
  # Parent panel is guarded: logged-out opens but reset actions remain hidden before independent demo PIN.
  page.locator('#logoutBtn').click();page.locator('#parentOpenBtn').click()
  assert page.locator('#parentPinRow').is_visible() and not page.locator('#parentControls').is_visible()
  assert stored(page)[a]==prev[a]
  ok('parent controls hidden until separate parent verification; no real password or reset')
  page.locator('#parentCloseBtn').click();open_role(page,a);ui=academy(page)
  assert ui.get_by_text('1 題',exact=True).count()==1
  # Saturday -> Sunday, then Monday. Test auto-gate transitions; no write from summary.
  before=stored(page);page.clock.set_fixed_time(tdate(2026,12,27,3,0));page.clock.fast_forward(31000)
  assert ui.get_by_text('50/50',exact=True).count()==1 and ui.get_by_text('1 題',exact=True).count()==1
  assert stored(page)==before
  page.clock.set_fixed_time(tdate(2026,12,27,16,0));page.clock.fast_forward(31000)
  assert '尚未開課' in ui.inner_text() and 'VALID WEEK NOTE' not in ui.inner_text()
  assert stored(page)==before
  ok('Saturday to Sunday preserves records, Monday removes previous week with no mutation')
  assert not errors and not blocked,(errors,blocked)
  ok('no page errors and zero external requests in both isolated contexts')
  ctx.close();browser.close()
server.shutdown()
print(f'RESULT {count} browser checks passed',flush=True)

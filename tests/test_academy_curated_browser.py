"""Confirmed bank read-only, synthetic localhost demo profiles, zero remote requests."""
from pathlib import Path
from datetime import datetime, timezone
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
from playwright.sync_api import sync_playwright
import os, json, base64
root=Path(__file__).resolve().parent.parent
bank=json.loads((root/'questions.json').read_text())
cat=json.loads((root/'audio/voice-v1/catalog.js').read_text().split('=',1)[1].strip().rstrip(';'))
packs={}
count=0
for ds in (bank,bank['tracks']['studio']):
 for e in ds['weeks']['2026-12-28']['summary']:
  for s in e.get('sentences',[]):
   name=cat[s['text']].split('?')[0]
   if name not in packs:packs[name]=json.loads((root/'audio/voice-v1'/name).read_text())
   assert base64.b64decode(packs[name][s['text']]).startswith((b'ID3',b'\xff'))
   count+=1
assert count==40
print('PASS all 40 exact curated sentences resolve existing real MP3 bytes',flush=True)
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
origin=f'http://127.0.0.1:{server.server_port}/'
def stored(p):return p.evaluate("JSON.parse(localStorage.getItem('ink-quest-local-v2')||'{}')")
def login(p,role):p.locator(f'[data-local-player="{role}"]').click();p.locator('#mainTabs').wait_for(state='visible')
def academy(p):p.locator('[data-tab=academy]').click();return p.locator('#academyContent')
def select(p,course):
 p.locator('[data-tab=battle]').click()
 if p.locator('#courseSelect').input_value()!=course:p.locator('#courseSelect').select_option(course)
def check(p,course):
 box=p.locator('#academyHighlights');box.wait_for();cards=box.locator('.academy-focus')
 assert cards.count()==5 and cards.first.get_attribute('open') is not None
 assert p.locator('.academy-lesson').count()==5 and p.locator('.academy-lesson[open]').count()==0
 assert [cards.nth(i).get_attribute('data-source-date') for i in range(5)]==['2026-12-28','2026-12-29','2026-12-30','2026-12-31','2027-01-01']
 assert box.locator('button[data-act=academy_speak]').count()==40
 assert box.get_by_text('精選 4 重點',exact=True).count()==5
 expected='我今年想嘗試一些新事物。' if course=='lets_talk' else '團隊一完成模擬，警示燈就亮了。'
 unwanted='團隊一完成模擬，警示燈就亮了。' if course=='lets_talk' else '我今年想嘗試一些新事物。'
 assert box.get_by_text(expected,exact=True).count()==1
 assert unwanted not in box.inner_text()
 assert p.locator('#weekendChallenge').get_by_text('本週尚無通過核對的獨立綜合題組。',exact=False).count()==1
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 return box
try:
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],args=['--no-sandbox','--disable-dev-shm-usage','--disable-background-networking','--mute-audio'])
  for width,role,course in [(390,'dong_dong_fei_long','lets_talk'),(1366,'ha_qiu_you','studio')]:
   ctx=browser.new_context(viewport={'width':width,'height':900},timezone_id='America/Los_Angeles')
   blocked=[];errors=[]
   def route(r):
    if r.request.url.startswith(origin):r.continue_()
    else:blocked.append(r.request.url);r.abort()
   ctx.route('**/*',route);p=ctx.new_page();p.on('pageerror',lambda e:errors.append(str(e)))
   p.clock.install(time=datetime(2027,1,1,15,58,30,tzinfo=timezone.utc))
   p.add_init_script("""Object.defineProperty(window,'speechSynthesis',{value:undefined,configurable:true});Object.defineProperty(window,'SpeechSynthesisUtterance',{value:undefined,configurable:true});
window.__clips=[];const RealAudio=window.Audio;window.Audio=function(src){const a=new RealAudio(src);const rec={src:src.slice(0,22)};window.__clips.push(rec);a.addEventListener('playing',()=>{rec.playing=true;rec.rate=a.playbackRate;rec.duration=a.duration});return a};""")
   p.goto(origin+'index.html?demo=1');p.wait_for_function("document.getElementById('bankLabel').textContent.includes('已載入題庫')")
   login(p,role);select(p,course);ui=academy(p);before=stored(p)
   assert '尚未開課' in ui.inner_text() and not p.locator('#academyHighlights').count()
   p.clock.fast_forward(125000)
   box=check(p,course)
   assert stored(p)==before
   print(f'PASS {width}px Friday to Taiwan Saturday cross-year; five compact days, correct course, no challenge fabricated',flush=True)
   box.get_by_role('button',name='▶ 朗讀').first.click()
   p.wait_for_function('window.__clips.some(x=>x.playing&&x.rate===1&&x.duration>0)',timeout=15000)
   box.get_by_role('button',name='慢速').first.click()
   p.wait_for_function('window.__clips.some(x=>x.playing&&x.rate===.75&&x.duration>0)',timeout=15000)
   assert all(x['src']=='data:audio/mpeg;base64' for x in p.evaluate('window.__clips'))
   p.locator('.academy-focus').last.locator('summary').click()
   p.locator('.academy-lesson').first.locator('summary').click()
   assert stored(p)==before
   assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
   p.screenshot(path=str(root/'tests'/f'curated-{course}-{width}.png'),full_page=True)
   print(f'PASS {width}px exact Chinese, normal and slow real static MP3 without web speech, full details, read-only',flush=True)
   if course=='studio':
    select(p,'lets_talk');academy(p);check(p,'lets_talk')
    assert stored(p)==before
   else:
    assert p.locator('#courseSelect option').count()==1
   p.clock.set_fixed_time(datetime(2027,1,3,9,tzinfo=timezone.utc));p.clock.fast_forward(32000)
   check(p,'lets_talk')
   p.clock.set_fixed_time(datetime(2027,1,3,16,tzinfo=timezone.utc));p.clock.fast_forward(32000)
   assert '尚未開課' in p.locator('#academyContent').inner_text()
   assert not p.locator('#academyHighlights').count() and stored(p)==before
   assert not blocked and not errors,(blocked,errors)
   print(f'PASS {width}px Sunday and Monday boundaries, textbook/role access isolation, zero external requests and no profile changes',flush=True)
   ctx.close()
  browser.close()
finally:server.shutdown()

"""Real MP3 decoding and playback, no device voice, synthetic isolated local accounts."""
from pathlib import Path
from datetime import datetime,timezone
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
from playwright.sync_api import sync_playwright
import os,json,base64
root=Path(__file__).resolve().parent.parent
bank=json.loads((root/'questions.json').read_text())
cat=json.loads((root/'audio/voice-v1/catalog.js').read_text().split('=',1)[1].strip().rstrip(';'))
def clip(t):
 name=cat[t.strip()].split('?')[0]
 data=json.loads((root/'audio/voice-v1'/name).read_text())[t.strip()]
 assert base64.b64decode(data).startswith((b'ID3',b'\xff'))
for dataset in [bank,bank['tracks']['studio']]:
 for d in dataset['days']:
  for q in d['questions']:
   t=(q.get('listening') or {}).get('text') or (q.get('listening') or {}).get('speechText') or q['prompt'].replace('______',q['answer'])
   if t in cat:clip(t)
   else:raise AssertionError((q['id'],t))
print('PASS all 103 daily listening clips present',flush=True)
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
origin=f'http://127.0.0.1:{server.server_port}/'
try:
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or '/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage','--disable-background-networking','--mute-audio'])
  for role,course in [('ha_qiu_you','lets_talk'),('ha_qiu_you','studio'),('dong_dong_fei_long','lets_talk')]:
   ctx=browser.new_context(viewport={'width':1200,'height':800},is_mobile=True,has_touch=True,timezone_id='Asia/Taipei')
   errors=[];requests=[]
   def route(r):
    if r.request.url.startswith(origin):r.continue_()
    else:requests.append(r.request.url);r.abort()
   ctx.route('**/*',route)
   page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)))
   page.clock.set_fixed_time(datetime(2026,12,28,9,tzinfo=timezone.utc))
   page.add_init_script("""Object.defineProperty(window,'speechSynthesis',{value:undefined,configurable:true});Object.defineProperty(window,'SpeechSynthesisUtterance',{value:undefined,configurable:true});
window.__clips=[];const RealAudio=window.Audio;window.Audio=function(src){const a=new RealAudio(src);const rec={src:src.slice(0,22),ended:false};window.__clips.push(rec);a.addEventListener('playing',()=>{rec.playing=true;rec.rate=a.playbackRate;rec.duration=a.duration});a.addEventListener('ended',()=>rec.ended=true);return a};""")
   page.goto(origin+'index.html?demo=1')
   page.wait_for_function("document.getElementById('bankLabel').textContent.includes('已載入題庫')")
   page.locator(f'[data-local-player="{role}"]').click();page.locator('#mainTabs').wait_for(state='visible')
   page.locator('[data-tab=battle]').click()
   if course=='studio':page.locator('#courseSelect').select_option('studio')
   opt=page.locator('#daySelect option').filter(has_text='12/28');page.locator('#daySelect').select_option(opt.get_attribute('value'))
   page.locator('[data-act=start][data-key=listening]').click()
   page.locator('#listenStatus').wait_for()
   assert page.locator('.question-card').is_visible()
   assert page.locator('.question-label').inner_text() in ['聽力挑戰','純練習 · 聽力挑戰']
   page.locator('[data-act=listen]').first.click()
   page.wait_for_function("window.__clips.some(c=>c.playing&&c.rate===1&&c.duration>0)",timeout=20000)
   page.wait_for_function("window.__clips[0].ended",timeout=20000)
   assert '播放完成' in page.locator('#listenStatus').inner_text()
   page.locator('[data-act=listen]').nth(1).click()
   page.wait_for_function("window.__clips.some(c=>c.playing&&c.rate===.75&&c.duration>0)",timeout=15000)
   assert all(c['src'].startswith('data:audio/mpeg;base64') for c in page.evaluate('window.__clips'))
   page.locator('[data-tab=report]').click()
   assert not errors and not requests,(errors,requests)
   print('PASS real MP3 normal + slow without Web Speech API:',role,course,flush=True)
   ctx.close()
  browser.close()
finally:server.shutdown()

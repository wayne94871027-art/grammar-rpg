"""Actual Chromium, synthetic local profiles only, no remote traffic."""
from pathlib import Path
from datetime import datetime,timezone
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
from playwright.sync_api import sync_playwright
import json,os
root=Path(__file__).resolve().parent.parent
day='2026-12-28';key='ink-quest-local-v2';a='ha_qiu_you';b='dong_dong_fei_long'
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root)));Thread(target=server.serve_forever,daemon=True).start()
origin=f'http://127.0.0.1:{server.server_port}/'
def stored(p):return p.evaluate('(k)=>JSON.parse(localStorage.getItem(k)||"{}")',key)
def load(p):
 p.goto(origin+'index.html?demo=1');p.wait_for_function("document.getElementById('bankLabel').textContent.includes('已載入題庫')")
def login(p,role):
 p.locator(f'[data-local-player="{role}"]').click();p.locator('#mainTabs').wait_for(state='visible');p.locator('[data-tab=battle]').click()
def tab(p,t):p.locator(f'[data-tab={t}]').click()
def flag(p,m):return p.locator(f'[data-act=start][data-key={m}]').get_attribute('class')
def assert_overflow(p):assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
try:
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],args=['--no-sandbox','--disable-dev-shm-usage','--disable-background-networking','--mute-audio'])
  for width in (1366,390):
   ctx=browser.new_context(viewport={'width':width,'height':900});blocked=[];errors=[]
   def route(r):
    if r.request.url.startswith(origin):r.continue_()
    else:blocked.append(r.request.url);r.abort()
   ctx.route('**/*',route);p=ctx.new_page();p.on('pageerror',lambda e:errors.append(str(e)));p.clock.set_fixed_time(datetime(2027,1,2,9,tzinfo=timezone.utc))
   load(p);login(p,a)
   # Create a fully initialized profile by an actual free in-game action.
   tab(p,'town');p.locator('[data-act=house]').click();p.wait_for_function("(x)=>!!JSON.parse(localStorage.getItem(x[0]))[x[1]].v3",arg=[key,a])
   p.locator('#logoutBtn').click()
   state=stored(p);r=state[a];v=r['v3'];r['gold']=500;v['mats']['ore']=60;v['mats']['silk']=60
   v['gear']={'old':{'recipe':'staff','quality':1,'up':4},'fresh':{'recipe':'staff','quality':0,'up':3},'epic':{'recipe':'coat','quality':3,'up':5}}
   v['equipped']={'weapon':'old'};v['crafts']={'staff':3};v['weeklySkillDays']={day:{'lets_talk':{'spell':{'attempts':5,'correct':1},'listening':{'attempts':5,'correct':0},'dictation':{'attempts':6,'correct':0},'vocab':{'attempts':4,'correct':2}},'studio':{'reading':{'attempts':4,'correct':1}}}}
   p.evaluate('([key,state])=>localStorage.setItem(key,JSON.stringify(state))',[key,state]);load(p);login(p,a)
   new=stored(p)[a];assert new['v3']['gear']['old']['quality']==2 and new['v3']['gear']['epic']['quality']==3 and new['gold']==500 and new['v3']['mats']==v['mats']
   assert 'priority-mission' in flag(p,'spell') and 'priority-mission' in flag(p,'vocab')
   assert 'priority-mission' not in flag(p,'listening') and 'priority-mission' not in flag(p,'dictation')
   assert p.locator('#learningPriorityHome [data-priority-mode=spell]').is_visible()
   p.locator('#courseSelect').select_option('studio');assert 'priority-mission' in flag(p,'reading') and 'priority-mission' not in flag(p,'spell')
   p.locator('#courseSelect').select_option('lets_talk');tab(p,'gear')
   assert p.locator('#gearOwned .v3-quality').first.inner_text()=='珍品 +4'
   assert '必升珍品' in p.locator('[data-act=upgrade][data-key=fresh]').inner_text()
   assert '鍛造保底：再 1 次' in p.locator('#gearContent article').filter(has_text='丹霞杖').inner_text()
   p.locator('[data-act=upgrade][data-key=fresh]').click();p.wait_for_function("(x)=>JSON.parse(localStorage.getItem(x[0]))[x[1]].v3.gear.fresh.up===4",arg=[key,a])
   after=stored(p)[a];assert after['v3']['gear']['fresh']=={'recipe':'staff','quality':2,'up':4};assert after['gold']==435 and after['v3']['mats']['ore']==55 and after['v3']['mats']['silk']==56 and after['v3']['crafts']['staff']==3
   assert_overflow(p);tab(p,'report');assert p.locator('#reportContent [data-priority-course=lets_talk] [data-priority-mode=spell]').is_visible();assert p.locator('#reportContent [data-priority-mode=listening]').count()==0
   assert_overflow(p);p.screenshot(path=str(root/'tests'/f'priority-gear-{width}.png'),full_page=True)
   p.locator('#logoutBtn').click();load(p);login(p,a);assert stored(p)[a]['v3']['gear']['fresh']['quality']==2
   p.locator('#logoutBtn').click();login(p,b);assert p.locator('#learningPriorityHome [data-priority-mode]').count()==0
   p.locator('#logoutBtn').click();p.locator('#parentOpenBtn').click();p.locator('#parentPinInput').fill('7391');p.on('dialog',lambda d:d.accept());p.locator('#parentUnlockBtn').click();p.locator('#parentControls').wait_for(state='visible')
   cards=p.locator('#parentChildren > article');assert cards.nth(0).locator('[data-priority-course=lets_talk] [data-priority-mode=spell]').is_visible();assert cards.nth(1).locator('[data-priority-mode]').count()==0
   assert_overflow(p);assert not errors and not blocked,(errors,blocked);ctx.close()
   print(f'PASS {width}px login repair, fourth strengthen, cost, refresh, course and role priority, audio exclusion, parent report, no overflow',flush=True)
  browser.close()
finally:server.shutdown()

"""Isolated localhost DOM / mobile test. No real Firebase, no real player data, mock local speech."""
from pathlib import Path
from datetime import datetime, timezone
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
from playwright.sync_api import sync_playwright
import json, os
root=Path(__file__).resolve().parent.parent
fixture=(root/'tests/SYNTHETIC_ONLY_weekend_boss.json').read_bytes()
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
origin=f'http://127.0.0.1:{server.server_port}/'
count=0
def ok(s):
    global count;count+=1;print('PASS '+s,flush=True)
try:
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or '/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage','--disable-background-networking'])
  for width,height in [(1366,900),(390,844)]:
   ctx=browser.new_context(viewport={'width':width,'height':height},timezone_id='America/Los_Angeles')
   blocked=[];errors=[]
   def route(r):
    if r.request.url.startswith(origin+'questions.json'):r.fulfill(status=200,body=fixture,content_type='application/json')
    elif r.request.url.startswith(origin):r.continue_()
    else:blocked.append(r.request.url);r.abort()
   ctx.route('**/*',route)
   page=ctx.new_page()
   page.on('pageerror',lambda e:errors.append(str(e)))
   page.clock.install(time=datetime(2026,12,26,10,tzinfo=timezone.utc))
   page.goto(origin+'index.html?demo=1')
   page.wait_for_function("document.getElementById('bankLabel').textContent.includes('已載入題庫')")
   page.locator('[data-local-player="ha_qiu_you"]').click()
   page.locator('#mainTabs').wait_for(state='visible')
   page.locator('[data-tab=raid]').click()
   panel=page.locator('#weekendBoss')
   panel.wait_for();assert '先完成此教材' in panel.inner_text()
   assert '赤霄龍王' in page.locator('#raidContent').inner_text()
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
   panel.locator('[data-act=wb_academy]').click()
   page.locator('#weekendChallenge').wait_for(state='visible')
   page.locator('[data-act=wc_review]').click()
   for _ in range(7):
    page.locator('[data-act=wc_choice]').first.click();page.locator('[data-act=review_next]').click()
   page.locator('[data-act=wc_fallback]').click();page.locator('[data-act=wc_choice]').first.click();page.locator('[data-act=review_next]').click()
   while page.locator('[data-act=wc_add]').count():page.locator('[data-act=wc_add]').first.click()
   page.locator('[data-act=wc_order]').click();page.locator('[data-act=review_next]').click()
   page.locator('[data-act=wc_fallback]').click();page.locator('[data-act=wc_hide]').click()
   page.locator('#wcTyped').fill('synthetic answer');page.locator('[data-act=wc_typed]').click();page.locator('[data-act=review_next]').click()
   page.locator('[data-act=wc_finish]').click()
   page.locator('[data-tab=raid]').click()
   panel.locator('[data-act=wb_start]').click()
   for _ in range(3):
    panel.locator('[data-act=wb_choice]').first.click();page.locator('[data-act=review_next]').click()
   assert 'There is a yellow pencil on the desk.' not in panel.inner_text()
   panel.locator('[data-act=wb_fallback]').click()
   assert 'There is a yellow pencil on the desk.' in panel.inner_text()
   panel.locator('[data-act=wb_choice]').first.click();page.locator('[data-act=review_next]').click()
   while panel.locator('[data-act=wb_add]').count():panel.locator('[data-act=wb_add]').first.click()
   panel.locator('[data-act=wb_order]').click();page.locator('[data-act=review_next]').click();panel.locator('[data-act=wb_choice]').first.click();page.locator('[data-act=review_next]').click()
   panel.locator('[data-act=wb_finish]').click()
   assert '等待同伴完成' in panel.inner_text()
   assert panel.locator('[data-act=wb_claim]').count()==0
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
   assert not errors and not blocked,(errors,blocked)
   page.screenshot(path=str(root/'tests'/f'boss_{width}.png'),full_page=True)
   ok(f'{width}px actual DOM: gate, weekly completion, new six-stage item flow, no one-person reward, no overflow/network')
   ctx.close()
  browser.close()
finally:server.shutdown()
print(f'RESULT {count} actual browser checks passed')

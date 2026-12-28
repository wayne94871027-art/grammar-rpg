"""Actual DOM test using only localhost, synthetic fixture, local trial profiles.
Requires installed Chromium; speech is mocked, not real sound validation."""
from pathlib import Path
from datetime import datetime, timezone
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
from playwright.sync_api import sync_playwright
import os, json
root=Path(__file__).resolve().parent.parent
fixture=(root/'tests/SYNTHETIC_ONLY_weekend_challenge.json').read_bytes()
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
origin=f'http://127.0.0.1:{server.server_port}/'
try:
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None,args=['--no-sandbox','--disable-dev-shm-usage','--disable-background-networking'])
  for width,height in [(1366,900),(390,844)]:
   ctx=browser.new_context(viewport={'width':width,'height':height},timezone_id='America/Los_Angeles')
   errors=[];external=[]
   def route(r):
    if r.request.url.startswith(origin+'questions.json'):r.fulfill(status=200,body=fixture,content_type='application/json')
    elif r.request.url.startswith(origin):r.continue_()
    else:external.append(r.request.url);r.abort()
   ctx.route('**/*',route)
   page=ctx.new_page()
   page.on('pageerror',lambda e: errors.append(str(e)))
   page.clock.install(time=datetime(2026,12,26,10,tzinfo=timezone.utc))
   page.add_init_script("""Object.defineProperty(window,'speechSynthesis',{value:{getVoices:()=>[],cancel(){},speak(){throw Error('should not speak')}}});""")
   page.goto(origin+'index.html?demo=1')
   page.wait_for_function("document.getElementById('bankLabel').textContent.includes('已載入題庫')")
   page.locator('[data-local-player]').first.click()
   page.locator('[data-tab=academy]').click()
   panel=page.locator('#weekendChallenge')
   panel.get_by_text('已閱讀重點及個人錯題解析',exact=True).click()
   page.locator('[data-act=wc_choice]').nth(1).click()
   panel.get_by_text('已完成 1 / 10',exact=True).wait_for()
   page.clock.set_fixed_time(datetime(2026,12,27,10,tzinfo=timezone.utc))
   page.reload();page.wait_for_function("document.getElementById('bankLabel').textContent.includes('已載入題庫')")
   # local role may be logged out on reload; choose it if necessary
   if not page.locator('#mainTabs').is_visible():page.locator('[data-local-player]').first.click()
   page.locator('[data-tab=academy]').click()
   panel.get_by_text('已完成 1 / 10',exact=True).wait_for()
   for i in range(6):
    page.locator('[data-act=wc_choice]').first.click();page.locator('[data-act=review_next]').click()
   assert 'The pretend kite is purple.' not in panel.inner_text()
   panel.get_by_text('改用無音替代',exact=True).click()
   assert 'The pretend kite is purple.' in panel.inner_text()
   page.locator('[data-act=wc_choice]').first.click();page.locator('[data-act=review_next]').click()
   # UI order uses tokens, not text injection
   for word in ['The','paper','bird','flies','slowly.']:
    panel.locator('[data-act=wc_add]').filter(has_text=word).first.click()
   panel.get_by_text('送出句子',exact=True).click();page.locator('[data-act=review_next]').click()
   panel.get_by_text('改用無音替代',exact=True).click()
   panel.get_by_text('遮住句子，開始輸入',exact=True).click()
   page.locator('#wcTyped').fill('A toy train rolls home.')
   panel.get_by_text('送出句子',exact=True).click();page.locator('[data-act=review_next]').click()
   panel.get_by_text('已看完錯題解析，完成本週修行',exact=True).click()
   panel.get_by_text('本週綜合修行已完成 · 週末活動資格已取得',exact=True).wait_for()
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
   assert not external and not errors,(external,errors)
   page.screenshot(path=str(root/'tests'/f'weekend_{width}.png'),full_page=True)
   print(f'PASS {width}px actual DOM flow, reload, fallback, unlock and no overflow',flush=True)
   ctx.close()
  browser.close()
finally: server.shutdown()

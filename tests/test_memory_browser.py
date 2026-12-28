"""Chromium acceptance; real bank as read-only question source, only isolated demo profiles."""
from pathlib import Path
from datetime import datetime,timezone
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
from playwright.sync_api import sync_playwright
import json,os,copy
root=Path(__file__).resolve().parent.parent
bank=json.loads((root/'questions.json').read_text())
day='2026-12-28'
q=next(d for d in bank['days'] if d['id']==day)['questions']
studio=next(d for d in bank['tracks']['studio']['days'] if d['id']==day)['questions']
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
origin=f'http://127.0.0.1:{server.server_port}/'
key='ink-quest-local-v2';a='ha_qiu_you';b='dong_dong_fei_long'
def stored(page):return page.evaluate('(k)=>JSON.parse(localStorage.getItem(k)||"{}")',key)
def time(d):return datetime.fromisoformat(d+'T09:00:00+00:00')
def enter(page,role):
 page.locator(f'[data-local-player="{role}"]').click()
 page.locator('#mainTabs').wait_for(state='visible')
 page.locator('[data-tab=battle]').click()
def load(page):
 page.goto(origin+'index.html?demo=1');page.wait_for_function("document.getElementById('bankLabel').textContent.includes('已載入題庫')")
def pick(page,question,correct=True):
 card=page.locator('.question-card');card.wait_for()
 assert question['prompt'] in card.inner_text(),(question['prompt'],card.inner_text())
 idx=question['options'].index(question['answer']) if correct else next(i for i,x in enumerate(question['options']) if x!=question['answer'])
 button=card.locator('[data-act=answer]').nth(idx);token=button.get_attribute('data-key');button.click()
 gate=page.locator('#answerReview');gate.wait_for()
 assert question['prompt'] in gate.inner_text()
 assert gate.locator('.ar-card').first.locator('.ar-option').count()==4
 before=stored(page);gate.locator('[data-act=review_next]').click();assert stored(page)==before
 return token
def economic(p):
 v=p['v3'];return {k:p.get(k) for k in ['score','gold','dailyProgress','revenge','mastered','inventory','ownedGear','town']}|{'v3':{k:v.get(k) for k in ['xp','health','energy','mats','hunt','gear','pets','kills','raid','attemptedVariants','days']}}
def report(page):
 page.locator('[data-tab=report]').click()
 return page.locator('#reportContent .memory-panel')
def mission(page):return page.locator('[data-act=start][data-key=memory]')
count=0
def passed(s):
 global count;count+=1;print('PASS '+s,flush=True)
try:
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None,args=['--no-sandbox','--disable-dev-shm-usage','--disable-background-networking'])
  for width,height in [(1366,900),(390,844)]:
   ctx=browser.new_context(viewport={'width':width,'height':height},timezone_id='America/Los_Angeles')
   blocked=[];errors=[]
   def route(r):
    if r.request.url.startswith(origin):r.continue_()
    else:blocked.append(r.request.url);r.abort()
   ctx.route('**/*',route);page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)))
   page.clock.set_fixed_time(time(day));load(page);enter(page,a)
   page.locator('#daySelect').select_option(page.locator('#daySelect option').filter(has_text='12/28').get_attribute('value'))
   page.locator('#startDayBtn').click();pick(page,q[0],False);pick(page,q[1],True)
   assert '0 題到期' in mission(page).inner_text()
   page.locator('#courseSelect').select_option('studio')
   page.locator('#daySelect').select_option(page.locator('#daySelect option').filter(has_text='12/28').get_attribute('value'))
   page.locator('#startDayBtn').click();pick(page,studio[0],True)
   assert '0 題到期' in mission(page).inner_text()
   orig=stored(page)[a]['dailyProgress'];page.locator('#logoutBtn').click()
   page.clock.set_fixed_time(time('2026-12-29'));load(page);enter(page,a)
   assert '2 題到期' in mission(page).inner_text()
   page.locator('#courseSelect').select_option('studio');assert '1 題到期' in mission(page).inner_text()
   page.locator('#courseSelect').select_option('lets_talk')
   mission(page).click()
   # Starting an optional run can change only its own run/revision; answer must not change economy.
   # dayRecord migration can add a zero-value display date on start; baseline taken after start.
   # Snapshot actual persistent state before any answer, after the runtime has saved the start.
   page.locator('.question-label').wait_for();assert page.locator('.question-label').inner_text()=='間隔複習'
   assert q[0]['grammar'] not in page.locator('.question-label').inner_text()
   before=stored(page)[a];old=pick(page,q[0]['twin'],False);after=stored(page)[a]
   assert economic(after)==economic(before),(economic(after),economic(before))
   assert after['v3']['memoryReviews'][q[0]['id']]['next']=='2026-12-30'
   assert after['dailyProgress']==orig
   snapshot=stored(page)
   page.evaluate("""key=>{const btn=document.createElement('button');btn.dataset.act='answer';btn.dataset.key=key;document.body.append(btn);btn.click();btn.remove()}""",old)
   assert stored(page)==snapshot
   pick(page,q[1]['twin'],True)
   final=stored(page)[a];assert final['v3']['memoryReviews'][q[1]['id']]['next']=='2027-01-01'
   assert final['v3']['memoryDays']['2026-12-29']['lets_talk']=={'attempts':2,'correct':1}
   assert final['dailyProgress']==orig and economic(final)==economic(before)
   assert '0 題到期' in mission(page).inner_text()
   passed(f'{width}px Taiwan due date, course separation, correct/wrong twin, stale replay, no rewards or changed first answers')
   r=report(page);r.wait_for();text=r.inner_text()
   assert '每日首答：1/2 · 間隔複習：1/2' in text and '每日首答：1/1 · 間隔複習：尚無紀錄' in text
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
   page.screenshot(path=str(root/'tests'/f'memory-report-{width}.png'),full_page=True)
   # Resume next day; absent staged review remains due, not auto-failed.
   page.locator('#logoutBtn').click();page.clock.set_fixed_time(time('2026-12-31'));load(page);enter(page,a)
   assert '1 題到期' in mission(page).inner_text()
   page.locator('#courseSelect').select_option('studio');assert '1 題到期' in mission(page).inner_text()
   page.locator('#logoutBtn').click();enter(page,b)
   assert '0 題到期' in mission(page).inner_text() and not page.locator('#courseSelect option[value=studio]').count()
   assert '每日首答：尚無紀錄 · 間隔複習：尚無紀錄' in report(page).inner_text()
   assert stored(page)[a]['v3']['memoryDays']['2026-12-29']['lets_talk']['attempts']==2
   passed(f'{width}px weekly first/review accuracy separated, reload/overdue preserved and sibling isolated')
   page.locator('#logoutBtn').click()
   page.locator('#parentOpenBtn').click();page.locator('#parentPinInput').wait_for()
   assert not page.locator('#parentControls').is_visible()
   # Local isolated trial only — synthetic demo parent PIN; never a real family secret.
   page.on('dialog',lambda d:d.accept())
   page.locator('#parentPinInput').fill('7391');before=stored(page)
   page.locator('#parentUnlockBtn').click();page.locator('#parentControls').wait_for(state='visible')
   cards=page.locator('#parentChildren .memory-panel');assert cards.count()==2
   assert '每日首答：1/2 · 間隔複習：1/2' in cards.nth(0).inner_text()
   assert '每日首答：尚無紀錄 · 間隔複習：尚無紀錄' in cards.nth(1).inner_text()
   assert stored(page)==before
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
   page.screenshot(path=str(root/'tests'/f'memory-parent-{width}.png'),full_page=True)
   assert not errors and not blocked,(errors,blocked)
   passed(f'{width}px separate demo parent authentication, read-only weekly per child, no overflow or external requests')
   ctx.close()
  browser.close()
finally:server.shutdown()
print(f'RESULT {count} spaced-review browser checks passed')

/* Exact candidate functions, synthetic profiles only, no real DB or credentials. */
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path');
const root=path.resolve(__dirname,'..'),html=fs.readFileSync(path.join(root,'index.html'),'utf8'),bank=JSON.parse(fs.readFileSync(path.join(root,'questions.json'),'utf8'));
let count=0;
const pass=(name,fn)=>{fn();console.log('PASS '+name);count++};
const s=html.slice(html.indexOf('const MEMORY_INTERVALS='),html.indexOf('function candidateRefs('));
const courseDataset=(data,key)=>key==='studio'?data.tracks?.studio||{days:[]}:data;
const allowedCourses=id=>id==='a'?['lets_talk','studio']:['lets_talk'];
const shift=(date,offset)=>{const d=new Date(date+'T12:00:00Z');d.setUTCDate(d.getUTCDate()+offset);return d.toISOString().slice(0,10)};
const ctx=vm.createContext({Date,Intl,Number,JSON,Array,Map,Set,Math,Object,console,courseDataset,allowedCourses,academyDateShift:shift,academyCalendarDate:s=>typeof s==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(s)&&!Number.isNaN(+new Date(s+'T12:00:00Z'))&&shift(s,0)===s,TAIPEI_TODAY:()=> '2026-12-29'});
vm.runInContext(s,ctx);
const {memoryPlan:plan,memoryAnswer:answer,memoryWeekly:weekly,memoryDate:date}=ctx;
const day='2026-12-28', start=Date.parse('2026-12-28T15:59:59Z'),d=bank.days.find(d=>d.id===day),q=d.questions[0],q2=d.questions[1],adv=bank.tracks.studio.days.find(d=>d.id===day).questions[0],it={q,src:q.twin,ref:{day,q:q.id,variant:'twin'}};
const make=(correct=false)=>({score:42,gold:70,_rev:9,_resetEpoch:2,dailyProgress:{[day]:{answers:{[q.id]:{firstCorrect:correct,lastAt:start,course:'lets_talk'}}}},revenge:{[q.id]:{day,unlockAt:start+86400000}},v3:{schema:3,mats:{wood:7},gear:{a:{quality:3}},pets:{a:{level:4}},hunt:{hp:88,armor:12},xp:77,raid:{abc:{damage:10}},days:{}}});
const plain=x=>JSON.parse(JSON.stringify(x));
const keys=x=>JSON.stringify(x);
pass('Taiwan UTC midnight boundary, old record anchor, read-only lazy migration',()=>{
 let p=make();assert.equal(date(start),day);assert.equal(date(start+1000),'2026-12-29');assert.equal(plan(bank,p,'a','lets_talk',day).items[0].due,false);
 const before=keys(p);const x=plan(bank,p,'a','lets_talk','2026-12-29').items[0];assert.equal(x.next,'2026-12-29');assert.equal(x.due,true);assert.equal(x.ref.variant,'twin');assert.equal(keys(p),before);
 delete p.dailyProgress[day].answers[q.id].lastAt;assert.equal(plan(bank,p,'a','lets_talk','2026-12-29').items[0].due,true);
});
pass('successive 1/3/7/14/30 day intervals cross month/year, no early attempt',()=>{
 let p=make(true),now='2026-12-29';
 for(const [i,delay] of [3,7,14,30,0].entries()){
  assert.equal(answer(bank,p,'a','lets_talk',it,true,now).blocked,undefined);
  const state=p.v3.memoryReviews[q.id];assert.equal(state.step,i+1);
  if(delay){assert.equal(state.next,shift(now,delay));assert.equal(answer(bank,p,'a','lets_talk',it,true,now).blocked,true);now=state.next;}
  else{assert.equal(state.next,'');assert.equal(plan(bank,p,'a','lets_talk','2028-01-01').items[0].complete,true);assert.equal(answer(bank,p,'a','lets_talk',it,true,'2028-01-01').blocked,true);}
 }
 assert.equal(p.v3.memoryReviews[q.id].attempts,5);
});
pass('miss resets interval; absence can be made up without retroactive credit or loss',()=>{
 let p=make(),now='2027-01-10';assert.equal(plan(bank,p,'a','lets_talk',now).items[0].due,true);
 assert.equal(answer(bank,p,'a','lets_talk',it,true,now).blocked,undefined);
 now='2027-01-20';answer(bank,p,'a','lets_talk',it,false,now);
 assert.equal(p.v3.memoryReviews[q.id].step,0);assert.equal(p.v3.memoryReviews[q.id].next,'2027-01-21');
 assert.equal(p.v3.memoryDays[now].lets_talk.correct,0);assert.equal(plan(bank,p,'a','lets_talk','2027-01-20').items[0].due,false);
});
pass('first-answer truth preserved; reward, XP, inventory, combat, raids, legacy revenge, other data unchanged',()=>{
 let p=make(),before=plain(p);answer(bank,p,'a','lets_talk',it,true,'2026-12-29');
 delete p.v3.memoryReviews;delete p.v3.memoryDays;assert.deepEqual(p,before);
});
pass('role/course separation and no unattempted or future-source review',()=>{
 let p=make();p.dailyProgress[day].answers[adv.id]={firstCorrect:true,lastAt:start,course:'studio'};
 const future=bank.days.find(d=>d.id==='2026-12-30'),futureQ=future.questions[0];
 p.dailyProgress[future.id]={answers:{[futureQ.id]:{firstCorrect:false,lastAt:start}}};
 assert.equal(plan(bank,p,'a','lets_talk','2026-12-29').items.length,1);assert.equal(plan(bank,p,'a','studio','2026-12-29').items.length,1);
 assert.equal(plan(bank,p,'b','studio','2026-12-29').items.length,0);assert.equal(plan(bank,make(),'b','lets_talk','2026-12-29').items.length,1);
 assert.equal(answer(bank,p,'b','studio',it,true,'2026-12-29').blocked,true);
 assert.equal(answer(bank,p,'a','studio',it,true,'2026-12-29').blocked,true);
});
pass('incorrect first answer and correct first answer both scheduled; due prioritizes errors',()=>{
 let p=make(true);p.dailyProgress[day].answers[q2.id]={firstCorrect:false,lastAt:start};
 assert.equal(plan(bank,p,'a','lets_talk','2026-12-29').items[0].ref.q,q2.id);
});
pass('changed source or twin freezes schedule without overwriting historical records',()=>{
 let p=make(),changed=plain(bank);p.dailyProgress[day].answers[q.id].review={v:1,id:q.id,day,course:'lets_talk',prompt:q.prompt,answer:q.answer,options:q.options};
 changed.days.find(x=>x.id===day).questions[0].prompt+=' changed';
 assert.equal(plan(changed,p,'a','lets_talk','2026-12-29').paused,1);assert.equal(plan(changed,p,'a','lets_talk','2026-12-29').items.length,0);
 answer(bank,p,'a','lets_talk',it,true,'2026-12-29');
 const saved=keys(p);changed=plain(bank);changed.days.find(x=>x.id===day).questions[0].twin.prompt+=' changed';
 assert.equal(plan(changed,p,'a','lets_talk','2027-01-02').paused,1);assert.equal(answer(changed,p,'a','lets_talk',it,true,'2027-01-02').blocked,true);assert.equal(keys(p),saved);
});
pass('weekly first-answer and review accuracy split, correct role/course and date, no missing day penalty',()=>{
 let p=make();answer(bank,p,'a','lets_talk',it,true,'2026-12-29');
 p.dailyProgress[day].answers[adv.id]={firstCorrect:true,lastAt:start,course:'studio'};
 const s=weekly(bank,p,'a','lets_talk',day,'2026-12-29');
 assert.deepEqual([s.first,s.right,s.review,s.reviewRight],[1,0,1,1]);assert.equal(s.weak[0].wrong,1);
 const t=weekly(bank,p,'a','studio',day,'2026-12-29');assert.deepEqual([t.first,t.right,t.review],[1,1,0]);
 assert.equal(weekly(bank,p,'b','studio',day,'2026-12-29').first,0);
 assert.equal(weekly(bank,p,'a','lets_talk','2027-01-04','2027-01-06').first,0);
});
pass('new reset generation starts empty, previous profile preserved',()=>{
 const p=make();answer(bank,p,'a','lets_talk',it,true,'2026-12-29');
 const reset={_resetEpoch:3,dailyProgress:{},v3:{schema:3}};
 assert.equal(plan(bank,reset,'a','lets_talk','2027-01-05').items.length,0);
 assert.equal(p.v3.memoryReviews[q.id].attempts,1);
});
pass('actual latest bank has 103 unique IDs, ten per complete course day, future excluded by plan',()=>{
 let ids=new Set(),n=0;
 for(const ds of [bank,bank.tracks.studio])for(const d of ds.days){assert.equal(d.questions.length,d.id==='2026-12-24'?3:10);for(const q of d.questions){assert(!ids.has(q.id));ids.add(q.id);assert.equal(q.options.length,4);assert(q.options.includes(q.answer));n++;}}
 assert.equal(n,103);
});
async function cas(){
 // Execute exact existing saveProfile with mocked RTDB CAS; two devices use the same revision,
 // only the first transaction can commit, including the schedule and stats atomically.
 const saveCode=html.slice(html.indexOf('    async function saveProfile('),html.indexOf('    window.addEventListener("unhandledrejection"'));
 let server=make(),writes=0,snapshot=()=>({exists:()=>true,val:()=>plain(server)});
 const firebase={ref:(_,k)=>{assert.equal(k,'players/a');return k},db:{},runTransaction:async(ref,up)=>{const n=up(plain(server));if(!n)return{committed:false,snapshot:snapshot()};server=n;writes++;return{committed:true,snapshot:snapshot()}}};
 const device=()=>{const c=vm.createContext({currentUser:{id:'a'},saving:false,cloudMode:true,cloudReady:true,firebase,profiles:{},applyPlayersSnapshot(){},renderAll(){},renderPlayerBar(){}});vm.runInContext(saveCode,c);return c.saveProfile};
 const a=plain(server),b=plain(server);answer(bank,a,'a','lets_talk',it,true,'2026-12-29');answer(bank,b,'a','lets_talk',it,false,'2026-12-29');
 await device()(a);await assert.rejects(device()(b),/另一台裝置/);assert.equal(writes,1);assert.equal(server.v3.memoryDays['2026-12-29'].lets_talk.attempts,1);assert.equal(server.v3.memoryReviews[q.id].lastCorrect,true);
 const stale=plain(server);server._rev++;server._resetEpoch++;
 await assert.rejects(device()(stale),/另一台裝置/);assert.equal(writes,1);
 console.log('PASS actual saveProfile mock CAS: duplicate cross-device write rejected; reset generation rejected');count++;
}
cas().then(()=>console.log('RESULT '+count+' model checks passed')).catch(e=>{console.error(e);process.exitCode=1});

/* Exact candidate functions. All profiles and submissions are synthetic. */
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path');
const root=path.dirname(__dirname),html=fs.readFileSync(path.join(root,'index.html'),'utf8');
const bank=JSON.parse(fs.readFileSync(path.join(root,'questions.json'),'utf8'));
const shift=(d,n)=>{const x=new Date(d+'T12:00:00Z');x.setUTCDate(x.getUTCDate()+n);return x.toISOString().slice(0,10)};
const dateOk=d=>typeof d==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(d)&&!Number.isNaN(+new Date(d+'T12:00:00Z'))&&shift(d,0)===d;
const weekKey=d=>shift(d,-((new Date(d+'T12:00:00Z').getUTCDay()+6)%7));
const ctx=vm.createContext({Date,Intl,console,allowedCourses:id=>id==='a'?['lets_talk','studio']:['lets_talk'],academyCalendarDate:dateOk,academyDateShift:shift,weekKey,TAIPEI_TODAY:()=> '2026-12-30',adventure:p=>p.v3,currentUser:{id:'a'},esc:String});
vm.runInContext(html.slice(html.indexOf('function memoryDate('),html.indexOf('function memorySource('))+'\n'+html.slice(html.indexOf('const WEEK_SKILL_MODES='),html.indexOf('function memoryPanel('))+'\n'+html.slice(html.indexOf('function storeReview('),html.indexOf('function dailyReviewRows(')),ctx);
const {recordWeeklySkill:record,weeklySkillReport:report,storeReview:store}=ctx;
const modes=['vocab','listening','reading','spell','order','dictation'],extra=['review','revenge','raid'];
const day='2026-12-28',utc='2026-12-28T15:59:59.000Z',time=Date.parse(utc);
const q=bank.days.find(d=>d.id===day).questions,studio=bank.tracks.studio.days.find(d=>d.id===day).questions;
function snap(mode='spell',i=0,opt={}){const course=opt.course||'lets_talk';return {v:1,id:(course==='studio'?studio:q)[i%10].id,day,course,mode,variant:extra.includes(mode)||mode==='memory'?'twin':mode==='daily'?'base':mode,correct:i%2===0,at:time+i,...opt}}
const make=()=>({_rev:2,_resetEpoch:1,score:88,gold:19,dailyProgress:{},v3:{schema:3,gear:{rare:{quality:3}},pets:{fox:{level:3}},mats:{ore:5},hunt:{hp:22,armor:9},xp:65,raid:{},days:{}}});
const plain=x=>JSON.parse(JSON.stringify(x));let n=0;
function pass(name,f){f();console.log('PASS '+name);n++}
function totals(p,course='lets_talk',week=day,today='2026-12-30',id='a'){return report(p,id,course,week,today)}
pass('all six skills and three other reviews from accepted snapshots; first and spaced review excluded; no economy changes',()=>{
 const p=make(),before=plain(p);
 for(const m of [...modes,...extra])for(let i=0;i<3;i++)store(p,snap(m,i));
 store(p,snap('memory'));store(p,snap('daily'));
 const s=totals(p);for(const m of [...modes,...extra]){assert.equal(s.totals[m].attempts,3);assert.equal(s.totals[m].correct,2)}
 assert.equal(s.legacy,0);assert.equal(s.focus.length,2);
 assert.equal(p.v3.answerReviewHistory.filter(x=>x.weeklySkillV===1).length,27);
 assert(!p.v3.answerReviewHistory.find(x=>x.mode==='memory').weeklySkillV);
 delete p.v3.weeklySkillDays;delete p.v3.answerReviewHistory;assert.deepEqual(plain(p),before)
});
pass('Taiwan midnight and cross-year week; source after actual day, future and non-Monday rejected',()=>{
 const p=make();
 assert(record(p,'a',snap('order',0,{at:Date.parse('2026-12-27T15:59:59Z')}))===false); // Taipei Sunday before source
 assert(record(p,'a',snap('order',0,{at:time})));
 assert(record(p,'a',snap('order',1,{at:time+1000})));
 assert(record(p,'a',snap('order',2,{at:Date.parse('2027-01-03T16:00:00Z')}),'2027-01-04'));
 assert.equal(totals(p).totals.order.attempts,2);
 assert.equal(totals(p,'lets_talk','2027-01-04','2027-01-04').totals.order.attempts,1);
 assert.equal(totals(p,'lets_talk','2026-12-29').totals.order.attempts,0);
 assert.equal(totals(p,'lets_talk',day,'2026-12-28').totals.order.attempts,1);
 assert.equal(totals(p,'lets_talk','2027-01-04','2027-01-03').totals.order.attempts,0)
});
pass('course and role isolation; wrong course ID, mismatched variant, non-boolean and future snapshots refused',()=>{
 const p=make();assert(record(p,'a',snap('vocab',0,{course:'studio'})));assert(record(p,'a',snap('vocab',0)));
 assert(!record(p,'b',snap('vocab',2,{course:'studio'})));assert(!record(p,'a',snap('vocab',1,{id:studio[0].id})));
 assert(!record(p,'a',snap('vocab',1,{variant:'spell'})));assert(!record(p,'a',snap('vocab',1,{correct:1})));
 assert(!record(p,'a',snap('vocab',1,{day:'2027-01-01'})));
 assert.equal(totals(p,'studio').totals.vocab.attempts,1);assert.equal(totals(p).totals.vocab.attempts,1);
 assert.equal(totals(p,'studio',day,'2026-12-30','b').totals.vocab.attempts,0);
 assert.equal(totals(make()).totals.vocab.attempts,0)
});
pass('old snapshot lower bound, duplicate snapshot ignored and marked new snapshot not recounted; old combined count left unassigned',()=>{
 const p=make(),old=snap('spell',0,{correct:false}),oldStudio=snap('spell',1,{course:'studio'});
 p.v3.answerReviewHistory=[old,plain(old),oldStudio,snap('spell',1,{day:'2027-01-01'}),snap('memory')];
 store(p,snap('spell',2));p.v3.days[day]={skills:{spell:{attempts:5,correct:2}}};
 const before=plain(p),s=totals(p);assert.equal(s.totals.spell.attempts,2);assert.equal(s.totals.spell.correct,1);assert.equal(s.legacy,1);assert.equal(s.unassigned,2);
 assert.equal(totals(p,'studio').totals.spell.attempts,1);assert.deepEqual(plain(p),before);
 assert(!record(p,'a',p.v3.answerReviewHistory.at(-1)));assert.deepEqual(plain(p),before);
});
pass('durable new aggregates survive 80-snapshot history eviction; no false zero or reward; reset has empty report',()=>{
 const p=make();store(p,snap('spell',0));
 for(let i=0;i<85;i++)store(p,snap('listening',i,{at:time+100000+i,correct:true}));
 assert.equal(p.v3.answerReviewHistory.length,80);assert.equal(totals(p).totals.spell.attempts,1);
 assert.equal(totals(p).totals.listening.attempts,85);
 assert.equal(totals(make()).totals.spell.attempts,0);assert.equal(p.score,88);
});
pass('weakness requires three observations and errors, ranks by wrong rate; invalid aggregate ignored without repair',()=>{
 const p=make();for(let i=0;i<2;i++)store(p,snap('vocab',i,{correct:false}));
 for(let i=0;i<5;i++){store(p,snap('spell',i,{correct:i===0}));store(p,snap('listening',i,{correct:i<2}));store(p,snap('order',i,{correct:true}));}
 assert.deepEqual(Array.from(totals(p).focus),['spell','listening']);
 p.v3.weeklySkillDays[day].lets_talk.reading={attempts:1,correct:9};
 const before=plain(p);assert(!record(p,'a',snap('reading')));assert.equal(totals(p).totals.reading.attempts,0);assert.deepEqual(plain(p),before)
});
async function cas(){
 const saveCode=html.slice(html.indexOf('    async function saveProfile('),html.indexOf('    window.addEventListener("unhandledrejection"'));
 let server=make(),writes=0,snapshot=()=>({exists:()=>true,val:()=>plain(server)});
 const firebase={ref:(_,k)=>{assert.equal(k,'players/a');return k},db:{},runTransaction:async(ref,up)=>{const n=up(plain(server));if(!n)return{committed:false,snapshot:snapshot()};server=n;writes++;return{committed:true,snapshot:snapshot()}}};
 const device=()=>{const c=vm.createContext({currentUser:{id:'a'},saving:false,cloudMode:true,cloudReady:true,firebase,profiles:{},applyPlayersSnapshot(){},renderAll(){},renderPlayerBar(){}});vm.runInContext(saveCode,c);return c.saveProfile};
 const a=plain(server),b=plain(server);store(a,snap('dictation',0));store(b,snap('dictation',0,{correct:false}));
 await device()(a);await assert.rejects(device()(b),/另一台裝置/);assert.equal(writes,1);
 assert.equal(totals(server).totals.dictation.attempts,1);assert.equal(totals(server).totals.dictation.correct,1);
 const stale=plain(server);store(stale,snap('spell',2));server._rev++;server._resetEpoch++;
 await assert.rejects(device()(stale),/另一台裝置/);assert.equal(writes,1);
 console.log('PASS same revision concurrent answer keeps one weekly increment; stale reset generation rejected');n++;
}
cas().then(()=>console.log('RESULT '+n+' weekly skill model checks passed')).catch(e=>{console.error(e);process.exitCode=1});

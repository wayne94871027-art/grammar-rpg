const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path');
const root=path.dirname(__dirname),html=fs.readFileSync(path.join(root,'index.html'),'utf8'),bank=JSON.parse(fs.readFileSync(path.join(root,'questions.json'),'utf8'));
const shift=(d,n)=>{const x=new Date(d+'T12:00:00Z');x.setUTCDate(x.getUTCDate()+n);return x.toISOString().slice(0,10)};
const dateOk=d=>typeof d==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(d)&&!Number.isNaN(+new Date(d+'T12:00:00Z'))&&shift(d,0)===d;
const ctx=vm.createContext({Date,Intl,console,allowedCourses:id=>id==='a'?['lets_talk','studio']:['lets_talk'],academyCalendarDate:dateOk,academyDateShift:shift,weekKey:d=>shift(d,-((new Date(d+'T12:00:00Z').getUTCDay()+6)%7)),TAIPEI_TODAY:()=> '2027-01-04',adventure:p=>p.v3,currentUser:{id:'a'},esc:String,fullBank:bank,COURSE_NAMES:{lets_talk:'大家說英語',studio:'空中英語教室'},courseDataset:(d,k)=>k==='studio'?d.tracks.studio:d});
const pick=(start,end)=>html.slice(html.indexOf(start),html.indexOf(end,html.indexOf(start)));
vm.runInContext(pick('const V3_RECIPES=','const REWARD_CAP=')+'\n'+pick('function upgradeCost(','function salvageYield(')+'\n'+pick('function canPay(','function art(')+'\n'+pick('function memoryDate(','function memorySource(')+'\n'+pick('function memoryWeekly(','function memoryPanel('),ctx);
const {repairGearQuality:repair,strengthenGear:strengthen,learningPriority:priority,learningPriorityHtml:render,weeklySkillReport:weekly}=ctx;
const profile=()=>({gold:500,score:42,_rev:3,_resetEpoch:2,dailyProgress:{},v3:{gear:{staff:{recipe:'staff',quality:0,up:0},old:{recipe:'staff',quality:1,up:4},old5:{recipe:'coat',quality:0,up:5},epic:{recipe:'staff',quality:3,up:4},new3:{recipe:'staff',quality:1,up:3}},equipped:{weapon:'staff'},town:{forge:1},mats:{ore:50,silk:50},crafts:{staff:3},days:{},weeklySkillDays:{}}});
const plain=x=>JSON.parse(JSON.stringify(x));
const test=(label,f)=>{f();console.log('PASS '+label)};
test('old +4 and +5 quality repair only, idempotent, no material/gold/gear removal or extreme-quality downgrade',()=>{
 const p=profile(),expected=plain(p);expected.v3.gear.old.quality=2;expected.v3.gear.old5.quality=2;
 assert.equal(repair(p.v3),2);assert.equal(repair(p.v3),0);assert.deepEqual(plain(p),expected)
});
test('same staff +1 to +3 keeps old quality; +4 guarantees rare, +5 stays rare, payment exactly once per upgrade',()=>{
 const p=profile(),a=p.v3;for(let i=1;i<=5;i++){strengthen(p,a,'staff');assert.equal(a.gear.staff.up,i);assert.equal(a.gear.staff.quality,i<4?0:2)}
 assert.equal(p.gold,250);assert.equal(a.mats.ore,30);assert.equal(a.mats.silk,35);assert.equal(a.crafts.staff,3);
 const before=plain(p);assert.throws(()=>strengthen(p,a,'staff'));assert.deepEqual(plain(p),before)
});
test('insufficient materials on fourth attempt never changes quality or level; epic stays epic',()=>{
 const p=profile(),a=p.v3;a.mats.ore=0;const before=plain(p);assert.throws(()=>strengthen(p,a,'new3'));assert.deepEqual(plain(p),before);a.mats.ore=50;strengthen(p,a,'epic');assert.equal(a.gear.epic.quality,3)
});
test('two Taiwan weeks, actual first answers, course/sibling isolation and excluded listening/dictation even with worst rate',()=>{
 const p=profile(),days=p.v3.weeklySkillDays;days['2026-12-28']={lets_talk:{spell:{attempts:3,correct:0},listening:{attempts:7,correct:0},dictation:{attempts:7,correct:0},reading:{attempts:2,correct:0}},studio:{order:{attempts:5,correct:1}}};
 days['2027-01-04']={lets_talk:{spell:{attempts:2,correct:1},vocab:{attempts:4,correct:2}}};
 days['2027-01-05']={lets_talk:{reading:{attempts:10,correct:0}}};
 days['2026-12-21']={lets_talk:{order:{attempts:10,correct:0}}};
 const q=bank.days.find(d=>d.id==='2026-12-28').questions;
 p.dailyProgress['2026-12-28']={answers:Object.fromEntries(q.slice(0,4).map((v,i)=>[v.id,{firstCorrect:i===0,course:'lets_talk',lastAt:Date.parse('2026-12-28T09:00:00Z')}]))};
 const before=plain(p),r=priority(p,'a','lets_talk');
 assert.deepEqual(Array.from(r.focus),['spell','daily']);assert.equal(r.totals.daily.attempts,4);assert.equal(r.totals.spell.attempts,5);assert.equal(r.totals.reading.attempts,2);assert(!('listening'in r.totals));assert(!('dictation'in r.totals));
 assert.deepEqual(Array.from(priority(p,'a','studio').focus),['order']);assert.equal(priority(p,'b','studio').focus.length,0);assert.equal(priority(profile(),'b','lets_talk').focus.length,0);assert.deepEqual(plain(p),before);
 assert(!weekly(p,'a','lets_talk','2026-12-28','2027-01-04').focus.includes('listening'));assert(!weekly(p,'a','lets_talk','2026-12-28','2027-01-04').focus.includes('dictation'));
 const v=render(p,'a','lets_talk');assert(v.includes('data-priority-mode="spell"'));assert(v.includes('data-priority-mode="daily"'));assert(!v.includes('data-priority-mode="listening"'))
});

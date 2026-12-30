/* Exact candidate model on confirmed bank. No credentials or live writes. */
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path'),crypto=require('node:crypto');
const root=path.dirname(__dirname),html=fs.readFileSync(path.join(root,'index.html'),'utf8'),raw=JSON.parse(fs.readFileSync(path.join(root,'questions.json'),'utf8'));
const catalogPath=process.env.CATALOG_PATH||path.join(root,'audio/voice-v1/catalog.js');
const catalog=JSON.parse(fs.readFileSync(catalogPath,'utf8').split('=').slice(1).join('=').trim().replace(/;$/,''));
const {days,tracks}=raw,studio=tracks.studio,week='2026-12-28';
const base=structuredClone(raw);delete base.weeks;delete base.tracks.studio.weeks;
assert.equal(crypto.createHash('sha256').update(JSON.stringify(base,null,2)+'\n').digest('hex'),'fb621e9519d74e184610312a6ec2c5be8d0c7df84d05c0b0abe369bb3a34def5');
console.log('PASS byte-equivalent original 103 questions, twins, variants and dates after removing only added summary');
assert.equal(new Set([...days,...studio.days].flatMap(d=>d.questions.map(q=>q.id))).size,103);
const c=vm.createContext({console,Date,Intl,EXTRAS:{},TAIPEI_TODAY:()=> '2027-01-02',weekKey(date){const d=new Date(date+'T12:00:00Z');d.setUTCDate(d.getUTCDate()-((d.getUTCDay()+6)%7));return d.toISOString().slice(0,10)},wcReleasedChallenge:()=>null,wbReleasedBoss:()=>null,esc:s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;'),btn:(label,act,key)=>'<button>'+label+'</button>'});
vm.runInContext(html.slice(html.indexOf('function lessonSentence('),html.indexOf('// v3.13: exact sentence translations'))+html.slice(html.indexOf('function academyDateShift('),html.indexOf('function renderAcademy(')),c);
const profiles={a:{name:'Synthetic A',gold:97,score:27,dailyProgress:{[week]:{answers:{[days[1].questions[0].id]:{firstCorrect:false}}}},revenge:{},mastered:{}},b:{name:'Synthetic B',gold:10,dailyProgress:{}}};
for(const [course,ds] of [['lets_talk',raw],['studio',studio]]){
 const data={...ds,course},before=JSON.stringify(profiles),actual=data.weeks[week].summary;
 assert.equal(actual.length,35);
 const m=c.academyModel(data,profiles.a,'2027-01-02');assert.equal(m.available,5);assert.equal(m.questionCount,50);
 assert.equal(m.days.length,5);
 let clips=0;
 for(const d of m.days){
  assert.equal(d.focus.length,7);
  assert.equal(d.focus.reduce((n,e)=>n+e.grammar.length,0),4);
  assert.equal(d.focus.reduce((n,e)=>n+e.vocabulary.length,0),3);
  for(const e of d.focus)for(const sentence of e.sentences){
   assert(/[\u3400-\u9fff]/.test(sentence.meaning));assert(catalog[sentence.text],sentence.text);
   assert(m.speech.find(x=>x.key===sentence.key&&x.text===sentence.text));
   assert.equal(d.sentences.filter(s=>s.text===sentence.text).length,1);
   assert.equal(d.sentences.find(s=>s.text===sentence.text).meaning,sentence.meaning);
   clips++;
  }
 }
 assert.equal(clips,20);
 assert.equal(JSON.stringify(profiles),before);
 console.log('PASS '+course+' five separate days, 20 exact translated audio examples, 15 terms, compact plus full detail, no writes');
 const short=c.academyFocusHtml(m);assert(short.includes('本週精選重點'));assert.equal((short.match(/class="academy-detail academy-focus"/g)||[]).length,5);
 assert.equal(m.wrong.length,course==='lets_talk'?1:0);
 assert.equal(c.academyModel(data,profiles.b,'2027-01-02').wrong.length,0);
 assert.equal(c.academyModel(data,profiles.a,'2027-01-03').days.flatMap(d=>d.focus).length,35);
 for(const date of ['2026-12-27','2026-12-28','2027-01-01','2027-01-04','2027-01-09']){
  assert.equal(Object.keys(c.academyReleasedWeeks(data,date)).length,0);assert.equal(c.academyModel(data,profiles.a,date).days.flatMap(d=>d.focus).length,0)
 }
}
console.log('PASS Taiwan weekend-only including year crossover and role/course isolated wrong answers, no next-week carryover');
const bad=structuredClone(raw),entries=bad.weeks[week].summary,good=entries[0];
entries.push({...structuredClone(good),sourceDate:'2027-01-02'});
entries.push({...structuredClone(good),sourceIds:['studio-20261228-q01']});
const falseSentence=structuredClone(good);falseSentence.grammar[0].correct=falseSentence.sentences[0].text='An invented lesson.';entries.push(falseSentence);
const falseVocab=structuredClone(entries.find(e=>e.vocabulary));falseVocab.vocabulary[0].term='invented word';entries.push(falseVocab);
const falseZh=structuredClone(good);falseZh.sentences[0].meaning='';entries.push(falseZh);
const falseWrong=structuredClone(good);falseWrong.grammar[0].incorrect='An invented mistake.';entries.push(falseWrong);
assert.equal(c.academyReleasedWeeks(bad,'2027-01-02')[week].summary.length,35);
const missing={...raw,days:raw.days.filter(d=>d.id!=='2027-01-01')};const missingModel=c.academyModel(missing,profiles.a,'2027-01-02');
assert.equal(missingModel.available,4);assert.equal(missingModel.days.flatMap(d=>d.focus).length,28);
const legacy=structuredClone(raw);delete legacy.weeks;const lm=c.academyModel(legacy,profiles.b,'2027-01-02');assert.equal(lm.questionCount,50);assert.equal(c.academyFocusHtml(lm),'');assert(lm.days.every(d=>d.legends.length===10));
const released=c.academyReleasedWeeks(raw,'2027-01-02');assert.equal(c.academyReleasedWeeks({...raw,weeks:released},'2027-01-02')[week].summary.length,35);
console.log('PASS rejects cross-course/week, nonexistent examples/vocabulary, missing translations, invented distractors; legacy and missing lessons remain usable, double-release idempotent');

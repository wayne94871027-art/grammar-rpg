const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict'),path=require('path');
const root=path.dirname(__dirname),html=fs.readFileSync(path.join(root,'index.html'),'utf8'),bank=JSON.parse(fs.readFileSync(path.join(root,'questions.json'),'utf8'));
const details=html.slice(html.indexOf('const REVIEW_DETAILS='),html.indexOf(';\n',html.indexOf('const REVIEW_DETAILS='))+1);
const meta=html.slice(html.indexOf('function reviewClean('),html.indexOf('function makeReview('));
const sources=html.slice(html.indexOf('function lessonSentence('),html.indexOf('let orderState='));
const c=vm.createContext({console,esc:s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;'),safeLessonAudio:()=>false,hasLessonSpeech:()=>true});
vm.runInContext(details+'\n'+meta+'\n'+sources,c);
let checked=0;for(const d of [...bank.days,...bank.tracks.studio.days])for(const q of d.questions){
 for(const [fn,variant] of [[c.orderSource,'order'],[c.dictationSource,'dictation']]){
  const src=fn(q);assert(src,q.id+variant);
  assert.match(src.review.translation,/[\u3400-\u9fff]/,q.id+' '+variant);
  let clue=c.renderSentenceClue({src,ref:{variant}});assert(clue.includes('中文句意')&&!clue.includes(src.answer),q.id+' '+variant);
  if(variant==='order')assert.equal(src.words.join(' '),src.answer.trim());
  checked++;
 }
}
assert.equal(checked,206);console.log('PASS 206/206 order and dictation sources across both textbooks have matching Chinese clues, no English answer in clue');
const q={id:'synthetic',prompt:'I ______ school.',answer:'go to',options:['go to','go','went to','went'],review:{translation:'我去學校。'},order:{text:'My sister went to the park.',review:{translation:'我妹妹去了公園。'},chunks:['My sister','went','to the park.']},dictation:{text:'My dad went to work.',review:{translation:'我爸爸去上班了。'}}};
assert.equal(c.orderSource(q).review.translation,q.order.review.translation);
assert.equal(c.dictationSource(q).review.translation,q.dictation.review.translation);
assert.deepEqual(Array.from(c.orderSource(q).words),q.order.chunks);
q.order.chunks=['My sister','went','to the school.'];assert.equal(c.orderSource(q).words.join(' '),q.order.text);
delete q.order.review;delete q.dictation.review;
assert.equal(c.orderSource(q).review.translation,'');assert.equal(c.dictationSource(q).review.translation,'');
assert(c.renderSentenceClue({src:c.dictationSource(q),ref:{variant:'dictation'}}).includes('尚未收錄'));
q.dictation.review={translation:'我爸爸去上班了。 My dad went to work.'};assert.equal(c.dictationSource(q).review.translation,'');
delete q.dictation;delete q.order;q.listening={text:'My parents work here.',review:{translation:'我的父母在這裡工作。'}};
assert.equal(c.dictationSource(q).review.translation,q.listening.review.translation);
assert.equal(c.orderSource(q).review.translation,'我去學校。');
console.log('PASS future explicit variants, valid phrase tiles, invalid chunks fallback, missing/mismatched translation fail closed, listening-derived and base translation');

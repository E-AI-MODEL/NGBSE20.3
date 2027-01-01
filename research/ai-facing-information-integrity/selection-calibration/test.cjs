const assert = require('node:assert/strict');
const { benchmark, verifyCorpus } = require('./benchmark.cjs');
// Synthetic data only. Two questions, one exact answer and one annotated no-answer.
const context = 'The public library opened in 2005.';
const fixture = {version:'v2.0',data:[{title:'Fixture',paragraphs:[{context,qas:[{question:'When did the public library open?',is_impossible:false,answers:[{text:'2005',answer_start:context.indexOf('2005')}]},{question:'What is the library director name?',is_impossible:true,answers:[],plausible_answers:[]}]}]}]};
const r=benchmark(JSON.stringify(fixture));
assert.equal(r.questions,2);assert.equal(r.answerable,1);assert.equal(r.unanswerable,1);assert.equal(r.provided_answers,1);assert.equal(r.valid_spans,1);assert.equal(r.unanswerable_without_gold,1);
for (const v of Object.values(r.results)) for (const k of [1,3,5,10]) assert.equal(v.by_k[k].any_span,1);
assert.throws(()=>verifyCorpus(Buffer.from('not the official corpus')));
console.log('PASS synthetic retrieval, gold-span integrity, answerability annotation and publisher-blob gate');

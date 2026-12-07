/** Minimal document simulation for interaction/numerical checks, not visual QA. */
const fs=require('fs'),vm=require('vm'),assert=require('assert'),path=require('path'),r=__dirname;
const tiny=JSON.parse(fs.readFileSync(path.join(r,'tiny-recordings.json'))),large=JSON.parse(fs.readFileSync(path.join(r,'larger-recordings.json')));
const controls=JSON.parse(fs.readFileSync(path.join(r,'dom-controls.json'))),els={};
function node(id){
 if(els[id])return els[id];let html='',value=controls.values[id]??'';
 return els[id]={id,dataset:{},textContent:'',disabled:false,get value(){return value},set value(v){value=String(v)},get innerHTML(){return html},set innerHTML(v){html=v;if(['prompt','dot-candidate'].includes(id)&&value===''){const m=v.match(/<option value="([^"]*)"/);if(m)value=m[1]}},scrollIntoView(){},classList:{toggle(){},remove(){},add(){}}};
}
controls.ids.forEach(node);
const fake=s=>{
 if(s==='[data-jump]')return controls.jump.map(j=>({dataset:{jump:j}}));
 if(s==='[data-count]')return controls.count.map(j=>({dataset:{count:j}}));
 const [id,attribute]=s==='[data-head]'?['head-buttons','head']:s==='[data-layer]'?['layer-flow','layer']:s==='[data-pos]'?['position-tokens','pos']:s==='[data-quiz]'?['quiz-options','quiz']:[null,null];
 if(!id)return [];
 return [...node(id).innerHTML.matchAll(new RegExp('data-'+attribute+'="([^"]+)"','g'))].map(m=>({dataset:{[attribute]:m[1]}}));
};
const context={DATA:{tiny,large},document:{getElementById:node,querySelectorAll:fake},window:{print(){}},Math,Number,String,setInterval(){return 1},clearInterval(){}};
vm.createContext(context);vm.runInContext(fs.readFileSync(path.join(r,'bridge.js'),'utf8'),context);
assert(node('tiny-token-meta').textContent.includes('260'));
assert(node('choice').innerHTML.includes('time'));
assert(node('count-detail').textContent.includes('262,144'));
assert(node('lora-table').innerHTML.includes('8,683,520'));
node('prompt').value=1;node('prompt').onchange();assert(node('choice').innerHTML.includes('big'));assert(node('same-token').innerHTML.includes('identical'));
node('layer').value=3;node('layer').onchange();assert(node('head-title').textContent.includes('Layer 4'));
node('lens').value='output';node('lens').onchange();assert(node('lens-note').textContent.includes('next layer'));
node('temperature').value='.8';node('temperature').oninput();assert(node('choice').innerHTML.includes('Sampled'));
const first=node('choice').innerHTML;node('draw').onclick();const second=node('choice').innerHTML;assert(first!==second);node('reset-draw').onclick();assert(node('choice').innerHTML===first);
node('vocab-search').value='time';node('vocab-search').oninput();assert(node('vocab-results').innerHTML.includes('time'));
node('paper-h').value='0.2';node('paper-h').oninput();assert(node('paper-ranking').innerHTML.includes('little → time → store'));
node('paper-h').value='4.5';node('paper-h').oninput();assert(node('paper-ranking').innerHTML.includes('little → time → store'));
node('vector-direction').value='.2';node('vector-direction').oninput();assert(node('vector-ranking').textContent.includes('Winner: B'));
node('vector-direction').value='1.9';node('vector-direction').oninput();assert(node('vector-ranking').textContent.includes('Winner: A'));
node('checkpoint').value='0';node('checkpoint').onchange();assert(node('tiny-embedding').innerHTML.length>0);
node('rope-position').value='5';node('rope-position').oninput();assert(node('rope-note').textContent.includes('position'));
console.log('PASS: initialization, prompt/checkpoint changes, layer/lens inspection, dot readout, temperature/sampling reset, vocabulary search, invariant scalar ranking and vector-ranking reversal.');

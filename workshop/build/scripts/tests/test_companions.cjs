/* Offline DOM/number tests; no browser/network/model inference required. */
const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert');
const root=path.resolve(process.env.WORKSHOP_OUTPUT_DIR||path.join(__dirname,'../../../instructor-guide'));
let checks=0;const results=[];
function check(name,fn){fn();checks++;results.push(name)}
class Element{
 constructor(tag='div'){this.tagName=tag;this.children=[];this.style={};this.dataset={};this.listeners={};this.textContent='';this.value='';this.className=''}
 append(...xs){this.children.push(...xs)}
 replaceChildren(...xs){this.children=[...xs]}
 addEventListener(name,fn){this.listeners[name]=fn}
}
function load(relative,defaults={}){
 const html=fs.readFileSync(path.join(root,relative),'utf8'),nodes={};
 for(const [,id]of html.matchAll(/\bid="([^"]+)"/g))nodes[id]=new Element();
 for(const [id,v]of Object.entries(defaults))nodes[id].value=v;
 const demos=[...html.matchAll(/data-demo="([^"]+)"/g)].map(m=>{const e=new Element('button');e.dataset.demo=m[1];return e});
 const context={document:{getElementById:id=>{assert(nodes[id],`missing ${id}`);return nodes[id]},createElement:tag=>new Element(tag),createTextNode:text=>({textContent:text}),querySelectorAll:selector=>selector==='[data-demo]'?demos:[]},console};context.window=context;vm.createContext(context);
 const scripts=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)];assert(scripts.length===1);vm.runInContext(scripts[0][1],context);
 return {html,nodes,demos,ctx:context,run:code=>vm.runInContext(code,context)};
}
const s=load('tools/sampling-lab.html',{'temperature':'0','seed':'42','model-stage':'before'});
const ref=JSON.parse(fs.readFileSync(path.join(__dirname,'../../content/sampling-reference.json')));
function near(a,b,t=1e-9){assert(Math.abs(a-b)<t,`${a} differs from ${b}`)}
check('Default selects highest score and does not use seed',()=>{assert.equal(s.ctx.lastSamplingResult.picked,'little');assert.equal(s.ctx.lastSamplingResult.draw,null)});
for(const f of ref.fixtures){check(`Python fixture T=${f.temperature}, seed=${f.seed}`,()=>{s.nodes.temperature.value=String(f.temperature);s.nodes.seed.value=String(f.seed);s.run('calculate()');const actual=s.ctx.lastSamplingResult;assert.equal(actual.picked,f.picked);actual.probabilities.forEach((p,i)=>near(p,f.probabilities[i]))})}
check('Same settings replay identical result',()=>{s.nodes.temperature.value='0.8';s.nodes.seed.value='42';s.run('calculate()');let first=JSON.stringify(s.ctx.lastSamplingResult);s.nodes.repeat.onclick();assert.equal(JSON.stringify(s.ctx.lastSamplingResult),first)});
check('Changing seed leaves probabilities unchanged',()=>{const p=s.ctx.lastSamplingResult.probabilities.slice();s.nodes.seed.value='2';s.nodes.seed.listeners.change();s.ctx.lastSamplingResult.probabilities.forEach((v,i)=>near(v,p[i]));assert.equal(s.ctx.lastSamplingResult.picked,'store')});
check('After weights match rounded worksheet update',()=>{s.nodes['model-stage'].value='after';s.nodes['model-stage'].listeners.change();s.ctx.lastSamplingResult.weights.forEach((v,i)=>near(v,ref.weights.before[i]-.1*2.74*([.27,.61,.12][i]-(i===0?1:0))));assert(s.html.includes('rounded worksheet arithmetic'))});
for(const temp of [0,.4,.8,1,1.5,2])for(const seed of [0,1,2,42,999])check(`Finite normalized distribution T=${temp} seed=${seed}`,()=>{s.nodes.temperature.value=String(temp);s.nodes.seed.value=String(seed);s.run('calculate()');near(s.ctx.lastSamplingResult.probabilities.reduce((a,b)=>a+b,0),1);assert(s.ctx.lastSamplingResult.probabilities.every(v=>v>0&&Number.isFinite(v)));assert.equal(s.nodes.bars.children.length,3)});
for(const seed of ['','1000','-1','2.5','not-a-number'])check(`Invalid seed ${JSON.stringify(seed)} clears stale selection`,()=>{s.nodes.seed.value=seed;s.run('calculate()');assert.equal(s.ctx.lastSamplingResult,null);assert.equal(s.nodes.bars.children.length,0);assert.equal(s.nodes.result.textContent,'No selection')});
check('Demo buttons restore intended controlled comparison',()=>{for(const button of s.demos){button.onclick();assert.equal(s.nodes['model-stage'].value,'before');assert(s.ctx.lastSamplingResult)}assert.equal(s.ctx.lastSamplingResult.picked,'store')});
check('No model numbers change across controls',()=>{assert.equal(JSON.stringify(s.run('DATA.weights')),JSON.stringify(ref.weights))});
const b=load('references/interactive-bridge.html',{'prompt-choice':'0','layer':'0','head':'0'});
const recorded=JSON.parse(fs.readFileSync(path.join(__dirname,'../../content/bridge-recordings-subset.json')));
for(let c=0;c<3;c++)for(let layer=0;layer<4;layer++)for(let head=0;head<4;head++)check(`Bridge case ${c+1}, layer ${layer+1}, head ${head+1}`,()=>{
 b.nodes['prompt-choice'].value=String(c);b.nodes.layer.value=String(layer);b.nodes.head.value=String(head);b.run('update()');
 const r=recorded.cases[c],h=r.tiny.layers[layer].heads[head];assert.equal(b.nodes['current-prompt'].textContent,r.prompt);
 for(const grid of ['tiny-saved','tiny-final','larger-saved','larger-final','query-values','key-values','head-values'])assert.equal(b.nodes[grid].children.length,8);
 assert.equal(b.nodes.attention.children.length,r.tiny.pieces.length);near(h.shares.reduce((a,b)=>a+b,0),1,2e-6);
 const max=Math.max(...h.scores),ex=h.scores.map(v=>Math.exp(v-max)),total=ex.reduce((a,b)=>a+b,0);h.shares.forEach((v,i)=>near(v,ex[i]/total,2e-6));
 near(h.q.reduce((a,v,i)=>a+v*h.k[i],0)/Math.sqrt(32),h.scores.at(-1),1e-5);
 assert.equal(h.q.length,32);assert.equal(h.k.length,32);assert.equal(h.mixed.length,32);
 assert(b.nodes['head-caption'].textContent.includes(`Layer ${layer+1}, head ${head+1}`));assert(b.nodes['tiny-top'].textContent.startsWith('Leading next-piece chances:'));
});
check('Same final token has same saved pattern across different stretches',()=>{for(const r of recorded.cases.slice(1)){assert.deepEqual(r.tiny.embedding,recorded.cases[0].tiny.embedding);assert.deepEqual(r.larger.embedding,recorded.cases[0].larger.embedding)}});
check('Different stretches produce distinct final working patterns',()=>{assert.notDeepEqual(recorded.cases[0].tiny.final,recorded.cases[1].tiny.final);assert.notDeepEqual(recorded.cases[0].larger.final,recorded.cases[1].larger.final)});
check('Companions use embedded data, no fetch or remote script',()=>{for(const text of [s.html,b.html]){assert(!/\bfetch\s*\(/.test(text));assert(!/<script[^>]+src=/.test(text));assert(fs.existsSync(path.join(root,'assets/style.css')))}});
const report={status:'pass',checks,tested:'Offline Node VM with minimal DOM; actual embedded JS executed; recorded numeric arrays independently checked',limitations:'These tests do not verify a full browser layout, run a model, or measure teaching outcomes.',results};
fs.writeFileSync(path.join(__dirname,'test-report.json'),JSON.stringify(report,null,2)+'\n');console.log(`PASS: ${checks} companion interaction/numerical checks`);

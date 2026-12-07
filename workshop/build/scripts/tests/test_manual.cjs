/* DOM-contract tests for guide controls; browser visual checks remain separate. */
const fs=require('fs'),vm=require('vm'),assert=require('assert'),path=require('path');
const kit=process.env.WORKSHOP_OUTPUT_DIR||path.resolve(__dirname,'../../../instructor-guide');
const source=fs.readFileSync(path.join(kit,'guide.html'),'utf8').match(/<script>([\s\S]*?)<\/script>/)[1];
class El{
 constructor(id){this.id=id;this.dataset={};this.listeners={};this.attributes={};this.hidden=false;this.checked=false;this.value='';this.style={};this.textContent='';this.tagName='DIV';this.children=[];this.classList={toggle:()=>{}};}
 addEventListener(n,f){this.listeners[n]=f}setAttribute(k,v){this.attributes[k]=v}querySelectorAll(){return this.children}focus(){}click(){if(this.onclick)this.onclick({target:this});if(this.listeners.click)this.listeners.click({target:this})}change(){if(this.onchange)this.onchange({target:this});if(this.listeners.change)this.listeners.change({target:this})}
}
const ids=['prev','next','bottomprev','bottomnext','position','progressbar','showall','expand','clock','minutes','starttimer','resettimer','learners','pairs','printresult'];const el=Object.fromEntries(ids.map(x=>[x,new El(x)]));el.minutes.value='10';el.learners.value='12';
const names=[...fs.readFileSync(path.join(kit,'guide.html'),'utf8').matchAll(/<section class="page" id="([^"]+)"/g)].map(m=>m[1]);
const pages=names.map(n=>{const e=new El(n);e.children=[new El('detail')];e.children[0].open=false;return e});const nav=pages.map((p,i)=>{const e=new El('nav'+i);e.dataset.go=''+i;return e});const check=new El('check');check.dataset.check='trial';let interval,cleared=0;const storage={};const doc={querySelectorAll:s=>s==='.page'?pages:s==='[data-go]'?nav:s==='[data-check]'?[check]:[],getElementById:id=>el[id],addEventListener:(n,f)=>{doc[n]=f}};
const ctx={document:doc,history:{replaceState(){}},location:{hash:''},window:{scrollTo(){}},localStorage:{getItem:k=>storage[k],setItem:(k,v)=>storage[k]=v},fetch:()=>Promise.resolve({ok:true,json:()=>Promise.resolve({files:[{path:'participant/participant-pack.pdf',pages:11}]})}),setInterval:f=>(interval=f,1),clearInterval:()=>cleared++};vm.createContext(ctx);vm.runInContext(source,ctx);
(async()=>{
 assert.equal(pages.length,15);assert.equal(pages.filter(p=>!p.hidden).length,1);assert.equal(el.position.textContent,'1 / 15');assert(el.prev.disabled);
 el.next.click();assert.equal(el.position.textContent,'2 / 15');nav[7].listeners.click();assert.equal(el.position.textContent,'8 / 15');
 doc.keydown({target:{tagName:'DIV'},key:'ArrowRight',preventDefault(){}});assert.equal(el.position.textContent,'9 / 15');
 el.showall.checked=true;el.showall.change();assert.equal(pages.filter(p=>!p.hidden).length,15);
 el.expand.click();assert(pages.every(p=>p.children[0].open));el.expand.click();assert(pages.every(p=>!p.children[0].open));
 el.showall.checked=false;el.showall.change();assert.equal(pages.filter(p=>!p.hidden).length,1);
 el.minutes.value='1';el.minutes.change();assert.equal(el.clock.textContent,'01:00');el.starttimer.click();interval();assert.equal(el.clock.textContent,'00:59');el.starttimer.click();assert.equal(el.starttimer.textContent,'Start timer');
 await new Promise(setImmediate);assert(el.printresult.textContent.includes('14 participant packs'));assert(el.printresult.textContent.includes('154 single-sided sheets'));el.pairs.checked=true;el.pairs.change();assert(el.printresult.textContent.includes('8 participant packs'));
 check.checked=true;check.change();assert.equal(storage['tip-v2-check-trial'],'1');
 el.pairs.checked=false; let offlineFetches=0; const offline={...ctx,location:{hash:'',protocol:'file:'},fetch:()=>{offlineFetches++;throw Error('Offline fetch should not run')}};vm.createContext(offline);vm.runInContext(source,offline);assert.equal(offlineFetches,0);assert(el.printresult.textContent.includes('182 single-sided sheets'));
 console.log('PASS: offline file:// print totals, 15 guide sections, navigation, keyboard, show-all, answer reveal, timer, catalogue print totals, paired quantities and local checklist state.');
})();

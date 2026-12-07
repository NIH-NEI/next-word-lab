/* Offline execution of the actual embedded portal JS with a minimal DOM.
 * This verifies logic/contracts; it does not claim a browser layout test.
 */
const fs=require('fs'),vm=require('vm'),assert=require('assert'),path=require('path');
const root=path.resolve(process.env.WORKSHOP_OUTPUT_DIR||path.join(__dirname,'../../../instructor-guide'));
const html=fs.readFileSync(path.join(root,'index.html'),'utf8');
const scripts=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)];
const source=scripts.at(-1)[1];
assert(!html.includes('Suggested manuscript'));assert(!html.includes('Revision record'));assert(!html.includes('Rebuild and verify'));
let checksPassed=0;const check=(fn)=>{fn();checksPassed++};
class El{
 constructor(tag='div',id=''){this.tagName=tag.toUpperCase();this.id=id;this.dataset={};this.listeners={};this.children=[];this.attributes={};this.value='';this.checked=false;this.open=false;this.className='';this._text='';}
 set textContent(v){this._text=String(v);this.children=[];}
 get textContent(){return this._text+this.children.map(c=>c.textContent||'').join('');}
 append(...els){this.children.push(...els.map(v=>typeof v==='string'?Object.assign(new El('#text'),{_text:v}):v));}
 replaceChildren(...els){this.children=[];this._text='';this.append(...els);}
 addEventListener(n,f){this.listeners[n]=f;}
 click(e={}){this.onclick?.(e);this.listeners.click?.(e);}
 input(){this.listeners.input?.({target:this});}
 change(){this.onchange?.({target:this});this.listeners.change?.({target:this});}
 setAttribute(k,v){this.attributes[k]=v;}
}
function make(storage={},throws=false){
 const ids=['search','type-filter','folder-filter','audience-filter','file-list','file-count','reset-filters','expand-files','collapse-files','participants','extras','print-result','clear-checks'];
 const els=Object.fromEntries(ids.map(id=>[id,new El(id.includes('filter')?'select':'div',id)]));
 for(const id of ['participants','extras'])els[id].value=html.match(new RegExp('<input[^>]*id="'+id+'"[^>]*value="([^"]+)"'))[1];
 const boxes=[...html.matchAll(/data-check="([^"]+)"/g)].map(m=>{const e=new El('input');e.dataset.check=m[1];return e});
 const doc={getElementById:id=>{assert(els[id],'Unexpected DOM id '+id);return els[id]},createElement:t=>new El(t),createTextNode:t=>Object.assign(new El('#text'),{_text:String(t)}),querySelectorAll:s=>s==='[data-check]'?boxes:s==='#file-list details'?els['file-list'].children.filter(c=>c.tagName==='DETAILS'):[]};
 let network=0;
 const ctx={document:doc,localStorage:{getItem:k=>{if(throws)throw Error('storage blocked');return storage[k]},setItem:(k,v)=>{if(throws)throw Error('storage blocked');storage[k]=v},removeItem:k=>{if(throws)throw Error('storage blocked');delete storage[k]}},fetch:()=>{network++;throw Error('No network permitted')},window:{},location:{protocol:'file:'},console};
 vm.createContext(ctx);vm.runInContext(source,ctx,{timeout:3000});
 return {els,boxes,storage,ctx,get network(){return network},files:()=>JSON.parse(vm.runInContext('JSON.stringify(CATALOGUE.files)',ctx))};
}
const app=make(),e=app.els,catalogue=app.files();
const listed=()=>e['file-list'].children;
const paths=()=>listed().map(d=>d.children[1].textContent);
check(()=>assert(catalogue.length>35));
check(()=>assert.equal(listed().length,catalogue.length));
check(()=>assert(e['file-count'].textContent.startsWith(catalogue.length+' of '+catalogue.length)));
check(()=>assert(listed().every(d=>d.tagName==='DETAILS'&&d.children.length===4)));
check(()=>assert(listed().every(d=>d.children[3].textContent.includes('How to use it:'))));
check(()=>assert.equal(app.network,0));
e.search.value='starting-story.txt';e.search.input();
check(()=>assert.deepEqual(paths(),['participant/starting-story.txt']));
e['reset-filters'].click();
check(()=>assert.equal(listed().length,catalogue.length));
e['type-filter'].value='PDF';e['type-filter'].change();
check(()=>assert.equal(listed().length,catalogue.filter(f=>f.kind==='PDF').length));
check(()=>assert(paths().every(p=>p.endsWith('.pdf'))));
e['folder-filter'].value='instructor-keys';e['folder-filter'].change();
check(()=>assert.deepEqual(paths().sort(),['instructor-keys/completed-cards.pdf','instructor-keys/second-example.pdf']));
e['audience-filter'].value='instructor';e['audience-filter'].change();
check(()=>assert.equal(listed().length,2));
e.search.value='no-such-workshop-resource-765';e.search.input();
check(()=>assert.equal(listed().length,0));
check(()=>assert(e['file-count'].textContent.startsWith('0 of ')));
e['reset-filters'].click();
check(()=>assert(['search','type-filter','folder-filter','audience-filter'].every(id=>e[id].value==='')));
check(()=>assert.equal(listed().length,catalogue.length));
e['expand-files'].click();check(()=>assert(listed().every(d=>d.open===true)));
e['collapse-files'].click();check(()=>assert(listed().every(d=>d.open===false)));
let stopped=false;listed()[0].children[0].children[0].children[0].onclick({stopPropagation(){stopped=true}});
check(()=>assert(stopped));
check(()=>assert(e['print-result'].textContent.includes('22 packs ×13 pages = 286 printed sides.')));
check(()=>assert(e['print-result'].textContent.includes('Plus 22 copies of the separate second-example answer sheet')));
check(()=>assert(e['print-result'].textContent.includes('instructor key (5 pages) and manual (15 pages)')));
e.participants.value='0';e.participants.input();check(()=>assert(e['print-result'].textContent.includes('Choose 1–200 participants')));
e.participants.value='2.5';e.participants.input();check(()=>assert(e['print-result'].textContent.includes('Choose 1–200 participants')));
e.participants.value='20';e.extras.value='21';e.extras.input();check(()=>assert(e['print-result'].textContent.includes('0–20 spare packs')));
e.extras.value='0';e.extras.input();check(()=>assert(e['print-result'].textContent.startsWith('20 packs ×13 pages = 260')));
e.participants.value='200';e.extras.value='20';e.extras.input();check(()=>assert(e['print-result'].textContent.startsWith('220 packs ×13 pages = 2860')));
check(()=>assert.equal(app.boxes.length,5));
app.boxes[0].checked=true;app.boxes[0].change();
check(()=>assert.equal(app.storage['transformer-paper-guide-v2-0'],'1'));
const restored=make(app.storage);
check(()=>assert(restored.boxes[0].checked));
restored.boxes[0].checked=false;restored.boxes[0].change();
check(()=>assert.equal(app.storage['transformer-paper-guide-v2-0'],'0'));
app.boxes.forEach(b=>{b.checked=true;b.change()});e['clear-checks'].click();
check(()=>assert(app.boxes.every(b=>!b.checked)));
check(()=>assert(Object.keys(app.storage).every(k=>!k.startsWith('transformer-paper-guide-v2-'))));
const blocked=make({},true);check(()=>assert.equal(blocked.network,0));
blocked.boxes[0].checked=true;blocked.boxes[0].change();blocked.els['clear-checks'].click();check(()=>assert(blocked.boxes.every(b=>!b.checked)));
const order=JSON.parse(fs.readFileSync(path.join(__dirname,'../../content/participant-pack-order.json'),'utf8'));
check(()=>assert.equal(order.pages,13));
check(()=>assert(order.components.every(c=>!c.source.startsWith('instructor-keys/'))));
check(()=>assert.equal(order.components.at(-1).last_page,13));
check(()=>assert(catalogue.filter(f=>f.folder==='instructor-keys').every(f=>f.print_stage==='After participants complete the first example')));
const result={status:'PASS',date:'2026-11-19',test_count:checksPassed,catalogue_files:catalogue.length,network_calls:app.network,coverage:['initial catalogue rendering','search and combined filters','filter reset and empty result','expand/collapse','file-link event isolation','22 packs x13=286 and22 staged second-example copies','instructor keys separate from blank participant pack','invalid print quantities','browser-local checklist save/restore/clear','storage-blocked resilience'],limitation:'Minimal-DOM/offline logic tests. No browser rendering test was performed; file:// browser navigation was disallowed by the browser security policy.'};
fs.writeFileSync(path.join(__dirname,'portal-test-results.json'),JSON.stringify(result,null,2)+'\n');
console.log(JSON.stringify(result,null,2));

/** Runtime/numerical test with a minimal DOM stub, not a browser-rendering test. */
const fs=require('fs'),vm=require('vm'),assert=require('assert'),path=require('path');
const dir=__dirname,data=JSON.parse(fs.readFileSync(path.join(dir,'dom-test-input.json'))),els={};
function node(id){return els[id]||(els[id]={id,hidden:false,value:'',textContent:'',innerHTML:'',dataset:{},classList:{toggle(){},add(){},remove(){},contains(){return false}},setAttribute(){},removeAttribute(){},scrollIntoView(){},focus(){},querySelector(){return node(id+'-heading')}})}
data.ids.forEach(node);const steps=Array.from({length:9},(_,i)=>node('step-'+(i+1))),nav=Array.from({length:9},(_,i)=>node('nav'+i));
const calc=['a','b'].map(k=>Object.assign(node('calc'+k),{dataset:{calc:k}}));
const context={document:{getElementById:node,body:node('body'),querySelectorAll:s=>s==='.step'?steps:s==='[data-go]'?nav:s==='[data-calc]'?calc:[],addEventListener(){}},window:{print(){}},Math,Number,Blob:global.Blob,URL:global.URL,setTimeout};
vm.createContext(context);vm.runInContext(fs.readFileSync(path.join(dir,'walkthrough.js'),'utf8'),context);
assert.equal(node('position').textContent,'1 / 9');assert.equal(steps[1].hidden,true);
nav[3].onclick();assert.equal(node('position').textContent,'4 / 9');
node('scores-a').value='1.5, 3, 4.5';calc[0].onclick();assert(node('result-a').innerHTML.includes('2.74'));assert(node('result-a').innerHTML.includes('78%'));
node('scores-b').value='0.548,1.370,−0.274';calc[1].onclick();assert(node('result-b').innerHTML.includes('27%'));assert(node('result-b').innerHTML.includes('61%'));assert(node('result-b').innerHTML.includes('12%'));
node('scores-a').value='';calc[0].onclick();assert(node('status-a').textContent.includes('exactly three'));
node('all').onclick();assert(steps.every(s=>s.hidden===false));
console.log('PASS: navigation, show-all, matching-score mixing, candidate probabilities, Unicode minus and invalid input.');

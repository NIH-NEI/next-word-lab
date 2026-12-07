'use strict';
const $=id=>document.getElementById(id),esc=x=>String(x).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let promptIndex=0,tokenIndex=0,layerIndex=0,headIndex=0,drawIndex=0,quizIndex=0,timer=null,computed=[];
const fmt=(v,n=4)=>(v>=0?'+':'')+Number(v).toFixed(n),visible=t=>t.replace(/ /g,'·').replace(/\n/g,'↵')||'⟨empty⟩';
function tiny(){return DATA.tiny.checkpoints[$('checkpoint').value][promptIndex]}
function large(){return DATA.large.cases[promptIndex]}
function widthLimit(v){return $('visible').value==='all'?v.length:Math.min(v.length,Number($('visible').value))}
function vector(id,v,label){
 const max=Math.max(...v.map(Math.abs),.001),n=widthLimit(v);
 $(id).innerHTML=v.slice(0,n).map((x,i)=>{const alpha=.12+.62*Math.abs(x)/max,color=x>=0?'35,108,144':'171,87,46';return '<span class="cell" tabindex="0" data-tip="'+esc(label+' · coordinate '+i+' = '+Number(x).toPrecision(8))+'" aria-label="'+esc(label+' coordinate '+i+' value '+x)+'" style="background:rgba('+color+','+alpha.toFixed(3)+');color:'+(alpha>.54?'white':'#26343d')+'"><span class="idx">'+i+'</span>'+fmt(x)+'</span>'}).join('');
}
function rowbars(id,rows,chosen=null){
 $(id).innerHTML=rows.map(r=>'<div class="barrow '+(r.id===chosen?'chosen':'')+'"><span>'+esc(visible(r.text))+'</span><div class="track"><div class="bar" style="width:'+Math.max(0,Math.min(100,r.p*100))+'%"></div></div><span>'+(r.p*100).toFixed(3)+'%</span></div>').join('');
}
function softmax(a,temp=1){const m=Math.max(...a),p=a.map(x=>Math.exp((x-m)/temp)),sum=p.reduce((a,b)=>a+b,0);return p.map(x=>x/sum)}
function demoDraw(seed,index){
 let a=seed>>>0,v=0;
 for(let i=0;i<=index;i++){a=(a+0x6D2B79F5)>>>0;let t=a;t=Math.imul(t^(t>>>15),t|1);t^=t+Math.imul(t^(t>>>7),t|61);v=((t^(t>>>14))>>>0)/4294967296}
 return v;
}
function selectedRows(){const t=tiny(),temp=Number($('temperature').value);computed=softmax(t.logits,temp===0?1:temp);return computed.map((p,id)=>({id,p,text:DATA.tiny.vocab[id]})).sort((a,b)=>b.p-a.p)}
function renderVectors(){
 const t=tiny(),l=large(),i=t.ids.length-1,j=l.ids.length-1;
 vector('tiny-embedding',t.embeddings[i],'Tiny stored token pattern');vector('large-embedding',l.embeddings[j],'Larger stored token pattern');
 $('tiny-token-meta').textContent='Last native piece: '+visible(t.pieces[i])+' · ID '+t.ids[i]+' (name tag)';
 $('large-token-meta').textContent='Last native piece: '+visible(l.pieces[j])+' · ID '+l.ids[j]+' (different tokenizer)';
 $('tiny-embedding-count').textContent='Showing '+widthLimit(t.embeddings[i])+' of128 measured coordinates.';
 $('large-embedding-count').textContent='Showing '+widthLimit(l.embeddings[j])+' of960 measured coordinates.';
 const reference=DATA.tiny.checkpoints[$('checkpoint').value][0],same=t.ids[i]===reference.ids.at(-1),sameValues=same&&t.embeddings[i].every((v,k)=>v===reference.embeddings.at(-1)[k]);
 $('same-token').innerHTML=sameValues?'<b>Try Once upon a ↔ Ben found a.</b> Both end in the same native “·a” piece. Its stored128-number pattern is identical at this checkpoint, but its final128-number processed pattern changes with the earlier pieces.':'This input ends in a different native piece from Once upon a. It selects a different stored row; the model weights have not changed.';
 $('saved-snippet').textContent='Stored last-piece pattern: ['+t.embeddings[i].slice(0,4).map(x=>fmt(x)).join(', ')+', …]';
 $('working-snippet').textContent='Final input-dependent pattern: ['+t.final.slice(0,4).map(x=>fmt(x)).join(', ')+', …]';
 vector('tiny-final',t.final,'Tiny final processed pattern');vector('large-final',l.final,'Larger final processed pattern');
}
function renderPosition(){
 const t=tiny();tokenIndex=Math.min(tokenIndex,t.ids.length-1);
 $('position-tokens').innerHTML=t.pieces.map((s,i)=>'<button class="token '+(i===tokenIndex?'selected':'')+'" data-pos="'+i+'">'+esc(visible(s))+'<small>position '+i+'</small></button>').join('');
 document.querySelectorAll('[data-pos]').forEach(b=>b.onclick=()=>{tokenIndex=Number(b.dataset.pos);renderPosition()});
 const k=Number($('coordinate').value),a=t.embeddings[tokenIndex][k],b=t.positions[tokenIndex][k],total=t.initial[tokenIndex][k];$('coordinate-value').value=k;
 $('position-math').innerHTML='Token coordinate '+k+': <b>'+fmt(a,6)+'</b><br>Position '+tokenIndex+' coordinate '+k+': <b>'+fmt(b,6)+'</b><br>Add: '+fmt(a,6)+' + ('+fmt(b,6)+') = <b>'+fmt(total,6)+'</b>';
}
function renderRope(){
 const p=Number($('rope-position').value),pair=Number($('rope-pair').value),angle=p/Math.pow(100000,2*pair/64),x=Math.cos(angle),y=Math.sin(angle);
 $('rope-value').value=p;
 $('rope-svg').innerHTML='<svg viewBox="0 0 340 225" role="img" aria-label="Illustrative two-coordinate position rotation"><line x1="50" y1="115" x2="290" y2="115" stroke="#bbb"/><line x1="170" y1="15" x2="170" y2="215" stroke="#bbb"/><circle cx="170" cy="115" r="85" fill="none" stroke="#c9d5dc"/><line x1="170" y1="115" x2="255" y2="115" stroke="#999" stroke-width="3" stroke-dasharray="4 3"/><line x1="170" y1="115" x2="'+(170+x*85)+'" y2="'+(115-y*85)+'" stroke="#246c90" stroke-width="5"/><circle cx="'+(170+x*85)+'" cy="'+(115-y*85)+'" r="7" fill="#246c90"/><text x="15" y="220" font-size="13">Unit arrow [1,0] → ['+x.toFixed(4)+', '+y.toFixed(4)+']</text></svg>';
 $('rope-note').textContent='Illustrative unit arrow, not a recorded Q/K vector. Using the checkpoint’s base100,000 and64channels: angle = position /100000^(2×pair/64). Different coordinate pairs rotate at different rates.';
}
const lensNotes={joined:'The four32-number head outputs are concatenated into128numbers; they are not averaged into one scalar.',projected:'A learned128×128projection recombines information across the heads.',residual:'The incoming128-number pattern is added to the learned head combination.',refinement:'A further learned nonlinear network produces128refinement values. These are temporary calculated values.',output:'The incoming/residual pattern plus the refinement forms the128-number layer output. This becomes the next layer’s input; after layer4, final rescaling precedes readout.'};
function renderHeads(){
 const t=tiny(),l=t.layers[layerIndex],h=l.heads[headIndex];
 $('layer-flow').innerHTML=Array.from({length:4},(_,i)=>'<button data-layer="'+i+'" class="flow-node '+(i===layerIndex?'current':'')+'">Layer '+(i+1)+'<small>4 heads →128values</small></button>'+(i<3?'<span class="arrow">→</span>':'')).join('')+'<span class="arrow">→</span><span>Final pattern</span>';
 document.querySelectorAll('[data-layer]').forEach(b=>b.onclick=()=>{layerIndex=+b.dataset.layer;$('layer').value=layerIndex;renderHeads()});
 $('head-buttons').innerHTML=Array.from({length:4},(_,i)=>'<button data-head="'+i+'" class="'+(i===headIndex?'selected':'')+'">Head '+(i+1)+'<br>32channels</button>').join('');
 document.querySelectorAll('[data-head]').forEach(b=>b.onclick=()=>{headIndex=+b.dataset.head;renderHeads()});
 $('head-title').textContent='Layer '+(layerIndex+1)+', head '+(headIndex+1)+' · measured mixture';
 vector('head-vector',h.mixed,'Head mixed output');vector('layer-vector',l[$('lens').value],'Layer '+$('lens').value);$('lens-note').textContent=lensNotes[$('lens').value];
 for(const k of ['q','k','v'])vector(k+'-vector',h[k],k.toUpperCase()+' calculated vector');
 rowbars('attention-bars',t.pieces.map((text,i)=>({id:i,text,p:h.shares[i]})));
 const rows=t.pieces.map((text,i)=>{let y=35+i*42;return '<path d="M100 '+y+' C200 '+y+', 200 100, 300 100" stroke="#246c90" stroke-width="'+(1+h.shares[i]*18)+'" stroke-opacity=".5" fill="none"/><text x="5" y="'+(y+5)+'" font-size="14">'+esc(visible(text))+'</text>'}).join('');
 $('attention-diagram').innerHTML='<svg viewBox="0 0 410 '+Math.max(155,t.pieces.length*42+20)+'" role="img" aria-label="Attention mixing weights as differently thick connecting lines">'+rows+'<rect x="300" y="73" width="100" height="54" rx="8" fill="#e1eef4" stroke="#a9c2ce"/><text x="310" y="96" font-size="12">32-number</text><text x="310" y="114" font-size="12">head mixture</text></svg>';
}
function renderDotOptions(){
 const t=tiny(),old=$('dot-candidate').value,ids=Object.keys(t.candidate_vectors).map(Number);
 $('dot-candidate').innerHTML=ids.sort((a,b)=>t.logits[b]-t.logits[a]).map(i=>'<option value="'+i+'">'+esc(visible(DATA.tiny.vocab[i]))+' · ID '+i+'</option>').join('');
 if(ids.includes(Number(old))&&old!=='')$('dot-candidate').value=old;
 renderDot();
}
function renderDot(){
 const t=tiny(),i=Number($('dot-candidate').value),k=Number($('dot-coordinate').value),w=t.candidate_vectors[String(i)];if(!w)return;
 const sum=t.final.reduce((s,x,j)=>s+x*w[j],0);$('dot-coordinate-value').value=k;
 $('dot-math').innerHTML='One term: '+fmt(t.final[k],6)+' × '+fmt(w[k],6)+' = <b>'+fmt(t.final[k]*w[k],6)+'</b><br>Sum all128terms = <b>'+fmt(sum,6)+'</b><br>Recorded model logit = <b>'+fmt(t.logits[i],6)+'</b><br><small>Small last-decimal differences come from floating-point arithmetic and rounding.</small>';
}
function renderSelection(){
 const temp=Number($('temperature').value),rows=selectedRows();$('temperature-value').value=temp.toFixed(1);
 const seed=Math.max(0,Math.min(999999,Number($('seed').value)||0))>>>0,u=demoDraw(seed,drawIndex);let picked=rows[0].id;
 if(temp>0){let c=0;for(let i=0;i<computed.length;i++){c+=computed[i];if(u<c){picked=i;break}}}
 const row={id:picked,text:DATA.tiny.vocab[picked],p:computed[picked]},shown=rows.slice(0,6);if(!shown.some(r=>r.id===picked))shown.push(row);
 rowbars('tiny-bars',shown,picked);
 $('choice').innerHTML=temp===0?'<b>Greedy choice: '+esc(visible(row.text))+'</b><br>No random draw is used. The largest raw score and largest softmax probability identify the same piece.':'<b>Sampled choice: '+esc(visible(row.text))+'</b> · '+(row.p*100).toFixed(3)+'%<br>Seed '+seed+', draw '+drawIndex+' → marker '+u.toFixed(6)+'. The seed changes the draw, not these probabilities.';
 $('draw').disabled=temp===0;$('seed').disabled=temp===0;
 const sum=computed.reduce((a,b)=>a+b,0);
 $('prob-note').textContent='All2,048 probabilities sum to '+sum.toFixed(8)+'. At temperature0 the displayed percentages use unscaled softmax; the actual selection is deterministic. Positive temperature changes the distribution before sampling.';
 rowbars('large-bars',large().top,large().top[0].id);
 renderVocab(rows);
}
function renderVocab(rows=selectedRows()){
 const q=$('vocab-search').value.toLowerCase().trim(),filtered=q?rows.filter(r=>r.text.toLowerCase().includes(q)):rows;
 $('vocab-results').innerHTML='<div class="tablewrap"><table><thead><tr><th>Piece / ID</th><th>Raw score</th><th>Probability</th></tr></thead><tbody>'+filtered.slice(0,15).map(r=>'<tr><td>'+esc(visible(r.text))+' / '+r.id+'</td><td>'+fmt(tiny().logits[r.id],4)+'</td><td>'+(r.p*100).toFixed(5)+'%</td></tr>').join('')+'</tbody></table></div><p class="caption">'+filtered.length+' matching entries.</p>';
}
function renderPaper(){
 const h=Number($('paper-h').value),weights=$('paper-state').value==='before'?[.2,.5,-.1]:[.40002,.33286,-.13288],scores=weights.map(w=>h*w),p=softmax(scores),names=['time','little','store'],order=[0,1,2].sort((a,b)=>scores[b]-scores[a]);$('paper-h-value').value=h.toFixed(2);
 $('paper-ranking').innerHTML='<div class="formula">'+names.map((n,i)=>n+': '+h.toFixed(2)+' × ('+weights[i].toFixed(5)+') = '+fmt(scores[i],5)).join('<br>')+'</div><p><b>Ranking: '+order.map(i=>names[i]).join(' → ')+'</b></p>';
}
function renderDirection(){
 const a=Number($('vector-direction').value),b=2.1-a,x=45+a*105,y=230-b*95;
 $('vector-svg').innerHTML='<svg viewBox="0 0 330 275" role="img" aria-label="Two-dimensional contextual vector"><line x1="45" y1="230" x2="300" y2="230" stroke="#999"/><line x1="45" y1="230" x2="45" y2="20" stroke="#999"/><text x="250" y="255" font-size="12">A direction</text><text x="8" y="18" font-size="12">B direction</text><path d="M45 230 L'+x+' '+y+'" stroke="#246c90" stroke-width="5"/><circle cx="'+x+'" cy="'+y+'" r="8" fill="#a65327"/><text x="75" y="25" font-size="14">Temporary pattern ['+a.toFixed(2)+', '+b.toFixed(2)+']</text></svg>';
 $('vector-ranking').textContent='A score = '+a.toFixed(2)+' ×1 + '+b.toFixed(2)+' ×0 = '+a.toFixed(2)+'; B score = '+a.toFixed(2)+' ×0 + '+b.toFixed(2)+' ×1 = '+b.toFixed(2)+'. Winner: '+(a>b?'A':a<b?'B':'tie');
 const cases=DATA.tiny.checkpoints[$('checkpoint').value],a0=cases[0],b0=cases[1];
 $('real-context-comparison').innerHTML='<b>Actual tiny-model example at this checkpoint:</b><br>“'+esc(a0.prompt)+'” → '+esc(visible(DATA.tiny.vocab[a0.top[0]]))+' ('+(a0.probabilities[a0.top[0]]*100).toFixed(2)+'%)<br>“'+esc(b0.prompt)+'” → '+esc(visible(DATA.tiny.vocab[b0.top[0]]))+' ('+(b0.probabilities[b0.top[0]]*100).toFixed(2)+'%)<br>The same stored ·a pattern is processed with different earlier pieces. These are recorded unscaled probabilities; the text is a next-piece example, not a scientific claim.';
}
const countText={token:'2,048 token entries ×128 coordinates =262,144 stored numbers.',position:'256 positions ×128 coordinates =32,768 stored numbers.',blocks:'4 blocks ×198,272 parameters =793,088. Each block includes attention projections, feed-forward processing and its normalizations.',norm:'Final normalization:128 scale values +128 offsets =256. Normalizations inside blocks are counted in the blocks.'};
function renderCounts(key='token'){
 $('count-detail').textContent=countText[key];
 const rows=[['Query','960→960',30720],['Key','960→320',20480],['Value','960→320',20480],['Attention output','960→960',30720],['Feed-forward gate','960→2560',56320],['Feed-forward up','960→2560',56320],['Feed-forward down','2560→960',56320]];
 $('lora-table').innerHTML='<table><tr><th>Projection per layer</th><th>Shape</th><th>Rank16 adapter count</th></tr>'+rows.map(r=>'<tr>'+r.map(x=>'<td>'+esc(x)+'</td>').join('')+'</tr>').join('')+'<tr><th>Per layer total</th><td></td><td>271,360</td></tr><tr><th>32 layers</th><td></td><td>8,683,520</td></tr></table>';
 rowbars('metric-bars',[{id:0,text:'Base next-token',p:.4533994627},{id:1,text:'Adapted next-token',p:.5023765241}]);
}
const quiz=[{name:'Stored token pattern',saved:true,why:'A learned token representation is a reusable parameter row.'},{name:'This input’s Q vector',saved:false,why:'Q is computed from the input using a stored projection matrix; the Q vector is not that matrix.'},{name:'Attention share78%',saved:false,why:'An attention share belongs to this calculation and changes with the input.'},{name:'Learned output weights',saved:true,why:'Output weights are reusable saved parameters.'},{name:'Final128-number pattern',saved:false,why:'This is an input-dependent working result, even if software caches it.'}];
function renderQuiz(){ $('quiz-options').innerHTML=quiz.map((q,i)=>'<button data-quiz="'+i+'" class="'+(i===quizIndex?'picked':'')+'">'+esc(q.name)+'</button>').join('');document.querySelectorAll('[data-quiz]').forEach(b=>b.onclick=()=>{quizIndex=+b.dataset.quiz;renderQuiz();$('quiz-feedback').textContent=''})}
function answerQuiz(saved){$('quiz-feedback').textContent=(quiz[quizIndex].saved===saved?'Yes. ':'Try the other category. ')+quiz[quizIndex].why}
function short(v){return '['+v.slice(0,4).map(x=>fmt(x,4)).join(', ')+', …]'}
function renderMapping(){
 const t=tiny(),l=large(),i=t.ids.length-1,j=l.ids.length-1,rows=[
 ['Token pattern','1 number: a=3','128 measured values: '+short(t.embeddings[i]),'960 measured values: '+short(l.embeddings[j])],
 ['Position','No position vector','128-number learned addition; position0 '+short(t.positions[0]),'RoPE on Q/K; native8,192; app256'],
 ['Mixing / processed pattern','Shares .04,.18,.78 →h2.74','4layers ×4heads;32channels/head →128 final values '+short(t.final),'32layers;15query/5KVheads;64channels/head →960 final values'],
 ['Scores','3: .548,1.370,−.274','2,048 scores; selected-input best '+visible(DATA.tiny.vocab[t.top[0]])+' '+fmt(t.logits[t.top[0]],4),'49,152 scores; best '+visible(l.top[0].text)+' '+fmt(l.top[0].logit,4)],
 ['Output probabilities','Rounded27%,61%,12%','Unscaled best '+(t.probabilities[t.top[0]]*100).toFixed(3)+'%; total100% over2,048','Unscaled best '+(l.top[0].p*100).toFixed(3)+'%; total100% over49,152'],
 ['Saved parameters','3 output weights updated; others fixed','1,088,256; tied output/embedding table counted once','361,821,120 base;8,683,520 adapter parameters'],
 ];
 const html='<div class="tablewrap"><table><thead><tr><th>Property</th><th>Paper</th><th>Our tiny model</th><th>Larger comparison model</th></tr></thead><tbody>'+rows.map(r=>'<tr>'+r.map(x=>'<td>'+esc(x)+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
 $('mapping-table').innerHTML=html;$('print-mapping').innerHTML=html;
}
function renderAll(){renderVectors();renderPosition();renderHeads();renderDotOptions();renderSelection();renderDirection();renderMapping()}
$('prompt').innerHTML=DATA.tiny.prompts.map((p,i)=>'<option value="'+i+'">'+esc(p)+'</option>').join('');
$('prompt').onchange=()=>{promptIndex=+$('prompt').value;tokenIndex=0;drawIndex=0;renderAll()};
$('checkpoint').onchange=()=>{drawIndex=0;renderAll()};
$('visible').onchange=()=>{renderVectors();renderHeads()};
$('coordinate').oninput=renderPosition;
$('rope-position').oninput=renderRope;$('rope-pair').onchange=renderRope;
$('layer').onchange=()=>{layerIndex=+$('layer').value;renderHeads()};
$('lens').onchange=renderHeads;
$('dot-candidate').onchange=renderDot;$('dot-coordinate').oninput=renderDot;
$('temperature').oninput=()=>{drawIndex=0;renderSelection()};
$('seed').oninput=()=>{drawIndex=0;renderSelection()};
$('draw').onclick=()=>{drawIndex++;renderSelection()};$('reset-draw').onclick=()=>{drawIndex=0;renderSelection()};
$('vocab-search').oninput=()=>renderVocab();
$('paper-h').oninput=renderPaper;$('paper-state').onchange=renderPaper;
$('vector-direction').oninput=renderDirection;
$('saved-choice').onclick=()=>answerQuiz(true);$('working-choice').onclick=()=>answerQuiz(false);
$('claim-fit').onclick=()=>{$('claim-feedback').textContent='Supported by the recorded text-prediction metrics. It does not establish that every completion improves or that claims are true.'};
$('claim-truth').onclick=()=>{$('claim-feedback').textContent='Not established. Reference next-token accuracy is different from independent scientific fact-checking or clinical accuracy.'};
document.querySelectorAll('[data-jump]').forEach(b=>b.onclick=()=>$(b.dataset.jump).scrollIntoView({behavior:'smooth'}));
document.querySelectorAll('[data-count]').forEach(b=>b.onclick=()=>renderCounts(b.dataset.count));
$('print').onclick=()=>window.print();
$('replay-layers').onclick=()=>{if(timer){clearInterval(timer);timer=null;$('replay-layers').textContent='Follow the four recorded layer outputs →';return}layerIndex=0;$('layer').value=0;renderHeads();$('replay-layers').textContent='Stop following layer outputs';timer=setInterval(()=>{if(layerIndex===3){clearInterval(timer);timer=null;$('replay-layers').textContent='Follow the four recorded layer outputs →';return}layerIndex++;$('layer').value=layerIndex;renderHeads()},1200)};
renderAll();renderRope();renderPaper();renderCounts();renderQuiz();

"use strict";
// What the audience can use = visible groups ∪ previously known groups.
// Known values survive a mask. Never count a protected, unknown group as open.
function audienceCut(links,masked,known,keep){
 const available=g=>known.has(g)||!masked.has(g);
 const immutable=g=>known.has(g)||keep.has(g);
 const open=links.filter(e=>e.groups.every(available)),fixed=[],required=new Set();
 for(const e of open){
  const choices=e.groups.filter(g=>!immutable(g));
  if(!choices.length)fixed.push(e);
  else if(choices.length===1)required.add(choices[0]);
 }
 const rest=open.filter(e=>!fixed.includes(e)&&!e.groups.some(g=>required.has(g)));
 // After forced choices, König's theorem gives the minimum additional group count.
 return {open,fixed,plan:new Set([...required,...minimumCover(rest)])};
}
const showMethod=$('method').onclick;
function changeTab(tab){
 lv.pause();video.pause();$('evidence').querySelectorAll('video').forEach(v=>v.pause());
 if(tab!=='trail')$('trailBoard').replaceChildren();
 document.body.dataset.tab=tab;
 for(const [id,t] of [['homeLab','stress'],['trailDemo','trail'],['proofTab','results']]){
  if(t===tab)$(id).setAttribute('aria-current','page');else $(id).removeAttribute('aria-current');
 }
 $('method').onclick=tab==='stress'?showMethod:tab==='trail'?trailMethod:proofMethod;
 window.scrollTo(0,0);
}
function trailMethod(){
 modal('How Identity Trail works',`<h3>1 · Find possible connections</h3><p>BlinkVeil compares a name, workplace or ID with an account shown at a different moment. Shared handle text, matching domains and matching digits are clues. None proves identity.</p>
 <h3>2 · Choose what viewers know</h3><p>Known means someone has that information before watching. Masking a known value cannot erase their memory. Use Keep visible to protect a detail the tutorial needs to show.</p>
 <h3>3 · Plan the fewest changes</h3><p>When one endpoint is fixed, we must hide the other one. For the remaining pairs, a minimum vertex cover selects the fewest extra field groups. The graph counts groups, regardless of size or duration.</p>
 <p>Keep visible excludes a field from the suggested plan. Existing masks and timing buffers can still overlap it. Inspect the preview. The fictional exercise uses the exact cuts between its four screens.</p>
 <p class="note">This is a planning aid. A single clue may identify someone, an unexpected link may be missing, and audio may still reveal details. Review the full recording before sharing.</p>`);
}
let trailState=null,trailExample=null;
const kindTitle=m=>types[m.kind]?.[0]||'Field';
const groupLabel=(s,g)=>kindTitle(s.sources.find(m=>m.group===g));
const hiddenSet=s=>new Set([...s.base,...s.hidden]);
function buildTrail(fromEditor){
 const {links,masks:src}=fromEditor?{links:clues,masks:sourceMasks}:proofData.trail;
 const all=new Set(links.flatMap(l=>l.groups)),accounts=[...new Set(links.map(l=>l.groups[1]))];
 const sources=src.filter(m=>all.has(m.group));
 const base=new Set([...all].filter(g=>fromEditor&&sources.filter(m=>m.group===g).every(m=>protectedBySelection(mask(m.id)))));
 return {links,sources,all,accounts,base,live:fromEditor,hidden:new Set(),known:new Set(),keep:new Set(),anchor:accounts[0],undo:null};
}
function openTrail(fromEditor=false){
 if(fromEditor&&!clues.length)return;
 video.pause();drawMode(false);document.body.classList.add('inLab');changeTab('trail');
 trailState=fromEditor?buildTrail(true):(trailExample||=buildTrail(false));
 drawTrail();
}
function remember(s){
 s.undo={hidden:new Set(s.hidden),known:new Set(s.known),keep:new Set(s.keep),anchor:s.anchor};
}
function clueCard(s,g,anchor=false){
 const nodes=s.sources.filter(m=>m.group===g);
 const m=nodes[0],title=kindTitle(m),hidden=s.base.has(g)||s.hidden.has(g),known=s.known.has(g),keep=s.keep.has(g);
 const source=s.live?`<span class="privateValue">${nodes.length} appearance${nodes.length>1?'s':''} · Text withheld</span>`:`<img class="pixel" alt="${({person:'Mira Sen',organization:'Solara',identifier:'EMP-4821',login:'solara/mira.4821'})[m.kind]||title}" src="${m.crop}">`;
 const control=(action,pressed,text,hint,disabled)=>`<button type="button" data-act="${action}" data-g="${g}" aria-pressed="${pressed}" aria-label="${hint} · ${title}" title="${hint}" ${disabled?'disabled':''}>${text}</button>`;
 return `<div class="clueBox ${anchor?'rootCard':''} ${hidden?'veiled':''}" data-node="${g}" style="--tone:${types[m.kind][2]}">
  <div class="clueTop"><span>${icon(types[m.kind][1])}${title}</span><button class="plain jumpClue" data-act="inspect" data-g="${g}" title="${s.live?'Find in editor':'Inspect original fictional frame'}">${time(m.at).slice(0,5)} ${icon('scan-eye')}</button></div>
  <div class="frameCrop">${hidden?`<span class="blocked">${icon('eye-off')}Masked${known?' · still known':''}</span>`:source}</div>
  <div class="clueOpts">${control('mask',hidden,hidden?'Masked':'Mask',s.base.has(g)?'Already covered in your edit':'Mask in video',s.base.has(g)||keep)}${control('known',known,'Known','Viewer already knows this',false)}${control('keep',keep,'Keep visible','Keep visible in the tutorial',hidden)}</div>
  </div>`;
}
function drawTrail(focus=''){
 const s=trailState,a=s.anchor,masked=hiddenSet(s),cut=audienceCut(s.links,masked,s.known,s.keep);
 const open=cut.open.length,stuck=cut.fixed.length,n=cut.plan.size;
 const local=s.links.filter(e=>e.groups[1]===a),now=local.filter(e=>cut.open.includes(e));
 const other=s.all.size-masked.size;
 const planText=Array.from(cut.plan,g=>groupLabel(s,g));
 const selector=s.accounts.length>1?`<select aria-label="Account shown" id="anchorSelect">${s.accounts.map((g,i)=>`<option value="${g}" ${g===a?'selected':''}>${groupLabel(s,g)} ${i+1} / ${s.accounts.length}</option>`).join('')}</select>`:'';
 const reasons={name:'Name in handle',work:s.sources.find(m=>m.group===a).kind==='login'?'Workplace in login':'Domain match',digits:'Shared digits'};
 const branches=local.map(e=>`<div class="branch">${clueCard(s,e.groups[0])}<span class="edgeLabel ${cut.open.includes(e)?'linked':''}">${reasons[e.rule.split('-')[0]]}</span></div>`).join('');
 const headline=n?`Mask ${plural(n,'group')}`:stuck?'Constraints conflict':'Links interrupted';
 const why=stuck?`${plural(stuck,'link')} cannot be broken with this combination of known and required details. Review your assumptions.${n?' You can still interrupt the others.':''}`:
  n?`${planText.slice(0,4).join(' · ')}${n>4?' + '+(n-4):''}`:
  other?`${plural(other,'linked field')} still visible. A single clue may be enough to identify someone.`:'Check for sensitive details outside this graph before sharing.';
 const chosen=s.known.has(a)?1:s.keep.has(a)?2:0;
 const acct=s.sources.find(m=>m.group===a).kind==='login'?'login':'email';
 const choices=[['New viewer','No prior clues'],['Knows the '+acct,'They can match it from memory'],['Keep '+acct+' visible','The tutorial needs it on screen']];
 const custom=[...s.known,...s.keep].some(g=>g!==a)||s.keep.has(a)&&s.known.has(a);
 const takeaway=chosen===1?'The viewer remembers this '+acct+', even under a mask.':chosen===2?'This '+acct+' must stay in the video.':'Each line connects details from different moments.';
 $('trailBoard').innerHTML=`
 <div class="deskIntro"><div><div class="eyebrow"><span class="signal"></span>IDENTITY TRAIL <span class="slash">/</span> ${s.live?'YOUR EDIT':'FICTIONAL RECORDING'}</div>
 <h1>What can a viewer piece together?</h1><p>${s.live?'Model your audience before you export. Your edits stay in place.':'Four screens. One account. Change what the viewer knows and see which clues to hide.'}</p></div>
 <button id="seeStress" class="plain">${icon('film')}Try a one-frame leak ${icon('arrow-right')}</button></div>
 <div class="trailGrid">
 <section class="mapPanel" aria-label="Linked video clues"><div class="mapTop"><b>${s.live?'Linked moments':'8-second walkthrough'}</b>${selector}<span class="right">${plural(now.length,'open link')} here</span></div>
 <div id="mapBody" class="mapBody"><svg id="connections" aria-hidden="true"></svg><div id="branches">${branches}</div><div id="account">${clueCard(s,a,true)}<p>${takeaway}</p></div></div>
 <div class="mapFoot"><span><i class="lineKey"></i>Link open</span><span><i class="lineKey closed"></i>Interrupted</span><button class="plain right" id="trailReset">${icon('rotate-ccw')}Reset</button></div></section>
 <section class="planner" aria-label="Audience planner">
 <h2>Who’s watching?</h2>
 <div class="scenarios">${choices.map(([name,detail],i)=>`<button data-scenario="${i}" aria-pressed="${!custom&&chosen===i}" ${i===2&&s.base.has(a)?'disabled':''}><span class="dot"></span><span><b>${name}</b><small>${detail}</small></span></button>`).join('')}</div>
 <div class="outcome" aria-live="polite"><div class="measure"><span>Open links${s.accounts.length>1?' · all accounts':''}</span><strong class="${open?'':'fine'}">${open}<small> / ${s.links.length}</small></strong></div>
 <div class="recommend"><b>${headline}</b><p>${why}</p></div></div>
 <div class="planActions"><button id="takePlan" class="primary" ${!n?'disabled':''}>${n?'Apply minimum plan':stuck?'No further cuts':'Plan applied'}${icon(n?'arrow-right':'shield-check')}</button><button id="undoPlan" ${s.undo?'':'disabled'}>Undo</button></div>
 <button id="applyTrail">${icon('monitor-play')}${s.live?(s.hidden.size?'Add masks to my edit':'Return to editor'):'Preview in editor'}</button></section>
 </div>
 <div class="deskFoot"><span>${icon('info')}Possible matches only. Breaking links leaves individual clues. Review every frame before sharing.</span><button id="resultsShortcut" class="plain">See test results ${icon('arrow-right')}</button></div>`;
 icons();
 $('trailReset').onclick=()=>{const t=buildTrail(s.live);if(!s.live)trailExample=t;trailState=t;drawTrail('#trailReset')};
 if(selector)$('anchorSelect').onchange=e=>{s.anchor=e.target.value;drawTrail('#anchorSelect')};
 for(const b of $('trailBoard').querySelectorAll('[data-act]'))b.onclick=()=>{
  const {act,g}=b.dataset;
  if(act==='inspect')return inspectClue(s,g);
  remember(s);
  const set=act==='mask'?s.hidden:act==='known'?s.known:s.keep;
  set.has(g)?set.delete(g):set.add(g);
  drawTrail(`[data-act="${act}"][data-g="${g}"]`);
 };
 for(const b of $('trailBoard').querySelectorAll('[data-scenario]'))b.onclick=()=>{
  remember(s);
  const choice=Number(b.dataset.scenario);
  s.known.clear();s.keep.clear();
  if(choice===1)s.known.add(a);
  if(choice===2){s.hidden.delete(a);s.keep.add(a)}
  drawTrail('[data-scenario="'+choice+'"]');
 };
 $('takePlan').onclick=()=>{remember(s);for(const g of cut.plan)s.hidden.add(g);drawTrail('#undoPlan')};
 $('undoPlan').onclick=()=>{if(s.undo){Object.assign(s,s.undo);s.undo=null;drawTrail('#takePlan')}};
 $('applyTrail').onclick=()=>commitTrail(s);
 $('seeStress').onclick=()=>{changeTab('stress');selectTrial('scroll-4-1')};
 $('resultsShortcut').onclick=()=>openProof();
 if(focus)$('trailBoard').querySelector(focus)?.focus({preventScroll:true});
 paintLinks();
}
function paintLinks(){
 const box=$('mapBody');if(!box||!box.offsetWidth)return;
 const s=trailState,open=audienceCut(s.links,hiddenSet(s),s.known,s.keep).open;
 const root=box.getBoundingClientRect(),end=$('account').firstElementChild.getBoundingClientRect();
 const list=s.links.filter(e=>e.groups[1]===s.anchor);
 const small=matchMedia('(max-width:670px)').matches;
 $('connections').innerHTML=list.map((e,i)=>{
  const r=box.querySelector('[data-node="'+e.groups[0]+'"]').getBoundingClientRect();
  const x=r.right-root.left,y=r.top-root.top+r.height*.5;
  const u=small?end.right-root.left:end.left-root.left,v=end.top-root.top+end.height*(i+1)/(list.length+1);
  const path=small?`M ${x} ${y} H ${x+37-i*8} V ${v} H ${u}`:`M ${x} ${y} C ${x+(u-x)*.66} ${y}, ${x+(u-x)*.53} ${v}, ${u} ${v}`;
  return `<g class="${open.includes(e)?'openEdge':'cutEdge'}"><path d="${path}" fill="none"/><circle cx="${x}" cy="${y}" r="4"/><circle cx="${u}" cy="${v}" r="4"/></g>`;
 }).join('');
}
new ResizeObserver(paintLinks).observe($('trailBoard'));
document.fonts.ready.then(paintLinks);
function inspectClue(s,g){
 const src=s.sources.find(m=>m.group===g);
 if(s.live){
  modal('Find in editor','<p>The editor opens at the first detected appearance with your current masks. Unapplied planning changes will be discarded.</p><div class="actions"><button id="stayTrail">Cancel</button><button class="primary" id="goToMoment">Go to '+time(src.at)+'</button></div>');
  $('stayTrail').onclick=dismiss;
  $('goToMoment').onclick=()=>{showEditor();bring(mask(src.id))};
  return;
 }
 modal('Original frame · '+time(src.at),'<p>Fictional example · '+kindTitle(src)+'</p><img class="sourceStill" alt="Original fictional screen" src="'+src.still+'"><div class="actions"><button id="backTrail" class="primary">Back to trail</button></div>');
 dialog.classList.add('roomy');$('backTrail').onclick=dismiss;
}
function commitTrail(s){
 if(!s.live)return replaceEditor(()=>demo('trail',()=>{
  // The four tutorial screens have exact, non-overlapping cuts. In the
  // exercise only, respect those cuts so the previous clue's time buffer
  // never obscures a deliberately visible field. Imports retain all padding.
  for(const m of masks){
   m.enabled=s.hidden.has(m.group);
   if(m.enabled){m.start=m.first;m.end=m.until}
  }
  mode(true);render();atReadyFrame(144);toast('Fictional preview · review all visible fields');
 }));
 const snapshot=masks.map(m=>({...m}));
 for(const src of s.sources){
  if(!s.hidden.has(src.group))continue;
  const m=mask(src.id);
  if(!m||protectedBySelection(m))continue;
  // Preserve manually edited geometry. Retain its former footprint as a manual mask.
  if(m.enabled&&['x','y','w','h','start','end','motion'].some(k=>m[k]!==src[k])){
   const id='manual'+(++serial);
   masks.push({...m,id,group:id,kind:'manual'});
  }
  Object.assign(m,src,{enabled:true,motion:src.motion});
 }
 $('cover').dataset.sig='planned';showEditor();mode(true);render();
 if(s.hidden.size)audit(snapshot);
}
$('proofTab').onclick=()=>openProof();
function atReadyFrame(n){
 if(video.readyState>=1)seek(n);
 else video.addEventListener('loadedmetadata',()=>seek(n),{once:true});
}
if(location.hash==='#stress')openLab();
else if(location.hash==='#results')openProof();
else openTrail(false);

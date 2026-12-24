"use strict";
function explain(kind){
 return ({
  person:'The field label suggests a name. Its value appears beside or below that label.',
  organization:'The field label suggests an employer, workplace or school.',
  address:'A nearby field label suggests a postal or residential address.',
  identifier:'A nearby field label suggests a personal identifier or account number.',
  phone:'The text resembles a phone number. Other long numbers can match too.',
  secret:'The text resembles a credential or appears next to a credential label.',
  email:'The text matches an email address pattern.',
  ip:'The text has four number groups consistent with an IPv4 address.',
  path:'The text resembles a path that could include a username or private directory.',
  custom:'The recognized line includes one of your custom keywords.',
  manual:'You drew this mask. Review its position and time range.'
 })[kind];
}
// Compare automatic detections with their own selected mask, never claiming a privacy guarantee.
function protectedBySelection(m){
 const src=sourceMasks.find(a=>a.id===m.id);
 if(!src)return m.enabled;
 return !!(m.enabled&&m.start<=src.first&&m.end>=src.until&&m.x<=src.x&&m.y<=src.y&&
   m.x+m.w>=src.x+src.w&&m.y+m.h>=src.y+src.h);
}
function related(link){return masks.filter(m=>link.groups.includes(m.group))}
function remainingLinks(){return clues.filter(l=>l.groups.every(g=>masks.some(m=>m.group===g&&!protectedBySelection(m))))}
function reviewState(){
 const auto=masks.filter(m=>m.kind!=='manual');
 return {appearances:auto.length,remaining:auto.filter(m=>!protectedBySelection(m)).length,
   linkedPairs:clues.length,remainingPairs:remainingLinks().length,
   tracked:auto.filter(m=>m.motion?.length).length,brief:auto.filter(m=>m.until-m.first<12).length};
}
function bring(m,original=false){
 dismiss();drawMode(false);expanded.clear();expanded.add(m.group);mode(!original);render();focusMask(m);
 $('rows').querySelector('[data-group="'+m.group+'"]')?.scrollIntoView({block:'nearest'});
}
function audit(){
 const r=reviewState(),remaining=remainingLinks();
 const risk=masks.filter(m=>m.kind!=='manual'&&!protectedBySelection(m)).sort((a,b)=>a.at-b.at);
 let html='<div class="duo"><div><small>Appearances to check</small><b>'+r.appearances+' → '+r.remaining+'</b></div><div><small>Possible links still visible</small><b>'+r.linkedPairs+' → '+r.remainingPairs+'</b></div></div>'+
 '<p>Original → current selection. Counts compare detected regions with their own masks. A moved or shortened mask may need another look.</p>'+
 '<h3>Sharing presets</h3><div class="presets"><button id="public">'+icon('globe')+'Public · mask all</button><button id="internal">'+icon('building-2')+'Team · show names & workplaces</button></div>'+
 '<p class="sub">Presets reset automatic masks. Manual masks stay as edited.</p>';
 if(clues.length){
  html+='<h3>Clues across the recording</h3><p>Similar text can connect different moments. These matches are suggestions, not proof of identity.</p>';
  for(const [i,l] of clues.entries()){
   const list=related(l),exposed=remaining.includes(l);
   const why=l.rule==='work-email'?'An employer matches part of an email domain.':'An email handle matches the start of a name.';
   html+='<div class="clue"><div class="trailTitle"><b>'+why+'</b><span class="'+(exposed?'atRisk':'fine')+'">'+(exposed?'Check both':'Link interrupted')+'</span></div><div class="chain">';
   const ordered=list.slice().sort((a,b)=>a.first-b.first);
   for(const m of ordered.slice(0,8)){
    html+='<button data-seek="'+m.id+'" title="Review this appearance in the editor">'+icon(types[m.kind][1])+types[m.kind][0]+' · '+time(m.first).slice(0,5)+'</button>';
   }
   html+='</div>'+(list.some(m=>!protectedBySelection(m))?'<button class="plain fix" data-fix="'+i+'">Restore all masks in this link</button>':'')+'</div>';
  }
 }else html+='<div class="note">'+icon('info')+'No name or workplace links found in the recognized text. Review the clip for other clues.</div>';
 if(risk.length){
  html+='<h3>Check these moments</h3><div class="chain">'+risk.slice(0,10).map(a=>'<button data-seek="'+a.id+'">'+types[a.kind][0]+' · '+time(a.at)+'</button>').join('')+'</div>';
 }
 html+='<div class="actions"><button id="done" class="primary">Back to editor</button></div>';
 modal('Privacy review',html);dialog.classList.add('roomy');
 const apply=(which,team=false)=>{
   for(const m of which){
    const src=sourceMasks.find(a=>a.id===m.id);if(!src)continue;
    Object.assign(m,src,{enabled:!(team&&['person','organization'].includes(m.kind))});
   }
   $('cover').dataset.sig='reset';mode(true);render();audit();
 };
 $('public').onclick=()=>apply(masks);$('internal').onclick=()=>apply(masks,true);
 $('modal').querySelectorAll('[data-fix]').forEach(b=>b.onclick=()=>apply(related(clues[Number(b.dataset.fix)])));
 $('modal').querySelectorAll('[data-seek]').forEach(b=>b.onclick=()=>bring(mask(b.dataset.seek)));
 $('done').onclick=dismiss;
}
$('audit').onclick=audit;
if(offline){
 $('new').hidden=true;
 $('info').innerHTML=icon('monitor-play')+'<span>Offline preview</span>';
 $('info').onclick=()=>modal('Interactive preview','<p>These recordings use saved detections from BlinkVeil. Try the toggles, manual masks and privacy review. Run the included Python app for new scans, your own recordings, and verified MP4 export.</p>');
 $('keyword').hidden=$('rescan').hidden=true;
 $('export').innerHTML=icon('film')+'See export';
 $('export').onclick=()=>{
   modal('Reference export','<p>This is the verified export with all automatic masks enabled. Changes made in this offline preview apply only to the editor.</p><video controls playsinline class="saved" src="'+offline[key].output+'"></video>');
 };
}
icons();demo();

"use strict";
function explain(kind){
 return ({
  otp:'A short numeric code appears with an authentication, sign-in or verification label.',
  person:'The field label suggests a name. Its value appears beside or below that label.',
  organization:'The field label suggests an employer, workplace or school.',
  login:'A login label precedes a workspace and account handle.',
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

// Subtract the union of selected rectangles. This handles partial manual
// masks as well as tracked masks whose geometry changes at a keyframe.
function covers(target, boxes){
 const rect=m=>[m.x,m.y,m.x+m.w,m.y+m.h];
 let uncovered=[rect(target)];
 for(const box of boxes){
  const [l,t,r,b]=rect(box);
  const next=[];
  for(const [x,y,u,v] of uncovered){
   if(r<=x||b<=y||l>=u||t>=v){next.push([x,y,u,v]);continue}
   if(l>x)next.push([x,y,l,v]);
   if(r<u)next.push([r,y,u,v]);
   if(t>y)next.push([Math.max(x,l),y,Math.min(r,u),t]);
   if(b<v)next.push([Math.max(x,l),b,Math.min(r,u),v]);
  }
  uncovered=next;
  if(!uncovered.length)return true;
 }
 return false;
}
function protectedBySelection(m){
 const src=sourceMasks.find(a=>a.id===m.id);
 if(!src)return m.enabled;
 if(m.enabled&&m.start<=src.first&&m.end>=src.until&&m.motion===src.motion&&
    ['x','y','w','h'].every(k=>m[k]===src[k]))return true;
 const peers=active().filter(a=>a.end>src.first&&a.start<src.until);
 if(!peers.length)return false;
 const cuts=new Set([src.first]);
 for(const a of [...peers,src]){
  cuts.add(a.start);cuts.add(a.end);
  for(const [at] of a.motion||[])cuts.add(at);
 }
 for(const at of cuts)if(at>=src.first&&at<src.until&&
   !covers(position(src,at),peers.filter(a=>on(a,at)).map(a=>position(a,at))))return false;
 return true;
}
function related(link){return masks.filter(m=>link.groups.includes(m.group))}
function reviewState(){
 const auto=masks.filter(m=>m.kind!=='manual');
 const risk=auto.filter(m=>!protectedBySelection(m));
 const groups=new Set(risk.map(m=>m.group));
 const edges=clues.filter(l=>l.groups.every(g=>groups.has(g)));
 return {appearances:auto.length,remaining:risk.length,linkedPairs:clues.length,remainingPairs:edges.length,
   tracked:auto.filter(m=>m.motion?.length).length,brief:auto.filter(m=>m.until-m.first<12).length};
}
function remainingLinks(){
 const visible=new Set(masks.filter(m=>!protectedBySelection(m)).map(m=>m.group));
 return clues.filter(l=>l.groups.every(g=>visible.has(g)));
}
// Every returned edge joins an account (left) and a field (right).
// Maximum matching + alternating paths gives a minimum vertex cover.
// Units are distinct groups, not pixels or appearances.
function minimumCover(edges){
 const graph=new Map(),matched=new Map();
 for(const {groups:[field,account]} of edges){
  if(!graph.has(account))graph.set(account,new Set());
  graph.get(account).add(field);
 }
 function pair(a,seen){
  for(const f of graph.get(a)){
   if(seen.has(f))continue;
   seen.add(f);
   if(!matched.has(f)||pair(matched.get(f),seen)){matched.set(f,a);return true}
  }
  return false;
 }
 for(const a of graph.keys())pair(a,new Set());
 const left=new Set(matched.values()),right=new Set();
 function visit(a){
  for(const f of graph.get(a)){
   if(matched.get(f)===a||right.has(f))continue;
   right.add(f);
   if(matched.has(f)&&left.delete(matched.get(f)))visit(matched.get(f));
  }
 }
 for(const a of graph.keys())if(!left.has(a))visit(a);
 return new Set([...left,...right]);
}
function bring(m,original=false){
 dismiss();drawMode(false);expanded.clear();expanded.add(m.group);mode(!original);render();focusMask(m);
 $('rows').querySelector('[data-group="'+m.group+'"]')?.scrollIntoView({block:'nearest'});
}
function audit(undo=null){
 if(!(undo instanceof Array))undo=null;
 const r=reviewState(),remaining=remainingLinks(),cut=minimumCover(remaining);
 const risk=masks.filter(m=>m.kind!=='manual'&&!protectedBySelection(m)).sort((a,b)=>a.at-b.at);
 const labels=Array.from(cut,g=>types[masks.find(m=>m.group===g).kind][0]);
 let html='<div class="duo"><div><small>Uncovered appearances</small><b>'+r.appearances+' → '+r.remaining+'</b></div><div><small>Possible links visible</small><b>'+r.linkedPairs+' → '+r.remainingPairs+'</b></div></div>'+
 '<p>Original → current selection. Coverage includes manual masks. Similar text can connect moments without proving anyone’s identity.</p>';
 if(clues.length){
  html+='<button class="planLink" id="audiencePlan">'+icon('link-2')+'Plan for what viewers already know'+icon('arrow-right')+'</button>';
  const anchors=[...new Set(clues.map(l=>l.groups[1]))];
  if(cut.size)html+='<div class="cut"><b>Interrupt '+remaining.length+' visible link'+(remaining.length===1?'':'s')+'</b><p>Fewest groups to mask · '+labels.slice(0,5).join(', ')+(labels.length>5?'…':'')+'. Other fields can still identify someone.</p><button class="primary" id="cut">Mask '+cut.size+' group'+(cut.size===1?'':'s')+'</button></div>';
  else html+='<div class="cut"><b>'+icon('link-2')+' Detected links interrupted</b><p>'+(risk.length?'Other detected fields are still visible. Mask all before sharing publicly.':'Check the video for details outside the detected regions.')+'</p></div>';
  if(undo)html+='<button class="plain fix" id="undoTrail">Undo last change</button>';
  for(const a of anchors){
   const links=clues.filter(l=>l.groups[1]===a),nodes=[a,...links.map(l=>l.groups[0])];
   const open=links.filter(e=>remaining.includes(e)).length,seen=masks.filter(m=>nodes.includes(m.group)).sort((a,b)=>a.first-b.first);
   const host=masks.find(m=>m.group===a),h=host.kind==='email'?'email':'login';
   html+='<div class="clue"><div class="trailTitle"><b>'+nodes.length+' clues around one '+h+'</b><span class="'+(open?'atRisk':'fine')+'">'+open+' of '+links.length+' links open</span></div><div class="trailNodes">';
   for(const m of seen.slice(0,16)){
    const rule=links.find(e=>e.groups[0]===m.group)?.rule.split('-')[0];
    const why={name:'Name matches the handle stem',work:'Organization matches the '+(h==='email'?'domain':'workspace'),digits:'ID and handle share ending digits'}[rule]||'Account connects the clues';
    const covered=protectedBySelection(m);
    const sampleCrop=clipId==='trail'?'<canvas class="clueCrop right" width="292" height="54" data-crop="'+m.id+'" aria-label="Fictional '+types[m.kind][0]+'"></canvas>':'';
    html+='<button data-seek="'+m.id+'"><span class="nodeIcon" style="--c:'+types[m.kind][2]+'">'+icon(types[m.kind][1])+'</span><span><b>'+types[m.kind][0]+' · '+time(m.first)+'</b><small>'+why+'</small></span>'+sampleCrop+'<small class="'+(sampleCrop?'':'right ')+(covered?'fine':'atRisk')+'">'+(covered?'Masked':'Visible')+'</small></button>';
   }
   html+='</div></div>';
  }
 }else html+='<div class="note">'+icon('info')+'No links between detected fields and accounts. Check for clues the scanner may have missed.</div>';
 if(risk.length&&clipId!=='trail'){
  html+='<h3>Review visible fields</h3><div class="chain">'+risk.slice(0,10).map(a=>'<button data-seek="'+a.id+'">'+types[a.kind][0]+' · '+time(a.at)+'</button>').join('')+'</div>';
 }
 html+='<h3>Sharing presets</h3><div class="presets"><button id="public">'+icon('globe')+'Public · mask all</button><button id="internal">'+icon('building-2')+'Team · show names & workplaces</button></div>'+
 '<p class="sub">Resets automatic masks. Manual masks stay as edited.</p><div class="actions">'+
 (clipId==='trail'?'<button id="uncover">Reveal fictional clues</button>':'')+'<button id="done" class="primary">Back to editor</button></div>';
 modal('Identity trail',html);dialog.classList.add('roomy');$('dialog').scrollTop=0;
 if($('audiencePlan'))$('audiencePlan').onclick=()=>{dismiss();openTrail(true)};
 for(const c of $('modal').querySelectorAll('[data-crop]')){
  const m=sourceMasks.find(a=>a.id===c.dataset.crop);
  if(m&&!protectedBySelection(mask(m.id)))drawEvidence(c,video.src,m.first,[m.x-1,m.y-4,m.x+291,m.y+50]);
 }
 const apply=(which,preset='')=>{
   const snapshot=masks.map(m=>({...m}));
   for(const m of which){
    const src=sourceMasks.find(a=>a.id===m.id);if(!src)continue;
    Object.assign(m,src,{enabled:preset!=='demo'&&!(preset==='team'&&['person','organization'].includes(m.kind))});
   }
   $('cover').dataset.sig='reset';mode(true);render();audit(snapshot);
 };
 $('public').onclick=()=>apply(masks);$('internal').onclick=()=>apply(masks,'team');
 if($('uncover'))$('uncover').onclick=()=>apply(masks,'demo');
 if($('cut'))$('cut').onclick=()=>apply(masks.filter(m=>cut.has(m.group)));
 if($('undoTrail'))$('undoTrail').onclick=()=>{masks=undo;$('cover').dataset.sig='undo';mode(true);render();audit()};
 $('modal').querySelectorAll('[data-seek]').forEach(b=>b.onclick=()=>bring(mask(b.dataset.seek)));
 $('done').onclick=dismiss;
}
$('audit').onclick=()=>audit();
if(offline){
 $('new').hidden=true;
 $('info').innerHTML=icon('monitor-play')+'<span>Offline preview</span>';
 $('info').onclick=()=>modal('Interactive preview','<p>These recordings use saved detections from BlinkVeil. Try the toggles, manual masks and identity trail. Run the Python app for new scans, your own recordings and verified MP4 export.</p>');
 $('keyword').hidden=$('rescan').hidden=true;
 $('export').innerHTML=icon('film')+'See export';
 $('export').onclick=()=>{
   modal('Reference export','<p>This is a saved export with the initial automatic masks. Changes in the offline editor affect the preview only.</p><video controls playsinline class="saved" src="'+offline[key].output+'"></video>');
 };
}
icons();

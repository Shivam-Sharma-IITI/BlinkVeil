"use strict";
const $=id=>document.getElementById(id), video=$('video'), dialog=$('dialog'), fps=24;
const offline=window.BLINKVEIL_REEL || null;
const types={
 otp:['Sign-in code','key-round','#ffcf72'],
 login:['Workspace login','user-round','#9de8fa'],
 person:['Name','user-round','#ff95b9'],identifier:['Personal ID','id-card','#ef99ed'],
 organization:['Workplace','building-2','#f3d98c'],address:['Street address','map-pin','#8dc9a4'],
 email:['Email address','mail','#bf9dff'],phone:['Phone number','phone','#6bdac9'],
 ip:['IP address','globe','#8bb9ff'],secret:['API key / secret','key-round','#ffb575'],
 path:['File path','folder','#ff92ad'],custom:['Keyword','text-search','#e1de86'],
 manual:['Manual mask','square-dashed','#c0ff65']
};
const icon=name=>'<i data-lucide="'+name+'"></i>';
let hasAudio=false,clues=[],clipId='',sourceMasks=[];
let key='', name='', sample=false, masks=[], phrases=[], frames=0, stats={}, pending=false, frame=0;
let selected='', expanded=new Set(), drawing=false, anchor=null, serial=0, toastTimer, thumbnails=[];
const pad=n=>String(n).padStart(2,'0');
const clock=t=>pad(Math.floor(t/60))+':'+pad(t%60);
const time=n=>clock(Math.floor(n/fps))+'.'+pad(Math.round(n%fps/fps*100));
const on=(m,n)=>m.enabled&&m.start<=n&&m.end>n;
const mask=id=>masks.find(m=>m.id===id);
const active=()=>masks.filter(m=>m.enabled);
const redacted=()=>$('after').getAttribute('aria-pressed')==='true';
const clamp=(n,l,h)=>Math.max(l,Math.min(n,h));
function toast(s){$('toast').textContent=s;$('toast').hidden=false;clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('toast').hidden=true,3500)}
async function api(path,data){
 const opt={headers:{'X-BlinkVeil':'editor'}};
 if(data!==undefined){
  opt.method='POST';
  if(data instanceof File) opt.body=data;
  else {opt.headers['Content-Type']='application/json';opt.body=JSON.stringify(data)}
 }
 const r=await fetch('/api/'+path,opt);
 const out=await r.json();
 if(!r.ok)throw Error(typeof out.detail==='string'?out.detail:'Unable to process this request.');
 return out;
}
const release=id=>!offline&&id&&fetch('/api/'+id+'/close',{method:'POST',keepalive:true,headers:{'X-BlinkVeil':'editor'}}).catch(()=>{});
function modal(title,html,locked=false){
 $('lv').pause();
 video.pause();dialog.classList.remove('roomy');$('modalTitle').textContent=title;$('modal').innerHTML=html;
 $('close').hidden=locked;icons();if(!dialog.open)dialog.showModal();
}
function dismiss(){dialog.classList.remove('roomy');dialog.close();$('modal').replaceChildren()}
$('close').onclick=dismiss;
dialog.oncancel=e=>{if(pending)e.preventDefault()};
dialog.onclick=e=>{if(!pending&&e.target===dialog){const r=dialog.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)dismiss()}};
const fail=e=>{
 modal('Could not finish','<p id="why"></p><div class="actions"><button id="ok">Close</button></div>');
 $('why').textContent=e.message==='Failed to fetch'?'The local server is unavailable. Start BlinkVeil again and reopen the video.':e.message;$('ok').onclick=dismiss;
};
const delay=n=>new Promise(r=>setTimeout(r,n));
async function job(title,path,body,done,fresh=false){
 if(pending)return;
 pending=true;drawMode(false);
 modal(title,'<div id="meter"><div style="width:1%"></div></div><p id="message" role="status">Working on this device…</p><div class="note">'+icon('lock-keyhole')+'Your recording stays on this computer.</div>',true);
 let res;
 try{
  res=await api(path,body);
  while(res.state==='running'||res.state==='starting'){
   $('meter').firstChild.style.width=(res.percent||1)+'%';
   $('message').textContent=(res.message||'Preparing')+' · '+(res.percent||0)+'%';
   await delay(350);res=await api(res.key);
  }
  if(res.state==='error')throw Error(res.message);
  dismiss();await done(res);
 }catch(e){if(fresh&&res?.key!==key)release(res?.key);fail(e)}
 finally{pending=false}
}
const samples={
 version:['Version number','Review a mistaken IP address mask','2s'],
 trail:['Identity trail','Four screens, one login and no complete email','8s'],
 sample:['Profile walkthrough','A six-frame notification','12s'],
 clues:['Scattered clues','Name, employer and email across three screens','9s'],
 scroll:['Scrolling contacts','Follow a phone number and email','3s'],
 editor:['Code editor','Find a path, key and IP in dark mode','2.5s'],
 profile:['Account form','Review the name and a pop-up','2.5s']
};
function openVideo(){
 if(offline)return gallery();
 modal('Open video','<button class="drop" id="browse">'+icon('upload')+'Choose a file or drop it here<small>MP4, MOV, WebM or AVI · 3 minutes · 300 MB</small></button><p>Use a screen recording with clear English text. The 720p preview is silent. You can choose to keep the audio at export. Opening a clip replaces current edits.</p><div class="actions"><button id="try">'+icon('monitor-play')+'Explore sample recordings</button></div>');
 $('browse').onclick=()=>$('file').click();$('try').onclick=gallery;
}
function gallery(){
 modal('Sample recordings','<p>These clips use fictional details and precomputed scans. Opening a clip replaces your edits.</p><div class="gallery">'+Object.entries(samples).map(([id,[label,desc,duration]],i)=>
 '<button class="choice" data-case="'+id+'"><span class="catIcon">'+icon(['link-2','monitor-play','link-2','mouse-pointer-2','key-round','user-round'][i])+'</span><span><b>'+label+'</b><small>'+desc+'</small></span><small class="right">'+duration+'</small></button>').join('')+'</div><p>'+(offline?'This interactive preview works offline. Run the Python app to scan and export your own videos.':'To run the local scanner on a sample, open it and click Rescan.')+'</p>');
 $('modal').querySelectorAll('[data-case]').forEach(el=>el.onclick=()=>{dismiss();demo(el.dataset.case)});
}
$('sample').onclick=$('examples').onclick=gallery;
$('new').onclick=openVideo;
$('file').onchange=()=>{loadFile($('file').files[0]);$('file').value=''};
window.ondragover=e=>e.preventDefault();
window.ondrop=e=>{e.preventDefault();if(!pending&&(!dialog.open||$('browse')))loadFile(e.dataTransfer.files[0])};
function loadFile(f){
 if(offline)return toast("Open the full app to scan your own video.");
 if(!f||pending)return;
 if(f.size>300*1024*1024)return fail(Error('Choose a clip under 300 MB.'));
 job('Scanning recording','open',f,r=>load(r,f.name,false),true);
}
function demo(id='sample',done=null){
 const open=r=>{load(r,samples[id][0]+'.mp4',id);if(done)done()};
 if(offline)return open({...offline[id],key:id});
 job('Opening sample','sample/'+id,{},open,true);
}
window.addEventListener('pagehide',e=>{if(!e.persisted)release(key)});
setInterval(()=>{if(!offline&&key&&!document.hidden)api(key).catch(()=>{})},300000);
function load(r,file,isDemo){
 showEditor();
 const old=key;key=r.key;frames=r.frames;stats=r.stats;sample=!!isDemo;name=file;clipId=isDemo||'';
 clues=r.links||[];hasAudio=!!r.audio;drawMode(false);sourceMasks=r.masks;
 masks=r.masks.map(m=>({...m,enabled:true}));phrases=[];expanded.clear();selected='';thumbnails=[];
 $('filename').textContent=name;$('filename').title=name;$('rows').scrollTop=0;$('duration').textContent=time(frames);
 video.src=offline?offline[key].video:'/api/'+key+'/video';video.load();$('zoom').value=100;$('line').style.width='';$('scroll').scrollLeft=0;
 $('cover').dataset.sig='reset';
 video.onloadedmetadata=()=>{video.playbackRate=Number($('speed').value);seek(clipId==='sample'?30:0);makeStrip(key)};
 mode(true);render();if(old!==key&&old!==liveKey)release(old);
 if(!sample)toast('Scan complete · '+masks.length+' detections');
}
function scan(){
 modal('Scan settings','<label>Additional keywords, one per line<textarea rows="4" id="terms" maxlength="1515" placeholder="e.g. a client name or project title"></textarea></label><p>Up to 15 phrases. Matching ignores case and spaces. A match covers the entire text line. Rescanning replaces automatic detections and keeps your manual masks.</p><div class="actions"><button id="go" class="primary">'+icon('scan-line')+'Scan video</button></div>');
 $('terms').value=phrases.join('\n');$('terms').focus();
 $('go').onclick=()=>{
  const extra=[...new Set($('terms').value.split('\n').map(x=>x.trim()).filter(Boolean))];
  if(extra.length>15||extra.some(p=>p.length>100))return $('terms').setCustomValidity('Use up to 15 keywords of 100 characters each.'),$('terms').reportValidity();
  job('Scanning recording',key+'/scan',{phrases:extra},r=>{
   phrases=extra;stats=r.stats;clues=r.links||[];sourceMasks=r.masks;$('cover').dataset.sig='rescan';expanded.clear();selected='';
   masks=[...r.masks.map(m=>({...m,enabled:true})),...masks.filter(m=>m.kind==='manual')];
   mode(true);render();toast('Scan complete · '+r.masks.length+' detections');
  });
 };$('terms').oninput=()=>$('terms').setCustomValidity('');
}
$('keyword').onclick=$('rescan').onclick=scan;
function render(){
 const groups=new Map(),n=active().length;
 masks.forEach(m=>{if(!groups.has(m.group))groups.set(m.group,[]);groups.get(m.group).push(m)});
 $('count').textContent=masks.length;$('selected').textContent=n+' of '+masks.length+' selected';
 $('toggle').textContent=n===masks.length?'Deselect all':'Select all';$('toggle').disabled=!masks.length;
 $('export').disabled=!frames;
 if(!offline)$('export').innerHTML=n?icon('download')+'Export<span class="wide"> video</span>':icon('scan-eye')+'Check again';
 $('total').textContent='720p  ·  24 fps  ·  '+(hasAudio?'Muted preview':'No audio');
 const summary=reviewState();
 $('audit').classList.toggle('warning',summary.remaining>0);
 $('audit').title=summary.remaining+' unmasked appearances · '+clues.length+' possible links';
 let html='';
 for(const [g,list] of groups){
  const m=list[0],[title,symbol,c]=types[m.kind],num=list.filter(a=>a.enabled).length;
  const text=(list.length>1?list.length+' appearances':'1 appearance')+(list.some(a=>a.motion?.length)?' · Tracked':'')+(m.repair?' · Repaired':'');
  const state=num===list.length?'true':num?'mixed':'false',open=expanded.has(g);
  html+='<div class="group" data-group="'+g+'" style="--c:'+c+'"><div class="cat">'+
   '<button class="catMain" data-expand="'+g+'" aria-expanded="'+open+'"><span class="catIcon">'+icon(symbol)+'</span><span><b>'+title+'</b><small>'+text+'</small></span>'+icon(open?'chevron-down':'chevron-right')+'</button>'+
   '<button class="switch" role="checkbox" aria-checked="'+state+'" aria-label="Mask all '+title+' occurrences" data-switch="'+g+'"></button></div>';
  if(open)html+='<p class="why">'+explain(m.kind)+'</p>';
  if(open)for(const a of list){
   html+='<div class="match"><input type="checkbox" data-select="'+a.id+'" aria-label="Mask at '+time(a.at)+'" '+(a.enabled?'checked':'')+'>'+
    '<button class="plain jump" data-jump="'+a.id+'" title="Jump to detection">'+time(a.start)+' – '+time(a.end)+'</button>'+
    '<button class="plain" data-edit="'+a.id+'" title="Edit mask" aria-label="Edit mask">'+icon('pencil')+'</button></div>';
  }
  html+='</div>';
 }
 const flashes=masks.filter(m=>m.kind!=='manual'&&m.until-m.first<12&&m.first>=m.start&&m.first<m.end);
 $('flash').hidden=!flashes.length;
 if(flashes.length){
  let current=0;
  $('brief').textContent=flashes.length===1?'Brief exposure · ~'+((flashes[0].until-flashes[0].first)/fps).toFixed(2)+'s':flashes.length+' brief exposures · Jump to next';
  $('flash').onclick=()=>{
   const a=flashes[current++%flashes.length];focusMask(a);
   toast(types[a.kind][0]+' at '+time(a.at)+' · '+(a.enabled?'Masked':'Unmasked'));
  };
 }
 $('rows').innerHTML=html||'<p class="empty">No automatic matches. Review the clip and draw masks over anything you want hidden.</p>';
 timeline();icons();overlay();drawStrip();
}
$('rows').onclick=e=>{
 const el=e.target.closest('button,input');if(!el)return;
 const {expand:g,switch:s,select:id,jump,edit}=el.dataset;
 if(g){
  if(expanded.has(g)){expanded.delete(g);selected=''}
  else{expanded.add(g);focusMask(masks.find(m=>m.group===g))}
  render();const el=$('rows').querySelector('[data-group="'+g+'"]');
  if(el.offsetHeight<$('rows').clientHeight)el.scrollIntoView({block:'nearest'});
 }else if(s){
  const list=masks.filter(m=>m.group===s),enable=list.some(m=>!m.enabled);
  list.forEach(m=>m.enabled=enable);mode(true);render();
 }else if(id){mask(id).enabled=el.checked;mode(true);render()}
 else if(jump)focusMask(mask(jump));else if(edit)editor(mask(edit));
};
$('toggle').onclick=()=>{const v=active().length!==masks.length;masks.forEach(m=>m.enabled=v);mode(true);render()};
function focusMask(m){
 video.pause();selected=m.id;seek(m.at);overlay();highlight();
}
function highlight(){document.querySelectorAll('.clip').forEach(a=>a.classList.toggle('focus',a.dataset.id===selected))}
function mode(b){
 $('before').setAttribute('aria-pressed',!b);$('after').setAttribute('aria-pressed',b);
 overlay();drawStrip();
}
$('before').onclick=()=>{drawMode(false);mode(false)};$('after').onclick=()=>mode(true);
function position(m,t){
 if(!m.motion?.length)return m;
 let lo=0,hi=m.motion.length;
 while(lo<hi){const mid=(lo+hi)>>1;if(m.motion[mid][0]<=t)lo=mid+1;else hi=mid}
 if(!lo)return m;
 const [,dx,dy]=m.motion[lo-1];
 return {...m,x:clamp(m.x+dx,0,1280-m.w),y:clamp(m.y+dy,0,720-m.h)};
}
function geometry(m){return 'left:'+m.x/12.8+'%;top:'+m.y/7.2+'%;width:'+m.w/12.8+'%;height:'+m.h/7.2+'%'}
function overlay(){
 const a=redacted()?masks.filter(m=>on(m,frame)):[];
 const sig=a.map(m=>m.id+(m.motion?.length?':'+frame:'')).join(',')+selected;
 if($('cover').dataset.sig===sig||anchor)return;
 $('cover').dataset.sig=sig;
 $('cover').innerHTML=a.map(m=>'<div class="box '+(m.id===selected?'focus':'')+'" style="'+geometry(position(m,frame))+'" data-id="'+m.id+'" title="Edit '+types[m.kind][0]+' mask"></div>').join('');
}
function drawMode(v){
 drawing=v;anchor=null;$('draft')?.remove();$('hint').hidden=!v;
 $('draw').setAttribute('aria-pressed',v);$('cover').classList.toggle('drawing',v);
 if(v){video.pause();mode(true)}
}
$('draw').onclick=()=>drawMode(!drawing);
function coords(e){
 const r=$('cover').getBoundingClientRect();
 return [clamp(Math.round((e.clientX-r.x)*1280/r.width),0,1280),clamp(Math.round((e.clientY-r.y)*720/r.height),0,720)];
}
function region(e){
 const [x,y]=coords(e),[a,b]=anchor;
 return {x:Math.min(x,a),y:Math.min(y,b),w:Math.abs(x-a),h:Math.abs(y-b)};
}
$('cover').onpointerdown=e=>{
 if(!drawing||e.button!==0)return;
 anchor=coords(e);$('cover').setPointerCapture(e.pointerId);
 $('cover').insertAdjacentHTML('beforeend','<div id="draft" class="box draft"></div>');
};
$('cover').onpointermove=e=>{if(anchor)$('draft').style.cssText=geometry(region(e))};
$('cover').onpointercancel=()=>drawMode(false);
$('cover').onpointerup=e=>{
 if(!anchor)return;
 const rect=region(e);anchor=null;$('draft').remove();
 if(rect.w<8||rect.h<8)return toast('Draw a larger rectangle.');
 const id='manual'+(++serial);
 setTimeout(()=>{drawMode(false);editor({id,group:id,...rect,kind:'manual',enabled:true,start:0,end:frames,at:frame},true)},0);
};
$('cover').onclick=e=>{if(!drawing){if(e.target.dataset.id)editor(mask(e.target.dataset.id));else play()}};
function editor(m,creating=false){
 focusMask(m);
 const field=(id,label,value,step='1')=>'<label>'+label+'<input type="number" id="f'+id+'" min="0" step="'+step+'" value="'+value+'"></label>';
 modal(creating?'New mask':'Edit '+types[m.kind][0].toLowerCase(),
  '<p>'+(m.motion?.length?'This mask follows motion. Edits adjust the base rectangle for the whole track.':'Set the rectangle on the 1280 × 720 frame.')+' The end time is exclusive.</p><br>'+
  '<div class="fieldHead">'+field('start','Start (seconds)',(m.start/24).toFixed(3),'.001')+field('end','End (seconds)',(m.end/24).toFixed(3),'.001')+'</div>'+
  '<div class="fieldHead">'+['x','y','w','h'].map((k,i)=>field(k,['Left','Top','Width','Height'][i],m[k])).join('')+'</div>'+
  '<p id="err" class="error"></p><div class="actions">'+(!creating&&m.kind==='manual'?'<button id="del">'+icon('trash-2')+'Remove</button>':'<button id="cancel">Cancel</button>')+'<button class="primary" id="save">Save mask</button></div>');
 if($('cancel'))$('cancel').onclick=dismiss;
 if($('del'))$('del').onclick=()=>{masks=masks.filter(a=>a.id!==m.id);selected='';dismiss();render()};
 $('save').onclick=()=>{
  const val=k=>$('f'+k).valueAsNumber;
  const [x,y,w,h]=['x','y','w','h'].map(val);
  const start=Math.round(val('start')*fps),end=Math.round(val('end')*fps);
  if(![x,y,w,h,start,end].every(Number.isInteger)||x<0||y<0||x+w>1280||y+h>720||w<4||h<4||start<0||end>frames||end<=start){
   $('err').textContent='Keep times inside the clip and use whole pixels within the frame (minimum 4 × 4).';return
  }
  Object.assign(m,{x,y,w,h,start,end,enabled:true,at:clamp(m.at,start,end-1)});
  if(creating)masks.push(m);
  $('cover').dataset.sig='';dismiss();mode(true);render();focusMask(m);
 };
}
function seek(n,stay=false){
 if(!frames)return;
 video.pause();n=clamp(Math.round(n),0,frames-1);
 video.currentTime=(n+.05)/fps;update(n,stay);
}
function update(n,stay=false){
 if(!frames)return;
 frame=clamp(n,0,frames-1);
 $('now').textContent=time(frame);$('playhead').style.left=(frame/frames*100)+'%';
 const s=$('scroll'),x=$('line').offsetWidth*frame/frames;
 if(!stay&&(x<s.scrollLeft||x>s.scrollLeft+s.clientWidth-15))s.scrollLeft=x-s.clientWidth*.3;
 overlay();
}
function play(){
 if(drawing||!frames)return;
 if(!video.paused){video.pause();return}
 selected='';highlight();if(frame>=frames-1)video.currentTime=0;
 video.play().catch(()=>toast('Could not play video. Reopen the file.'));
}
let playback=0;
function tick(run){
 if(video.paused||run!==playback)return;
 // Use the presented frame's timestamp when available. The playback clock can
 // run ahead of the pixels on screen, especially during fast scrolling.
 if(video.requestVideoFrameCallback){
  video.requestVideoFrameCallback((_,meta)=>{
   if(video.paused||run!==playback)return;
   update(Math.round(meta.mediaTime*fps));tick(run);
  });
 }else{
  update(Math.floor(video.currentTime*fps));requestAnimationFrame(()=>tick(run));
 }
}
function playIcon(){
 $('play').innerHTML=icon(video.paused?'play':'pause');$('play').setAttribute('aria-label',video.paused?'Play':'Pause');icons();
}
video.onplay=()=>{playIcon();tick(++playback)};video.onpause=()=>{playback++;playIcon()};video.onended=()=>update(frames-1);
$('play').onclick=play;$('prev').onclick=()=>seek(frame-1);$('next').onclick=()=>seek(frame+1);
$('speed').onchange=()=>video.playbackRate=Number($('speed').value);
$('full').onclick=()=>document.fullscreenElement?document.exitFullscreen():document.querySelector('.viewer').requestFullscreen();
document.onfullscreenchange=()=>{$('full').innerHTML=icon(document.fullscreenElement?'minimize':'maximize');icons()};
function timeline(){
 if(!frames)return;
 const rows=[];
 for(const m of [...masks].sort((a,b)=>a.start-b.start)){
  let row=rows.find(r=>r.at(-1).end<=m.start);
  if(!row){row=[];rows.push(row)}
  row.push(m);
 }
 $('tracks').innerHTML=rows.map(r=>'<div class="lane">'+r.map(m=>{
  const [title,symbol,c]=types[m.kind];
  return '<button data-id="'+m.id+'" class="clip '+(m.enabled?'':'off')+'" title="'+title+' · '+time(m.start)+' to '+time(m.end)+'" style="--c:'+c+';left:'+m.start/frames*100+'%;width:'+((m.end-m.start)/frames*100)+'%">'+icon(symbol)+'<span>'+title+'</span></button>'
 }).join('')+'</div>').join('');
 highlight();ruler();update(frame,true);
}
function ruler(){
 const n=Math.max(2,Math.min(Math.ceil(frames/24),Math.floor($('line').offsetWidth/76)));
 let h='';
 for(let k=0;k<=n*4;k++){
  const percent=k/(n*4),t=Math.round(frames*percent/24);
  h+=k%4?'<span class="tick" style="left:'+100*percent+'%"></span>':'<span style="left:'+100*percent+'%">'+(frames<48?(frames*percent/24).toFixed(2)+'s':clock(t))+'</span>';
 }
 $('ruler').innerHTML=h;
}
let dragging=false;
function scrub(e){
 const rect=$('line').getBoundingClientRect();
 seek((e.clientX-rect.left)/rect.width*frames,true);
}
$('line').onpointerdown=e=>{
 if(e.button!==0)return;
 const target=e.target.closest('.clip');if(target)return;
 dragging=true;$('line').setPointerCapture(e.pointerId);scrub(e);
};
$('line').onpointermove=e=>{if(dragging)scrub(e)};
$('line').onlostpointercapture=()=>dragging=false;
$('line').onclick=e=>{
 const target=e.target.closest('.clip');if(!target)return;
 const m=mask(target.dataset.id);expanded.add(m.group);render();focusMask(m);
 $('rows').querySelector('[data-group="'+m.group+'"]').scrollIntoView({block:'nearest'});
};
function zoom(){
 const n=Number($('zoom').value);
 $('line').style.width='calc('+n+'% - 12px)';
 $('scroll').scrollLeft=frame/frames*$('line').offsetWidth-$('scroll').clientWidth/2;
 ruler();drawStrip();
}
$('out').onclick=()=>{$('zoom').stepDown();zoom()};$('in').onclick=()=>{$('zoom').stepUp();zoom()};
$('zoom').oninput=zoom;
async function makeStrip(token){
 const img=new Image();
 img.src=offline?offline[token].strip:'/api/'+token+'/strip';
 try {await img.decode()}catch{return}
 if(token!==key)return;
 const size=Math.min(frames,24);
 thumbnails=Array.from({length:size},(_,i)=>{
  const c=document.createElement('canvas');c.width=192;c.height=108;
  c.getContext('2d').drawImage(img,i*192,0,192,108,0,0,192,108);
  return {c,at:Math.floor((i+.5)*frames/size)};
 });
 drawStrip();
}
function drawStrip(){
 const c=$('strip'),w=c.clientWidth,h=c.clientHeight;
 if(!w||!h)return;
 const d=Math.min(2,devicePixelRatio,12000/w);
 c.width=w*d;c.height=h*d;const ctx=c.getContext('2d');ctx.scale(d,d);
 const count=Math.max(1,Math.round(w/h*9/16)),width=w/count;
 for(let i=0;i<count;i++){
  const t=thumbnails[Math.floor((i+.5)/count*Math.min(frames,24))];if(!t)continue;
  ctx.drawImage(t.c,i*width,0,width+1,h);
  if(redacted())for(const m of masks)if(on(m,t.at)){
   const pt=position(m,t.at);ctx.fillStyle='#000';ctx.fillRect((i+pt.x/1280)*width,pt.y/720*h,Math.ceil(m.w/1280*width),Math.ceil(m.h/720*h))
  }
  ctx.fillStyle='#0a0a1333';ctx.fillRect(i*width,0,width,h);
  ctx.fillStyle='#0a0a1377';ctx.fillRect(i*width,0,1,h);
 }
}
new ResizeObserver(()=>{if(frames){ruler();drawStrip()}}).observe($('strip'));
function stat(k,v){return '<div class="stat"><span>'+k+'</span><b>'+v+'</b></div>'}
$('export').onclick=()=>{
 const list=active(),n=masks.length-list.length,risk=reviewState();
 if(!list.length)return runExport(false);
 modal('Export video','<p>Selected masks will be permanently rendered as solid black rectangles. The original file stays unchanged.</p>'+
  stat('Format','MP4 · 720p · 24 fps')+(hasAudio?'<label class="audioChoice"><input id="audio" type="checkbox"> Keep original audio</label><p>Audio is removed by default. If kept, speech and background sounds are not redacted.</p>':stat('Audio','No source audio'))+stat('Selected masks',list.length+' of '+masks.length)+
  (risk.remaining?'<p class="error">'+risk.remaining+' detected '+(risk.remaining===1?'appearance needs':'appearances need')+' review. A mask is off, moved or shortened.'+
   (risk.remainingPairs?' Possible links still visible — '+risk.remainingPairs+'.':'')+'</p><button id="checkAgain">Review before export</button>':
   n?'<p class="error">Some manual masks are off.</p>':'')+
  '<div class="note">'+icon('shield-check')+'Checks the masks, then searches the decoded MP4 for anything left readable. You choose which findings to repair.</div><div class="actions"><button id="render" class="primary">'+icon('download')+'Render & verify</button></div>');
 if($('checkAgain'))$('checkAgain').onclick=audit;
 $('render').onclick=()=>runExport(!!$('audio')?.checked);
};
function runExport(keep_audio,history=[]){
 const list=active();
 const body={keep_audio,phrases,masks:list.map(({start,end,x,y,w,h,motion})=>({start,end,x,y,w,h,motion}))};
 return job(!list.length?'Checking the source':history.length?'Rebuilding and checking again':'Exporting and checking',key+'/export',body,r=>report(r.report,list,history));
}
function overlapsDisabled(a){
 return masks.some(m=>{
  if(m.enabled||m.end<=a.start||a.end<=m.start)return false;
  const b=position(m,a.at);
  return Math.max(b.x,a.x)<Math.min(b.x+b.w,a.x+a.w)&&Math.max(b.y,a.y)<Math.min(b.y+b.h,a.y+a.h);
 });
}
function saveJson(file,data){
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));
 a.download=file;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
}
function report(r,list,history=[]){
 const errors=r.failedFrames.length,a=r.audit,findings=a?.findings||[],n=findings.length;
 const capped=a?.skipped||a?.truncated;
 const title=errors?'Mask check failed':n?'Review '+n+' possible exposure'+(n===1?'':'s'):capped?'Partial second pass':r.sourceOnly?'Source checked':history.length?'Repair checked':'Export checked';
 const download='<a href="/api/'+key+'/export" class="btn '+(n||capped?'':'primary')+'" download="BlinkVeil-redacted.mp4">'+icon('download')+(n?'Save as is':'Save MP4')+'</a>';
 let html=history.length?'<div class="duo"><div><small>Second-pass findings</small><b>'+[...history.map(h=>h.found),n].join(' → ')+'</b></div><div><small>Repairs applied</small><b>'+history.reduce((s,h)=>s+h.added,0)+'</b></div></div>':'';
 html+=errors?'<p>Return to the first failed frame and adjust the mask.</p>':
    r.sourceOnly?'<p>No masks selected. The second pass examined the source. Add a mask to export.</p>':
    '<p>Audio '+(r.audio==='retained'?'retained without redaction.':'removed.')+' Mask interiors checked on '+r.verifiedFrames+' of '+r.maskedFrames+' masked frames.</p>';
 if(a){
  html+=stat('Frames checked for changes',a.frames)+stat('OCR reads · second pass',a.reads)+stat('Repeated patches filtered',a.translated+a.reused);
  if(capped)html+='<p class="error">'+(a.skipped?a.skipped+' candidate regions skipped at the OCR limit. ':'')+(a.truncated?'The finding limit was reached. ':'')+'Review manually or use a shorter clip.</p>';
  if(n){
   html+='<h3>Still visible to the scanner</h3><p>Check the proposed intervals. Matches near disabled masks start unchecked.</p><div class="findings">';
   for(const [i,f] of findings.entries()){
    const kept=overlapsDisabled(f);
    html+='<div class="finding"><input type="checkbox" aria-label="Repair finding '+(i+1)+'" data-repair="'+i+'" '+(kept?'':'checked')+'><button class="plain" data-see="'+i+'">'+types[f.kind][0]+' · '+time(f.at)+icon('arrow-right')+'</button><span class="right">'+(kept?'Mask off · ':'')+'f'+f.start+'–'+(f.end-1)+'</span></div>';
   }
   html+='</div><div id="revealFinding" hidden></div><button class="primary" id="repair">Repair selected &amp; recheck</button>';
  }else html+='<p class="clearLine">No additional matches in the sampled regions.</p>';
 }
 html+='<div class="note">'+icon('info')+'OCR samples changes and can miss text. Frame checks cover selected mask interiors only. Review before sharing.</div>'+
 '<div class="actions"><button id="report">'+icon('file-check-2')+'Report</button>'+
 (errors?'<button id="review">Review frame</button>':r.sourceOnly?'<button id="review">Editor</button>':download)+'</div>';
 modal(title,html);dialog.classList.add('roomy');dialog.scrollTop=0;
 if($('review'))$('review').onclick=()=>{dismiss();if(errors)seek(r.failedFrames[0])};
 if(n){
  const checks=Array.from($('modal').querySelectorAll('[data-repair]'));
  const marked=()=>checks.filter(c=>c.checked).map(c=>findings[+c.dataset.repair]);
  const updateBtn=()=>{$('repair').disabled=!marked().length};
  checks.forEach(c=>c.onchange=updateBtn);updateBtn();
  $('modal').querySelectorAll('[data-see]').forEach(b=>b.onclick=()=>{
   const a=findings[+b.dataset.see],area=$('revealFinding');
   if(!area.hidden&&area.dataset.index===b.dataset.see){area.hidden=true;area.replaceChildren();return}
   area.dataset.index=b.dataset.see;area.hidden=false;
   area.innerHTML='<div>Decoded '+(r.sourceOnly?'source':'export')+' · f'+a.at+' <button class="plain" id="hideFinding">Hide</button></div><canvas width="'+a.w+'" height="'+a.h+'"></canvas><button id="jumpFinding">Edit this frame</button>';
   drawEvidence(area.querySelector('canvas'),'/api/'+key+'/'+(r.sourceOnly?'video':'export'),a.at,[a.x,a.y,a.x+a.w,a.y+a.h]);
   $('hideFinding').onclick=()=>{area.hidden=true;area.replaceChildren()};
   $('jumpFinding').onclick=()=>{
    dismiss();selected='';mode(true);seek(a.at);
    const guide=document.createElement('div');guide.className='proposed';guide.style.cssText=geometry(a);
    $('cover').append(guide);
    const clear=()=>guide.remove();
    video.addEventListener('play',clear,{once:true});setTimeout(clear,6000);
    toast('Proposed region · draw a new mask here or export again');
   };
  });
  $('repair').onclick=()=>{
   const add=marked(),batch=++serial;
   if(masks.length+add.length>2000)return fail(Error('Too many masks. Try a shorter clip.'));
   for(const f of add){
    const src={...f,id:'fix'+batch+'_'+f.id,group:'fix'+batch+'_'+f.group,repair:true};
    sourceMasks=[...sourceMasks,src];masks.push({...src,enabled:true});
   }
   $('cover').dataset.sig='repair';mode(true);render();seek(add[0].at);
   runExport(r.audio==='retained',[...history,{found:n,added:add.length,reads:a.reads,skipped:a.skipped}]);
  };
 }
 $('report').onclick=()=>saveJson('BlinkVeil-report.json',{
    product:'BlinkVeil 2.1',source:sample?'Synthetic sample':'Local video',fps:24,resolution:'1280x720',audio:r.audio,
    ocr:stats,review:reviewState(),links:clues,coverage:r,repairHistory:history,maskCount:list.length,
    skipped:masks.length-list.length,masks:list.map(({kind,start,end,x,y,w,h,motion,repair,group})=>({group,kind,start,endExclusive:end,x,y,w,h,motion,repair})),
    scope:'Zero-based frames. Selected black interiors only, up to 3 px edge tolerance. Additional OCR samples visual changes. No audio analysis or guarantee.'});
}
$('info').onclick=()=>modal('Local processing','<p>BlinkVeil runs on this computer. It reads text using RapidOCR and matches common email, phone, IPv4, file path and credential patterns. A local field classifier links likely names, employers, addresses and IDs to labels. Add a keyword for other text.</p>'+
 stat('Motion tracks',stats.tracked||0)+stat('Source',sample?'Pre-scanned sample':'Local recording')+stat('Frames read by OCR',stats.sampled||0)+stat('Extra scans between regular checks',stats.changed||0)+
 '<br><p>Audio is removed unless you choose to keep it. Work copies are temporary. Opening another clip or closing the tab requests cleanup. Inactive sessions expire after one hour. Your original files and downloads stay on disk.</p>');
$('shortcuts').onclick=()=>modal('Keyboard shortcuts',stat('Play or pause','Space')+stat('Step one frame','← / →')+stat('Original / redacted','R')+stat('Draw a mask','M')+stat('Fullscreen','F')+stat('Open a video','O')+stat('Cancel drawing','Esc'));
document.onkeydown=e=>{
 if(document.body.classList.contains('inLab'))return labKeys(e);
 if(dialog.open||e.ctrlKey||e.metaKey||e.altKey||/INPUT|TEXTAREA|SELECT/.test(e.target.tagName))return;
 if(e.code==='Space'&&e.target.tagName==='BUTTON'&&e.target.matches(':focus-visible'))return;
 const actions={Space:play,ArrowLeft:()=>seek(frame-1),ArrowRight:()=>seek(frame+1),KeyR:()=>mode(!redacted()),KeyM:()=>drawMode(!drawing),KeyF:()=>$('full').click(),KeyO:openVideo,Escape:()=>drawMode(false)};
 if(actions[e.code]){e.preventDefault();actions[e.code]()}
};
/* REVIEW */

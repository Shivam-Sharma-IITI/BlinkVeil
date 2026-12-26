"use strict";
// Both modes play the actual exported MP4s. Labels are used only to
// explain and grade these synthetic recordings, never to locate a repair.
const lv=$('lv'),trials=window.BLINKVEIL_LAB||{},homeCase='scroll-4-6';
const variantNames={dark:'One dark frame',double:'Two alerts',muted:'Faint text',late:'Long alert'};
const gridCases=[1,6,12].flatMap(d=>[1,4,7,10].flatMap(o=>['still','scroll'].map(m=>m+'-'+o+'-'+d)));
let currentCase='',trial=null,revision=0,view='first',moment=16,liveKey='',playId=0;
const labActive=()=>document.body.classList.contains('inLab');
const plural=(n,noun)=>n+' '+noun+(n===1?'':'s');
const description=c=>(c.moving?'Scrolling':'Still')+' · '+c.duration+'f · +'+c.offset+'f';
const initial=()=>12+trial.config.offset;
function drawEvidence(canvas,url,at,box){
 const [x,y,u,v]=box,clip=document.createElement('video');
 clip.muted=true;clip.preload='auto';clip.playsInline=true;
 clip.onloadedmetadata=()=>{clip.currentTime=(at+.25)/24};
 clip.onseeked=()=>{
  if(canvas.isConnected)canvas.getContext('2d').drawImage(clip,x,y,u-x,v-y,0,0,canvas.width,canvas.height);
  clip.onseeked=null;clip.removeAttribute('src');clip.load();
 };
 clip.onerror=()=>{if(canvas.isConnected)canvas.replaceWith('Unavailable')};
 clip.src=url;
}
function showEditor(){
 lv.pause();document.body.classList.remove('inLab');
 if(key)requestAnimationFrame(()=>{ruler();drawStrip();update(frame)});
}
function openLab(){
 video.pause();drawMode(false);document.body.classList.add('inLab');
 changeTab('stress');
 if(!trial)selectTrial(homeCase);
}
$('backLab').onclick=openLab;
$('homeLab').onclick=()=>{changeTab('stress');if(!trial)selectTrial(homeCase)};
$('toEditor').onclick=()=>key?showEditor():demo();
$('labOpen').onclick=()=>offline?gallery():openVideo();
if(offline)$('labOpen').innerHTML=icon('gallery-horizontal-end')+'Samples';
function replaceEditor(action){
 if(!key)return action();
 modal('Replace the editor clip?','<p>Opening this example replaces the current masks and timeline. Your original file stays unchanged.</p><div class="actions"><button id="keep">Keep editing</button><button class="primary" id="replace">Open example</button></div>');
 $('keep').onclick=()=>{dismiss();showEditor()};$('replace').onclick=()=>{dismiss();action()};
}
$('trailDemo').onclick=()=>openTrail(false);
$('method').onclick=()=>modal('How the test works',
 '<h3>1 · Create a known exposure</h3><p>A fictional invitation appears shortly after a contacts list opens. Change its timing or switch between identical scenes with and without scrolling.</p>'+
 '<h3>2 · Export and challenge it</h3><p>The first scanner can defer OCR while tracking a moving contact. A second pass reads the actual export on a separate schedule and proposes time-bounded masks.</p>'+
 '<h3>3 · Check the fix</h3><p>We render from the original again and repeat both checks. A separate grader compares every labeled text box with black pixels. Neither scanner receives the labels.</p>'+
 '<div class="note">'+icon('info')+(offline?'This offline file plays recorded runs. Run the Python app for custom tests and new exports.':'Use More tests to render a fresh challenge locally. Presets replay recorded runs.')+'</div>');
$('labTerms').onclick=()=>modal('Scope & limits',
 '<p>Fictional 1280 × 720 recordings at 24 fps. Frame numbers start at zero. An exposed frame has at least one labeled text area that is not fully black inside its bounds, using a pixel tolerance of 35. This measures masking, not whether a person could read it.</p>'+
 '<h3>Second pass</h3><p>Every decoded frame is checked for changes. OCR samples regions, including the opening and ending screens, with a 48-read budget. Both passes use RapidOCR. Small, faint or rapidly moving text can fool both.</p>'+
 '<h3>Scope of the result</h3><p>The invitation and contact are labeled. Some trials also have a second alert. The heading is a control for excessive masking. These recordings cannot establish a real-world detection rate. Speech, faces and unrelated private details require separate review.</p>');
async function fetchTrial(id){
 if(trials[id])return trials[id];
 if(offline)throw Error('Recording missing from the preview.');
 const response=await fetch('/static/trials/'+id+'/result.json');
 if(!response.ok)throw Error('This test is unavailable. Run build_lab.py to generate the recording.');
 const item=await response.json();trials[id]=item;return item;
}
async function selectTrial(id,live=null){
 const ticket=++revision;lv.pause();
 $('labLoading').hidden=false;$('labLoading').textContent='Loading test…';$('hot').hidden=true;
 try{
  const item=live?live.trial:await fetchTrial(id);
  if(ticket!==revision)return;
  if(liveKey&&liveKey!==key&&liveKey!==live?.key)release(liveKey);
  liveKey=live?.key||'';trial=item;currentCase=id;
  const c=item.config;
  $('caseSource').textContent=live?'Fresh run · '+c.duration+'f · +'+c.offset+'f':variantNames[id]||'Recorded run';
  document.querySelector('.paramHead b').textContent=gridCases.includes(id)?'Change the test':'Try a preset';
  for(const [group,value] of [['motionOpts',c.moving?'scroll':'still'],['durationOpts',c.duration],['delayOpts',c.offset]]){
   for(const btn of $(group).children)btn.setAttribute('aria-pressed',String(value)===btn.dataset.val);
  }
  $('seeFixed').disabled=!trial.after;
  $('seeFixed').title=trial.after?'Play the rechecked export':'No repair was generated';
  moment=trial.before.score.leaked[0]??initial();
  switchView('first');
 }catch(err){
  if(ticket===revision){$('labLoading').textContent='Test unavailable';fail(err)}
 }
}
function stageVideo(mode){
 if(liveKey)return '/api/'+liveKey+'/'+(mode==='source'?'video':mode);
 if(offline)return trial.media[mode];
 return '/static/trials/'+currentCase+'/'+mode+'.mp4';
}
function switchView(mode){
 if(!trial||mode==='fixed'&&!trial.after)return;
 lv.pause();view=mode;
 document.querySelectorAll('[data-version]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.version===view));
 $('labLoading').hidden=false;$('hot').hidden=true;
 $('labLoading').textContent='Decoding frame…';
 lv.onloadedmetadata=()=>{lv.playbackRate=.25;labSeek(moment)};
 lv.onseeked=()=>{$('labLoading').hidden=true;paintPointer(moment)};
 lv.onerror=()=>{$('labLoading').hidden=false;$('labLoading').textContent='Playback failed. Use an MP4-compatible browser.'};
 lv.src=stageVideo(mode);lv.load();
 refreshTrial();
}
function refreshTrial(){
 const before=trial.before,after=trial.after,c=trial.config,src=view==='source',fixed=view==='fixed';
 const current=fixed?after:before,leaks=current.score.leaked,uncovered=leaks.length;
 const total=before.score.leaked.length,found=before.audit.findings.length;
 const status=$('exposed'),title=$('question');
 $('pass').textContent=src?'—':current.verifiedFrames+' / '+current.maskedFrames;
 status.textContent=src?'—':uncovered;
 status.className=src?'':uncovered?'dangerText':'fine';
 title.textContent=src?'Start with the original.':fixed?(uncovered?'What’s still visible?':'Check the repair.'):(uncovered?'What slipped through?':'Did anything slip through?');
 const missed=uncovered&&current.audit.findings.length===0;
 let reason;
 if(src)reason='The contacts list opens on frame 12. The invite starts on frame '+initial()+' and lasts '+plural(c.duration,'frame')+'.';
 else if(fixed)reason=uncovered?'A labeled region is still exposed after repair. Inspect the affected frames in the editor.':
   plural(total,'exposed frame')+' → 0. The repair was rendered from the source and checked again.';
 else if(missed)reason='Both scans missed a labeled exposure. The test caught it using the known position. Draw a mask in the editor.';
 else if(uncovered)reason='The selected masks passed. '+plural(uncovered,'frame')+' still '+(uncovered===1?'has':'have')+' exposed text ('+Math.round(uncovered/24*1000)+' ms).';
 else reason='No labeled text escaped. '+(c.moving?'Try a different delay or the faint text test.':'Switch to scrolling and keep the same timing.');
 $('reveal').textContent=reason;
 const canPair=gridCases.includes(currentCase)&&!c.moving;
 $('fixLab').textContent=src?'Check first export':fixed?'Compare first export':after?'Show repaired export':missed?'Review in editor':canPair?'Try with scrolling':'Try another test';
 $('fixLab').disabled=false;
 $('fixLab').onclick=()=>src||fixed?switchView('first'):after?switchView('fixed'):missed?$('editTest').click():canPair?selectTrial('scroll-'+c.offset+'-'+c.duration):advanced();
 $('toLeak').textContent=total?'Jump to leak':'Jump to invite';
 $('labFact').textContent=(liveKey?'Fresh run · '+description(c)+' · ':'Recorded test · ')+(src?'Fictional source.':fixed?'Second pass repeated. '+current.audit.findings.length+' additional '+(current.audit.findings.length===1?'match':'matches')+'.':found?'Second pass proposed '+plural(found,'repair')+'.':'No second-pass findings.')+' '+(offline?'Offline playback.':'Local processing.');
 $('cells').innerHTML=Array.from({length:40},(_,i)=>{
  const s=src?i>=initial()&&i<initial()+c.duration?'input':'':leaks.includes(i)?'hit':i>=initial()&&i<initial()+c.duration||fixed&&before.score.leaked.includes(i)?'safe':'';
  const name='Frame '+i+(s==='hit'?' · exposed':s==='safe'?' · covered':s?' · invitation':'');
  return '<button class="'+s+'" title="'+name+'" aria-label="'+name+'" data-at="'+i+'"></button>';
 }).join('');
 $('lab').classList.toggle('isFixed',fixed);
 paintPointer(moment);
}
function paintPointer(n){
 if(!trial)return;
 moment=clamp(n,0,39);
 $('frameLabel').textContent='Frame '+String(moment).padStart(2,'0')+' / 39';
 $('frameTime').textContent=(moment/24).toFixed(2)+'s';
 $('cells').querySelector('[aria-current]')?.removeAttribute('aria-current');
 $('cells').children[moment]?.setAttribute('aria-current','true');
 const score=(view==='fixed'?trial.after:trial.before).score;
 const inView=moment>=initial()&&moment<initial()+trial.config.duration;
 const item=score.exposed.second?.includes(moment)?'second':'invitation';
 const box=trial.focus[item],ring=$('hot');
 ring.hidden=!(inView||item==='second')||!$('labLoading').hidden;
 if(!ring.hidden){
  const [x,y,u,v]=box;
  ring.style.cssText=geometry({x:x-22,y:y-16,w:u-x+44,h:v-y+32});
  ring.className=view==='source'?'input':score.exposed[item].includes(moment)?'hit':'safe';
 }
}
function labSeek(n){
 lv.pause();moment=clamp(n,0,39);
 if(lv.readyState)lv.currentTime=(moment+.15)/24;
 paintPointer(moment);
}
$('cells').onclick=e=>{if(e.target.dataset.at)labSeek(+e.target.dataset.at)};
$('toLeak').onclick=()=>labSeek(trial.before.score.leaked[0]??initial());
$('lPrev').onclick=()=>labSeek(moment-1);$('lNext').onclick=()=>labSeek(moment+1);
$('lScreen').onclick=$('lPlay').onclick=()=>{
 if(!lv.paused)return lv.pause();
 if(moment>=39)labSeek(0);
 lv.play().catch(()=>toast('Unable to play this recording.'));
};
lv.onplay=()=>{
 const id=++playId;
 $('lPlay').innerHTML=icon('pause');$('lPlay').setAttribute('aria-label','Pause test');icons();
 const step=(_,m)=>{
  if(lv.paused||id!==playId)return;
  paintPointer(m?Math.round(m.mediaTime*24):Math.floor(lv.currentTime*24));
  if(lv.requestVideoFrameCallback)lv.requestVideoFrameCallback(step);else requestAnimationFrame(step);
 };
 step();
};
lv.onpause=()=>{playId++;$('lPlay').innerHTML=icon('play');$('lPlay').setAttribute('aria-label','Play in slow motion');icons()};
function labKeys(e){
 if(document.body.dataset.tab!=='stress')return;
 if(dialog.open||e.ctrlKey||e.altKey||e.metaKey||e.target.matches('input,select,textarea'))return;
 const action={ArrowLeft:'lPrev',ArrowRight:'lNext',Space:'lPlay'}[e.code];
 if(!action||e.code==='Space'&&e.target.matches('button:focus-visible'))return;
 e.preventDefault();$(action).click();
}
for(const btn of document.querySelectorAll('.opts button'))btn.onclick=()=>{
 if(!trial)return;
 const c=trial.config,field=btn.parentNode.id,v=btn.dataset.val;
 const d=field==='durationOpts'?v:[1,6,12].includes(c.duration)?c.duration:6;
 const o=field==='delayOpts'?v:[1,4,7,10].includes(c.offset)?c.offset:4;
 const mode=field==='motionOpts'?v:c.moving?'scroll':'still';
 selectTrial(mode+'-'+o+'-'+d);
};
$('resetLab').onclick=()=>selectTrial(homeCase);
$('editTest').onclick=()=>replaceEditor(()=>{
 const restore=r=>{load(r,'Relay stress test.mp4','test');video.addEventListener('loadedmetadata',()=>seek(moment),{once:true})};
 if(offline)return restore({...offline[currentCase],key:currentCase});
 if(liveKey)return restore({...trial.scan,key:liveKey,frames:40});
 job('Opening the test recording','replay/'+currentCase,{},restore,true);
});
$('detailsLab').onclick=()=>{
 if(!trial)return;
 const {before,after,config}=trial,now=view==='fixed'?after:before;
 const at=before.score.exposed.invitation[0]??initial(),[x,y,u,v]=trial.focus.invitation;
 const versions=after?['source','first','fixed']:['source','first'];
 const zooms='<div class="zooms">'+versions.map((id,i)=>'<div><small>'+['Source','First export','Repaired'][i]+' · f'+at+'</small><canvas width="'+(u-x+28)+'" height="'+(v-y+20)+'" data-zoom="'+id+'"></canvas></div>').join('')+'</div>';
 const rows=Object.entries(now.score.exposed).map(([k,t])=>stat(({invitation:'Invitation',contact:'Contact',second:'Second alert'})[k],t.length?plural(t.length,'exposed frame'):'Covered')).join('');
 const evidence=before.audit.findings.map(m=>stat(types[m.kind][0]+' · '+m.reason,'f'+m.start+'–'+(m.end-1)+' · '+m.w+'×'+m.h+' px')).join('');
 modal('Evidence · '+(view==='fixed'?'repaired':'first export'),
 '<p>'+description(config)+' · Invitation detail from decoded MP4s. Frames start at zero. Intervals below are inclusive.</p>'+zooms+rows+
 stat('Heading obscured',plural(now.score.headingObscured.length,'frame'))+
 '<h3>Second pass on first export</h3>'+(evidence||'<p>No additional text matched.</p>')+
 stat('Frames checked for changes',before.audit.frames)+stat('OCR reads',before.audit.reads)+stat('Regions skipped by budget',before.audit.skipped)+
 (after?stat('Exposed frames after repair',before.score.leaked.length+' → '+after.score.leaked.length)+stat('New findings on recheck',after.audit.findings.length):'')+
 '<p class="note">The grader uses known text regions. Both scanners work without them.</p><div class="actions"><button id="jsonLab">Save test report</button><button id="backTest" class="primary">Back</button></div>');
 $('dialog').classList.add('roomy');
 for(const c of $('modal').querySelectorAll('[data-zoom]'))drawEvidence(c,stageVideo(c.dataset.zoom),at,[x-14,y-10,u+14,v+10]);
 $('jsonLab').onclick=()=>{const {media,...data}=trial;saveJson('BlinkVeil-test.json',data)};
 $('backTest').onclick=dismiss;
};
function advanced(){
 if(!trial)return;
 const c=trial.config;
 const variants=Object.entries(variantNames).map(([id,name])=>'<button data-extra="'+id+'">'+name+'</button>').join('');
 const line=(name,label,v,min,max)=>'<label>'+label+'<input type="number" id="'+name+'" value="'+v+'" min="'+min+'" max="'+max+'"></label>';
 modal('More tests','<p>Replay a harder recording. The small, faint example tests the limits of OCR.</p><div class="extraGrid">'+variants+'</div>'+
 (offline?'<p>Run the Python app to place new alerts, set contrast and render fresh exports.</p>':
 '<h3>Generate a fresh test</h3><p>Choose a delay and duration totaling at most 28 frames. Local rendering and two scans may take a minute.</p>'+
 '<div class="fieldHead">'+line('adOffset','Delay',c.offset,0,27)+line('adDuration','Frames',c.duration,1,24)+line('adSize','Text size',c.size,13,30)+'</div>'+
 '<div class="fieldHead"><label>Position<select id="adPosition"><option>top</option><option>middle</option><option>bottom</option></select></label><label>Contrast<select id="adContrast"><option>normal</option><option>dark</option><option>muted</option></select></label></div>'+
 '<label class="audioChoice"><input type="checkbox" id="adMove"> Scroll the list</label><label class="audioChoice"><input type="checkbox" id="adDouble"> Add a second overlapping alert</label>'+
 '<p id="labError" class="error"></p><div class="actions"><button id="fresh" class="primary">Generate, scan &amp; recheck</button></div>'));
 document.querySelectorAll('[data-extra]').forEach(b=>b.onclick=()=>{dismiss();selectTrial(b.dataset.extra)});
 if(offline)return;
 $('adPosition').value=c.position;$('adContrast').value=c.contrast;$('adMove').checked=c.moving;$('adDouble').checked=c.double;
 $('fresh').onclick=()=>{
  const inputs=['adOffset','adDuration','adSize'].map($);
  for(const el of inputs)if(!Number.isInteger(el.valueAsNumber)||!el.reportValidity())return $('labError').textContent='Enter whole numbers within the displayed limits.';
  const [offset,duration,size]=inputs.map(el=>el.valueAsNumber);
  if(offset+duration>28)return $('labError').textContent='Delay + frames must be 28 or less.';
  const cfg={offset,duration,size,moving:$('adMove').checked,double:$('adDouble').checked,contrast:$('adContrast').value,position:$('adPosition').value};
  job('Running your stress test','trial',cfg,r=>selectTrial('local',r),true);
 };
}
$('advanced').onclick=advanced;
$('suite').onclick=async()=>{
 try{
  const data=await Promise.all(gridCases.map(fetchTrial));
  const total=(key,fn)=>data.reduce((s,t)=>s+fn(key==='first'?t.before:t.after||t.before),0);
  const bad=a=>+!!a.score.leaked.length,count=a=>a.score.leaked.length;
  const controls=a=>a.score.headingObscured.length;
  const cells=gridCases.map((id,i)=>{
   const t=data[i],a=t.before,b=t.after||a;
   return '<button data-run="'+id+'" class="'+(bad(b)?'dangerText':bad(a)?'fine':'')+'">'+count(a)+' → '+count(b)+'</button>';
  });
  let rows='';
  for(let i=0;i<cells.length;i+=2)rows+='<div><span>'+data[i].config.duration+'f · +'+data[i].config.offset+'f</span>'+cells[i]+cells[i+1]+'</div>';
  modal('24 recordings · 12 pairs','<p>Only the contact motion changes within each pair. Every cell opens the actual test. Counts show exposed frames before → after repair.</p>'+
   '<div class="duo suiteStats"><div><small>Clips with an exposure</small><b>'+total('first',bad)+' → '+total('fixed',bad)+'</b></div><div><small>Exposed frames</small><b>'+total('first',count)+' → '+total('fixed',count)+'</b></div></div>'+
   '<div class="matrix"><div><small>Length · delay</small><small>Still</small><small>Scrolling</small></div>'+rows+'</div>'+
   '<p>Heading obscured after repair on '+total('fixed',controls)+' frames. These cases share one layout. The four extra challenges are separate.</p>');
  dialog.classList.add('roomy');
  $('modal').querySelectorAll('[data-run]').forEach(b=>b.onclick=()=>{dismiss();selectTrial(b.dataset.run)});
 }catch(e){fail(e)}
};
window.addEventListener('pagehide',e=>{if(!e.persisted&&liveKey!==key)release(liveKey)});
icons();

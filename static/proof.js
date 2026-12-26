"use strict";
// Each crop is taken from the corresponding movie at the annotated frame.
const stages=['source','first','cleanroom'];
const scoreText={access:'The label identifies a verification code. The next clip changes just that label.',ticket:'The same digits now describe a ticket number. Both tools leave them visible.',editor:'Both tools classified a harmless version as an IP address. Inspect the masked version in the editor.',table:'Three email rows and a brief callback number on a live Tabulator grid.',calendar:'A second email appeared for one frame during a scroll. Both tools masked the main email.',receipt:'Small type and stronger compression. Both tools covered the labeled contact fields.',chat:'A sign-in code appears briefly over a moving conversation.',phone:'A portrait settings page inside a widescreen video. Compare the employee ID.'};
const fieldNames={control:'Benign control',otp:'Sign-in code',phone:'Phone',identifier:'Employee ID',email:'Email'};
function proofMethod(){
 const t=proofData.report.totals;
 const stats=st=>t[st].counts;
 const row=(k,f)=>stats(k)[f].hits+' / '+stats(k)[f].frames;
 modal('How the comparison works',`<p>The detector was frozen before eight fictional recordings were built. Each is two seconds at 24 fps, with 1280 × 720 pixels. The sign-in and ticket clips are a matched pair.</p>
 <p>Both tools received the same source files, default categories, solid black masks, no custom terms and no manual corrections. The table counts exposed field-frames, so two visible emails on one frame count twice.</p>
 <table class="methodTable"><thead><tr><th>Field</th><th>BlinkVeil</th><th>Cleanroom</th></tr></thead><tbody>
 ${['email','phone','otp','identifier','control'].map(k=>`<tr><td>${k==='control'?'Control flags':fieldNames[k]}</td><td>${row('first',k)}</td><td>${row('cleanroom',k)}</td></tr>`).join('')}
 </tbody></table>
 <p>Above 2% of eligible glyph pixels still nonblack counts as exposed. Above 10% newly black flags a control. Both scanners are blind to the labels.</p>
 <p>Compression changed dark letter edges in 32 Cleanroom calendar frames. A follow-up check looked for black masks over originally bright pixels. Both tools covered the version number for 48 frames. The table above preserves the original flags.</p>
 <p>Local processing took ${t.first.seconds.toFixed(1)}s and ${t.cleanroom.seconds.toFixed(1)}s respectively. Browser and native runtimes differ. BlinkVeil skipped ${t.first.skipped} candidate regions in the second scan and proposed no repairs here.</p>
 <p>Cleanroom AI Video Redactor, revision 6cfaadd. Different tools cover different field types. These self-authored clips do not establish real-world accuracy.</p><div class="actions"><button id="saveBench">Save measurements</button><button class="primary" id="benchBack">Back</button></div>`);
 dialog.classList.add('roomy');
 $('saveBench').onclick=()=>saveJson('BlinkVeil-measurements.json',{...proofData.report,clips:proofData.report.clips.map(({media,crops,...item})=>item)});
 $('benchBack').onclick=dismiss;
}
function openProof(id='calendar'){
 changeTab('results');
 const {clips,totals}=proofData.report;
 const count=clips.reduce((n,c)=>n+c.frames,0);
 const table=clips.map(c=>`<button class="caseRow" data-clip="${c.id}" aria-pressed="${c.id===id}"><span>${c.title}</span><b>${c.first.exposed.length}</b><b>${c.cleanroom.exposed.length}</b></button>`).join('');
 const selected=clips.find(c=>c.id===id);
 $('evidence').innerHTML=`<div class="deskIntro"><div><div class="eyebrow"><span class="signal"></span>TEST RESULTS <span class="slash">/</span> FROZEN SCANNER</div>
 <h1>Check the exported pixels.</h1><p>Eight staged clips · ${count} frames · same inputs · default black masks · no manual fixes</p></div>
 <button id="showRegression">${icon('scan-eye')}2.0 vs 2.1</button></div>
 <div class="proofGrid"><section class="bench benchTable"><div class="mapTop"><b>Frames with a visible target</b></div>
 <div class="caseRow labels"><span>Recording</span><span>BlinkVeil</span><span>Cleanroom</span></div>
 ${table}
 <div class="caseRow totals"><span>Exposed frames</span><b>${totals.first.exposed} / ${count}</b><b>${totals.cleanroom.exposed} / ${count}</b></div>
 <div class="caseRow negatives"><span>Benign text masked¹</span><b>${proofData.report.controlAudit.first.frames} / ${count}</b><b>${proofData.report.controlAudit.cleanroom.frames} / ${count}</b></div></section>
 <section class="bench comparePanel"><div class="mapTop"><b>${selected.title}</b><span class="right">Frame ${selected.at} · ${fieldNames[selected.kind]}</span></div>
 <p>${scoreText[id]}</p><div class="exportSamples">
 ${stages.map((v,i)=>`<button data-image="${v}" title="Open full recording"><div><b>${['Source','BlinkVeil 2.1','Cleanroom'][i]}</b><small>${icon('film')} Play</small></div><img class="proofCrop" src="${selected.crops[v]}" alt="${['Original','BlinkVeil','Cleanroom'][i]} crop"></button>`).join('')}</div>
 <div class="compareActions">${id==='editor'?'<button class="primary" id="correctMask">Review mistaken mask</button>':'<button id="seeMistake">See our false positive</button>'}<button class="plain" id="fullScores">Method &amp; data ${icon('arrow-right')}</button></div>
 </section></div>
 <div class="deskFoot proofNote"><span>${icon('info')}Codes and an ID account for 73 of the 74 frames. For email and phone alone, BlinkVeil left 0 of 543 field-frames exposed and Cleanroom left 1.</span></div><p class="auditNote">¹ Follow-up check for solid masks. The original test flagged 32 additional frames due to compression. See Method &amp; data.</p>`;
 for(const b of $('evidence').querySelectorAll('[data-clip]'))b.onclick=()=>{const scroll=window.scrollY;openProof(b.dataset.clip);$('evidence').querySelector('[aria-pressed=true]').focus({preventScroll:true});window.scrollTo(0,scroll)};
 for(const b of $('evidence').querySelectorAll('[data-image]')){
  b.onclick=()=>{
   const title=b.querySelector('b').textContent;
   modal(selected.title+' · '+title,`<video id="proofMovie" muted playsinline controls class="saved" src="${selected.media[b.dataset.image]}"></video><p>Fictional recording · 24 fps · full frame</p><div class="actions"><button id="proofSeek">Frame ${selected.at}</button><button id="proofClose" class="primary">Back to results</button></div>`);
   const el=$('proofMovie');dialog.classList.add('roomy');
   el.onloadedmetadata=$('proofSeek').onclick=()=>{el.pause();el.currentTime=(selected.at+.25)/24};
   $('proofClose').onclick=dismiss;
  };
 }
 $('showRegression').onclick=helpdeskProof;
 if($('seeMistake'))$('seeMistake').onclick=()=>openProof('editor');
 if($('correctMask'))$('correctMask').onclick=()=>replaceEditor(()=>demo('version',()=>{expanded.add('g2');render();atReadyFrame(24);toast('Turn off IP address to keep the version number visible.')}));
 $('fullScores').onclick=proofMethod;
 icons();
}
function helpdeskProof(){
 const a=proofData.helpVisible;
 modal('A known failure · helpdesk',`<p>In the original test, a sign-in code slipped through and a harmless label disappeared. Both are checked separately here.</p>
 <div class="oldNew"><span>Frame 16</span><b>Version 2.0</b><b>Version 2.1</b>
 ${['sign-in code','control: Reply to'].map((field,i)=>`<span>${i?'“Reply to”':'Sign-in code'}</span>${['previous','current'].map(ver=>`<div><canvas width="350" height="114" data-hd="${ver}" data-label="${i}"></canvas><small>${a[ver][field]} / ${a.source[field]} visible</small></div>`).join('')}`).join('')}</div>
 <p>The new scanner checks for an authentication label near a short number. The reply label stays readable. This development case is separate from the eight new clips.</p><div class="actions"><button id="helpBack" class="primary">Back to results</button></div>`);
 dialog.classList.add('roomy');
 for(const c of $('modal').querySelectorAll('[data-hd]'))drawEvidence(c,proofData.help[c.dataset.hd],16,c.dataset.label==='0'?[767,145,932,199]:[30,253,165,297]);
 $('helpBack').onclick=dismiss;
}

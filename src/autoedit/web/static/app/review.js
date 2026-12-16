// Local review of measured differences. Only explicit Apply actions update the project.
export function proposals(current, candidate, controls, locks={}) {
  const pieces=[];
  for (const {op,min,max} of controls) {
    if (Object.hasOwn(locks,op))continue;
    const before=current[op]||0, after=candidate[op]||0;
    const value=Number(Math.max(min,Math.min(max,after-before)).toFixed(4));
    if(value)pieces.push({op,value,before,after});
  }
  return pieces;
}
export function changesForVersion(current, saved) {
  const keys=new Set([...Object.keys(current),...Object.keys(saved)]);
  return Object.fromEntries([...keys].filter(k=>!['manual','history','future'].includes(k)).map(k=>[k,saved[k]]));
}
export const numericDelta=(a,b)=>Number((b-a).toFixed(3));
const keys=['brightness','contrast','color','warmth','highlights','shadows','detail'];
const names=['Brightness','Contrast','Colour spread','Warmth (red − blue)','Clipped light channels','Clipped dark channels','Fine detail'];
const local=options=>({...options,decider:'rules',allow_cloud:false,local_only:true,translator:'off',preview_edge:640});
const signed=n=>(n>0?'+':'')+Number(n.toFixed(3));

export function referenceSummary(a,b){
  const labels=[['darker','brighter'],['lower contrast','higher contrast'],
    ['less colour spread','more colour spread'],['cooler','warmer']];
  const differences=labels.flatMap(([less,more],i)=>{
    const delta=numericDelta(a[keys[i]],b[keys[i]]);
    return delta>0?[more]:delta<0?[less]:[];
  });
  return differences.length?'Reference compared with this source · '+differences.join(', ')+'.':
    'The first four measurements match at this precision.';
}

export async function persistVersions(file,next,persist){
  const previous=file.versions;
  file.versions=next;
  try{
    if(!await persist())throw Error('Could not save versions. Try again.');
  }catch(e){
    if(file.versions===next)file.versions=previous;
    throw e;
  }
}

// The cache belongs to a single open sheet. No version or image data survives closing.
export function previewCache(api,signal){
  const previews=new Map();
  signal.addEventListener('abort',()=>previews.clear(),{once:true});
  return async body=>{
    signal.throwIfAborted();
    const options=local(body),key=JSON.stringify(options);
    if(!previews.has(key)){
      if(previews.size>=3)previews.delete(previews.keys().next().value);
      previews.set(key,api('/preview',options,{signal}));
    }
    const request=previews.get(key);
    try{
      const result=await request;
      signal.throwIfAborted();
      return result;
    }catch(e){
      if(previews.get(key)===request)previews.delete(key);
      throw e;
    }
  };
}

export function review({el,api,openSheet,me,request,versionBody,alive,getPhotoValues,updatePhoto,state,persistProject,store}) {
  const {file}=me, path=file.path, own=()=>getPhotoValues(path), photo=own();
  const signature=JSON.stringify(request());
  const answer=me.answerKey===signature?me.answer:null;
  const sliders=answer?.editor?.sliders||[], plan=answer?.result?.global_settings||{};
  const button=(label,fn,attrs={})=>el('button',{type:'button',class:'line',...attrs,on:{click:fn}},label);
  const row=(...items)=>el('div',{class:'review-row'},...items);
  const section=(title,...items)=>el('section',{},el('h3',{},title),...items);
  const choose=(name,choices)=>el('select',{'aria-label':name},...choices.map(([value,label])=>el('option',{value},label)));
  const note=el('p',{role:'status',class:'fine'});
  const pic=(src,caption)=>el('figure',{},el('img',{src,alt:caption}),el('figcaption',{},caption));
  const gallery=(...pairs)=>el('div',{class:'review-pair'},pairs.map(([src,caption])=>pic(src,caption)));
  const proposed=el('div',{class:'review-proposals'});
  let busy=false;
  openSheet('Review and versions',(body,close)=>{
    body.classList.add('studio-review');
    const controller=new AbortController(),render=previewCache(api,controller.signal);
    body.closest('dialog').addEventListener('close',()=>controller.abort(),{once:true});
    const live=()=>alive() && body.isConnected && body.closest('dialog')?.open;
    const run=async(fn,progress='Rendering locally…')=>{
      if(busy)return;
      busy=true;note.textContent=progress;
      body.setAttribute('aria-busy','true');
      try{
        const msg=await fn();
        if(live())note.textContent=msg||'';
      }catch(e){if(live()) note.textContent=e.message;}
      finally{busy=false;body.removeAttribute('aria-busy');}
    };
    function update(changes){
      if(!live())return;
      if(JSON.stringify(request())!==signature){note.textContent='The photo changed. Reopen this panel.';return;}
      updatePhoto(path,changes);close();
    }
    function showSuggestions(settings,source,regions=[]){
      proposed.replaceChildren();
      const rows=proposals(plan,settings,sliders,photo.control_locks);
      for(const region of regions){
        const target=region.target;
        if(!answer.objects?.some(o=>o.name===target && o.found)) continue;
        const base=answer.result.masks.find(m=>m.target===target)?.ops||{};
        rows.push(...proposals(base,region.ops,sliders).map(change=>({...change,target})));
      }
      for(const {op,value,before,after,target} of rows){
        const caption=(target?target+' · ':'')+op;
        const accept=button('Apply '+caption,()=>{
          const steps=[...(photo.edit_steps||[]),{id:'proposal-'+crypto.randomUUID(),label:(source.slice(0,30)+' · '+caption).slice(0,60),
            origin:'suggested',amount:1,on:true,global:target?{}:{[op]:value},regions:target?{[target]:{[op]:value}}:{},
            note:('Local '+source+' proposed '+signed(after)+' from '+signed(before)+'.').slice(0,240)}];
          try{me.tools.checkStepCapacity(photo,steps);update({edit_steps:steps});}
          catch(e){note.textContent=e.message;}
        });
        proposed.append(row(accept,el('span',{class:'mono'},signed(value)+' · '+signed(before)+' → '+signed(after))));
      }
      return rows.length?'Choose one offset. It gets its own undo step. Photo limits still apply.':'No unlocked control differs.';
    }
    body.append(note);
    if (photo.manual) {note.textContent='Save Fine-tune through its own editor. Guided versions exclude Fine-tune data.';return;}
    if(me.answer && !answer)note.textContent='The edit has changed. Reopen after the preview updates to review suggestions.';
    if (sliders.length) {
      const styles=me.styles||[];
      const style=choose('Suggestion style',styles.map(s=>[s.id,s.label]));
      const different=styles.find(s=>s.id!==me.u.style.value);if(different)style.value=different.id;
      const strength=choose('Suggested strength',[['','Current strength'],['0.5','50%'],['1','100%'],['1.5','150%']]);
      strength.onchange=style.onchange=()=>proposed.replaceChildren();
      const suggest=button('Suggest changes',()=>run(async()=>{
        const before=[style.value,strength.value].join('/');
        const target=await render({...request(),style:style.value,...(strength.value?{intensity:+strength.value}:{}),control_locks:{}});
        if(before!==[style.value,strength.value].join('/'))return 'Settings changed. Request new suggestions.';
        return showSuggestions(target.result.global_settings,style.selectedOptions[0].textContent,target.result.masks);
      }),{disabled:!styles.length});
      const soften=button('Review gentler adjustments',()=>{
        const half=ops=>Object.fromEntries(Object.entries(ops).map(([op,v])=>[op,v/2]));
        note.textContent=showSuggestions(half(plan),'Half strength',answer.result.masks.map(m=>({...m,ops:half(m.ops)})));
      });
      const examples=()=>store.get('approvedExamples',[]).filter(e=>e?.name && e?.ops);
      const approved=choose('Approved examples',examples().map((e,i)=>[i,e.name]));
      const proposeExample=button('Review example',()=>{
        const entry=examples()[+approved.value];if(entry)note.textContent=showSuggestions(entry.ops,entry.name);
      },{disabled:!approved.options.length});
      const remember=button('Approve this edit as an example',()=>{
        const ops=Object.fromEntries(sliders.map(({op})=>[op,plan[op]||0]));
        const name='Example '+new Date().toLocaleString();
        store.set('approvedExamples',[{name,ops},...examples()].slice(0,20));
        approved.replaceChildren(...examples().map((e,i)=>el('option',{value:i},e.name)));
        proposeExample.disabled=!approved.options.length;
        note.textContent=approved.options.length?'Saved control values locally.':'Storage unavailable.';
      });
      const clear=button('Forget examples',()=>{store.set('approvedExamples',[]);approved.replaceChildren();proposeExample.disabled=true;});
      body.append(section('Local suggestions',row(style,strength,suggest),soften,proposed,
        el('details',{},el('summary',{},'Personal examples'),el('p',{class:'fine'},'Only explicitly approved global controls are kept in this browser. Images are excluded.'),
          row(remember,clear),row(approved,proposeExample))));
      const locks={...photo.control_locks};
      const controls=sliders.map(({op,min,max})=>{
        const held=locks[op]??plan[op]??0;
        const box=el('input',{type:'checkbox',checked:Object.hasOwn(locks,op),disabled:held<min||held>max});
        box.onchange=()=>{if(box.checked)locks[op]=held;else delete locks[op];};
        return el('label',{},box,' '+op+' '+signed(held));
      });
      body.append(section('Hold on rerun',el('div',{class:'review-locks'},controls),
        button('Save locks',()=>update({control_locks:Object.keys(locks).length?locks:undefined}))));
      const words=el('textarea',{rows:3,maxLength:2000,placeholder:'One instruction per line','aria-label':'Targeted instructions'});
      const instructions=el('div',{class:'review-proposals'});
      const preview=button('Check instructions',()=>run(async()=>{
        const prompt=words.value;
        const entries=[...(photo.entries||[]),...prompt.split('\n').map(s=>s.trim()).filter(Boolean)];
        if(entries.length===(photo.entries||[]).length)throw Error('Write at least one instruction.');
        const trial=await render(versionBody({...photo,entries}));
        if(words.value!==prompt)return 'Instructions changed. Check them again.';
        const warnings=trial.instruction_problems||[];
        instructions.replaceChildren(gallery([trial.before,'Source'],[trial.after,'Preview']),
          ...warnings.map(w=>el('p',{},String(w))),...(trial.result.adjustments||[]).map(a=>el('p',{class:'fine'},
            a.target+' · '+Object.entries(a.ops).map(([k,v])=>k+' '+signed(v)).join(', '))),
          button('Apply instructions',()=>update({entries}),{disabled:!!warnings.length}));
        return warnings.length?'Review the unrecognised instructions.':'Review the changes before applying.';
      }));
      words.oninput=()=>instructions.replaceChildren();
      body.append(section('Targeted instructions',words,preview,instructions));
    }
    const measures=el('div',{class:'review-proposals'});
    const choices=state.files.filter(f=>f.path!==path);
    const target=choose('Reference frame',[['','Source only'],...choices.map(f=>[f.path,f.name])]);
    target.onchange=()=>measures.replaceChildren();
    const inspect=button('Measure',()=>run(async()=>{
      const files=[path,...(target.value?[target.value]:[])];
      const {items}=await api('/library/measure',{dir:state.dir,files},{signal:controller.signal});
      if(target.value!==(files[1]||''))return 'Reference changed. Measure again.';
      const error=items.find(i=>i.error);if(error)throw Error(error.error);
      const [a,b]=items;
      const noise=item=>item.noise?item.noise.levels.toFixed(2)+' levels · '+item.noise.patches+' patches':'No suitable patches';
      measures.replaceChildren(...(b?[el('p',{},referenceSummary(a,b))]:[]),
        ...keys.map((k,i)=>row(el('span',{},names[i]),
        el('span',{class:'mono'},a[k].toFixed(3)+(b?' → '+b[k].toFixed(3)+' ('+signed(numericDelta(a[k],b[k]))+')':'')))),
        el('p',{class:'fine'},'Source previews up to 512 px. Fine detail includes texture and noise. Warmth is relative.'),
        row(el('span',{},'Estimated noise'),el('span',{class:'mono'},noise(a))),
        ...(b?[row(el('span',{},'Reference noise'),el('span',{class:'mono'},noise(b)))]:[]),
        el('p',{class:'fine'},'Luminance variation in smooth patches at original size, on a 0–255 scale. Texture and compression can affect this estimate.'),
        ...['rgb_highlight_clip_any','rgb_shadow_clip_any','mean_chroma','warmth'].flatMap((key,i)=>{
          const original=answer?.result?.global_stats?.[key],edited=answer?.result?.post_edit_stats?.[key];
          if(!Number.isFinite(original)||!Number.isFinite(edited))return [];
          return [row(['Source → edit · high clipping','Source → edit · low clipping','Source → edit · chroma','Source → edit · warmth'][i],
            el('span',{class:'mono'},original.toFixed(3)+' → '+edited.toFixed(3))),
            ...(i<2 && edited>original?[el('p',{class:'fine'},'More '+(i?'shadow':'highlight')+' clipping after editing. Check detail at 100%.')]:[])];
        }),
        ...(answer?.result?.warnings||[]).map(w=>el('p',{},w)),
        ...(answer?.objects||[]).filter(o=>o.found===false).map(o=>el('p',{class:'fine'},o.name+' · no editable region')));
    },'Measuring source previews…'));
    const night=button('Blind night preview',()=>run(async()=>{
      const base=request(), swap=crypto.getRandomValues(new Uint8Array(1))[0]%2;
      const a=await render({...base,gentle_nights:!!swap}),b=await render({...base,gentle_nights:!swap});
      measures.replaceChildren(gallery([a.after,'A'],[b.after,'B']),
        button('Reveal settings',()=>{note.textContent='Gentle nights was enabled for '+(swap?'A':'B')+'.';}));
      return a.after===b.after?'No visible difference at this size.':'Only you judge these previews. No vote is saved.';
    }));
    body.append(section('Inspect',row(target,inspect),night,measures));
    const list=el('div',{class:'review-proposals'}),compare=el('div');
    function versions(){
      list.replaceChildren(...(file.versions||[]).map((v,i)=>row(el('strong',{},v.name),
        button('Compare',()=>run(async()=>{
          const a=await render(request()),b=await render(versionBody(v.values));
          compare.replaceChildren(gallery([a.after,'Current'],[b.after,v.name]),
            button('Restore '+v.name,()=>update(changesForVersion(own(),v.values)),{class:'primary'}));
        })),button('Remove',()=>run(async()=>{
          await persistVersions(file,file.versions.filter(item=>item!==v),persistProject);
          compare.replaceChildren();versions();
        },'Saving…')))));
    }
    versions();
    const name=el('input',{type:'text',maxLength:60,placeholder:'Version name','aria-label':'Version name'});
    const save=button('Save version',()=>run(async()=>{
      const label=name.value.trim();if(!label)throw Error('Enter a version name.');
      const items=file.versions||[];
      if(items.length>=20 || items.some(v=>v.name===label))throw Error('Choose a new name or remove a version. Limit 20.');
      await persistVersions(file,[...items,{name:label,values:own()}],persistProject);
      versions();if(name.value.trim()===label)name.value='';return 'Saved '+label;
    },'Saving…'));
    const recover=button('Check interrupted save',()=>run(async()=>{
      const {project}=await api('/library/recovery',{dir:state.dir});
      const previous=project?.photos?.[path];
      if(!previous||previous.manual)return 'No interrupted Guided save for this photo.';
      compare.replaceChildren(gallery([(await render(versionBody(previous))).after,'Recovered draft']),
        button('Restore draft as an edit',()=>update(changesForVersion(own(),previous))));
    },'Checking local drafts…'));
    body.append(section('Versions',row(name,save),list,compare,recover));
  });
}

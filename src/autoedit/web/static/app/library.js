// Folder tools never alter a source or turn ratings into training examples.
export function matches(file, filter) {
  return (!filter.rating || (file.rating||0)>=filter.rating) &&
    (!filter.color || filter.color===file.color) && (!filter.pick || filter.pick===file.pick);
}
export function distance(a,b){
  return a.reduce((total,x,i)=>total+Math.abs(x-b[i]),0)/(a.length*255);
}
export function deliverySummary(work){
  const done=work.filter(item=>item.done).length;
  return done+' of '+work.length+' variants exported.';
}
export function neighbours(items) {
  return items.map((item,i)=>{
    const around=[items[i-1],items[i+1]].filter(Boolean);
    const score=around.reduce((n,x)=>n+Math.abs(item.brightness-x.brightness)+Math.abs(item.warmth-x.warmth),0);
    return {...item,change:around.length?score/around.length:0};
  }).sort((a,b)=>b.change-a.change);
}
const colors=['Red','Orange','Green','Blue','Purple'];
const presetNames={full:'Full JPEG',web:'Web JPEG',social:'Social JPEG',archive:'TIFF archive',webp:'WebP'};
export function library({el,api,openSheet,store,state,filter,paint,thumbUrl,baseName,joinPath,
    scheduleProjectSave,getPhoto,updatePhoto,request,runTool,selected}){
  const dir=state.dir, files=state.files.filter(f=>!f.companion), ticks=files.filter(f=>f.checked);
  const first=selected||ticks[0]||files[0];if(!first)return;
  const btn=(text,fn,attrs={})=>el('button',{type:'button',class:'line',...attrs,on:{click:fn}},text);
  const select=(title,options,value)=>{const node=el('select',{'aria-label':title},options.map(([value,label])=>el('option',{value},label)));
    if(value!==undefined)node.value=value;return node;};
  const row=(...items)=>el('div',{class:'review-row'},...items);
  const panel=(name,...items)=>el('section',{},el('h3',{},name),...items);
  const msg=el('p',{class:'fine',role:'status'});
  const call=(name,files=[])=>api('/library/'+name,{dir,files:files.map(f=>f.path)});
  const names=files.map(f=>[f.path,f.name]);
  const saved=()=>store.get('libraryFilters',[]).filter(f=>typeof f?.name==='string');
  let busy=false;
  openSheet('Organize and deliver',(body,close)=>{
    body.classList.add('studio-review');
    const live=()=>body.isConnected && body.closest('dialog')?.open && state.dir===dir;
    const task=async(fn)=>{
      if(busy)return;
      busy=true;msg.textContent='Working locally…';
      try{const result=await fn();if(live())msg.textContent=result||'';}
      catch(e){if(live())msg.textContent=e.message;}
      finally{busy=false;}
    };
    const flags=(file,isFilter=false)=>{
      const rating=select(isFilter?'Minimum stars':'Stars',Array.from({length:6},(_,n)=>[n,n?'★'.repeat(n):isFilter?'Any rating':'Unrated']),file.rating||0);
      const pick=select(isFilter?'Filter flag':'Flag',[['',isFilter?'Any flag':'Unmarked'],['Pick','Pick'],['Reject','Reject']],file.pick||'');
      const color=select(isFilter?'Filter colour':'Colour label',[['',isFilter?'Any colour':'No colour'],...colors.map(c=>[c,c])],file.color||'');
      return {node:row(rating,pick,color),read:()=>({rating:+rating.value,pick:pick.value,color:color.value})};
    };
    const edit=flags(first), fields=flags(filter||{},true);
    const set=btn('Save rating and flag',()=>{Object.assign(first,edit.read());scheduleProjectSave();paint();msg.textContent='Saved for '+first.name;});
    const label=el('input',{type:'text',maxLength:48,placeholder:'Collection name','aria-label':'Collection name'});
    const collections=el('div',{class:'review-proposals'});
    const use=value=>{paint(value);close();};
    function list(){
      collections.replaceChildren(...saved().map(({name,query},index)=>row(btn(name,()=>use(query)),btn('Remove',()=>{
        store.set('libraryFilters',saved().filter((_,i)=>i!==index));list();
      },{'aria-label':'Remove collection '+name}))));
    }
    list();
    const save=btn('Save collection',()=>{
      const name=label.value.trim();if(!name){msg.textContent='Enter a collection name.';return;}
      store.set('libraryFilters',[{name,query:fields.read()},...saved().filter(x=>x.name!==name)].slice(0,30));
      label.value='';list();
    });
    body.append(msg,panel('Rate · '+first.name,edit.node,row(set),
      el('small',{},'On a selected grid tile use 0–5 stars, P to pick, X to reject, or U to clear the flag.')),
      panel('Collections',fields.node,row(btn('Filter grid',()=>use(fields.read())),btn('Clear filters',()=>use(null))),
        row(label,save),collections));
    const pairs=el('div',{class:'review-proposals'});
    const left=select('Left frame',names,first.path),right=select('Right frame',names,(ticks.find(f=>f!==first)||files.find(f=>f!==first))?.path);
    const compare=()=>{
      const controls=el('input',{type:'range',min:1,max:5,step:.1,value:1,'aria-label':'Comparison zoom'});
      const photos=[left.value,right.value].map(file=>el('img',{src:thumbUrl(file,1600),alt:baseName(file),draggable:false}));
      const frames=photos.map(img=>el('div',{class:'library-viewport',tabIndex:0},img));
      let x=.5,y=.5,drag;
      function draw(){
        const k=+controls.value;
        for(const img of photos)img.style.transform='translate('+((.5-x)*(k-1)*100)+'%,'+((.5-y)*(k-1)*100)+'%) scale('+k+')';
      }
      controls.oninput=draw;
      const unit=v=>Math.max(0,Math.min(1,v));
      for(const f of frames){
        f.onpointerdown=e=>{drag={x,y,u:e.clientX,v:e.clientY};f.setPointerCapture(e.pointerId);};
        f.onpointermove=e=>{
          if(!f.hasPointerCapture(e.pointerId)||!drag)return;
          const d=Math.max(1,+controls.value-1);
          x=unit(drag.x-(e.clientX-drag.u)/(f.clientWidth*d));y=unit(drag.y-(e.clientY-drag.v)/(f.clientHeight*d));draw();
        };
        f.onkeydown=e=>{
          const move={ArrowLeft:[-.1,0],ArrowRight:[.1,0],ArrowUp:[0,-.1],ArrowDown:[0,.1]}[e.key];
          if(move){e.preventDefault();x=unit(x+move[0]);y=unit(y+move[1]);draw();}
        };
      }
      pairs.replaceChildren(el('div',{class:'review-pair'},frames),row('Linked zoom',controls));
    };
    left.onchange=right.onchange=()=>pairs.replaceChildren();
    const ranks=el('div',{class:'review-proposals'});
    const stacks=el('div',{class:'review-proposals'});
    const currentStacks=()=>store.get('visualStacks',[]).filter(s=>s?.dir===dir && Array.isArray(s.files));
    const writeStacks=next=>store.set('visualStacks',[...next,...store.get('visualStacks',[]).filter(s=>s?.dir!==dir)].slice(0,100));
    function showStacks(){
      stacks.replaceChildren(...currentStacks().map((stack,i)=>{
        const members=files.filter(f=>stack.files.includes(f.path));
        return el('details',{},el('summary',{},stack.name+' · '+members.length+' frames'),
          ...members.map(f=>row(el('img',{src:thumbUrl(f.thumb,100),width:66,alt:'',loading:'lazy'}),
            btn(f.name,()=>{left.value=members[0].path;right.value=f.path;compare();}))),
          btn('Remove stack',()=>{writeStacks(currentStacks().filter((_,n)=>n!==i));showStacks();}));
      }));
    }
    showStacks();
    const rank=()=>task(async()=>{
      const chosen=ticks.length>1?ticks:files;
      const items=[];
      for(let i=0;i<chosen.length;i+=8){
        if(!live())return;
        msg.textContent='Measuring '+(i+1)+' of '+chosen.length;
        const block=await call('measure',chosen.slice(i,i+8));
        items.push(...block.items);
      }
      const ok=items.filter(r=>!r.error);
      if(!ok.length) throw Error(items[0].error);
      const from=ok.find(r=>r.file===left.value)||ok[0];left.value=from.file;
      const cluster=ok.filter(r=>r!==from).map(r=>({...r,d:distance(r.samples,from.samples)})).sort((a,b)=>a.d-b.d);
      const open=file=>{right.value=file;compare();pairs.scrollIntoView({block:'nearest'});};
      const count=el('input',{type:'number',min:2,max:Math.min(50,ok.length),value:Math.min(3,ok.length),'aria-label':'Frames to stack'});
      ranks.replaceChildren(el('strong',{},'Closest to '+baseName(from.file)),
        row(count,btn('Stack closest frames',()=>{
          if(!count.validity.valid||!count.value)return;
          const entry={dir,name:baseName(from.file),files:[from.file,...cluster.slice(0,+count.value-1).map(r=>r.file)]};
          writeStacks([entry,...currentStacks().filter(s=>s.files[0]!==from.file)]);showStacks();
          msg.textContent='Stack saved in this browser. All originals remain in the grid.';
        },{disabled:ok.length<2})),
        ...cluster.slice(0,10).map(r=>row(btn(baseName(r.file),()=>open(r.file)),(r.d*100).toFixed(1)+'% colour distance')),
        el('strong',{},'Largest changes from neighbours'),
        ...neighbours(ok).slice(0,6).map(r=>row(baseName(r.file),el('span',{class:'mono'},r.change.toFixed(3)))),
        el('small',{},'Ranked by brightness and warmth change. Review differences before syncing.'),
        ...items.filter(r=>r.error).map(r=>el('small',{},baseName(r.file)+' · '+r.error)));
      return 'Measured '+ok.length+' of '+items.length+' originals.';
    });
    if(files.length>1)body.append(panel('Compare originals',row(left,right),row(btn('Compare frames',compare),
      btn('Find similar frames',rank)),pairs,ranks,stacks));
    const source=select('Adjustment source',names,first.path);
    const parts=[['sliders','Light'],['look','Look'],['region_settings','Named regions']].map(([key,label])=>({
      key,label,input:el('input',{type:'checkbox'})}));
    const report=el('div',{class:'review-proposals'});
    const sync=btn('Sync selected adjustments',()=>task(async()=>{
      const photo=getPhoto(source.value),chosen=parts.filter(p=>p.input.checked && photo[p.key]!==undefined);
      const recipients=ticks.filter(f=>f.path!==source.value);
      if(!chosen.length||!recipients.length)throw Error('Choose a saved adjustment and tick at least one other frame.');
      report.replaceChildren();
      for (const f of recipients) {
        if(!live())return;
        try{
          const other=getPhoto(f.path);
          if(other.manual)throw Error('Finish in Fine-tune first');
          const patch=Object.fromEntries(chosen.map(p=>[p.key,photo[p.key]]));
          let missing=[];
          if(patch.region_settings){
            const check=await api('/preview',{...request(f),region_settings:patch.region_settings,preview_edge:640});
            if(!live())return;
            const found=new Set(check.objects.filter(o=>o.found).map(o=>o.name));
            missing=Object.keys(patch.region_settings).filter(name=>!found.has(name));
            const regions=Object.fromEntries(Object.entries(patch.region_settings).filter(([k])=>found.has(k)));
            delete patch.region_settings;
            if(Object.keys(regions).length)patch.region_settings={...other.region_settings,...regions};
          }
          if(Object.keys(patch).length)updatePhoto(f.path,patch);
          report.append(el('small',{},f.name+' · '+(Object.keys(patch).length?'Updated':'Skipped')+(missing.length?' · Missing '+missing.join(', '):'')));
        }catch(e){report.append(el('small',{},f.name+' · '+e.message));}
      }
      return 'Recipient masks were kept separate.';
    }));
    if(ticks.length)body.append(panel('Sync to ticked photos',source,row(...parts.map(p=>el('label',{},p.input,' '+p.label))),sync,report));
    const receipts=el('div',{class:'review-proposals'});
    const history=()=>task(async()=>{
      const {runs}=await call('history');
      receipts.replaceChildren(...runs.map(r=>el('p',{},new Date(r.at*1000).toLocaleString()+' · '+r.status+' · '+r.finished+' finished, '+r.review+' to review, '+r.failed+' failed of '+r.total)));
      return runs.length?'Counts from this computer.':'No recorded folder runs yet.';
    });
    const targets=ticks.length?ticks:[first];
    const result=el('div',{class:'review-proposals'}), formats=Object.entries(presetNames).map(([id,name])=>({id,name,tick:el('input',{type:'checkbox'})}));
    let estimate;
    const countFormats=()=>formats.filter(f=>f.tick.checked).length;
    function updateEstimate(){
      if(!estimate)return;
      const {line,check}=estimate, count=countFormats()||1;
      const mb=bytes=>(bytes/1048576).toFixed(1)+' MB';
      line.textContent=mb(check.estimate*count)+' estimated from source sizes for '+count+
        (count===1?' set':' sets')+' · '+mb(check.free)+' free';
    }
    for (const format of formats) format.tick.onchange=updateEstimate;
    const preflight=()=>task(async()=>{
      result.replaceChildren();estimate=null;
      const check=await call('preflight',targets);
      const conflicts=check.items.filter(i=>i.conflict||i.error);
      estimate={line:el('p',{}),check};updateEstimate();
      result.replaceChildren(el('p',{},check.output),estimate.line,
        el('small',{},'Compressed output sizes vary. Each delivery uses a new folder.'),
        ...conflicts.map(i=>el('p',{},baseName(i.file)+' · '+(i.error||'Existing name or duplicate stem'))));
      if(!check.items.some(i=>i.error))result.append(btn('Export variants',deliver,{class:'primary'}));
      return conflicts.length+' potential conflicts for standard filenames.';
    });
    async function deliver(){
      const presets=formats.filter(f=>f.tick.checked);if(!presets.length){msg.textContent='Select export formats.';return;}
      if(busy)return;
      const folder=joinPath(joinPath(dir,'AutoEdit Exports'),'Delivery '+Date.now());
      const work=targets.flatMap(f=>presets.map(p=>{
        const options={...request(f),out_dir:folder,export:p.id};
        // Each preset owns its format, subfolder, template and size, including explicit full size.
        for(const key of ['out_format','out_subdir','out_name','out_long_edge','quality','out_aspect'])delete options[key];
        return {name:f.name+' · '+p.name,options,manual:getPhoto(f.path).manual};
      }));
      result.replaceChildren();estimate=null;
      async function write(item,line){
        line.textContent=item.name+' · Rendering…';
        try {
          if(item.manual)throw Error('Finish in Fine-tune first');
          const output=await api('/run-one', item.options);
          line.replaceChildren(item.name,btn('Show export',()=>runTool('reveal',{path:output.image_out}).catch(e=>{msg.textContent=e.message;})));
          item.done=true;
        } catch(e) {
          line.replaceChildren(item.name+' · '+e.message,btn('Retry',()=>task(async()=>{
            await write(item,line);return deliverySummary(work);
          })));
        }
      }
      await task(async()=>{
        for(const item of work){
          if(!live())break;
          const line=row();result.append(line);await write(item,line);
        }
        return deliverySummary(work);
      });
    }
    body.append(panel('Local delivery · '+targets.length+' photos',row(...formats.map(p=>el('label',{},p.tick,' '+p.name))),
      btn('Check destination',preflight),result),panel('Job history',btn('Read past runs',history),receipts));
  });
}

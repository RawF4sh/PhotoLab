// Edges remain separate from the source alpha. Only Apply changes the photo's history.
export const modes = {Replace:'copy', Add:'source-over', Subtract:'destination-out', Intersect:'destination-in'};
export const maskSources=(layers,id)=>layers.filter(m=>m.id!==id && m.asset);
export function point(x, y, bounds, width, height) {
  const unit = v => Math.min(1, Math.max(0, v));
  return [unit((x-bounds.left)/bounds.width)*width, unit((y-bounds.top)/bounds.height)*height];
}
export function shape(ctx, tool, points, size) {
  if (!points.length) return;
  const [x,y] = points[0], [u,v] = points.at(-1);
  ctx.beginPath();
  if (tool === 'Rectangle') ctx.rect(x,y,u-x,v-y);
  else if (tool === 'Ellipse') ctx.ellipse((x+u)/2,(y+v)/2,Math.abs(u-x)/2,Math.abs(v-y)/2,0,0,Math.PI*2);
  else {
    ctx.moveTo(x,y);
    for (const pt of points.slice(1)) ctx.lineTo(...pt);
    if (tool === 'Brush') {
      ctx.lineCap = ctx.lineJoin = 'round'; ctx.lineWidth = size;
      if (points.length === 1) ctx.lineTo(x+.01,y);
      ctx.stroke(); return;
    }
    ctx.closePath();
  }
  ctx.fill();
}
const load = async url => { const img = new Image(); img.src = url; await img.decode(); return img; };
const title = key => key[0].toUpperCase()+key.slice(1);
const percent = x => (100*x).toFixed(1)+'%';
const tools = ['Pick','Brush','Rectangle','Ellipse','Polygon','Freehand'];
// Tool shortcuts are scoped to this modal. Leave text editing and native controls alone.
export function maskKey(e) {
  if (e.defaultPrevented || e.isComposing || e.altKey || e.target?.isContentEditable ||
      (e.target?.tagName==='INPUT' && !['checkbox','range'].includes(e.target.type)) ||
      e.target?.tagName==='TEXTAREA') return;
  const key=e.key.toLowerCase();
  if (e.ctrlKey || e.metaKey) {
    if (e.shiftKey) return key==='i'?'Invert':undefined;
    return ({z:'Undo',enter:'Apply'})[key];
  }
  if (e.target?.tagName==='SELECT') return;
  if (e.shiftKey) return ({m:'Ellipse',l:'Polygon'})[key];
  return ({b:'Brush',e:'Erase',w:'Pick',m:'Rectangle',l:'Freehand',x:'Swap',q:'Mask','[':'Smaller',']':'Larger'})[key];
}
const fresh = name => ({id:crypto.randomUUID(), name, on:true, edge:{expand:0,smooth:0,feather:0,invert:false}, ops:{}});

export async function openSelections({el, api, path, request, alive, getPhoto, updatePhoto, query, id}) {
  const {backend, raw_mode, fast_analysis, lens_ca, lens_vignette, raw_recover} = request();
  const opts = {file:path, backend, raw_mode, fast_analysis, lens_ca, lens_vignette, raw_recover};
  const post = (action,body={},signal) => api('/selections/'+action,{...opts,...body},{signal});
  const dlg = el('dialog',{class:'sel-work','aria-label':'Select and mask'});
  const status = el('span',{class:'sel-status',role:'status'},'Opening the original…');
  let busy = false, timer, serial = 0, result = null, ready = false;
  let pending, lowContrast, boundary;
  const close = () => { clearTimeout(timer); ++serial; pending?.abort(); dlg.close(); dlg.remove(); };
  const btn = (str, fn, attrs={}) => el('button',{type:'button',...attrs,on:{click:fn}},str);
  const row = (...children) => el('div',{class:'sel-row'},...children);
  const option = (label,choices) => el('select',{'aria-label':label},choices.map(value=>el('option',{value},value)));
  const cancel = btn('Cancel',close);
  const apply = btn('Apply masks',()=>run(commit),{class:'primary',disabled:true});
  const header = el('header',{},el('h2',{},'Select and mask'),status,cancel,apply);
  dlg.append(header); document.body.append(dlg); dlg.showModal();
  dlg.addEventListener('cancel',e=>{e.preventDefault(); close();});
  dlg.addEventListener('keydown',e=>e.stopPropagation());
  let doc, photo;
  try {
    doc=await post('open'); opts.source=doc.source;
    photo=await load(doc.image);
  } catch(e) { status.textContent=e.message; return; }
  if (!dlg.open || !alive()) return close();
  const {width:w,height:h} = doc;
  const canvas = () => el('canvas',{width:w,height:h});
  const view = canvas(), raw = canvas(), draft = canvas(), tint = canvas();
  const ctx = view.getContext('2d'), base = raw.getContext('2d'), paint=draft.getContext('2d'), overlay=tint.getContext('2d');
  const tool=option('Selection tool',tools), mode=option('Combine selections',Object.keys(modes));
  const display=option('Mask view',['Overlay','Outline','Edge check','Mask only','Source','Edited']);
  const brush=el('input',{type:'range',min:1,max:180,value:34,'aria-label':'Mask brush diameter'});
  const brushBox=el('label',{class:'sel-row',hidden:true},'Size',brush);
  const undo=btn('Undo stroke',()=>run(undoStroke),{disabled:true});
  const finish=btn('Close polygon',finishShape,{hidden:true});
  const toolbar=el('div',{class:'sel-tools'},tool,mode,brushBox,finish,undo,display);
  const rail=el('aside',{'aria-label':'Mask properties'}), results=el('div',{class:'sel-results'});
  const input=el('input',{type:'text',placeholder:'Person, tree, boat…',value:query||'',maxLength:120,'aria-label':'Object to select'});
  const find=el('form',{class:'sel-row',on:{submit:e=>{e.preventDefault();run(search);}}},input,el('button',{type:'submit'},'Find objects'));
  const list=option('Saved mask',[]);
  const name=el('input',{type:'text','aria-label':'Mask name',maxLength:60});
  const enabled=el('input',{type:'checkbox'}), inverse=el('input',{type:'checkbox'});
  const add=btn('New',()=>run(async()=>{await store(); layers.push(fresh('Mask '+(layers.length+1))); await select(layers.length-1);}));
  const duplicate=btn('Duplicate',()=>run(async()=>{
    await store(); const item=structuredClone(active());
    item.id=crypto.randomUUID(); item.name=item.name.slice(0,55)+' copy'; layers.push(item); await select(layers.length-1);
  }));
  const remove=btn('Delete',()=>run(async()=>{layers.splice(index,1); await select(Math.max(0,index-1));}));
  const controls=[];
  let layers=getPhoto(path).mask_layers || [], index=0, paths=[], points=[], pointer=null, candidates=[], refined=null;
  let dirty=false, filled=false, searchTerm='', highlighted=-1;
  const openedLayers=JSON.stringify(layers);
  const active=()=>layers[index];
  const note=message=>{ status.textContent=message; };
  const info=el('p',{class:'fine'});
  const section=(heading,...kids)=>el('section',{},el('h3',{},heading),...kids);
  const sliders=(field,table)=>Object.entries(table).map(([key,[min,max,step=1]])=>{
    const output=el('output',{class:'num'});
    const label=({expand:'Expand',temp:'Warmth'})[key]||title(key);
    const control=el('input',{type:'range',min,max,step,'aria-label':'Mask '+key});
    controls.push(()=>{output.textContent=control.value=active()?.[field][key]||0;});
    control.oninput=()=>{
      const num=+control.value; output.textContent=control.value;
      if (!num && field==='ops') delete active().ops[key]; else active()[field][key]=num;
      invalidate(field==='edge');
    };
    control.ondblclick=()=>{control.value=0;control.oninput();};
    return el('label',{class:'sel-slider'},el('span',{},label),control,output);
  });
  const edge=section('Refine edge',...sliders('edge',doc.edges),info);
  const preview=btn('Preview edit',()=>run(showEdit),{class:'line'});
  const light=section('Adjust inside mask',...sliders('ops',doc.controls),preview);
  const props=el('div',{},row(name),row(el('label',{},enabled,' Enabled'),el('label',{},inverse,' Invert')));
  const donor=option('Combine with saved mask',[]);
  const reuse=btn('Use mask',()=>run(combineSaved));
  const sources=row(donor,reuse);
  const shortcuts=el('details',{class:'sel-shortcuts'},el('summary',{},'Keyboard shortcuts'),
    el('p',{},'W Pick · B Brush · E Erase · [ ] Size · X Switch add and subtract'),
    el('p',{},'M Rectangle · Shift M Ellipse · L Freehand · Shift L Polygon · Q Mask view'),
    el('p',{},'Cmd/Ctrl Shift I Invert · Cmd/Ctrl Z Undo · Cmd/Ctrl Enter Apply'));
  rail.append(section('Saved masks',row(list,add),row(duplicate,remove),props,sources),
    section('Individual objects',find,results),edge,light,shortcuts);
  const stage=el('div',{class:'sel-stage'},view);
  const help=el('div',{class:'sel-help'});
  const diagnostic=el('div',{class:'sel-help',role:'status',hidden:true});
  const work=el('div',{class:'sel-body'},el('div',{class:'sel-centre'},toolbar,stage,help),rail);
  help.after(diagnostic);
  dlg.append(work);
  view.tabIndex=0; view.setAttribute('aria-label','Selection canvas. Arrow keys move, Space draws or picks, Enter closes.');
  let cursor=[w/2,h/2];
  function fit(){
    const k=Math.min((stage.clientWidth-16)/w,(stage.clientHeight-16)/h);
    view.style.width=Math.max(1,w*k)+'px'; view.style.height=Math.max(1,h*k)+'px';
  }
  const resize=new ResizeObserver(fit); resize.observe(stage);
  dlg.addEventListener('close',()=>resize.disconnect(),{once:true});
  async function run(fn) {
    if (busy || !dlg.open) return;
    const focused=document.activeElement;
    busy=true; work.inert=true; list.disabled=true; apply.disabled=true;
    try {await fn();} catch(e) {note(e.message);}
    finally {
      busy=false;work.inert=false;list.disabled=!layers.length;apply.disabled=false;
      if(dlg.open && focused?.isConnected && work.contains(focused))focused.focus({preventScroll:true});
    }
  }
  function render(){
    ctx.fillStyle='#000'; ctx.fillRect(0,0,w,h);
    const mask=display.value==='Mask only', inspect=display.value==='Edge check';
    help.hidden=inspect; diagnostic.hidden=!inspect;
    if(inspect) {
      const message=!filled?'Draw or pick a selection to inspect its edges.':!boundary?'Checking edges…':
        !boundary.total?'No boundary inside the frame.':
        'Amber marks low contrast at '+percent(boundary.low/boundary.total)+' of edge crossings. Inspect fine detail along the cyan outline.';
      if(diagnostic.textContent!==message)diagnostic.textContent=message;
    }
    if (!mask) ctx.drawImage(result && display.value==='Edited'?result:photo,0,0,w,h);
    if (!mask && !inspect && !['Overlay','Outline'].includes(display.value)) return;
    overlay.clearRect(0,0,w,h); overlay.drawImage(refined||raw,0,0);
    overlay.globalCompositeOperation='source-in';overlay.fillStyle=mask?'white':inspect?'#39edee':'#e44c83';
    overlay.fillRect(0,0,w,h);overlay.globalCompositeOperation='source-over';
    if(inspect || display.value==='Outline'){
      // Draw the inner boundary by subtracting the intersection of shifted masks.
      paint.clearRect(0,0,w,h);paint.drawImage(refined||raw,0,0);
      paint.globalCompositeOperation='destination-in';
      const offset=Math.max(1,Math.round(w/550));
      for(const [dx,dy] of [[offset,0],[0,offset],[-offset,0],[0,-offset]]){
        paint.drawImage(refined||raw,dx,dy);
      }
      paint.globalCompositeOperation='source-over';
      overlay.globalCompositeOperation='destination-out';overlay.drawImage(draft,0,0);
      overlay.globalCompositeOperation='source-over';
    }
    ctx.globalAlpha=mask||inspect||display.value==='Outline'?1:.55;ctx.drawImage(tint,0,0);ctx.globalAlpha=1;
    if(inspect && lowContrast){
      overlay.clearRect(0,0,w,h);overlay.drawImage(lowContrast,0,0);
      overlay.globalCompositeOperation='source-in';overlay.fillStyle='#ffb528';
      overlay.fillRect(0,0,w,h);overlay.globalCompositeOperation='source-over';
      ctx.drawImage(tint,0,0);
    }
    if (points.length) {
      paint.clearRect(0,0,w,h); paint.fillStyle=paint.strokeStyle=mode.value==='Subtract'?'#ff896e':'#54e2da';
      shape(paint,tool.value,points,+brush.value);
      ctx.globalAlpha=.7; ctx.drawImage(draft,0,0);ctx.globalAlpha=1;
      if (tool.value==='Polygon') {
        ctx.beginPath(); for (const [x,y] of points) { ctx.lineTo(x,y);ctx.fillStyle='#fff';ctx.fillRect(x-3,y-3,6,6); }
        ctx.strokeStyle='#47d4d8'; ctx.lineWidth=3; ctx.stroke();
      }
    }
    if (tool.value==='Pick' && !mask) candidates.forEach((c,i)=>{
      const x=c.x*w,y=c.y*h,r=Math.max(9,w/76);
      ctx.fillStyle=i===highlighted?'#ffd693':'#141518';ctx.strokeStyle='#fff';ctx.lineWidth=2;
      ctx.beginPath();ctx.arc(x,y,r,0,2*Math.PI);ctx.fill();ctx.stroke();
      ctx.fillStyle=i===highlighted?'#171717':'white';ctx.font='bold '+r+'px sans-serif';ctx.textAlign='center';ctx.fillText(i+1,x,y+r*.35);
    });
    if (document.activeElement===view) {
      const [x,y]=cursor;ctx.strokeStyle='white';ctx.lineWidth=3;ctx.strokeRect(x-6,y-6,12,12);
    }
  }
  function invalidate(edges=true){
    result=null;
    if (display.value==='Edited' || display.value==='Source') display.value='Overlay';
    if (edges) {
      const me=++serial;
      clearTimeout(timer);pending?.abort();refined=lowContrast=boundary=null;info.textContent='';
      if (filled && active()) timer=setTimeout(async()=>{
        try {
          pending=new AbortController();
          const res=await post('refine',{png:raw.toDataURL(),edge:active().edge,inspect:display.value==='Edge check'},pending.signal);
          if (me!==serial) return;
          const [bitmap,low]=await Promise.all([load(res.alpha),res.low && load(res.low)]);
          if (me!==serial) return;
          lowContrast=low;boundary=res.boundary;
          refined=bitmap; info.textContent=percent(res.area)+' of the source · radii in preview pixels';render();
        } catch(e){if(me===serial){note(e.message);if(display.value==='Edge check'){display.value='Overlay';render();}}}
      },130);
    }
    render();
  }
  async function store(){
    if (!active()) return;
    if (!ready && active().on) throw Error('Disable or remove the missing mask.');
    if (!active().name.trim()) throw Error('Give this mask a name.');
    if (dirty || !active().asset) {
      note('Saving the mask…'); active().asset=(await post('save',{png:raw.toDataURL()})).asset;dirty=false;
    }
  }
  async function commit(){
    if (points.length) throw Error('Finish the outline or press Escape to clear it.');
    await store();
    if (!dlg.open || !alive()) return;
    if(JSON.stringify(getPhoto(path).mask_layers||[])!==openedLayers)throw Error('Selections changed. Close and reopen before saving.');
    updatePhoto(path,{mask_layers:layers.length?layers:undefined});close();
  }
  async function showEdit(){
    await store(); note('Rendering locally…');
    const response=await api('/preview',{...request(),mask_layers:layers,preview_unframed:true,
      preview_edge:1600,local_only:true,decider:'rules',allow_cloud:false});
    result=await load(response.after);display.value='Edited';render();note('Local edit · before cropping');
  }
  function refreshList(){
    list.replaceChildren(...layers.map((m,i)=>el('option',{value:String(i)},(m.on?'':'Off · ')+m.name)));
    list.value=String(index);list.disabled=busy || !layers.length;
    add.disabled=duplicate.disabled=layers.length>=doc.limit;
    duplicate.disabled ||= !active();remove.disabled=!active();
    props.hidden=edge.hidden=light.hidden=!active();
    const selected=donor.value;
    const choices=maskSources(layers,active()?.id);
    sources.hidden=!choices.length;
    donor.replaceChildren(...choices.map(m=>el('option',{value:m.id},m.name)));
    if (choices.some(m=>m.id===selected)) donor.value=selected;
    reuse.textContent=mode.value+' mask';
  }
  async function select(i){
    results.querySelectorAll('button').forEach(btn=>btn.setAttribute('aria-pressed','false'));
    index=i;refreshList();paths=[];undo.disabled=true;points=[];highlighted=-1;
    base.clearRect(0,0,w,h);dirty=filled=false;ready=false;invalidate();
    const item=active();
    if (!item) {note('Add a new mask or apply to keep the deletion.');return;}
    name.value=item.name;enabled.checked=item.on;inverse.checked=item.edge.invert;controls.forEach(fn=>fn());
    if (item.asset) {
      note('Reading mask…');
      const {alpha}=await post('read',{asset:item.asset});
      base.drawImage(await load(alpha),0,0,w,h);filled=true;
    }
    ready=true;invalidate();note('Original frame · local only');
  }
  list.onchange=()=>{const next=+list.value;list.value=String(index);run(async()=>{await store();await select(next);});};
  name.oninput=()=>{active().name=name.value;refreshList();};
  enabled.onchange=()=>{active().on=enabled.checked;refreshList();invalidate(false);};
  inverse.onchange=()=>{active().edge.invert=inverse.checked;invalidate();};
  async function search(){
    const term=input.value.trim();if (!term) throw Error('Enter an object name.');
    candidates=[];highlighted=-1;results.replaceChildren();render();note('Looking for '+term+'…');
    const data=await post('find',{name:term});searchTerm=term;
    if (!dlg.open) return;
    if (data.approximate) results.append(el('p',{class:'fine'},'Rough regions · whole areas only'));
    for (const [i,c] of data.candidates.entries()) {
      const img=await load(c.alpha);
      candidates.push({...c,img});
      const pick=btn('',()=>choose(i),{'aria-label':'Select '+term+' '+(i+1)});
      pick.append(img,el('span',{},(i+1)+' · '+term+' · '+percent(c.score)+' match',
        el('small',{},percent(c.area)+' area · '+percent(c.overlap)+' overlaps · '+percent(c.rim)+' edge')));
      results.append(pick);
    }
    if (candidates.length) results.append(el('small',{},'Edge counts pixels along the boundary. Inspect fine detail before applying.'));
    for (const c of data.rejected) results.append(el('p',{class:'fine'},'Skipped · '+percent(c.score)+' match · '+percent(c.area)+' area · '+c.reason));
    if (data.omitted) results.append(el('small',{},data.omitted+' more results omitted.'));
    results.querySelectorAll('button').forEach(btn=>btn.classList.add('line'));
    note(candidates.length?'Choose an object on the image or in the list.':'No match for “'+term+'”. '+(data.approximate?'Things you name need SAM 3: Settings › Object selection setup. Or draw it.':'Try another name or draw.'));
    tool.value='Pick';tool.onchange();
  }
  function combine(image){
    if (!ready || !active()) return note('Create a mask first.');
    paths.push({png:raw.toDataURL(),filled}); if (paths.length>12) paths.shift();undo.disabled=false;
    const invertRaw=()=>{
      base.globalCompositeOperation='xor';base.fillStyle='white';base.fillRect(0,0,w,h);
    };
    if(active().edge.invert) invertRaw();
    base.globalCompositeOperation=modes[mode.value];base.drawImage(image,0,0,w,h);
    if(active().edge.invert) invertRaw();
    base.globalCompositeOperation='source-over';
    dirty=filled=true; invalidate();note('Selection updated');
  }
  async function combineSaved(){
    if (points.length) throw Error('Finish the outline or press Escape to clear it.');
    const source=maskSources(layers,active()?.id).find(m=>m.id===donor.value);
    if (!source) throw Error('Choose a different saved mask.');
    // Copy the donor's visible coverage. Its controls, source and history stay independent.
    const {alpha}=await post('read',{asset:source.asset});
    const bitmap=await load(alpha);
    paint.clearRect(0,0,w,h);paint.drawImage(bitmap,0,0,w,h);
    const response=await post('refine',{png:draft.toDataURL(),edge:source.edge});
    const coverage=await load(response.alpha);
    if (dlg.open && alive()) combine(coverage);
  }
  function choose(i){
    if (!ready || !candidates[i]) return;
    results.querySelectorAll('button').forEach((btn,k)=>btn.setAttribute('aria-pressed',String(k===i)));
    highlighted=i;
    if (!filled) {name.value=(searchTerm+' '+(i+1)).slice(0,60);name.oninput();}
    combine(candidates[i].img);
  }
  async function undoStroke(){
    if (!paths.length) return;
    const last=paths.pop();base.clearRect(0,0,w,h);base.drawImage(await load(last.png),0,0);
    dirty=true;filled=last.filled;undo.disabled=!paths.length;invalidate();
  }
  function finishShape(){
    if (!points.length || (tool.value==='Polygon' && points.length<3)) return;
    if (tool.value!=='Brush' && (points.length<2 ||
        (tool.value!=='Polygon' && tool.value!=='Freehand' && points[0].some((n,i)=>n===points.at(-1)[i])))) {
      points=[];pointer=null;render();return;
    }
    paint.clearRect(0,0,w,h);paint.fillStyle=paint.strokeStyle='white';
    shape(paint,tool.value,points,+brush.value);points=[];pointer=null;combine(draft);
  }
  function start(pt){
    if (tool.value==='Pick') {
      const distances=candidates.map(c=>Math.hypot(pt[0]-c.x*w,pt[1]-c.y*h));
      let i=distances.findIndex(d=>d<=Math.max(9,w/76));
      if (i<0) i=candidates.findIndex(c=>{
        paint.clearRect(0,0,w,h);paint.drawImage(c.img,0,0);return paint.getImageData(...pt,1,1).data[3]>0;
      });
      if (i>=0) choose(i); else note('No object here. Use Find objects or draw.');
      return;
    }
    if (tool.value!=='Polygon') points=[];
    points.push(pt);render();
  }
  const pos=e=>point(e.clientX,e.clientY,view.getBoundingClientRect(),w,h);
  view.onpointerdown=e=>{
    if (!ready || e.button!==0 || pointer!==null) return;
    e.preventDefault();cursor=pos(e);start(cursor);
    if (!['Pick','Polygon'].includes(tool.value)){pointer=e.pointerId;view.setPointerCapture(pointer);}
  };
  view.onpointermove=e=>{if (pointer===e.pointerId){points.push(pos(e));render();}};
  view.onpointerup=e=>{if (pointer===e.pointerId){points.push(pos(e));finishShape();}};
  view.onpointercancel=()=>{points=[];pointer=null;render();};
  view.ondblclick=()=>{if(tool.value==='Polygon')finishShape();};
  view.onfocus=view.onblur=render;
  view.onkeydown=e=>{
    if(e.ctrlKey || e.metaKey || e.altKey || !ready)return;
    const move={ArrowUp:[0,-1],ArrowDown:[0,1],ArrowLeft:[-1,0],ArrowRight:[1,0]}[e.key];
    if (move) {
      cursor=cursor.map((n,i)=>Math.max(0,Math.min(i?h:w,n+move[i]*(e.shiftKey?20:1))));
      if (points.length && tool.value!=='Polygon') points.push(cursor);
      render();
    } else if (e.key===' ') {if(points.length && tool.value!=='Polygon')finishShape();else start(cursor);}
    else if (e.key==='Enter') finishShape(); else return;
    e.preventDefault();
  };
  dlg.addEventListener('keydown',e=>{
    if (e.key==='Escape' && points.length) {e.preventDefault();points=[];pointer=null;render();}
    const action=maskKey(e);
    if (!action || busy) return;
    e.preventDefault();
    if(action==='Apply'){if(!e.repeat)apply.click();return;}
    if(!ready || pointer!==null || points.length)return;
    if(action==='Undo'){undo.click();return;}
    if(action==='Invert'){if(!e.repeat)inverse.click();return;}
    if(action==='Mask'){
      if(e.repeat)return;
      display.value=display.value==='Mask only'?'Overlay':'Mask only';display.onchange();return;
    }
    if(action==='Swap'){
      if(e.repeat)return;
      mode.value=mode.value==='Subtract'?'Add':'Subtract';mode.onchange();return;
    }
    if(action==='Smaller'||action==='Larger'){
      if(tool.value==='Brush'){brush.value=+brush.value+(action==='Smaller'?-5:5);render();}
      return;
    }
    if(action==='Erase'||action==='Brush'){
      mode.value=action==='Erase'?'Subtract':'Add';mode.onchange();tool.value='Brush';
    }else tool.value=action;
    tool.onchange();view.focus({preventScroll:true});
  });
  display.onchange=()=>{
    if(display.value==='Edge check' && !boundary)invalidate();
    else if(display.value==='Edited' && !result) run(showEdit);
    else render();
  };
  mode.onchange=()=>{reuse.textContent=mode.value+' mask';render();};
  tool.onchange=()=>{
    points=[];pointer=null;brushBox.hidden=tool.value!=='Brush';finish.hidden=tool.value!=='Polygon';
    if (display.value==='Edited'||display.value==='Source') display.value='Overlay';
    help.textContent=tool.value==='Pick'?'Search for an object, then choose its number. Newer masks take priority in overlaps.':
      (tool.value==='Polygon'?'Click each corner, then press Enter.':'Drag to draw.')+'  ·  Arrow keys move the cursor. Space marks a point.';
    render();
  };
  if (!layers.length) layers.push(fresh('Mask 1'));
  const at=layers.findIndex(m=>m.id===id);
  await run(()=>select(at<0?layers.length-1:at));tool.onchange();fit();input.focus();
}

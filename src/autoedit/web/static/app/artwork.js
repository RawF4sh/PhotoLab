// F81. A modal over Photo keeps the AI / Fine-tune session mounted. Only a finished export
// enters here. No project, segmentation, preview or cloud request belongs to this workspace.
import {glyph} from './studio.js';
import {historyFor, transform, adjusted, renderer, clamp, decode, limit, modes} from './art_canvas.js';

export function openArtwork({el, api, path, doc, reveal, onClose}) {
  const {width:w, height:h, digest} = doc;
  const state = historyFor(doc.layers), images = new Map();
  let revision = doc.revision, painter, tool = 'move', gesture, zoom = 0, nextFrame, busy = false;
  let draft = null;
  let brushColor = '#ffffff', alternate = '#000000', brushSize = Math.max(4,Math.round(w/100)), hand = false, showEdges = true;
  const icon = id => glyph(el,id);
  const btn = (label, click, attrs={}) => el('button', {type:'button',...attrs,on:{click}}, label);
  const action = (name, id, click, attrs={}) => btn(icon(id),click,{title:name,'aria-label':name,...attrs});
  const row = (...kids) => el('div',{class:'art-actions'},...kids);
  const box = (...kids) => el('div',{class:'art-section'},...kids);
  const label = (name,control) => {
    control.setAttribute('aria-label',name);
    return el('label',null,el('span',null,name),control);
  };
  const option = (value,name) => el('option',{value},name);
  const nice = s => s.charAt(0).toUpperCase() + s.slice(1);
  const get = () => state.current;
  const modal = el('dialog',{class:'art-workspace','aria-label':'Artwork'});
  const canvas = el('canvas',{tabIndex:0,'aria-label':'Artwork canvas. Drag to move the selected layer or paint.'});
  const stage = el('div',{class:'art-stage'},canvas);
  const status = el('span',{role:'status',class:'art-message'},'Preparing the canvas…');
  const showFile = btn('Show file',()=>reveal(output).catch(e=>message(e.message,true)),{hidden:true,class:'link'});
  let output;
  function message(text='', error=false, file='') {
    status.textContent = text;
    status.classList.toggle('art-error',error);
    output = file; showFile.hidden = !file; showFile.title = file;
  }
  const badge = el('span',{class:'art-state'});
  const save = btn('Save',()=>write(false),{class:'line',title:'Save editable artwork in your local profile (⌘/Ctrl S)'});
  const format = el('select',{'aria-label':'Artwork format'},option('png','PNG'),option('psd','PSD'));
  const send = btn('Export copy',()=>write(true),{class:'primary',title:'Write a new file in Artwork (⌘/Ctrl Shift S)'});
  const exit = btn('‹ Photo',leave,{'aria-label':'Back to Photo'});
  const header = el('header',null,exit,el('h1',null,'Artwork'),el('span',{class:'mono art-file'},path.split(/[/\\]/).pop()),
    badge,save,format,send);
  const undo = action('Undo','undo',()=>travel(false)), redo = action('Redo','redo',()=>travel(true));
  const fit = btn('Fit',()=>magnify(0)), actual = btn('100%',()=>magnify(1),{title:'Preview at the export’s dimensions'});
  const edges = btn('Edges',()=>{ showEdges=!showEdges; refresh(); },{title:'Toggle selection edges (⌘/Ctrl H)'});
  const hints = el('span',{class:'art-hint fine'});
  const pick = el('input',{type:'file',accept:'image/png,image/jpeg,.psd',hidden:true,on:{
    change:() => { const file=pick.files[0]; pick.value=''; if (file) place(file); },
  }});
  const toolbar = [
    ['move','Move','V',()=>choose('move')], ['type','Type','T',()=>add('text')],
    ['add','Brush','B',()=>choose('brush')], ['subtract','Erase','E',()=>choose('erase')],
    ['sample','Sample','I',()=>choose('sample')], ['transform','Transform','⌘/Ctrl T',beginTransform],
    ['place','Place','P',()=>pick.click()], ['pan','Hand','H',()=>choose('hand')],
  ].map(([id,name,key,click])=>btn([icon(id),name],click,{title:name+' ('+key+')','aria-label':name,data:{name:name.toLowerCase()}}));
  const colors = el('div',{class:'art-colors'},
    el('input',{type:'color','aria-label':'Foreground color',on:{input:e=>setColors(e.target.value,alternate)}}),
    el('input',{type:'color','aria-label':'Background color',on:{input:e=>setColors(brushColor,e.target.value)}}),
    btn('⇄',()=>swapColors(),{title:'Swap colors (X)','aria-label':'Swap colors'}),
    btn('◩',()=>swapColors(true),{title:'Reset colors (D)','aria-label':'Reset colors'}));
  const rail = el('div',{class:'art-rail',role:'group','aria-label':'Artwork tools'},...toolbar,colors,pick);
  const help = btn('?',()=>toggleHelp(),{'aria-label':'Artwork shortcuts',title:'Keyboard shortcuts'});
  const apply = btn('Apply',()=>finishTransform(true),{class:'primary'});
  const cancel = btn('Cancel',()=>finishTransform(false),{class:'line'});
  const readout = el('span',{class:'art-values mono'});
  const less = btn('−',()=>zoomBy(-1),{'aria-label':'Zoom out',title:'Zoom out (⌘/Ctrl −)'});
  const more = btn('+',()=>zoomBy(1),{'aria-label':'Zoom in',title:'Zoom in (⌘/Ctrl +)'});
  const context = el('div',{class:'art-context'},undo,redo,less,more,fit,actual,edges,hints,help,readout,cancel,apply);
  const props = el('div',{class:'art-fields'}), list = el('div',{class:'art-list'});
  const up = action('Move layer up','up',()=>order(1)), down = action('Move layer down','down',()=>order(-1));
  const duplicate = action('Duplicate layer','duplicate',()=>clone());
  const remove = action('Delete layer','trash',()=>eraseLayer());
  const blank = btn('+ Paint',()=>add('paint'),{class:'line','aria-label':'New paint layer'});
  const layers = box(row(el('h2',null,'Layers'),blank,up,down,duplicate,remove),list,
    el('div',{class:'art-base'},icon('lock'),'Photo',el('span',{class:'fine'},'Locked export')));
  const note = el('p',{class:'fine art-note'});
  const notice = () => {
    note.textContent = format.value === 'psd' ? 'PSD keeps each layer, including hidden layers. Type becomes pixels. Save to keep text editable.'
      : 'PNG combines visible layers. Save keeps the editable layers in your local profile.';
  };
  format.addEventListener('change',notice); notice();
  const side = el('aside',{'aria-label':'Artwork layers and properties'},layers,props,note);
  const dimensions = el('span',{class:'mono'},w+' × '+h+' px');
  const footer = el('footer',null,dimensions,status,showFile);
  const question = el('dialog',{'aria-label':'Unsaved artwork'},box(el('h2',null,'Save your artwork?'),
    el('p',null,'Leaving discards changes since the last save. Exported copies will stay on disk.'),
    row(btn('Keep editing',()=>question.close()),btn('Discard',dispose,{class:'line'}),
      btn('Save and close',async()=>{question.close(); if (await write(false)) dispose();},{class:'primary'}))));
  const keys = el('dialog',{'aria-label':'Artwork shortcuts'},box(row(el('h2',null,'Artwork shortcuts'),btn('Done',()=>keys.close(),{class:'line'})),
    ...[['Move · Type · Place','V · T · P'],['Brush · Erase · Hand','B · E · H'],['Temporarily pan','Space + drag'],
      ['Transform · Apply · Cancel','⌘/Ctrl T · Enter · Esc'],
      ['Sample color','I · Alt click with brush'],['Swap · Reset colors','X · D'],
      ['Pick top layer','⌘/Ctrl click'],['Change brush size','[  ]'],['Nudge 1 or 10 px','Arrows · Shift'],['Remove layer','Delete'],
      ['Duplicate · New paint','⌘/Ctrl J · ⇧ N'],['Move down · up','⌘/Ctrl [  ]'],['Undo · Redo','⌘/Ctrl Z · ⇧ Z'],
      ['Fit · 100% preview','⌘/Ctrl 0 · 1'],['Zoom in · out','⌘/Ctrl + · −'],['Selection edges','⌘/Ctrl H'],
      ['Save · Export copy','⌘/Ctrl S · ⇧ S']].map(([a,b])=>row(a,el('kbd',null,b)))));
  const toggleHelp = () => keys.open ? keys.close() : keys.showModal();
  modal.append(header,rail,context,stage,side,footer,question,keys);
  document.body.append(modal);
  modal.showModal();

  function dispose() {
    if (!modal.isConnected) return;
    cancelAnimationFrame(nextFrame);
    observer.disconnect();
    window.removeEventListener('beforeunload',warn);
    window.removeEventListener('blur',release);
    if (question.open) question.close();
    if (keys.open) keys.close();
    modal.close(); modal.remove(); onClose();
  }
  function warn(e) {
    if (state.dirty || busy || draft) {e.preventDefault(); e.returnValue='';}
  }
  function leave() {
    if (busy) return false;
    if (draft) { finishTransform(false); return false; }
    if (state.dirty) {
      if (!question.open) question.showModal();
      return false;
    }
    dispose(); return true;
  }
  function invalidate() {
    if (!painter || nextFrame) return;
    nextFrame = requestAnimationFrame(()=>{
      nextFrame = null;
      const layers=draft ? state.layers.map((l,i)=>i===state.index?draft:l) : state.layers;
      painter.draw(layers,state.index,showEdges && tool === 'move',!!draft);
    });
  }
  function refresh() {
    undo.disabled = busy || !state.canUndo; redo.disabled = busy || !state.canRedo;
    save.disabled = busy || !!draft || !state.dirty; send.disabled = busy || !!draft || !state.layers.length;
    for (const n of [undo,redo,less,more,fit,actual,edges,hints,help]) n.hidden=!!draft;
    apply.hidden=cancel.hidden=readout.hidden=!draft;
    if (draft) readout.textContent=Math.round(draft.scale*100)+'% · '+draft.angle+'°';
    badge.textContent = state.dirty ? 'Unsaved' : revision ? 'Saved' : 'New';
    up.disabled = !get() || state.index === state.layers.length-1; down.disabled = state.index <= 0;
    duplicate.disabled = !get() || state.layers.length >= limit;
    remove.disabled = !get(); blank.disabled = state.layers.length >= limit;
    fit.setAttribute('aria-pressed',String(!zoom)); actual.setAttribute('aria-pressed',String(zoom === 1));
    edges.setAttribute('aria-pressed',String(showEdges));
    toolbar.forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.name === tool)));
    hints.textContent = {move:'Drag the selected layer · Arrows to nudge',brush:'Paint on the selected layer · [ ] size',
      erase:'Erase paint · [ ] size',hand:'Drag to pan', sample:'Sample a preview color for type or paint'}[tool];
    canvas.dataset.tool = hand ? 'hand' : tool;
    invalidate();
  }
  function zoomBy(direction) {
    const current=canvas.getBoundingClientRect().width/w;
    magnify(clamp(current * (direction>0 ? 1.25 : .8),.005,8));
  }
  function magnify(ratio) {
    const center = (scroll, viewport, old) => old<=viewport ? .5 : (scroll+viewport/2)/old;
    const {clientWidth,clientHeight,scrollLeft,scrollTop}=stage;
    const x=center(scrollLeft,clientWidth,canvas.clientWidth);
    const y=center(scrollTop,clientHeight,canvas.clientHeight);
    zoom = ratio;
    const scale = zoom || Math.min(Math.max(1,stage.clientWidth-28)/w,Math.max(1,stage.clientHeight-28)/h);
    canvas.style.width = w*scale+'px'; canvas.style.height = h*scale+'px';
    if (zoom) {
      stage.scrollLeft=x*stage.scrollWidth-stage.clientWidth/2;
      stage.scrollTop=y*stage.scrollHeight-stage.clientHeight/2;
    }
    dimensions.textContent=w+' × '+h+' px · '+(100*scale).toFixed(scale<.1?1:0)+'% preview';
    refresh();
  }
  const observer = new ResizeObserver(()=>magnify(zoom));
  observer.observe(stage);
  function focus() { canvas.focus({preventScroll:true}); }
  function updateTitle() {
    const node = list.querySelector('[aria-pressed=true] .art-name');
    if (node) node.textContent = get().name || nice(get().kind);
  }
  function patch(value,group) {
    state.patch(value,group);
    message();
    refresh();
  }
  function fields() {
    const l = get();
    if (!l) {
      props.replaceChildren(box(el('h2',null,'Add a layer'),el('p',{class:'fine'},'Start with Type, a brush stroke or a placed image. The photo stays locked.'),
        row(btn('Add type',()=>add('text'),{class:'line'}),btn('Place image…',()=>pick.click(),{class:'line'}))));
      return;
    }
    const field = (control,key,read=()=>control.value) => {
      control.value = l[key];
      control.addEventListener('input',()=>{
        const v = read();
        if (v == null || get()[key] === v) return;
        patch({[key]:v},control);
        if (key === 'name') updateTitle();
      });
      control.addEventListener('change',()=>{control.value=get()[key]; state.end();});
      return control;
    };
    const number = (key,min,max) => {
      const input = el('input',{type:'number',min,max,step:1});
      return field(input,key,()=>input.value && input.validity.valid ? +input.value : null);
    };
    const select = (key,items) => field(el('select',null,...items.map(([value,name])=>option(value,name))),key);
    const slider = (key,title,min,max,factor=1,suffix='') => {
      const value = el('output',{class:'mono'});
      const input = el('input',{type:'range',min,max,value:Math.round(l[key]*factor),'aria-label':title});
      const read = ()=>{ value.textContent=input.value+suffix; };
      read();
      input.addEventListener('input',()=>{read();patch({[key]:+input.value/factor},input);});
      input.addEventListener('change',()=>state.end());
      return el('div',{class:'art-slider'},title,input,value);
    };
    const common = box(row(el('h2',null,nice(l.kind)),field(el('input',{type:'text',maxLength:100,'aria-label':'Layer name'}),'name')),
      row(label('Blend',select('blend',modes.map(m=>[m,nice(m)])))),
      slider('opacity','Opacity',0,100,1,'%'));
    let detail;
    if (l.kind === 'text') {
      const text = field(el('textarea',{rows:2,maxLength:1000,'aria-label':'Text content',spellcheck:false}),'text');
      const bold = btn('Bold',()=>{patch({bold:!get().bold});bold.setAttribute('aria-pressed',String(get().bold));},
        {'aria-pressed':String(l.bold)});
      detail = box(text,row(select('font',[['sans','Instrument Sans'],['mono','Geist Mono']]),
        bold,field(el('input',{type:'color','aria-label':'Text color'}),'color')),
        row(label('Size',number('size',1,4096)),select('align',['left','center','right'].map(a=>[a,nice(a)]))));
      const selects = detail.querySelectorAll('select');
      selects[0].setAttribute('aria-label','Font'); selects[1].setAttribute('aria-label','Alignment');
    } else if (l.kind === 'paint') {
      const color = el('input',{type:'color',value:brushColor,'aria-label':'Brush color',on:{input:e=>setColors(e.target.value,alternate)}});
      const size = el('input',{type:'number',min:1,max:4096,value:brushSize,on:{
        input:()=>{if(size.value && size.validity.valid) brushSize=+size.value;},
        change:()=>{size.value=brushSize;},
      }});
      detail = box(row(label('Brush size',size),color,btn('Clear paint',()=>patch({strokes:[]}),{class:'line'})),
        row(btn('Swap',()=>swapColors(),{class:'line',title:'Swap colors (X)'}),btn('Default pair',()=>swapColors(true),{class:'line'})));
    }
    const geometry = box(row(label('X',number('x',-100000,100000)),label('Y',number('y',-100000,100000))),
      slider('scale','Scale',5,500,100,'%'),slider('angle','Rotate',-180,180,1,'°'));
    props.replaceChildren(...[common,detail,geometry].filter(Boolean));
  }
  function rebuild() {
    list.replaceChildren(...state.layers.map((l,i)=>{
      const eye = action((l.visible?'Hide ':'Show ')+l.name,l.visible?'eye':'hidden',()=>{
        state.select(i); patch({visible:!l.visible}); rebuild();
      });
      const content = l.kind === 'image' ? el('img',{alt:'',src:l.src}) : icon(l.kind === 'text'?'type':'add');
      const select = btn([content,el('span',{class:'art-name'},l.name || nice(l.kind))],()=>{
        state.select(i); choose('move');
      },{'aria-pressed':String(state.index===i),title:l.name});
      return row(eye,select);
    }).reverse());
    fields();refresh();
  }
  function changed() {
    message(); rebuild();
    list.querySelector('[aria-pressed=true]')?.scrollIntoView({block:'nearest'});
    focus();
  }
  function insert(items) {
    if ([...state.layers,...items].reduce((n,l)=>n+(l.src?.length||0),0) > 63*1024*1024) {
      message('Placed images would exceed the document size. Use a smaller image.',true);return false;
    }
    if (state.layers.length + items.length > limit) {message('A document can have up to 24 artwork layers.',true);return false;}
    const layers = state.layers.slice(), at = state.index+1;
    layers.splice(at,0,...items);
    state.change(layers,at+items.length-1);
    return true;
  }
  function add(kind,extra={}) {
    const initial = kind === 'text' ? {text:'Your text',size:clamp(Math.round(w/12),1,4096),color:brushColor,
      font:'sans',bold:true,align:'center'} : kind === 'paint' ? {strokes:[]} : {};
    const count = state.layers.filter(l=>l.kind===kind).length + 1;
    const layer = {kind,name:nice(kind)+' '+count,visible:true,opacity:100,blend:'normal',
      x:Math.round(w/2),y:Math.round(h/2),angle:0,scale:1,...initial,...extra};
    if (!insert([layer])) return;
    tool = kind === 'paint' ? 'brush' : 'move';
    changed();
    if (kind === 'text') { const t=props.querySelector('textarea'); t.focus(); t.select(); }
  }
  function choose(name) {
    if (name === 'brush' || name === 'erase') {
      if (get()?.kind !== 'paint') {
        if (name === 'brush') add('paint');
        else message('Select a paint layer to erase.',true);
        return;
      }
    }
    tool = name;
    if (name === 'hand' && !zoom) magnify(1);
    rebuild(); focus();
  }
  function beginTransform() {
    if (!get()?.visible) {message('Select a visible layer first.',true);return;}
    if (get().kind==='paint' && !get().strokes.length) {message('Paint a stroke first.',true);return;}
    draft={...get()};tool='transform';rail.inert=side.inert=true;
    message('Drag corners to scale or the circle to rotate. Shift snaps to 15°.');refresh();focus();
  }
  function finishTransform(commit) {
    if (!draft) return;
    const before=get(), after=draft;
    draft=null;tool='move';rail.inert=side.inert=false;
    if (commit && ['angle','scale','x','y'].some(k=>after[k]!==before[k])) state.patch(after);
    changed();
  }
  function setColors(first,second) {
    brushColor=first; alternate=second;
    colors.children[0].value=first; colors.children[1].value=second;
    const input=props.querySelector('[aria-label="Brush color"]');
    if (input) input.value=first;
  }
  function swapColors(reset=false) {
    if (reset) setColors('#000000','#ffffff');
    else setColors(alternate,brushColor);
    message(brushColor.toUpperCase()+' · Next stroke or title');
    focus();
  }
  function sample(x,y) {
    setColors(painter.sample(state.layers,x,y),alternate);
    const text=get()?.kind==='text';
    if (text && get().color!==brushColor) patch({color:brushColor});
    fields(); refresh();
    message(brushColor.toUpperCase()+(text?' · Text color':' · Ready for the next stroke or title'));
  }
  function clone() {
    if (!get()) return;
    const name = get().name.slice(0,94)+' copy';
    if (insert([{...get(),name}])) changed();
  }
  function eraseLayer() {
    if (!get()) return;
    const layers=state.layers.filter((_,i)=>i!==state.index);
    state.change(layers,Math.min(state.index,layers.length-1));
    tool='move';changed();
  }
  function order(delta) {
    const index=state.index+delta;
    if (!get() || index<0 || index>=state.layers.length) return;
    const layers=state.layers.slice();
    layers.splice(index,0,...layers.splice(state.index,1));
    state.change(layers,index);changed();
  }
  function travel(forward) {
    if (forward ? !state.canRedo : !state.canUndo) return;
    forward ? state.redo() : state.undo();
    if (get()?.kind !== 'paint') tool='move';
    changed();
  }

  function point(e) {
    const r=canvas.getBoundingClientRect();
    return [(e.clientX-r.left)*w/r.width,(e.clientY-r.top)*h/r.height];
  }
  function drag(e) {
    const g=gesture;
    if (!g || e.pointerId!==g.id) return;
    if (g.pan) {
      stage.scrollLeft=g.left+g.startX-e.clientX;
      stage.scrollTop=g.top+g.startY-e.clientY;
      return;
    }
    const [x,y]=point(e);
    if (draft) {
      draft=g.handle==='move' ? {...g.layer,...position(g.layer,x-g.x,y-g.y)}
        : adjusted(g.layer,g.handle,[g.x,g.y],[x,y],e.shiftKey);
      refresh();return;
    }
    if (g.stroke) {
      const p=transform(g.layer,x,y,true).map(n=>Math.round(n*10)/10);
      const points=g.stroke.points, prev=points.at(-1);
      if (prev && (Math.hypot(p[0]-prev[0],p[1]-prev[1]) < .5 || points.length>=10000)) return;
      points.push(p);
      patch({strokes:[...g.layer.strokes,g.stroke]},g.id);
    } else {
      const next = position(g.layer,x-g.x,y-g.y);
      if (get().x!==next.x || get().y!==next.y) patch(next,g.id);
    }
  }
  const position = (l,dx,dy) => ({
    x:clamp(Math.round(l.x+dx),0,w), y:clamp(Math.round(l.y+dy),0,h),
  });
  canvas.addEventListener('pointerdown',e=>{
    if (busy || gesture || e.button!==0 || !painter) return;
    const pan=hand || tool==='hand', layer=draft || get();
    focus();
    const [x,y]=point(e);
    if (!pan && !draft && (tool==='sample' || (e.altKey && tool==='brush'))) {sample(x,y);return;}
    if (!pan && !draft && (e.metaKey || e.ctrlKey)) {
      const index=painter.pick(state.layers,x,y);
      if (index<0) message('Only the locked photo is visible here.');
      else {state.select(index);choose('move');message(get().name+' selected.');}
      return;
    }
    if (!pan && (!layer || !layer.visible)) {message('Select a visible layer first.');return;}
    gesture={x,y,id:e.pointerId,layer,pan,startX:e.clientX,startY:e.clientY,left:stage.scrollLeft,top:stage.scrollTop};
    if (draft) gesture.handle=painter.handle(layer,x,y);
    canvas.setPointerCapture(e.pointerId);
    if (!pan && (tool==='brush' || tool==='erase')) {
      gesture.stroke={size:brushSize,color:brushColor,erase:tool==='erase',points:[]};
      drag(e);
    }
  });
  canvas.addEventListener('pointermove',drag);
  function endGesture() {
    if (!gesture) return;
    gesture=null;state.end();fields();refresh();
  }
  canvas.addEventListener('pointerup',e=>{drag(e);endGesture();});
  canvas.addEventListener('lostpointercapture',endGesture);
  function release() {hand=false;endGesture();refresh();}
  window.addEventListener('blur',release);
  function lock(value) {
    busy=value;
    for (const part of [rail,context,stage,side]) part.inert=busy;
    exit.disabled=format.disabled=busy;
    modal.setAttribute('aria-busy',String(busy));
    refresh();
  }
  async function write(copy) {
    if (busy || gesture || (copy ? send.disabled : save.disabled)) return false;
    const layers=state.layers;
    const kind=format.value;
    state.end(); lock(true);
    message(copy?'Rendering '+kind.toUpperCase()+'…':'Saving editable layers…');
    try {
      if (copy) {
        await new Promise(resolve=>setTimeout(resolve,25));
        const result=await api('/artwork/export',{path,digest,format:kind,layers:painter.export(layers)});
        message('Exported Artwork/'+result.path.split(/[/\\]/).pop(),false,result.path);
      } else {
        const result=await api('/artwork/save',{path,digest,revision,layers});
        revision=result.revision;state.saved(layers);
        message('Saved locally. Open Artwork on this export to resume.');
      }
      return true;
    } catch (error) { message(error.message,true); return false; }
    finally { lock(false);focus(); }
  }
  async function remember(src) {
    if (!images.has(src)) images.set(src,await decode(src));
    return images.get(src);
  }
  async function place(file) {
    if (busy || gesture || draft || !painter) return;
    lock(true);message('Opening '+file.name+'…');
    try {
      if (/\.psd$/i.test(file.name)) {
        const {readPSD}=await import('./art_psd.js');
        const additions=await readPSD(file,w,h,limit-state.layers.length);
        for (const l of additions) await remember(l.src);
        if (insert(additions)) {tool='move';changed();message('Placed '+additions.length+' raster layers from PSD.');}
        return;
      }
      if (file.type!=='image/png' && file.type!=='image/jpeg') throw Error('Place a PNG, JPEG or RGB PSD.');
      if (file.size>22*1024*1024) throw Error('Choose a placed image under 22 MB.');
      const src=await new Promise((resolve,reject)=>{
        const r=new FileReader();r.onload=()=>resolve(r.result);r.onerror=()=>reject(r.error);r.readAsDataURL(file);
      });
      const image=await remember(src);
      const width=Math.max(1,Math.round(Math.min(w*.55,h*.65*image.naturalWidth/image.naturalHeight,image.naturalWidth)));
      add('image',{src,width,name:file.name.slice(0,100)});
    } catch (error) {message(error.message,true);}
    finally {lock(false);focus();}
  }
  modal.addEventListener('dragover',e=>e.preventDefault());
  modal.addEventListener('drop',e=>{
    e.preventDefault();
    if (e.dataTransfer?.files[0]) place(e.dataTransfer.files[0]);
  });
  modal.addEventListener('cancel',e=>{if(e.target===modal){e.preventDefault();leave();}});
  modal.addEventListener('keyup',e=>{
    e.stopPropagation();
    if (e.key===' ' && hand) {hand=false;refresh();}
    if (e.key.startsWith('Arrow')) state.end();
  });
  modal.addEventListener('keydown',e=>{
    e.stopPropagation();
    if (keys.open || question.open || busy || e.isComposing || e.altKey || gesture) return;
    const k=e.key.toLowerCase(), mod=e.metaKey||e.ctrlKey;
    if (draft) {
      if (k==='enter' && e.target===cancel) return;
      if (k==='escape' || k==='enter') {e.preventDefault();finishTransform(k==='enter');}
      else if (mod && ['s','t','z'].includes(k)) e.preventDefault();
      return;
    }
    if (mod && k==='s') {e.preventDefault(); if(!e.repeat) write(e.shiftKey);return;}
    if (e.target.matches('input,select,textarea,[contenteditable]')) {
      if (k==='escape') {e.preventDefault();focus();}
      return;
    }
    if (k==='escape') return;
    if (k===' ' && e.target===canvas) {
      e.preventDefault(); hand=true;refresh();return;
    }
    const step=e.shiftKey?10:1;
    const nudge=(dx,dy)=>{
      if (!get()) return;
      patch(position(get(),dx*step,dy*step),'nudge');
      fields();
    };
    const resize=delta=>{
      if (get()?.kind!=='paint') return;
      brushSize=clamp(brushSize+delta*Math.max(1,Math.round(brushSize*.1)),1,4096);fields();
    };
    const commands=mod ? {
      t:beginTransform, z:()=>travel(e.shiftKey), y:()=>travel(true), j:clone, '[':()=>order(-1), ']':()=>order(1),
      '+':()=>zoomBy(1), '=':()=>zoomBy(1), '-':()=>zoomBy(-1),
      '0':()=>magnify(0), '1':()=>magnify(1), h:()=>edges.click(),
      ...(e.shiftKey?{n:()=>add('paint')}:{})
    } : {
      i:()=>choose('sample'), x:()=>swapColors(), d:()=>swapColors(true),
      v:()=>choose('move'), t:()=>add('text'), b:()=>choose('brush'), e:()=>choose('erase'), p:()=>pick.click(),
      h:()=>choose('hand'), '?':toggleHelp, '[':()=>resize(-1), ']':()=>resize(1),
      delete:eraseLayer,backspace:eraseLayer,arrowup:()=>nudge(0,-1),arrowdown:()=>nudge(0,1),
      arrowleft:()=>nudge(-1,0),arrowright:()=>nudge(1,0),
    };
    if (!Object.hasOwn(commands,k)) return;
    e.preventDefault();
    if (!e.repeat || k.startsWith('arrow') || k==='[' || k===']') commands[k]();
  });
  window.addEventListener('beforeunload',warn);
  async function prepare() {
    lock(true);
    try {
      await Promise.all(['Instrument Sans','Geist Mono'].map(f=>document.fonts.load('16px "'+f+'"')));
      for (const layer of state.layers) if (layer.kind==='image') await remember(layer.src);
      const photo=await decode(doc.preview);
      painter=renderer(canvas,photo,w,h,images);
      setColors(brushColor,alternate);rebuild();magnify(0);
      message(revision?'Reopened saved artwork.':'Local artwork · The exported photo stays unchanged.');
    } catch (error) {message('Cannot open artwork. '+error.message,true);}
    finally {
      lock(false);
      if (painter) focus();
      else {for (const part of [rail,context,stage,side]) part.inert=true;send.disabled=true;}
    }
  }
  prepare();
  return {leave,dispose};
}

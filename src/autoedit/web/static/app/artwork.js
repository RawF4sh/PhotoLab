// F81. A modal over Photo keeps the AI / Fine-tune session mounted. Only a finished export
// enters here. No project, segmentation, preview or cloud request belongs to this workspace.
import {glyph} from './studio.js';
import {historyFor, transform, adjusted, transformedGroup, renderer, previewQueue,
  clamp, decode, limit, modes, shown} from './art_canvas.js';
import {span, nextId, groupRange, ungrouped, freshGroups, canMove, reordered, moved,
  visibleRows, stackCommand, relocated, rowDrags} from './art_groups.js';

export function openArtwork({el, api, path, doc, reveal, onClose}) {
  const {width:w, height:h, digest} = doc;
  const state = historyFor(doc.layers), images = new Map();
  const folded = new Set();
  const selection = () => span(state.layers,state.index,!!state.group);
  let revision = doc.revision, painter, tool = 'move', gesture, zoom = 0, busy = false;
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
  const up = action('Move layer up','up',e=>order(1,e.shiftKey)), down = action('Move layer down','down',e=>order(-1,e.shiftKey));
  const duplicate = action('Duplicate layer','duplicate',()=>clone());
  const remove = action('Delete layer','trash',()=>eraseLayer());
  const blank = btn('+ Paint',()=>add('paint'),{class:'line','aria-label':'New paint layer'});
  const groupButton = action('Group layers','folder',()=>groupDialog(),{title:'Group layers (⌘/Ctrl G)'});
  const unpackButton = action('Ungroup layers','ungroup',ungroup,{title:'Ungroup layers (⌘/Ctrl Shift G)'});
  const layers = box(row(el('h2',null,'Layers'),blank,groupButton,unpackButton,up,down,duplicate,remove),list,
    el('div',{class:'art-base'},icon('lock'),'Photo',el('span',{class:'fine'},'Locked export')));
  const note = el('p',{class:'fine art-note'});
  const notice = () => {
    note.textContent = format.value === 'psd' ? 'PSD keeps groups and hidden layers. Type becomes pixels. Save to keep text editable.'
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
  const grouping = el('dialog',{'aria-label':'Group layers'});
  const keys = el('dialog',{'aria-label':'Artwork shortcuts'},box(row(el('h2',null,'Artwork shortcuts'),btn('Done',()=>keys.close(),{class:'line'})),
    ...[['Move · Type · Place','V · T · P'],['Brush · Erase · Hand','B · E · H'],['Temporarily pan','Space + drag'],
      ['Transform · Apply · Cancel','⌘/Ctrl T · Enter · Esc'],
      ['Sample color','I · Alt click with brush'],['Swap · Reset colors','X · D'],
      ['Pick top layer','⌘/Ctrl click'],['Change brush size','[  ]'],['Nudge 1 or 10 px','Arrows · Shift'],['Remove layer','Delete'],
      ['Duplicate · New paint','⌘/Ctrl J · ⇧ N'],['Move down · up','⌘/Ctrl [  ]'],['Undo · Redo','⌘/Ctrl Z · ⇧ Z'],
      ['Group · Ungroup','⌘/Ctrl G · ⇧ G'],['Group adjacent layers','Shift + click layer'],
      ['Select below · above','Alt/Option [  ]'],['Select bottom · top','Alt/Option ,  .'],
      ['Send to back · front','⌘/Ctrl ⇧ [  ]'],
      ['Fit · 100% preview','⌘/Ctrl 0 · 1'],['Zoom in · out','⌘/Ctrl + · −'],['Selection edges','⌘/Ctrl H'],
      ['Save · Export copy','⌘/Ctrl S · ⇧ S']].map(([a,b])=>row(a,el('kbd',null,b)))));
  const toggleHelp = () => keys.open ? keys.close() : keys.showModal();
  modal.append(header,rail,context,stage,side,footer,question,keys,grouping);
  document.body.append(modal);
  modal.showModal();

  function dispose() {
    if (!modal.isConnected) return;
    preview.cancel();
    observer.disconnect();
    window.removeEventListener('beforeunload',warn);
    window.removeEventListener('blur',release);
    if (question.open) question.close();
    if (grouping.open) grouping.close();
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
  const preview = previewQueue(()=>{
    let layers=state.layers;
    if (draft) layers=state.group ? transformedGroup(layers,draft) : layers.map((l,i)=>i===state.index?draft:l);
    painter.draw(layers,state.index,showEdges && tool === 'move',draft,state.group?.id);
  });
  function refresh() {
    undo.disabled = busy || !state.canUndo; redo.disabled = busy || !state.canRedo;
    save.disabled = busy || !!draft || !state.dirty; send.disabled = busy || !!draft || !state.layers.length;
    for (const n of [undo,redo,less,more,fit,actual,edges,hints,help]) n.hidden=!!draft;
    apply.hidden=cancel.hidden=readout.hidden=!draft;
    if (draft) readout.textContent=Math.round(draft.scale*100)+'% · '+draft.angle+'°';
    badge.textContent = state.dirty ? 'Unsaved' : revision ? 'Saved' : 'New';
    const {first,last}=selection(), noun=state.group?'group':'layer';
    up.disabled = !canMove(state.layers,state.index,!!state.group,1);
    down.disabled = !canMove(state.layers,state.index,!!state.group,-1);
    duplicate.disabled = first<0 || state.layers.length+last-first+1>limit;
    remove.disabled = first<0; blank.disabled = state.layers.length >= limit;
    groupButton.disabled = state.index<0;
    groupButton.hidden = !!(state.group || get()?.group);
    unpackButton.hidden = !groupButton.hidden;
    for (const [button,name] of [[up,'Move '+noun+' up'],[down,'Move '+noun+' down'],
      [duplicate,'Duplicate '+noun],[remove,'Delete '+noun]]) {
      button.title=name+(button===up?' (Shift for front)':button===down?' (Shift for back)':'');
      button.setAttribute('aria-label',name);
    }
    fit.setAttribute('aria-pressed',String(!zoom)); actual.setAttribute('aria-pressed',String(zoom === 1));
    edges.setAttribute('aria-pressed',String(showEdges));
    toolbar.forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.name === tool)));
    hints.textContent = {move:'Drag the selected '+noun+' · Arrows to nudge',brush:'Paint on the selected layer · [ ] size',
      erase:'Erase paint · [ ] size',hand:'Drag to pan', sample:'Sample a preview color for type or paint'}[tool];
    canvas.dataset.tool = hand ? 'hand' : tool;
    if (painter) preview.request();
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
  function groupDialog(other=state.index) {
    const layers=state.layers, anchor=state.index;
    if (!get() || get().group) {message('Select a layer outside a group.');return;}
    let first=anchor, last=anchor;
    while (first>0 && !layers[first-1].group) first--;
    while (last<layers.length-1 && !layers[last+1].group) last++;
    if (other<first || other>last) {message('Choose adjacent layers outside existing groups.');return;}
    const title=el('input',{type:'text',maxLength:100,value:'Group '+nextId(layers)});
    const range=(low,high,value)=>{
      const input=el('select');
      for (let i=high;i>=low;i--) input.append(option(i,layers[i].name||nice(layers[i].kind)));
      input.value=value;
      input.disabled=high===low;
      return input;
    };
    const top=range(anchor,last,Math.max(anchor,other)), bottom=range(first,anchor,Math.min(anchor,other));
    const hint=el('p',{class:'fine'});
    const create=btn('Create group',()=>{
      const a=+bottom.value, b=+top.value;
      const result=groupRange(layers,a,b,title.value.trim());
      folded.delete(result[b].group.id);
      state.change(result,b,null,true);
      grouping.close();tool='move';changed();
    },{class:'primary'});
    function update() {
      create.disabled=!title.value.trim();
      const count=Number(top.value)-Number(bottom.value)+1;
      hint.textContent=count===1 ? 'One layer selected. Add layers by choosing a wider range.'
        : count+' adjacent layers will keep their current order.';
      if (first===last) hint.textContent='One layer selected. Select it inside the group to add more layers above it.';
    }
    const form=box(el('h2',null,'Group layers'),label('Name',title),
      first!==last && label('Top layer',top),first!==last && label('Bottom layer',bottom),hint,
      row(btn('Cancel',()=>grouping.close(),{class:'line'}),create));
    form.addEventListener('input',update);
    title.addEventListener('keydown',e=>{if (e.key==='Enter' && !e.isComposing) {e.preventDefault();create.click();}});
    update();grouping.replaceChildren(form);grouping.showModal();title.select();
  }
  function ungroup() {
    const g=state.group || get()?.group;
    if (!g) {message('Select a group or one of its layers.');return;}
    state.change(ungrouped(state.layers,g.id),state.index);
    tool='move';changed();
  }
  function editGroup(props,batch) {
    const group={...state.group,...props};
    const layers=state.layers.map(l=>l.group?.id===group.id ? {...l,group} : l);
    state.change(layers,state.index,batch,true);
    message();refresh();
  }
  function groupFields() {
    const {first,last}=selection(), count=last-first+1;
    const name=el('input',{type:'text',maxLength:100,value:state.group.name,'aria-label':'Group name'});
    name.addEventListener('input',()=>{
      if (name.value.trim() && name.value.trim()!==state.group.name) {
        editGroup({name:name.value.trim()},name);layerList();
      }
    });
    name.addEventListener('change',()=>{name.value=state.group.name;state.end();});
    const summary=count+(count===1?' layer':' layers')+' · Pass Through';
    props.replaceChildren(box(row(el('h2',null,'Group'),name),
      row(el('span',{class:'fine'},summary),btn('Ungroup',ungroup,{class:'line',title:'Ungroup (⌘/Ctrl Shift G)'})),
      el('p',{class:'fine'},state.group.visible?'Drag to move. Transform scales or rotates all layers.':
        'Show this group to restore visible layers.')));
  }
  function patch(value,group) {
    state.patch(value,group);
    message();
    refresh();
  }
  function arrange({layers,index,whole}) {
    state.change(layers,index,null,whole);
    tool='move';changed();
  }
  const bindDrag=rowDrags(state,arrange);
  function membership(layer) {
    const folders=visibleRows(state.layers,folded).filter(r=>r.whole);
    if (!folders.length) return null;
    const choices=folders.map(({index})=>{
      const g=state.layers[index].group;
      const repeated=folders.some(r=>r.index!==index && state.layers[r.index].group.name===g.name);
      return option(g.id,g.name+(repeated?' · '+g.id:''));
    });
    const picker=el('select',null,option(0,'No group'),...choices);
    picker.value=layer.group?.id || 0;
    picker.addEventListener('change',()=>{
      const destination=Number(picker.value);
      const folder=folders.find(r=>state.layers[r.index].group.id===(destination || layer.group?.id));
      const result=relocated(state.layers,{index:state.index,whole:false},folder,destination?'inside':'above');
      if (result) arrange(result);
    });
    return row(label('Group',picker));
  }
  function fields() {
    if (state.group) {groupFields();return;}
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
        if (key === 'name') layerList();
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
      membership(l),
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
  function layerList() {
    const rows=[];
    if (get()?.group) folded.delete(get().group.id);
    for (const {index:i,whole} of visibleRows(state.layers,folded)) {
      const l=state.layers[i], g=l.group;
      if (whole) {
        const closed=folded.has(g.id);
        const eye=action((g.visible?'Hide group ':'Show group ')+g.name,g.visible?'eye':'hidden',()=>{
          state.select(i,true); editGroup({visible:!g.visible}); choose('move');
        });
        const fold=action((closed?'Expand ':'Collapse ')+g.name,'down',()=>{
          if (closed) folded.delete(g.id); else folded.add(g.id);
          state.select(i,true); choose('move');
          list.querySelector('[aria-pressed=true]')?.previousElementSibling.focus();
        },{'aria-expanded':String(!closed)});
        const title=btn([icon('folder'),el('span',{class:'art-name'},g.name)],()=>{
          state.select(i,true); choose('move');
        },{'aria-pressed':String(state.group?.id===g.id),title:g.name});
        const header=row(eye,fold,title);
        header.classList.add('art-folder');
        bindDrag(header,title,i,true);
        rows.push(header);
        continue;
      }
      const eye = action((l.visible?'Hide ':'Show ')+l.name,l.visible?'eye':'hidden',()=>{
        state.select(i); patch({visible:!l.visible}); choose('move');
      });
      const content = l.kind === 'image' ? el('img',{alt:'',src:l.src}) : icon(l.kind === 'text'?'type':'add');
      if (l.kind==='image') content.draggable=false;
      const select = btn([content,el('span',{class:'art-name'},l.name || nice(l.kind))],e=>{
        if (e.shiftKey && get() && state.index!==i) {groupDialog(i);return;}
        state.select(i); choose('move');
      },{'aria-pressed':String(!state.group && state.index===i),title:l.name});
      const item=row(eye,select);
      bindDrag(item,select,i,false);
      if (g) {
        item.classList.add('art-member');
        if (!g.visible) item.classList.add('art-muted');
      }
      rows.push(item);
    }
    list.replaceChildren(...rows);
  }
  function rebuild() {
    layerList();fields();refresh();
  }
  function changed() {
    message(); rebuild();
    list.querySelector('[aria-pressed=true]')?.scrollIntoView({block:'nearest'});
    focus();
  }
  function insert(items, {external=false, whole=false}={}) {
    if ([...state.layers,...items].reduce((n,l)=>n+(l.src?.length||0),0) > 63*1024*1024) {
      message('Placed images would exceed the document size. Use a smaller image.',true);return false;
    }
    if (state.layers.length + items.length > limit) {message('A document can have up to 24 artwork layers.',true);return false;}
    const layers = state.layers.slice();
    const at = span(layers,state.index,external || !!state.group).last+1;
    if (external) {
      items=freshGroups(layers,items);
      for (const l of items) if (l.group) folded.delete(l.group.id);
    } else if (get()?.group) items=items.map(l=>({...l,group:get().group}));
    layers.splice(at,0,...items);
    state.change(layers,at+items.length-1,null,whole);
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
    if (state.group) {
      draft=painter.frame(state.layers,state.group.id);
      if (!draft) {message('Show a layer in this group first.',true);return;}
    } else {
      if (!shown(get())) {message('Select a visible layer first.',true);return;}
      if (get().kind==='paint' && !get().strokes.length) {message('Paint a stroke first.',true);return;}
      draft={...get()};
    }
    tool='transform';rail.inert=side.inert=true;
    message('Drag corners to scale or the circle to rotate. Shift snaps to 15°.');refresh();focus();
  }
  function finishTransform(commit) {
    if (!draft) return;
    const before=state.group ? {x:draft.origin[0],y:draft.origin[1],scale:1,angle:0} : get();
    if (commit && ['angle','scale','x','y'].some(k=>draft[k]!==before[k])) {
      if (state.group) {
        const layers=transformedGroup(state.layers,draft);
        if (layers.some(l=>Math.max(Math.abs(l.x),Math.abs(l.y))>100000)) {
          message('Move the group closer to the canvas before applying.',true);return;
        }
        state.change(layers,state.index,null,true);
      } else state.patch(draft);
    }
    draft=null;tool='move';rail.inert=side.inert=false;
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
    if (state.group) {
      const {first,last}=selection();
      const group={...state.group,name:state.group.name.slice(0,94)+' copy'};
      const copies=state.layers.slice(first,last+1).map(l=>({...l,group}));
      if (insert(copies,{external:true,whole:true})) changed();
      return;
    }
    if (!get()) return;
    const name = get().name.slice(0,94)+' copy';
    if (insert([{...get(),name}])) changed();
  }
  function eraseLayer() {
    if (state.index<0) return;
    const {first,last}=selection();
    const layers=state.layers.filter((_,i)=>i<first || i>last);
    state.change(layers,Math.min(first,layers.length-1));
    tool='move';changed();
  }
  function order(delta,edge=false) {
    const result=reordered(state.layers,state.index,!!state.group,delta,edge);
    if (!result) return;
    state.change(result.layers,result.index,null,!!state.group);changed();
  }
  function selectRow(direction,edge) {
    const rows=visibleRows(state.layers,folded);
    const current=rows.findIndex(r=>r.index===state.index && r.whole===!!state.group);
    const target=edge ? rows.at(direction>0?0:-1) : rows[current-direction];
    if (!target) return;
    state.select(target.index,target.whole);
    tool='move';changed();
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
  function moveGroup(start,dx,dy,batch) {
    if (!state.group.visible) {message('Show the group to move it.');return;}
    const next=moved(start,state.group.id,dx,dy,w,h);
    const a=state.layers[state.index], b=next[state.index];
    if (a.x===b.x && a.y===b.y) return;
    state.change(next,state.index,batch,true);
    message();refresh();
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
    if (g.members) {
      moveGroup(g.members,x-g.x,y-g.y,g.id);
    } else if (g.stroke) {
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
    if (!pan && !(state.group?.visible || shown(layer))) {message('Select a visible layer or group first.');return;}
    gesture={x,y,id:e.pointerId,layer,pan,startX:e.clientX,startY:e.clientY,left:stage.scrollLeft,top:stage.scrollTop};
    if (state.group) gesture.members=state.layers;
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
    if (busy || gesture || draft || !painter || grouping.open || question.open || keys.open) return;
    lock(true);message('Opening '+file.name+'…');
    try {
      if (/\.psd$/i.test(file.name)) {
        const {readPSD}=await import('./art_psd.js');
        const additions=await readPSD(file,w,h,limit-state.layers.length);
        for (const l of additions) await remember(l.src);
        if (insert(additions,{external:true})) {tool='move';changed();message('Placed '+additions.length+' raster layers from PSD.');}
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
    if (keys.open || question.open || grouping.open || busy || e.isComposing || gesture) return;
    const k=e.key.toLowerCase(), mod=e.metaKey||e.ctrlKey;
    const typing=e.target.matches('input,select,textarea,[contenteditable]');
    const command=!draft && !typing && stackCommand(e);
    if (command) {
      e.preventDefault();
      if (!e.repeat || !command.edge) (command.select ? selectRow : order)(command.direction,command.edge);
      return;
    }
    if (e.altKey) return;
    if (draft) {
      if (k==='enter' && e.target===cancel) return;
      if (k==='escape' || k==='enter') {e.preventDefault();finishTransform(k==='enter');}
      else if (mod && ['s','t','z'].includes(k)) e.preventDefault();
      return;
    }
    if (mod && k==='s') {e.preventDefault(); if(!e.repeat) write(e.shiftKey);return;}
    if (typing) {
      if (k==='escape') {e.preventDefault();focus();}
      return;
    }
    if (k==='escape') return;
    if (k===' ' && e.target===canvas) {
      e.preventDefault(); hand=true;refresh();return;
    }
    const step=e.shiftKey?10:1;
    const nudge=(dx,dy)=>{
      if (state.group) {moveGroup(state.layers,dx*step,dy*step,'nudge');return;}
      if (!shown(get())) return;
      patch(position(get(),dx*step,dy*step),'nudge');
      fields();
    };
    const resize=delta=>{
      if (get()?.kind!=='paint') return;
      brushSize=clamp(brushSize+delta*Math.max(1,Math.round(brushSize*.1)),1,4096);fields();
    };
    const commands=mod ? {
      t:beginTransform, z:()=>travel(e.shiftKey), y:()=>travel(true), j:clone,
      g:()=>e.shiftKey ? ungroup() : groupDialog(),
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

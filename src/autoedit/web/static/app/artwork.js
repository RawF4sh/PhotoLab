// Artwork edits an immutable local background or finished export. Photo stays mounted.
import {glyph} from './studio.js';
import {historyFor, transform, adjusted, transformedGroup, renderer, previewQueue,
  clamp, decode, limit, modes, shown, strokePressure, remainingImagePixels} from './art_canvas.js';
import {span, outerSpan, nextId, groupRange, ungrouped, freshGroups, canMove, reordered, moved,
  visibleRows, findLayers, stackCommand, relocated, rowDrags, coordinateLimit, validPositions, moveLinked} from './art_groups.js';

export function openArtwork({el, api, path, doc, reveal, onClose, linked=false}) {
  const {width:w, height:h, digest} = doc;
  const state = historyFor(doc.layers), images = new Map();
  const folded = new Set(), marked = new Set();
  function batchEdit(patch) {
    const layers=state.layers.map((l,i)=>marked.has(i)?{...l,...patch}:l);
    state.change(layers,state.index,null,!!state.group);marked.clear();changed();
  }
  const selection = () => span(state.layers,state.index,!!state.group);
  let revision = doc.revision, painter, tool = 'move', gesture, zoom = 0, busy = false;
  let draft = null, guides=false, brushes=[];
  let brush={flow:100,opacity:100,hardness:100,spacing:10};
  try {
    const stored=JSON.parse(localStorage.getItem('autoedit.brushes')||'[]');
    if(Array.isArray(stored)) brushes=stored.filter(b=>typeof b?.name==='string' && b.size>=1 && b.size<=4096 &&
      Object.keys(brush).every(k=>Number.isFinite(b.brush?.[k]) && b.brush[k]>=0 && b.brush[k]<=100)).slice(0,20);
  } catch {}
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
  const canvas = el('canvas',{tabIndex:0,'aria-label':'Artwork canvas'});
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
    ['crop','Shape','U',()=>add('shape')], ['place','Place','P',()=>pick.click()], ['pan','Hand','H',()=>choose('hand')],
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
  const find = el('input',{type:'search',placeholder:'Find layer or group',autocomplete:'off',
    'aria-label':'Find layer or group','aria-keyshortcuts':'Meta+f Control+f',title:'Find layer or group (⌘/Ctrl F)'});
  const count = el('output',{class:'fine','aria-live':'polite'});
  const search = row(find,count);
  const results = el('div',{class:'art-list art-results',role:'group','aria-label':'Matching layers'});
  const up = action('Move layer up','up',e=>order(1,e.shiftKey)), down = action('Move layer down','down',e=>order(-1,e.shiftKey));
  const duplicate = action('Duplicate layer','duplicate',()=>clone());
  const remove = action('Delete layer','trash',()=>eraseLayer());
  const blank = btn('+ Paint',()=>add('paint'),{class:'line','aria-label':'New paint layer'});
  const groupButton = action('Group layers','folder',()=>groupDialog(),{title:'Group layers (⌘/Ctrl G)'});
  const unpackButton = action('Ungroup layers','ungroup',ungroup,{title:'Ungroup layers (⌘/Ctrl Shift G)'});
  const layers = box(row(el('h2',null,'Layers'),blank,groupButton,unpackButton,up,down,duplicate,remove),search,results,list,
    el('div',{class:'art-base'},icon('lock'),'Photo',el('span',{class:'fine'},linked?'Local background':'Locked export')));
  const batchBar=row(btn('Link',()=>batchEdit({link:crypto.randomUUID()})),btn('Unlink',()=>batchEdit({link:''})),
    btn('Lock',()=>batchEdit({locked:true})),btn('Unlock',()=>batchEdit({locked:false})),
    btn('Clear',()=>{marked.clear();layerList();}));
  batchBar.hidden=true;batchBar.classList.add('art-batch');layers.prepend(batchBar);
  const note = el('p',{class:'fine art-note'});
  const notice = () => {
    note.textContent = format.value === 'psd' ? 'PSD keeps groups, clipping and visibility. Type, placed content, masks and effects become pixels. Save to keep controls editable.'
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
      ['Brush hardness','Shift [  ]'],['Clip or release layer','⌘/Ctrl Alt G'],
      ['Duplicate · New paint','⌘/Ctrl J · ⇧ N'],['Move down · up','⌘/Ctrl [  ]'],['Undo · Redo','⌘/Ctrl Z · ⇧ Z'],
      ['Find layer or group','⌘/Ctrl F'],['Choose result','↑ ↓ · Enter · Esc'],
      ['Group · Ungroup','⌘/Ctrl G · ⇧ G'],['Group adjacent layers','Shift + click layer'],
      ['Select below · above','Alt/Option [  ]'],['Select bottom · top','Alt/Option ,  .'],
      ['Send to back · front','⌘/Ctrl ⇧ [  ]'],
      ['Fit · 100% preview','⌘/Ctrl 0 · 1 or Z'],['Zoom in · out','⌘/Ctrl + · −'],['Selection edges','⌘/Ctrl H'],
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
  function selectionLabel() {
    const layer=get(), group=state.group;
    if (!layer && !group) return 'No layer selected.';
    const name=group ? 'Group '+group.name : 'Layer '+(layer.name || nice(layer.kind));
    const visible=group ? group.visible && group.parent?.visible!==false : shown(layer);
    return name+' selected.'+(visible?'':' Hidden.')+(layer?.locked?' Locked.':'');
  }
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
    hints.textContent = {hide:'Paint to hide parts of this layer',restore:'Paint to restore the layer',move:'Drag the selected '+noun+' · Arrows to nudge',brush:'Paint on the selected layer · [ ] size',
      erase:'Erase paint · [ ] size',hand:'Drag to pan', sample:'Sample a preview color for type or paint'}[tool];
    canvas.dataset.tool = hand ? 'hand' : tool;
    const description='Artwork canvas. '+selectionLabel()+' '+(draft?'Transform':nice(canvas.dataset.tool))+' tool.';
    if (canvas.getAttribute('aria-label')!==description) canvas.setAttribute('aria-label',description);
    stage.classList.toggle('art-guides',guides);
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
    const inner=span(state.layers,state.index), outer=outerSpan(state.layers,state.index);
    if (inner.first>outer.first && inner.last<outer.last) {
      message('Move this group to the edge of its parent or remove the parent folder first.',true);return;
    }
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
    const parent=state.group.parent;
    const nest=btn(parent?'Remove parent folder':'Nest in new folder',()=>{
      if(parent){
        const layers=state.layers.map(l=>{
          if(l.group?.parent?.id!==parent.id)return l;
          const {parent:outer,...group}=l.group;
          return {...l,group:{...group,visible:outer.visible && group.visible}};
        });
        state.change(layers,state.index,null,true);
      } else {
        const key=nextId(state.layers);
        editGroup({parent:{id:key,name:'Folder '+key,visible:true}});
      }
      changed();
    },{class:'line'});
    const summary=count+(count===1?' layer':' layers')+' · Pass Through';
    const outerName=el('input',{type:'text',maxLength:100,value:parent?.name||'','aria-label':'Parent folder name'});
    outerName.onchange=()=>{if(outerName.value.trim())editParent(parent.id,{name:outerName.value.trim()});};
    props.replaceChildren(box(row(el('h2',null,'Group'),name),parent?label('Parent',outerName):null,nest,
      row(el('span',{class:'fine'},summary),btn('Ungroup',ungroup,{class:'line',title:'Ungroup (⌘/Ctrl Shift G)'})),
      el('p',{class:'fine'},state.group.visible?'Drag to move. Transform scales or rotates all layers.':
        'Show this group to restore visible layers.')));
  }
  function patch(value,group) {
    const layer=get();
    if(layer?.locked && !('locked' in value || 'visible' in value)){message('Unlock this layer first.',true);return;}
    if(layer?.link && ('x' in value || 'y' in value)){
      const next=moveLinked(state.layers,state.index,value);
      if (!next) {message('A linked layer would move too far. Try a smaller move or unlink it.',true);return;}
      state.change(next,state.index,group);
    }else state.patch(value,group);
    message();
    refresh();
  }
  function arrange({layers,index,whole}) {
    if(layers.some((l,i)=>l.locked && state.layers[i]!==l)) {
      message('Unlock the layers before moving them.',true);return;
    }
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
  function brushSettings(){
    const controls=Object.entries(brush).map(([key,value])=>{
      const input=el('input',{type:'range',min:key==='hardness'?0:1,max:100,value,'aria-label':'Brush '+key});
      const output=el('output',{class:'mono'},value+'%');
      input.oninput=()=>{brush[key]=+input.value;output.textContent=input.value+'%';};
      return el('div',{class:'art-slider'},nice(key),input,output);
    });
    const preset=el('select',{'aria-label':'Brush preset'},option('','Saved brushes…'),...brushes.map((b,i)=>option(i,b.name)));
    preset.onchange=()=>{
      if(!preset.value)return;
      const b=brushes[+preset.value];brush={...b.brush};brushSize=b.size;fields();message('Using '+b.name);
    };
    const name=el('input',{type:'text',placeholder:'Brush name',maxLength:32,'aria-label':'Brush name'});
    return el('details',{class:'art-more'},el('summary',{},'Brush dynamics'),...controls,
      row(preset),row(name,btn('Save brush',()=>{
        if(!name.value.trim()){message('Enter a brush name.',true);return;}
        const entry={name:name.value.trim(),brush:{...brush},size:brushSize};
        brushes=[entry,...brushes.filter(b=>b.name!==entry.name)].slice(0,20);
        try{localStorage.setItem('autoedit.brushes',JSON.stringify(brushes));fields();message('Brush saved.');}
        catch{message('Storage unavailable. Brush kept for this session.',true);}
      },{class:'line'})),el('small',{},'Pen pressure sets diameter. Flow and opacity control each dab.'));
  }

  function toggleClip(){
    if(state.group || !get() || (!get().clip && state.index<1) || lockedSelection())return;
    patch({clip:!get().clip});rebuild();
  }
  function extras(l){
    const update=(props)=>{patch(props);rebuild();};
    const maskTools=['hide','restore'].map(key=>btn(key==='hide'?'Hide parts':'Restore parts',()=>{
      if(l.maskOff)patch({maskOff:false});
      choose(key);
    },{'aria-pressed':String(tool===key),class:'line'}));
    const masking=box(el('h2',{},'Layer mask'),row(...maskTools),
      row(btn(l.maskOff?'Enable mask':'Disable mask',()=>update({maskOff:!l.maskOff}),{disabled:!l.mask?.length}),
        btn('Clear mask',()=>update({mask:[],maskOff:false}),{disabled:!l.mask?.length})),
      btn(l.clip?'Release clipping':'Clip to layer below',toggleClip,{class:'line',disabled:state.index<1&&!l.clip}));
    if (['hide','restore'].includes(tool)) {
      const size=el('input',{type:'number',min:1,max:4096,value:brushSize});
      size.onchange=()=>{brushSize=clamp(Math.round(+size.value),1,4096);size.value=brushSize;};
      masking.append(label('Mask brush size',size),brushSettings());
    }
    const effects=el('details',{class:'art-section art-more'},el('summary',{},'Layer effects'));
    for(const [key,title] of Object.entries({shadow:'Drop shadow',outline:'Outline',inner:'Inner shadow',overlay:'Color overlay'})){
      const initial={color:key==='outline'?'#ffffff':'#101018',size:Math.min(256,Math.max(2,Math.round(w/300))),opacity:65,on:false};
      const data=l.effects?.[key]||initial;
      const effect=(param,value,batch)=>patch({effects:{...get().effects,[key]:{...(get().effects?.[key]||initial),[param]:value}}},batch);
      const on=el('input',{type:'checkbox',checked:data.on,'aria-label':title});
      on.onchange=()=>effect('on',on.checked);
      const color=el('input',{type:'color',value:data.color,'aria-label':title+' color'});
      color.oninput=()=>effect('color',color.value,color);
      const size=el('input',{type:'number',min:1,max:256,value:data.size,hidden:key==='overlay','aria-label':title+' pixels'});
      size.onchange=()=>{size.value=clamp(+size.value,1,256);effect('size',+size.value);};
      const opacity=el('input',{type:'range',min:0,max:100,value:data.opacity,'aria-label':title+' opacity'});
      opacity.oninput=()=>effect('opacity',+opacity.value,opacity);
      effects.append(row(el('label',{},on,title),color,size),opacity);
    }
    const axis=key=>{
      const n=el('input',{type:'number',min:5,max:500,step:1,value:Math.round(100*(l[key]??1))});
      n.onchange=()=>{n.value=clamp(Math.round(+n.value),5,500);patch({[key]:+n.value/100});};
      return label(key==='scaleX'?'Width %':'Height %',n);
    };
    const snap=el('input',{type:'checkbox',checked:guides,on:{change:e=>{guides=e.target.checked;refresh();}}});
    const rotation=el('input',{type:'number',min:-180,max:180,step:.1,value:l.angle});
    rotation.onchange=()=>{rotation.value=clamp(+rotation.value,-180,180);update({angle:+rotation.value});};
    const axes=box(el('h2',{},'Transform and align'),row(axis('scaleX'),axis('scaleY')),
      row(btn('Flip horizontal',()=>update({flipX:!l.flipX}),{'aria-pressed':String(!!l.flipX)}),
        btn('Flip vertical',()=>update({flipY:!l.flipY}),{'aria-pressed':String(!!l.flipY)})),
      label('Rotation °',rotation),el('label',{},snap,'Snap to centre guides'),
      row(btn('Centre X',()=>update({x:w/2}),{class:'line'}),btn('Centre Y',()=>update({y:h/2}),{class:'line'})));
    return [masking,effects,axes];
  }

  function fields() {
    if (state.group) {groupFields();return;}
    const l = get();
    if (!l) {
      props.replaceChildren(box(el('h2',null,'Add a layer'),el('p',{class:'fine'},'Start with Type, a brush stroke or a placed image. The photo stays locked.'),
        row(btn('Add type',()=>add('text'),{class:'line'}),btn('Place image…',()=>pick.click(),{class:'line'}))));
      return;
    }
    const lockButton=btn(l.locked?'Unlock layer':'Lock layer',()=>{patch({locked:!l.locked});rebuild();},{class:'line'});
    if(l.locked){props.replaceChildren(box(el('h2',{},l.name+' · Locked'),lockButton));return;}
    const tag=el('input',{type:'color',value:l.label||'#97989e','aria-label':'Layer label color'});
    tag.onchange=()=>{patch({label:tag.value});layerList();};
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
      membership(l),row(lockButton,tag),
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
      const spacing = (key,value,min,max,step) => {
        const n=el('input',{type:'number',min,max,step,value:l[key]??value});
        n.onchange=()=>{n.value=clamp(+n.value,min,max);patch({[key]:+n.value});};
        return n;
      };
      detail.append(row(label('Line height',spacing('leading',1.15,.5,5,.05)),label('Tracking',spacing('tracking',0,-100,500,1))));
      const selects = detail.querySelectorAll('select');
      selects[0].setAttribute('aria-label','Font'); selects[1].setAttribute('aria-label','Alignment');
    } else if (l.kind==='shape') {
      detail=box(row(label('Shape',select('shape',[['rectangle','Rectangle'],['ellipse','Ellipse'],['line','Line']])),
        field(el('input',{type:'color','aria-label':'Shape color'}),'color')),
        row(label('Width',number('width',1,16384)),label('Height',number('height',1,16384))),
        label('Line width',number('weight',1,4096)));
    } else if (l.kind === 'paint') {
      const color = el('input',{type:'color',value:brushColor,'aria-label':'Brush color',on:{input:e=>setColors(e.target.value,alternate)}});
      const size = el('input',{type:'number',min:1,max:4096,value:brushSize,on:{
        input:()=>{if(size.value && size.validity.valid) brushSize=+size.value;},
        change:()=>{size.value=brushSize;},
      }});
      detail = box(row(label('Brush size',size),color,btn('Clear paint',()=>patch({strokes:[]}),{class:'line'})),
        row(btn('Swap',()=>swapColors(),{class:'line',title:'Swap colors (X)'}),btn('Default pair',()=>swapColors(true),{class:'line'})));
    }
    if(l.kind==='paint') detail.append(brushSettings());
    const geometry = box(row(label('X',number('x',-coordinateLimit,coordinateLimit)),label('Y',number('y',-coordinateLimit,coordinateLimit))),
      slider('scale','Scale',5,500,100,'%'),slider('angle','Rotate',-180,180,1,'°'));
    props.replaceChildren(...[common,detail,geometry,...extras(l)].filter(Boolean));
  }
  function editParent(id,props){
    const layers=state.layers.map(l=>l.group?.parent?.id===id?
      {...l,group:{...l.group,parent:{...l.group.parent,...props}}}:l);
    state.change(layers,state.index,null,!!state.group);changed();
  }
  // A search is a temporary list of jump targets. Keep the actual stack,
  // checked layers and folder state intact until a result is chosen.
  function searchLayers() {
    const query=find.value.trim(), matches=findLayers(state.layers,query);
    search.hidden=!state.layers.length;
    list.hidden=!!query;
    count.textContent=query ? matches.length+(matches.length===1?' match':' matches')
      : state.layers.length+' / '+limit;
    results.replaceChildren(...matches.map(i=>{
      const l=state.layers[i], name=l.name || nice(l.kind);
      const context=[l.group?.parent?.name,l.group?.name,nice(l.kind),!shown(l)?'Hidden':''].filter(Boolean).join(' › ');
      return btn([el('span',{class:'art-name'},name),el('small',{class:'art-name'},context)],()=>{
        state.select(i);
        choose('move');
        list.querySelector('[aria-pressed=true]')?.scrollIntoView({block:'nearest'});
      },{title:name+' · '+context});
    }));
    if (query && !matches.length) results.append(el('p',{class:'fine'},'No matching layers'));
    results.scrollTop=0;
  }
  find.oninput=searchLayers;
  function clearSearch() {
    find.value='';
    searchLayers();
  }
  modal.addEventListener('focusin',e=>{
    if (find.value && e.target!==find && !results.contains(e.target)) clearSearch();
  });
  function layerList() {
    clearSearch();
    const rows=[];let previous;
    if (get()?.group) folded.delete(get().group.id);
    for (const {index:i,whole} of visibleRows(state.layers,folded)) {
      const l=state.layers[i], g=l.group;
      if (whole) {
        const parent=g.parent;
        if(parent && parent.id!==previous){
          const toggle=action((parent.visible?'Hide folder ':'Show folder ')+parent.name,parent.visible?'eye':'hidden',
            ()=>editParent(parent.id,{visible:!parent.visible}));
          const parentRow=row(toggle,icon('folder'),el('strong',{class:'art-name'},parent.name));
          rows.push(parentRow);
        }
        previous=parent?.id;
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
        header.classList.add('art-folder');if(parent)header.style.marginLeft='12px';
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
      const tick=el('input',{type:'checkbox','aria-label':'Select '+l.name,checked:marked.has(i)});
      tick.onchange=()=>{if(tick.checked)marked.add(i);else marked.delete(i);batchBar.hidden=!marked.size;};
      const item=row(tick,eye,select);
      if(l.label)item.style.borderLeft='3px solid '+l.label;
      if(l.link || l.locked || l.clip) select.append(el('small',{},[l.link?'Linked':'',l.locked?'Locked':'',l.clip?'Clip':''].filter(Boolean).join(' · ')));
      bindDrag(item,select,i,false);
      if (g) {
        item.classList.add('art-member');
        if (!g.visible) item.classList.add('art-muted');
      }
      rows.push(item);
    }
    batchBar.hidden=!marked.size;list.replaceChildren(...rows);
  }
  function rebuild() {
    layerList();fields();refresh();
  }
  function changed() {
    state.pruneImages(images);
    marked.clear();message(); rebuild();
    list.querySelector('[aria-pressed=true]')?.scrollIntoView({block:'nearest'});
    focus();
  }
  const fullMessage='A document can have up to '+limit+' artwork layers.';
  function insert(items, {external=false, whole=false}={}) {
    const combined=[...state.layers,...items];
    if (combined.length > limit) {message(fullMessage,true);return false;}
    if (remainingImagePixels(combined,images)<0) {
      message('Placed images would exceed 100 MP. Remove a placed layer or use a smaller original.',true);return false;
    }
    if (combined.reduce((n,l)=>n+(l.src?.length||0),0) > 63*1024*1024) {
      message('Placed images would exceed the document size. Use a smaller image.',true);return false;
    }
    const layers = state.layers.slice();
    const at = (external || state.group ? outerSpan(layers,state.index) : span(layers,state.index,false)).last+1;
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
      font:'sans',bold:true,align:'center'} : kind === 'paint' ? {strokes:[]} : kind==='shape' ?
      {shape:'rectangle',width:Math.max(1,Math.round(w/3)),height:Math.max(1,Math.round(h/4)),
        weight:Math.max(1,Math.round(w/200)),color:brushColor}: {};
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
    if (lockedSelection()) return;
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
        if (!validPositions(layers)) {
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
  function lockedSelection(){
    const {first,last}=selection();
    const locked=first>=0 && state.layers.slice(first,last+1).some(l=>l.locked);
    if(locked)message('Unlock the selected layers first.',true);
    return locked;
  }
  function eraseLayer() {
    if (lockedSelection()) return;
    if (state.index<0) return;
    const {first,last}=selection();
    const layers=state.layers.filter((_,i)=>i<first || i>last);
    state.change(layers,Math.min(first,layers.length-1));
    tool='move';changed();
  }
  function order(delta,edge=false) {
    if (lockedSelection()) return;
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
    message(selectionLabel());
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
      const pressure=g.stroke.dynamics?.pressure;
      if(pressure)pressure.push(strokePressure(e,pressure.at(-1)));
      patch({[g.channel]:[...(g.layer[g.channel]||[]),g.stroke]},g.id);
    } else {
      const next = position(g.layer,x-g.x,y-g.y);
      if (get().x!==next.x || get().y!==next.y) patch(next,g.id);
    }
  }
  const position = (l,dx,dy) => ({
    x:guides && Math.abs(l.x+dx-w/2)<w*.01 ? w/2 : clamp(Math.round(l.x+dx),0,w),
    y:guides && Math.abs(l.y+dy-h/2)<h*.01 ? h/2 : clamp(Math.round(l.y+dy),0,h),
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
    if (!pan && lockedSelection())return;
    if (!pan && !(state.group?.visible || shown(layer))) {message('Select a visible layer or group first.');return;}
    gesture={x,y,id:e.pointerId,layer,pan,startX:e.clientX,startY:e.clientY,left:stage.scrollLeft,top:stage.scrollTop};
    if (state.group) gesture.members=state.layers;
    if (draft) gesture.handle=painter.handle(layer,x,y);
    canvas.setPointerCapture(e.pointerId);
    if (!pan && !draft && ['brush','erase','hide','restore'].includes(tool)) {
      gesture.channel=['hide','restore'].includes(tool)?'mask':'strokes';
      gesture.stroke={size:brushSize,color:brushColor,erase:tool==='erase'||tool==='hide',points:[]};
      if(e.pointerType==='pen'||brush.flow!==100||brush.hardness!==100||brush.opacity!==100||brush.spacing!==10)
        gesture.stroke.dynamics={...brush,pressure:[]};
      drag(e);
    }
  });
  canvas.addEventListener('pointermove',drag);
  function endGesture() {
    if (!gesture) return;
    gesture=null;state.end();fields();refresh();
  }
  canvas.addEventListener('pointerup',e=>{if(e.pointerId===gesture?.id){drag(e);endGesture();}});
  canvas.addEventListener('lostpointercapture',e=>{if(e.pointerId===gesture?.id)endGesture();});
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
        message(linked?'Saved locally. Open Artwork on this photo to resume.':'Saved locally. Open Artwork on this export to resume.');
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
    if (state.layers.length>=limit) {message(fullMessage,true);return;}
    lock(true);message('Opening '+file.name+'…');
    try {
      if (/\.psd$/i.test(file.name)) {
        const {readPSD}=await import('./art_psd.js');
        const {layers:additions,wrapped}=await readPSD(file,w,h,limit-state.layers.length,
          remainingImagePixels(state.layers,images));
        for (const l of additions) await remember(l.src);
        if (insert(additions,{external:true})) {
          tool='move';changed();message('Placed '+additions.length+' raster layers from PSD.'+
            (wrapped?' Loose layers were grouped in their original order.':''));
        }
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
    finally {state.pruneImages(images);lock(false);focus();}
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
    if (!draft && !search.hidden && mod && k==='f' && !e.altKey && !e.shiftKey && (!typing || e.target===find)) {
      e.preventDefault();find.focus();find.select();return;
    }
    if (e.target===find || results.contains(e.target)) {
      if (k==='escape') {e.preventDefault();clearSearch();focus();return;}
      if (!mod && !e.altKey && !e.shiftKey) {
        const options=Array.from(results.querySelectorAll('button'));
        if (k==='arrowdown' || k==='arrowup') {
          e.preventDefault();
          const index=options.indexOf(e.target);
          const next=k==='arrowdown' ? index+1 : index<0 ? options.length-1 : index-1;
          (options[next] || find).focus();return;
        }
        if (k==='enter' && e.target===find) {e.preventDefault();options[0]?.click();return;}
      }
      if (!(mod && k==='s')) return;
    }
    const command=!draft && !typing && stackCommand(e);
    if(!draft && !typing && mod && e.altKey && !e.shiftKey && (e.code==='KeyG'||k==='g')){
      e.preventDefault();if(!e.repeat)toggleClip();return;
    }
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
      if(lockedSelection())return;
      if (state.group) {moveGroup(state.layers,dx*step,dy*step,'nudge');return;}
      if (!shown(get())) return;
      patch(position(get(),dx*step,dy*step),'nudge');
      fields();
    };
    const resize=delta=>{
      if (get()?.kind!=='paint' && !['hide','restore'].includes(tool)) return;
      brushSize=clamp(brushSize+delta*Math.max(1,Math.round(brushSize*.1)),1,4096);fields();
    };
    if(!mod && e.shiftKey && ['BracketLeft','BracketRight'].includes(e.code)){
      if(get()?.kind!=='paint' && !['hide','restore'].includes(tool))return;
      e.preventDefault();
      brush.hardness=clamp(brush.hardness+(e.code==='BracketLeft'?-10:10),0,100);
      fields();message('Brush hardness '+brush.hardness+'%');return;
    }
    const commands=mod ? {
      t:beginTransform, z:()=>travel(e.shiftKey), y:()=>travel(true), j:clone,
      g:()=>e.shiftKey ? ungroup() : groupDialog(),
      '+':()=>zoomBy(1), '=':()=>zoomBy(1), '-':()=>zoomBy(-1),
      '0':()=>magnify(0), '1':()=>magnify(1), h:()=>edges.click(),
      ...(e.shiftKey?{n:()=>add('paint')}:{})
    } : {
      i:()=>choose('sample'), x:()=>swapColors(), d:()=>swapColors(true),
      v:()=>choose('move'), u:()=>add('shape'), t:()=>add('text'), b:()=>choose('brush'), e:()=>choose('erase'), p:()=>pick.click(),
      h:()=>choose('hand'), z:()=>magnify(zoom?0:1), '?':toggleHelp, '[':()=>resize(-1), ']':()=>resize(1),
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
      message(revision?'Reopened saved artwork.':linked?'Local background · Photo edits stay editable.':'Local artwork · The exported photo stays unchanged.');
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

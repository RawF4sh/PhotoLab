// Studio owns the view. Edits live in the project and use the same history and export as Photo.
// Only unmodified letters are user-assignable. M belongs to Mark in both presets.
export const letterTools = [
  ['focus', 'f', 'Enter or leave Focus'], ['zoom', 'z', 'Zoom between Fit and 100%'],
  ['pan', 'h', 'Hand tool at 100%'], ['crop', 'c', 'Draw a crop'], ['isolate', 'w', 'Select a region'],
  ['add', 'b', 'Brush to add to a mask'], ['subtract', 'e', 'Erase from a mask'],
  ['swap', 'x', 'Switch between Brush and Erase'], ['masks', 'q', 'Toggle masks'],
];
export const defaultLetters = Object.fromEntries(letterTools.map(([id, key]) => [id,key]));
export function letterError(map) {
  const used = new Map([['m','Mark']]);
  for (const [id,,title] of letterTools) {
    const key = map?.[id];
    if (typeof key !== 'string' || !/^[a-z]$/.test(key)) return 'Choose one letter from A to Z for “' + title + '”.';
    if (used.has(key)) return key.toUpperCase() + ' is already assigned to “' + used.get(key) + '”.';
    used.set(key,title);
  }
  return '';
}

const paths = {
  ai:'M10 3l2.2 6.8L19 12l-6.8 2.2L10 21l-2.2-6.8L1 12l6.8-2.2zM19 2v6m-3-3h6',
  isolate:'M7 3H3v4m8-4h3m4 0h3v4M3 11v3m18-3v2M3 18v3h4m4 0h2M10 9l5 12 2-4 5-2z',
  light:'M3 6h4m4 0h10M3 12h10m4 0h4M3 18h4m4 0h10M7 4h4v4H7zm6 6h4v4h-4zm-6 6h4v4H7z',
  crop:'M6 2v16h16M2 6h16v16M8 16L21 3',
  looks:'M12 14a6 6 0 1 0-.01 0M9 10a6 6 0 1 0 .01 0m6 0a6 6 0 1 0 .01 0',
  adjust:'M12 3a9 9 0 1 0 .01 0M12 3v18M15 6v12m3-10v8',
  learn:'M3 4h5l4 2 4-2h5v15h-5l-4 2-4-2H3zM12 6v15',
  gemini:'M7 18a5 5 0 0 1-1-10 7 7 0 0 1 13 2 4 4 0 0 1-1 8H7z',
  add:'M9 14L18 3q3-3 4 1L12 16zM9 14c-6-1-3 5-7 6 5 2 10 1 10-4',
  subtract:'M3 14L14 3l7 7-11 11H8zM8 9l7 7m-5 5h12',
  pan:'M7 12V5a1.5 1.5 0 0 1 3 0v5-7a1.5 1.5 0 0 1 3 0v7-6a1.5 1.5 0 0 1 3 0v7-4a1.5 1.5 0 0 1 3 0v8a7 7 0 0 1-13 4l-4-7q0-3 3-1l2 2z',
  zoom:'M10 3a7 7 0 1 0 .01 0M15 15l6 6M10 7v6m-3-3h6',
  stack:'M2 7l10-5 10 5-10 5zM2 12l10 5 10-5M2 17l10 5 10-5',
  folder:'M2 5h8l2 2h10v13H2zM2 10h20',
  ungroup:'M8 20H2V5h7l2 2h10v4M2 10h10M17 13v9M13 18l4 4 4-4',
  lock:'M6 10h12v11H6zM8 10V7a4 4 0 0 1 8 0v3',
  transform:'M3 3h4v4H3zM17 3h4v4h-4zM17 17h4v4h-4zM3 17h4v4H3zM7 5h10m2 2v10M17 19H7m-2-2V7',
  sample:'M8 11l5-5 5 5-5 5-5 4H4v-4zM11 4l9 9M15 7l4-4 2 2-4 4',
  move:'M12 2v20M2 12h20M9 5l3-3 3 3M9 19l3 3 3-3M5 9l-3 3 3 3m14-6 3 3-3 3',
  type:'M4 7V4h16v3M12 4v16m-4 0h8',
  place:'M3 4h18v16H3zM3 17l6-6 4 4 3-3 5 5M16 7a1.5 1.5 0 1 0 .01 0',
  eye:'M2 12q10-14 20 0-10 14-20 0M12 9a3 3 0 1 0 .01 0',
  hidden:'M3 3l18 18M8 6q8-3 14 6l-3 3M5 8l-3 4q6 9 15 6',
  up:'M5 15l7-7 7 7', down:'M5 9l7 7 7-7',
  duplicate:'M9 9h12v12H9zM6 15H3V3h12v3',
  trash:'M3 6h18M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7',
  undo:'M3 10l5-5m-5 5 5 5M3 10h12a6 6 0 0 1 6 6v3',
  redo:'M21 10l-5-5m5 5-5 5m5-5H9a6 6 0 0 0-6 6v3',
};
export function glyph(el, name) {
  const svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path fill="none" stroke="black" stroke-linejoin="round" stroke-linecap="round" stroke-width="1.7" d="' + paths[name] + '"/></svg>';
  return el('span', {class:'studio-icon', 'aria-hidden':'true', style:{maskImage:'url("data:image/svg+xml,' + encodeURIComponent(svg) + '")'}});
}

// Sample only the displayed preview. The histogram never decodes a full-size source.
export function rgbBins(data) {
  const bins = [new Uint32Array(128), new Uint32Array(128), new Uint32Array(128)];
  for (let i = 0; i < data.length; i += 4) if (data[i+3]) {
    for (let c = 0; c < 3; c++) bins[c][data[i+c] >> 1]++;
  }
  return bins;
}

function histogram(el) {
  const graph = el('canvas', {width:512, height:128, 'aria-hidden':'true'});
  const caption = el('span', {class:'mono'});
  const wrap = el('details', {class:'studio-hist', open:true, hidden:true},
    el('summary', null, 'Histogram', caption), graph);
  const sample = el('canvas');
  let previous;
  function paint(image, label) {
    if (!image.complete || !image.naturalWidth) { wrap.hidden = true; previous = null; return; }
    caption.textContent = label + ' · ' + image.naturalWidth + ' px';
    if (image.src === previous) return;
    const scale = Math.min(1, 480 / Math.max(image.naturalWidth, image.naturalHeight));
    sample.width = Math.max(1, Math.round(image.naturalWidth * scale));
    sample.height = Math.max(1, Math.round(image.naturalHeight * scale));
    const read = sample.getContext('2d', {willReadFrequently:true}), ctx = graph.getContext('2d');
    if (!read || !ctx) return;
    try {
      read.drawImage(image, 0, 0, sample.width, sample.height);
      const bins = rgbBins(read.getImageData(0, 0, sample.width, sample.height).data);
      const peak = Math.max(1, ...bins[0], ...bins[1], ...bins[2]);
      ctx.clearRect(0, 0, 512, 128);
      ctx.globalCompositeOperation = 'screen';
      bins.forEach((line, c) => {
        ctx.beginPath(); ctx.moveTo(0, 128);
        line.forEach((n, i) => ctx.lineTo(4*i+2, 128 - 124*Math.sqrt(n/peak)));
        ctx.lineTo(512, 128); ctx.closePath();
        ctx.fillStyle = ['#da454589','#53c98582','#5494fa99'][c];
        ctx.strokeStyle = ['#ef8181','#74d998','#76aaff'][c];
        ctx.fill(); ctx.stroke();
      });
      wrap.hidden = false; previous = image.src;
    } catch { wrap.hidden = true; previous = null; }
  }
  return {wrap, paint};
}

const historyNames = {ai_enabled:'AI edit', style:'Style', scene:'Scene', intensity:'Strength', photo_geometry:'Crop or rotation',
  mask_layers:'Saved masks', control_locks:'Control locks', mask_refinements:'Selection brush', region_settings:'Region', sliders:'Light', entries:'Instruction', manual:'Fine-tune',
  edit_steps:'Adjustment layers', neutral:'White balance', base:'Copied adjustments', hideMethod:'Hide method', local_only:'Local edit'};
export function historyText(before, after) {
  const keys = new Set([...Object.keys(before), ...Object.keys(after)]);
  return [...keys].filter(k => k !== 'history' && k !== 'future' && JSON.stringify(before[k]) !== JSON.stringify(after[k]))
    .map(k => historyNames[k] || k.charAt(0).toUpperCase()+k.slice(1)).join(' · ') || 'Photo';
}

export function createStudio({el, me, space, store, getPhoto, updatePhoto, openSheet, nice, toast, zoom, show, travel, alive}) {
  const {u, file} = me, side = u.sidebar, path = file.path;
  const btn = (label, click, attrs) => el('button', {type:'button', ...attrs, on:{click}}, label);
  const sections = ['ai','isolate','light','crop','looks','adjust','learn','gemini'];
  const hist = histogram(el);
  const history = el('section', {class:'studio-history', hidden:true});
  const inspector = el('div', {class:'studio-inspector'}, ...sections.map(k => side.panel(k)));
  const stack = el('div', {class:'studio-items'});
  const count = el('span', {class:'mono'});
  const add = btn('+ Adjust', () => layer(), {title:'New adjustment layer', 'aria-label':'New adjustment layer'});
  const artwork = btn('Artwork…', () => u.artwork(), {title:'Text, paint, placed images and layered PSD'});
  const layers = el('section', {class:'studio-stack', 'aria-label':'Edit stack'},
    el('div', {class:'studio-caption'}, glyph(el,'stack'), 'Edit stack', count, add, artwork), stack);
  let inHistory = false;
  function viewHistory(on) {
    inHistory = on;
    history.hidden = !on; inspector.hidden = layers.hidden = on;
    props.setAttribute('aria-pressed', String(!on)); log.setAttribute('aria-pressed', String(on));
    if (on) renderHistory();
  }
  function renderHistory() {
    const photo = getPhoto(path), steps = [...(photo.history || []), photo];
    const redo = [...(photo.future || [])].reverse();
    const current = steps.length - 1;
    steps.push(...redo);
    history.replaceChildren(el('h3', null, 'Photo history'),
      el('div', {class:'studio-pair'}, btn('Step back', () => travel(), {disabled:!current, class:'line'}),
        btn('Step forward', () => travel(true), {disabled:!redo.length, class:'line'})),
      el('ol', null, ...steps.map((p, i) => el('li', {class:i > current ? 'future' : '', 'aria-current':String(i === current)},
        i ? historyText(steps[i-1],p) : 'Starting state', i === current ? el('span', {class:'fine'}, 'Current') : null))));
  }
  const props = btn('Properties', () => viewHistory(false));
  const log = btn('History', () => viewHistory(true));
  const close = btn('×', () => drawer(false), {class:'studio-close', 'aria-label':'Close properties'});
  const toggle = btn('Panels', () => drawer(space.dataset.drawer !== 'open'), {class:'studio-toggle', 'aria-expanded':'false'});
  const tabs = el('div', {class:'studio-tabs'}, props, log, close);
  side.aside.replaceChildren(tabs, hist.wrap, inspector, layers, history);
  viewHistory(false);
  const positions = new Map();
  let lastPanel = 'ai', opener;
  function drawer(open, source = toggle) {
    if (open) opener = source;
    space.dataset.drawer = open ? 'open' : 'closed';
    toggle.setAttribute('aria-expanded', String(open));
    if (!open && me.narrow?.matches) (opener || toggle).focus();
  }
  for (const name of sections) {
    const tool = side.button(name);
    if (name === 'gemini') {
      tool.setAttribute('aria-label', '☁ Ask\u00a0Gemini');
      tool.replaceChildren('Gemini');
    }
    tool.prepend(glyph(el, name));
    tool.title = name === 'gemini' ? 'Ask Gemini' : tool.textContent;
  }
  const toolButtons = {};
  function tool(id, name, action, hint) {
    const b = btn([glyph(el, id), name], action, {class:'studio-tool', 'aria-label':name, title:hint || name});
    toolButtons[id] = b;
    side.rail.insertBefore(b, side.button('looks'));
  }
  tool('add','Brush', () => me.select('isolate','add'), 'Add to a selected mask');
  tool('subtract','Erase', () => me.select('isolate','subtract'), 'Subtract from a selected mask');
  tool('pan','Hand', () => { me.tools?.setMode('none'); if(!me.zoom)zoom(true); u.frame.focus({preventScroll:true}); });
  tool('zoom','Zoom', () => zoom(!me.zoom));
  const origin = el('div', {class:'studio-origin'}, glyph(el,'lock'), 'Original', el('span', {class:'fine'}, 'Locked'));
  const modeButtons = {};
  let saved = null;
  function mode(next) {
    if (me.tools?.drawing || me.u.native.active || !alive()) return;
    if (me.narrow.matches && space.dataset.drawer === 'open') drawer(false);
    if (next === 'compare' && (!me.editing || u.split.disabled)) return;
    if (next !== 'studio' && !saved) saved = {split:me.split, latch:me.latch, zoom:me.zoom, scale:me.previewScale, masks:me.masks,
      scroll:[u.canvas.scrollLeft,u.canvas.scrollTop], anchor:me.zoomAnchor && {...me.zoomAnchor}};
    const restore = next === 'studio' && saved;
    if (restore) {
      me.split = restore.split; me.latch = restore.latch;
      delete u.frame.dataset.inspect;
    } else if (next !== 'studio') {
      me.split = next === 'compare'; me.latch = false; me.hold = false;
      u.frame.dataset.inspect = next;
    }
    space.dataset.studio = next;
    for (const [id,b] of Object.entries(modeButtons)) b.setAttribute('aria-pressed', String(next === id));
    show();
    if (restore) {
      saved = null;
      zoom(restore.zoom,restore.scale); me.zoomAnchor = restore.anchor;
      [u.canvas.scrollLeft,u.canvas.scrollTop] = restore.scroll;
    }
    (next === 'compare' ? u.splitControl : u.frame).focus({preventScroll:true});
  }
  for (const [id, title] of [['studio','Studio'], ['compare','Compare'], ['focus','Focus']])
    modeButtons[id] = btn(title, () => mode(id), {'aria-pressed':String(id === 'studio')});
  const artworkMode = btn('Artwork', () => u.photoArtwork(), {title:'Switch to Artwork with this photo as the background'});
  const modes = el('div', {class:'studio-modes', role:'group', 'aria-label':'Workspace'}, modeButtons.studio, artworkMode, modeButtons.compare, modeButtons.focus);
  const hint = el('span', {class:'studio-context'});
  u.toolbar.prepend(modes, toggle, u.run, hint);
  space.dataset.studio = 'studio';
  const workspace = space.ownerDocument && arrangeWorkspace({el,btn,space,me,side,store,zoom,openSheet,
    controls:[...Object.values(modeButtons),artworkMode,...sections.map(id=>side.button(id)),...Object.values(toolButtons),
      props,log,add,artwork,u.review,u.edited,u.masks,u.split,u.orig,u.zoom,u.run,u.exportButton,u.undo,u.redo],
    tabs,hist:hist.wrap,inspector,layers,history});
  let lastKey;
  function display() {
    const showing = u.frame.dataset.showing;
    const image = showing === 'before' ? u.before : showing === 'engine' ? u.engine : u.after;
    workspace?.paint(image);
    hist.paint(image, me.split ? 'After' : showing === 'before' ? 'Before' : 'Preview');
    modeButtons.compare.disabled = !me.editing || u.split.disabled;
    const action = me.tools?.mode;
    for (const [id,b] of Object.entries(toolButtons)) {
      b.disabled = side.active() === 'adjust' || (['add','subtract'].includes(id) && !me.editing);
      b.setAttribute('aria-pressed', String(id === 'zoom' ? me.zoom : id === 'pan' ? me.zoom && (!action || action === 'none') : action === id));
    }
    const titles = {add:'Brush · add', subtract:'Brush · subtract', mark:'Oval', neutral:'White balance', select:'Select region', crop:'Crop'};
    hint.textContent = titles[action] || (me.zoom ? Math.round(me.previewScale*100)+'% preview' : 'Fit');
  }
  function sync() {
    display();
    if (inHistory) renderHistory();
    const photo = getPhoto(path), steps = photo.edit_steps || [];
    const ignored = Object.keys(photo.mask_refinements || {}).filter(k => photo.mask_refinements[k].at(-1)?.mode === 'ignore');
    const masks = (me.answer?.objects || []).filter(o => o.found !== false && !ignored.includes(o.name));
    const selected = me.tools?.selected;
    artworkMode.disabled = !photo.manual && (!me.editing || !me.answer);
    add.disabled = !me.editing || !me.answer?.editor?.sliders?.length || me.view !== 'edit' || side.active() === 'adjust';
    const savedMasks = photo.mask_layers || [];
    const key = JSON.stringify([steps,savedMasks,ignored,selected,photo.manual,me.editing,side.active(),add.disabled]);
    if (key === lastKey && stack.answer === me.answer) return;
    lastKey = key; stack.answer = me.answer;
    const total = masks.length + savedMasks.length;
    count.textContent = total ? total + (total === 1 ? ' mask' : ' masks') : '';
    const rows = [...steps].reverse().map(step => {
      const isLayer = step.origin === 'manual';
      const enabled = el('input', {type:'checkbox', checked:step.on, disabled:!me.tools, 'aria-label':'Enable ' + step.label, on:{change:() => {
        try { change(step.id, {on:enabled.checked}); }
        catch (e) { enabled.checked = !enabled.checked; toast(e.message); }
      }}});
      return el('div', {class:'studio-step'}, enabled,
        btn(step.label, () => isLayer ? layer(step.id) : me.select('ai'), {disabled:isLayer && add.disabled, title:isLayer ? 'Edit adjustment layer' : 'Show changes'}),
        el('span', {class:'mono'}, Math.round(step.amount*100)+'%'));
    });
    for (const mask of savedMasks) {
      const enabled = el('input',{type:'checkbox', checked:mask.on, disabled:!me.tools,
        'aria-label':'Enable mask '+mask.name, on:{change:()=>{
          const all=getPhoto(path).mask_layers || [];
          updatePhoto(path,{mask_layers:all.map(m=>m.id===mask.id?{...m,on:enabled.checked}:m)});
        }}});
      rows.unshift(el('div',{class:'studio-step'},enabled,
        btn(mask.name,()=>me.tools?.editMask(mask.id),{disabled:!me.tools,title:'Edit saved mask'}),
        el('span',{class:'fine'},'Mask')));
    }
    for (const name of ignored) rows.push(btn('Restore ' + nice(name) + ' mask', () => me.tools.ignore(name,false),
      {class:'studio-row yours', disabled:!me.tools, title:'Include this selection in the edit again'}));
    if (photo.manual) rows.unshift(btn('Fine-tune · saved', () => me.select('adjust'), {class:'studio-row'}));
    if (me.editing) rows.push(btn([glyph(el,'light'),'Whole photo'], () => me.select('light'), {class:'studio-row'}));
    for (const object of masks) {
      const thumb = el('span', {class:'studio-mask', 'aria-hidden':'true'});
      if (/^data:image\/(png|webp);base64,[\w+/=]+$/.test(object.alpha || ''))
        thumb.append(el('span', {style:{maskImage:'url("' + object.alpha + '")'}}));
      const label = nice(object.label || object.name);
      const coverage = Number.isFinite(object.coverage) ? +(object.coverage*100).toFixed(1)+'%' : '';
      rows.push(btn([thumb, el('span', null, label), el('span', {class:'mono'}, coverage)], async () => {
        await me.select('isolate','select');
        if (alive() && side.active() === 'isolate') me.tools.choose(object.name);
      }, {class:'studio-row', 'aria-label':'Adjust ' + label + ' mask', 'aria-pressed':String(selected === object.name && side.active() === 'isolate')}));
    }
    stack.replaceChildren(...rows, origin);
  }
  function change(id, patch) {
    const photo = getPhoto(path);
    const steps = (photo.edit_steps || []).flatMap(s => s.id === id ? patch ? [{...s,...patch}] : [] : [s]);
    me.tools.checkStepCapacity(photo, steps);
    updatePhoto(path, {edit_steps:steps.length ? steps : undefined});
  }
  function layer(id) {
    if (add.disabled || !alive()) return;
    const steps = getPhoto(path).edit_steps || [], previous = steps.find(s => s.id === id);
    const corrections = getPhoto(path).mask_refinements || {};
    const targets = (me.answer.objects || []).filter(o => o.found !== false && corrections[o.name]?.at(-1)?.mode !== 'ignore');
    const current = previous ? Object.keys(previous.regions)[0] : me.tools.selected;
    const list = new Map(targets.map(o => [o.name,nice(o.label || o.name)]));
    if (current && previous && !list.has(current)) list.set(current, nice(current) + ' · missing');
    openSheet(previous ? 'Edit adjustment layer' : 'New adjustment layer', (body, closeSheet) => {
      const name = el('input', {type:'text', maxLength:60, value:previous?.label || 'Adjustment ' + (steps.length+1), id:'layer-name'});
      const target = el('select', {id:'layer-target'}, el('option',{value:''},'Whole photo'),
        ...[...list].map(([key,label]) => el('option',{value:key},label)));
      target.value = list.has(current) ? current : '';
      const start = previous ? (current ? previous.regions[current] : previous.global) : {};
      const inputs = new Map();
      const message = el('p',{class:'fine',role:'status'}, 'Offsets add to the existing edit. Each mask follows the current selection outline.');
      const controls = me.answer.editor.sliders.map(s => {
        const input = el('input',{type:'range',id:'layer-'+s.op, min:s.min,max:s.max,step:s.step,value:start[s.op] || 0});
        inputs.set(s.op,input);
        const out = el('output',{class:'num',htmlFor:input.id});
        const paint = () => { out.textContent = (+input.value > 0 ? '+' : '') + input.value; };
        input.addEventListener('input',paint); paint();
        return el('div',{class:'sl'}, el('div',{class:'row'},el('label',{htmlFor:input.id},s.name || nice(s.op)),out),input);
      });
      const amount = el('input',{type:'range',id:'layer-strength',min:0,max:2,step:.05,value:previous?.amount ?? 1});
      const value = el('output',{class:'num',htmlFor:amount.id});
      const paint = () => { value.textContent = Math.round(+amount.value*100)+'%'; };
      amount.addEventListener('input',paint); paint();
      const commit = btn(previous ? 'Update layer' : 'Add layer', () => {
        if (!alive()) return;
        const ops = Object.fromEntries([...inputs].filter(([,v]) => +v.value).map(([k,v]) => [k,+v.value]));
        if (!Object.keys(ops).length || !name.value.trim()) { message.textContent = 'Name the layer and move at least one slider.'; return; }
        const patch = {label:name.value.trim(), amount:+amount.value, global:target.value ? {} : ops,
          regions:target.value ? {[target.value]:ops} : {}};
        try {
          if (previous) change(id,patch);
          else {
            const photo = getPhoto(path);
            const next = [...(photo.edit_steps || []), {...patch,id:'layer-'+crypto.randomUUID(),origin:'manual',on:true}];
            me.tools.checkStepCapacity(photo,next); updatePhoto(path,{edit_steps:next});
          }
          closeSheet();
        } catch (e) { message.textContent = e.message; }
      }, {class:'primary'});
      const remove = previous ? btn('Delete layer', () => { if (alive()) change(id,null); closeSheet(); }, {class:'line'}) : null;
      body.append(el('section',{class:'studio-layer'},el('label',{htmlFor:name.id},'Layer name'), name,
        el('label',{htmlFor:target.id},'Apply to'),target, el('div',{class:'sliders'},...controls),
        el('div',{class:'row'},el('label',{htmlFor:amount.id},'Strength'),value),amount,
        el('div',{class:'studio-commit'}, message,el('div',{class:'row'},remove,commit))));
    });
  }
  function keyHints(letters) {
    const buttons = {...toolButtons, crop:side.button('crop'), isolate:side.button('isolate'), focus:modeButtons.focus};
    for (const [id, button] of Object.entries(buttons)) {
      const label = button.dataset.hint ||= button.title || button.textContent;
      const key = letters?.[id]?.toUpperCase();
      button.title = label + (key ? ' (' + key + ')' : '');
      if (key) button.setAttribute('aria-keyshortcuts',key);
      else button.removeAttribute('aria-keyshortcuts');
    }
  }
  return {sync, display, mode, layer, keyHints, workspace,
    get inspecting() { return !!saved; },
    selected(id) {
      if (lastPanel !== id) {
        positions.set(lastPanel, inspector.scrollTop);
        inspector.scrollTop = positions.get(id) || 0;
        lastPanel = id;
      }
      viewHistory(false);
      if (me.narrow.matches) drawer(id !== 'adjust',side.button(id));
      sync();
    },
    escape() {
      if (saved) { mode('studio'); return true; }
      if (me.narrow.matches && space.dataset.drawer === 'open') { drawer(false); return true; }
      return false;
    }};
}

// The palette activates the visible controls themselves. It cannot bypass a disabled action.
export function matchingCommands(commands, value) {
  const terms=value.toLowerCase().trim().split(/\s+/);
  return commands.filter(({name})=>terms.every(term=>name.toLowerCase().includes(term)));
}

export function navigatorArea(view) {
  const part=(offset,size,total)=>[Math.max(0,Math.min(1,offset/total)),Math.min(1,size/total)];
  if (!view.scrollWidth || !view.scrollHeight) return [0,0,1,1];
  const [x,w]=part(view.scrollLeft,view.clientWidth,view.scrollWidth);
  const [y,h]=part(view.scrollTop,view.clientHeight,view.scrollHeight);
  return [Math.min(1-w,x),Math.min(1-h,y),w,h];
}

function arrangeWorkspace({el,btn,space,me,side,store,zoom,openSheet,controls,tabs,hist,inspector,layers,history}) {
  const {canvas,toolbar}=me.u;
  const defaults={preset:'Photography',width:0,collapsed:false,first:false,hideStack:false};
  let layout={...defaults,...store.get('studioLayout',{})};
  const presets=['Photography','Compositing','Minimal'];
  const select=el('select',{'aria-label':'Workspace layout'},...presets.map(p=>el('option',{value:p},p)));
  const order=btn('Stack first',()=>{layout.first=!layout.first;apply();});
  const collapse=btn('Hide panels',()=>{layout.collapsed=!layout.collapsed;apply();});
  function toggleStack(){
    if(layout.collapsed){layout.collapsed=false;layout.hideStack=false;}
    else layout.hideStack=!layout.hideStack;
    apply();
  }
  const stack=btn('Hide stack',toggleStack);
  const reset=btn('Restore default layout',()=>{layout={...defaults};apply();});
  const options=btn('Layout',()=>openSheet('Workspace layout',body=>{
    body.append(el('div',{class:'studio-options'},select,order,stack,collapse,reset,
      el('small',{},'Drag the inner edge of the inspector to resize it, or focus it and use the arrow keys.')));
  }),{title:'Arrange panels and layouts'});
  tabs.insertBefore(options,tabs.lastElementChild);
  const handle=el('div',{class:'studio-resize',tabIndex:0,role:'separator','aria-label':'Inspector width',
    'aria-orientation':'vertical','aria-valuemin':'282','aria-valuemax':'550'});
  side.aside.append(handle);
  const nav=el('canvas',{width:400,height:210,tabIndex:0,'aria-label':'Navigator. Drag or use arrow keys to pan at 100%.'});
  const navigator=el('details',{class:'studio-nav'},el('summary',{},'Navigator'),nav);
  let source;
  function draw(){
    if (!navigator.open || !source?.naturalWidth) return;
    const g=nav.getContext('2d');
    const ratio=Math.min(nav.width/source.naturalWidth,nav.height/source.naturalHeight);
    const w=source.naturalWidth*ratio,h=source.naturalHeight*ratio,x=(nav.width-w)/2,y=(nav.height-h)/2;
    nav.box={x,y,w,h};
    g.clearRect(0,0,nav.width,nav.height);g.drawImage(source,x,y,w,h);
    const [left,top,width,height]=navigatorArea(canvas);
    g.lineWidth=3;g.strokeStyle='#f7b353';g.strokeRect(x+left*w,y+top*h,width*w,height*h);
  }
  function pan(x,y){
    if(!me.zoom) zoom(true);
    canvas.scrollLeft=x*canvas.scrollWidth-canvas.clientWidth/2;
    canvas.scrollTop=y*canvas.scrollHeight-canvas.clientHeight/2;
    me.zoomAnchor={x,y};draw();
  }
  function move(e){
    if(!nav.box)return;
    const b=nav.getBoundingClientRect(),{x,y,w,h}=nav.box;
    const unit=v=>Math.min(1,Math.max(0,v));
    pan(unit(((e.clientX-b.left)*nav.width/b.width-x)/w),unit(((e.clientY-b.top)*nav.height/b.height-y)/h));
  }
  nav.onpointerdown=e=>{nav.setPointerCapture(e.pointerId);move(e);};
  nav.onpointermove=e=>{if(nav.hasPointerCapture(e.pointerId))move(e);};
  nav.onkeydown=e=>{
    const [x,y,w,h]=navigatorArea(canvas);
    const delta={ArrowLeft:[-.05,0],ArrowRight:[.05,0],ArrowUp:[0,-.05],ArrowDown:[0,.05]}[e.key];
    if(delta){e.preventDefault();e.stopPropagation();pan(x+w/2+delta[0],y+h/2+delta[1]);}
  };
  navigator.ontoggle=draw;
  canvas.addEventListener('scroll',draw);
  const observer=new ResizeObserver(draw);observer.observe(canvas);
  const restore=btn('Show panels',()=>{layout.collapsed=false;apply();},{class:'studio-restore'});
  const find=btn('Commands',commands,{title:'Find commands (⌘/Ctrl K)','aria-keyshortcuts':'Meta+k Control+k',class:'studio-commands'});
  // Keep one row on a phone. Each entry uses the same live button as the desktop toolbar.
  const more=btn('More',()=>openSheet('Photo actions',(body,close)=>{
    const {edited,split,orig,masks,zoom:actual,full,review}=me.u;
    const actions=[edited,split,orig,masks,actual,full,review,find].filter(b=>b && !b.closest('[hidden]'));
    body.append(el('div',{class:'studio-results'},...actions.map(b=>btn(b.textContent,()=>{
      close();b.click();
    },{disabled:b.disabled,'aria-pressed':b.getAttribute('aria-pressed')}))));
  }),{class:'studio-more','aria-haspopup':'dialog',title:'Photo actions'});
  toolbar.append(find,restore,more);
  function apply(){
    if (!presets.includes(layout.preset)) layout={...defaults};
    select.value=layout.preset;
    space.dataset.layout=layout.preset;
    space.dataset.collapsed=String(layout.collapsed);
    space.dataset.hideStack=String(layout.hideStack);
    if (layout.width) space.style.setProperty('--panel-w','min('+Math.min(550,Math.max(282,Number(layout.width)||282))+'px,46vw)');
    else space.style.removeProperty('--panel-w');
    handle.setAttribute('aria-valuenow',String(layout.width||Math.round(side.aside.offsetWidth)||320));
    order.textContent=layout.first?'Move stack below properties':'Move stack above properties';
    stack.textContent=layout.hideStack||layout.collapsed?'Show edit stack':'Hide edit stack';
    collapse.textContent=layout.collapsed?'Show inspector':'Hide inspector';
    restore.hidden=!layout.collapsed;
    const items=layout.first?[layers,inspector]:[inspector,layers];
    side.aside.replaceChildren(tabs,hist,navigator,...items,history,handle);
    store.set('studioLayout',layout);
  }
  function preset(name){
    layout={...defaults,preset:name,first:name==='Compositing',collapsed:name==='Minimal',
      width:name==='Compositing'?380:0};apply();
  }
  select.onchange=()=>preset(select.value);
  function resize(width){
    layout.width=Math.max(282,Math.min(550,Math.round(width)));
    space.style.setProperty('--panel-w','min('+layout.width+'px,46vw)');
    handle.setAttribute('aria-valuenow',String(layout.width));store.set('studioLayout',layout);
  }
  handle.onpointerdown=e=>{handle.setPointerCapture(e.pointerId);e.preventDefault();};
  handle.onpointermove=e=>{if(handle.hasPointerCapture(e.pointerId))resize(space.getBoundingClientRect().right-e.clientX);};
  handle.ondblclick=()=>{layout.width=0;apply();};
  handle.onkeydown=e=>{
    if (!['ArrowLeft','ArrowRight'].includes(e.key)) return;
    e.preventDefault();e.stopPropagation();resize(side.aside.offsetWidth+(e.key==='ArrowLeft'?12:-12));
  };
  function commands(){
    const items=[...controls,me.u.full].filter(b=>b && !b.hidden && !b.disabled && !b.closest('[hidden]')).map(b=>({
      name:b.getAttribute('aria-label')||b.textContent.trim(), execute:()=>b.click()}));
    items.push({name:'Workspace layout',execute:()=>options.click()},
      {name:stack.textContent,execute:toggleStack},
      {name:layout.collapsed?'Show inspector':'Hide inspector',execute:()=>collapse.click()},
      ...presets.map(name=>({name:'Layout · '+name,execute:()=>preset(name)})));
    if(me.tools)items.push({name:'Select and mask',execute:()=>me.tools.editMask()});
    openSheet('Commands',(body,close)=>{
      const search=el('input',{type:'search',placeholder:'Search tools and actions','aria-label':'Find command'});
      const list=el('div',{class:'studio-results'});body.append(search,list);
      function filter(){
        const matches=matchingCommands(items,search.value);
        list.replaceChildren(...matches.map(item=>btn(item.name,()=>{close();item.execute();})));
        if(!matches.length)list.append(el('p',{role:'status'},'No matching commands in this view.'));
      }
      search.oninput=filter;
      body.onkeydown=e=>{
        if (e.key==='Enter' && e.target===search){e.preventDefault();list.querySelector('button')?.click();}
        if (['ArrowUp','ArrowDown'].includes(e.key)){
          const buttons=[search,...list.querySelectorAll('button')];
          e.preventDefault();buttons[(buttons.indexOf(e.target)+(e.key==='ArrowDown'?1:-1)+buttons.length)%buttons.length].focus();
        }
      };
      filter();requestAnimationFrame(()=>search.focus());
    });
  }
  apply();
  return {commands, toggleStack, paint(image){source=image;draw();}, dispose(){observer.disconnect();canvas.removeEventListener('scroll',draw);}};
}

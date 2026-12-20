// Source-coordinate object and framing tools; reviewed assistance and native detail.
import { el, api, state, nice, openSheet, toast } from './main.js';
import { getPhoto, updatePhoto } from './project.js';
import { changesPanel, checkStepCapacity, selectedChanges } from './edit_steps.js';
import { opName, regionColors, regionPin, unlooked, roughOnly } from './scenes.js';
import { runTool } from './tools.js';
import { generateSection } from './generate.js';
import { assistantOptions, openSettings, setAssistantConsent, setAssistantKey } from './settings.js';

const IMAGE = /^data:image\/(png|webp|jpeg);base64,[A-Za-z0-9+/=]+$/;
const round = n => Math.round(n * 10000) / 10000;
const clamp = (n, lo, hi) => Math.max(lo, Math.min(hi, n));
const button = (label, click, attrs = {}) => el('button', { type: 'button', ...attrs, on: { click } }, label);
const valueText = (op, value) => value === 0 ? 'No added change' : (value > 0 ? '+' : '-') + (Math.abs(value) < 0.005 ? '<0.01' : Number(Math.abs(value).toFixed(2))) + (['exposure','shadows_ev','burn_ev'].includes(op) ? ' EV' : '');

const pct = x => { const n = (+x || 0) * 100; return (n < 10 && n !== 0 ? n.toFixed(1).replace(/\.0$/, '') : Math.round(n)) + ' %'; };

// A rejected candidate is evidence about a search, never proof of what the photo contains.
// The areas here are from before overlaps are assigned. The list and pins use the final areas.
export function missedReason(d) {
  if (!d) return 'No selection was returned for this name.';
  if (d.accepted) return 'The detector found a match, but no editable area remains after overlaps and mask corrections.';
  if (!d.coverage) return 'The detector returned no area for this name.';
  const reasons = [];
  const below = (name, value, cut, factor, unit) => {
    if (!(value < cut)) return;
    const a = (factor*value).toFixed(3), b = (factor*cut).toFixed(3);
    reasons.push(name + (a === b ? ' just below ' : ' ' + a + unit + ' below ') + b + unit + '.');
  };
  below('Match score',d.score,d.min_score,1,'');
  below('Area',d.coverage,d.min_coverage,100,'%');
  return reasons.join(' ') || 'No selection was returned for this name.';
}

export function createPhotoTools({ path, frame, displayImage, request, alive, onMode, refresh, onMasks, onSelection, exportDir }) {
  let mode = 'none', selected = '', finding = '', answer = null, definitions = [], objects = [], decoded = new Map();
  let decodeGeneration = 0, sourceReady = false, stroke = null, cropStart = null, cropDraft = null, aspect = 0;
  let nativeController = null, assistController = null, proposal = null, proposalSignature = '', appliedSuggestion = null, disposed = false;
  let asking = false, serverKey = false, showAll = false, regionsOpen = false;
  const rows = new Map(), pins = new Map();
  let stepMasks = [], stepColors = {}, stepGeneration = 0;   // Explain's chosen step
  const overlay = el('div', { class: 'editor-source-overlay', 'aria-hidden': 'true' });
  const regions = el('canvas', { class: 'editor-regions' }), brush = el('canvas', { class: 'editor-brush' });
  const pinLayer = el('div', { class: 'editor-pins', hidden: true });   // outside the aria-hidden overlay: pins have names
  const crop = el('div', { class: 'editor-crop-box', hidden: true });
  overlay.append(regions, brush, crop); frame.append(overlay, pinLayer);
  const ui = {}, changes = changesPanel(path);
  let previewSignature = '';
  const active = () => !disposed && alive();
  const sourceMode = () => ['select', 'add', 'subtract', 'crop', 'mark', 'neutral'].includes(mode);
  const currentGeometry = () => getPhoto(path).photo_geometry || { angle: 0, crop: null };
  const photoSignature = () => JSON.stringify(request());
  const note = text => { ui.objectNote.textContent = text; };
  const displayed = () => !!answer && displayImage.complete && displayImage.naturalWidth > 0 && displayImage.src === answer.after;
  const sameView = () => active() && displayed() && (sourceMode() ? sourceReady : answer && (answer.coordinate_space !== 'source' || !answer.result?.geometry));

  function setMode(next) {
    mode = next;
    sourceReady = answer && answer.coordinate_space === 'source' && displayed();
    frame.classList.toggle('source-tool', !['none', 'mark', 'neutral'].includes(mode));
    frame.classList.toggle('brush-tool', ['add', 'subtract'].includes(mode));
    if (!['add', 'subtract'].includes(mode)) { stroke = null; clearBrush(); }
    cropDraft = null; crop.hidden = mode !== 'crop';
    onMode(next, sourceMode()); sync(); paintSelection();
    if (next !== 'none') frame.focus({ preventScroll: true });
    if (sourceMode()) ui.sourceNote.textContent = 'Uncropped source view. Changes use the original photo’s coordinates.';
    else ui.sourceNote.textContent = '';
  }
  const colorsOf = () => regionColors([...(answer?.mask_overlays || []), ...objects.filter(o => o.found !== false)].map(o => o.name));
  const foundObjects = () => objects.filter(o => o.found !== false);
  const usingStub = () => (answer?.result?.audit?.run_config?.backend || state.finder) === 'stub';
  // A mask's outline is found once, when it is decoded, in the mask's own pixels, and scaled to the frame each time it is drawn.
  function trace({ pixels, width: w, height: h }) {
    const points = [], inside = (x, y) => pixels[(clamp(y, 0, h - 1) * w + clamp(x, 0, w - 1)) * 4 + 3] > 127;
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++)
      if (inside(x, y) && !(inside(x - 1, y) && inside(x + 1, y) && inside(x, y - 1) && inside(x, y + 1))) points.push(x, y);
    return points;
  }
  function outline(context, mask, color, width, height) {
    const points = mask.contour ||= trace(mask), sx = width / mask.width, sy = height / mask.height, w = Math.max(1, Math.ceil(sx)), h = Math.max(1, Math.ceil(sy));
    context.fillStyle = typeof getComputedStyle === 'function' ? getComputedStyle(frame).getPropertyValue(color.slice(4, -1)).trim() : color;
    for (let i = 0; i < points.length; i += 2) context.fillRect(Math.floor(points[i] * sx), Math.floor(points[i + 1] * sy), w, h);
  }
  // Masks are in source coordinates: nothing is drawn over a cropped or turned picture.
  function paintSelection() {
    const aligned = !!answer && answer.coordinate_space === 'source' && displayed();
    const mask = aligned && ['select', 'add', 'subtract'].includes(mode) && foundObjects().some(o => o.name === selected) && decoded.get(selected);
    const maskOnly = !!ui.maskOnly?.checked && !!mask;
    frame.classList.toggle('mask-only', maskOnly);
    pinLayer.hidden = !(aligned && regionsOpen && ['none', 'select'].includes(mode));
    for (const [name, pin] of pins) pin.setAttribute('aria-pressed', String(name === selected));
    const context = regions.getContext?.('2d');
    if (context) {
      const width = regions.width = Math.max(1, frame.clientWidth || 0), height = regions.height = Math.max(1, frame.clientHeight || 0);
      const colors = colorsOf();
      if (mask) {
        if (!maskOnly) { context.fillStyle = 'rgb(8 8 9 / .58)'; context.fillRect(0, 0, width, height); }
        context.globalCompositeOperation = maskOnly ? 'source-over' : 'destination-out';
        context.drawImage(mask.image, 0, 0, width, height);
        if (maskOnly) { context.globalCompositeOperation = 'source-in'; context.fillStyle = '#fff'; context.fillRect(0, 0, width, height); }
        context.globalCompositeOperation = 'source-over';
      }
      if (aligned && mode !== 'crop' && !maskOnly) for (const o of foundObjects()) {
        const each = decoded.get(o.name);
        if (each && (showAll || (mask && o.name === selected))) outline(context, each, colors[o.name], width, height);
      }
      // These come with the picture of their step, in its frame, so a crop does not matter.
      for (const each of stepMasks) outline(context, each, stepColors[each.name], width, height);
    }
    paintCrop();
  }
  function paintPins() {
    pinLayer.replaceChildren(); pins.clear();
    const colors = colorsOf();
    for (const object of foundObjects()) {
      const at = decoded.get(object.name)?.center; if (!at) continue;
      const name = nice(object.label || object.name), dot = el('i', { class: 'editor-dot' });
      dot.style.backgroundColor = colors[object.name];
      const pin = button('', () => choose(object.name), { class: at[0] > .75 ? 'editor-pin flip' : 'editor-pin', tabIndex: -1,
        'aria-label': 'Select ' + name + ', ' + pct(object.coverage) + ' of the photo', 'aria-pressed': String(selected === object.name) });
      pin.replaceChildren(dot, el('span', null, name));
      pin.addEventListener('pointerdown', event => event.stopPropagation());   // not a hold, pan or split drag
      pin.style.left = at[0] * 100 + '%'; pin.style.top = at[1] * 100 + '%';
      pins.set(object.name, pin); pinLayer.append(pin);
    }
  }
  function ignore(name, on) {
    const edits = {...(getPhoto(path).mask_refinements || {})};
    const marks = edits[name] || [];
    if ((marks.at(-1)?.mode === 'ignore') === on) return;
    if (on && (marks.length >= 100 || Object.values(edits).flat().length >= 256 ||
        new Set([...Object.keys(edits),name]).size > 32)) {
      toast('The selection limit has been reached. Reset a selection first.'); return;
    }
    if (on) edits[name] = [...marks, {mode:'ignore'}];
    else if (marks.length > 1) edits[name] = marks.slice(0,-1);
    else delete edits[name];
    if (selected === name) { selected = ''; setMode('none'); }
    updatePhoto(path, {mask_refinements:edits});
    note(on ? nice(name) + ' ignored for this edit. Restore it in the edit stack.' : 'Restoring ' + nice(name) + '…');
    refresh();
  }
  function deselect() {
    selected = finding = '';
    if (['select','add','subtract'].includes(mode)) setMode('none');
    onSelection?.(); sync(); paintSelection();
    note('Selection cleared. Your adjustments are unchanged.');
  }
  function choose(name) {
    if (getPhoto(path).mask_refinements?.[name]?.at(-1)?.mode === 'ignore') {
      note('Restore this mask in the edit stack first.'); return;
    }
    selected = name; onSelection?.(); if (!sourceMode() || mode === 'crop') setMode('select');
    sync(); paintSelection();
    const object = objects.find(o => o.name === name);
    note(object && object.found !== false ? nice(object.label || object.name) + ' selected. Adjust it or refine its outline.' : 'This object was not found. Choose another detected object.');
  }
  function objectPanel() {
    ui.objectNote = el('p', { class: 'fine', role: 'status' }, 'Objects appear after the first preview.');
    ui.objectModeNote = el('p', { class: 'fine', hidden: true });
    ui.setup = button('Set up object selection', () => openSettings('setup'), { class: 'line', hidden: true });
    ui.objectName = el('input', { id: 'find_object', type: 'text', maxLength: 120, placeholder: 'e.g. jacket or bouquet', autocomplete: 'off' });
    const find = el('form', { class: 'editor-find-object', on: { submit: event => {
      event.preventDefault(); const raw = ui.objectName.value, name = raw.trim().toLowerCase().replace(/\s+/g, ' ');
      if (!name || name.length > 120 || /[\x00-\x1f\x7f]/.test(raw) || /^(global|__proto__|constructor|prototype)$/.test(name) || /^(mark:|place:)/.test(name)) {
        note('Use a short object name such as jacket or bouquet. Global, mark and place commands are not object names.'); ui.objectName.focus(); return;
      }
      const known = objects.find(o => o.name === name);
      if (known) {
        if (known.found !== false) choose(name);
        else if (getPhoto(path).mask_refinements?.[name]?.at(-1)?.mode === 'ignore')
          note('Restore this mask in the edit stack first.');
        else retry(known);
        return;
      }
      const photo = getPhoto(path), regions = { ...(photo.region_settings || {}) };
      try { checkStepCapacity({ ...photo, region_settings: { ...regions, [name]: {} } }, photo.edit_steps || []); }
      catch (error) { note(error.message); return; }
      selected = name; finding = name; if (!Object.hasOwn(regions, name)) regions[name] = {};
      updatePhoto(path, { region_settings: regions }); setMode('select'); ui.objectName.value = name;
      note('Finding ' + name + ' in this photo…');
      refresh();
    } } }, el('label', { htmlFor: 'find_object' }, 'Find an object'), el('div', { class: 'editor-find-row' }, ui.objectName, el('button', { type: 'submit', class: 'line' }, 'Find')));
    ui.draw = button('Draw an oval selection', () => {
      setMode('mark'); note('Drag across the area, then describe the change below the photo.');
    }, {class:'line', hidden:true});
    ui.objectList = el('div', { class: 'editor-object-list', role: 'group', 'aria-label': 'Detected objects' });
    ui.select = button('Choose in photo', () => setMode(mode === 'select' ? 'none' : 'select'), { class: 'line', 'aria-pressed': 'false' });
    ui.add = button('Add to selection', () => setMode('add'), { class: 'line', disabled: true, 'aria-pressed': 'false' });
    ui.subtract = button('Subtract', () => setMode('subtract'), { class: 'line', disabled: true, 'aria-pressed': 'false' });
    ui.maskOnly = el('input', {type:'checkbox', on:{change:paintSelection}});
    ui.showAll = button('Show all', () => onMasks?.(), { class: 'line', 'aria-pressed': 'false' });
    ui.regionInfo = el('div', { class: 'editor-region-info' });
    ui.radius = el('input', { type: 'range', min: .002, max: .2, step: .002, value: .035, 'aria-label': 'Brush size' });
    ui.radiusValue = el('output', { class: 'num' });
    showRadius();
    ui.radius.addEventListener('input', showRadius);
    ui.regionSliders = el('div', { class: 'sliders' });
    ui.regionTitle = el('h3', null, 'Choose an object');
    ui.regionControls = {};
    ui.deselect = button('Deselect', deselect, {class:'line', disabled:true});
    ui.ignore = button('Ignore mask', () => { if (selected) ignore(selected,true); },
      {class:'line', disabled:true, title:'Exclude a mistaken selection from this edit. The share check still considers it.'});
    const reset = button('Reset this object', () => {
      if (!selected) return; const p = getPhoto(path), regions = { ...(p.region_settings || {}) }, masks = { ...(p.mask_refinements || {}) };
      delete regions[selected]; delete masks[selected]; selected = finding = ''; updatePhoto(path, { region_settings: regions, mask_refinements: masks });
    }, { class: 'link' });
    ui.objectSection = el('section', { class: 'editor-tool' }, ui.objectNote, ui.objectModeNote, ui.setup,
      button('Select and mask…', () => editMask(), {class:'line', title:'Pick an individual object, draw and reuse masks'}),
      find, ui.select, ui.draw,
      el('div', {class:'editor-history'}, ui.deselect, ui.ignore), ui.objectList,
      el('div', { class: 'editor-history' }, ui.showAll, el('label', {class:'check'}, ui.maskOnly, 'Mask only')),
      ui.regionTitle, ui.regionInfo, ui.regionSliders, reset,
      el('div', { class: 'editor-history' }, ui.add, ui.subtract),
      el('div', { class: 'sl' }, el('div', { class: 'row' }, el('span', null, 'Brush size'), ui.radiusValue), ui.radius),
      button('Done selecting', () => setMode('none'), { class: 'line' }),
      el('p', { class: 'fine' }, 'Brushes correct the selection on the uncropped frame. A found region is never widened by guesswork.'));
    return ui.objectSection;
  }
  async function editMask(id) {
    try {
      const { openSelections } = await import('./selections.js');
      if (alive()) await openSelections({ el, api, path, request, alive, getPhoto, updatePhoto,
        query: ui.objectName.value.trim() || selected, id });
    } catch (error) { toast(error.message); }
  }
  function showRadius() { ui.radiusValue.textContent = (+ui.radius.value * 100).toFixed(1) + '%'; }
  const markYours = (input, value) => { for (const n of [input, value]) n.classList.toggle('yours', +input.value !== 0); };
  function regionControls() {
    if (!definitions.length || ui.regionSliders.childNodes.length) return;
    for (const def of definitions) {
      const id = 'region_' + def.op, value = el('output', { class: 'num' });
      const input = el('input', { type: 'range', id, min: def.min, max: def.max, step: def.step, disabled: true, value: 0 });
      input.addEventListener('input', () => { value.textContent = valueText(def.op, +input.value); markYours(input, value); });
      input.addEventListener('change', () => {
        if (!selected) return;
        const regions = { ...(getPhoto(path).region_settings || {}) }, ops = { ...(regions[selected] || {}) };
        if (+input.value) ops[def.op] = +input.value; else delete ops[def.op];
        regions[selected] = ops;  // Empty controls still keep a requested object available for selection.
        updatePhoto(path, { region_settings: regions });
      });
      ui.regionControls[def.op] = { input, value };
      ui.regionSliders.append(el('div', { class: 'sl' }, el('div', { class: 'row' }, el('label', { htmlFor: id }, def.name || nice(def.op)), value), input));
    }
  }
  function retry(object) {
    ui.objectName.value = object.name;
    ui.objectName.focus();
    ui.objectName.select?.();
    note(nice(object.label || object.name) + ' has no mask. Type another name, then choose Find.');
  }
  function paintObjectList() {
    const expanded = new Set(Array.from(ui.objectList.querySelectorAll('details[open]'), d => d.dataset.name));
    ui.objectList.replaceChildren(); rows.clear();
    const colors = colorsOf();
    for (const object of foundObjects()) {
      const dot = el('i', { class: 'editor-dot', 'aria-hidden': 'true' });
      dot.style.backgroundColor = colors[object.name];
      const row = button('', () => choose(object.name), { class: 'line', 'aria-pressed': String(selected === object.name) });
      row.replaceChildren(dot, el('span', null, nice(object.label || object.name)), el('span', { class: 'mono' }, pct(object.coverage)));
      rows.set(object.name, row); ui.objectList.append(row);
    }
    const ignored = getPhoto(path).mask_refinements || {};
    for (const object of objects.filter(o => o.found === false && ignored[o.name]?.at(-1)?.mode !== 'ignore')) {
      const name = nice(object.label || object.name);
      const blind = unlooked(answer?.finds, object.name), reason = blind ? roughOnly(answer.finds) : missedReason(object.detection);
      ui.objectList.append(el('details', {class:'editor-missed',data:{name:object.name},open:expanded.has(object.name)},
        el('summary', null, name + (blind ? ' · not looked for' : ' · no mask')),
        el('p',{class:'fine'},reason),
        el('div',{class:'editor-history'},
          blind ? null : button('Try another name',()=>retry(object),{class:'line','aria-label':'Try another name for '+name}),
          button('Draw oval',()=>{setMode('mark');note('Drag across the area, then describe the change below the photo.');},
            {class:'line','aria-label':'Draw an oval instead of '+name}))));
    }
    const chosen = objects.find(o => o.name === selected);
    ui.draw.hidden = !((selected && chosen?.found === false) || !objects.some(o => o.found !== false));
    if (selected && chosen?.found === false && unlooked(answer?.finds, selected))
      note('Did not look for ' + nice(selected).toLowerCase() + '. ' + roughOnly(answer.finds) + ' Set up object selection, or draw an oval selection.');
    else if (selected && chosen?.found === false) note(nice(selected) + ' was not found. Try another name or draw an oval selection.');
    else if (selected && chosen?.found !== false && chosen) note(nice(selected) + ' selected. Adjust it or refine its outline.');
    else if (finding) note('Finding ' + finding + ' in this photo…');
    else if (!objects.some(o => o.found !== false)) note(usingStub()
      ? 'No rough regions were found. Set up object selection or draw an oval selection.'
      : 'No matching objects were found. Try another name or draw an oval selection.');
    else note('Choose a detected object below, or select it on the uncropped photo.');
  }
  // The selected region, from the answer on screen. `masks` is what was rendered there, the user's own changes included.
  function paintRegionInfo() {
    ui.regionInfo.replaceChildren();
    const match = foundObjects().find(o => o.name === selected);
    if (!match) return;
    if (!usingStub() && Number.isFinite(match.detection?.score))
      ui.regionInfo.append(el('p', {class:'fine'}, 'Detector score ' + match.detection.score.toFixed(3)
        + ' · Current mask ' + pct(match.coverage) + ' of the photo'));
    const result = answer?.result || {}, lum = list => (list || []).find(r => r.name === selected)?.lum;
    const before = lum(result.region_stats), after = lum(result.post_region_stats);
    if (Number.isFinite(before) && Number.isFinite(after))
      ui.regionInfo.append(el('p', { class: 'mono' }, 'Brightness ' + before.toFixed(2) + ' → ' + after.toFixed(2)));
    const done = (result.masks || []).filter(m => m.target === selected).flatMap(m => Object.entries(m.ops || {})).filter(([, x]) => typeof x === 'number' && x !== 0);
    if (done.length) {
      ui.regionInfo.append(el('h3', null, 'What AutoEdit did here'), el('ul', { class: 'editor-set num' },
        ...done.map(([op, x]) => el('li', null, (definitions.find(d => d.op === op)?.name || opName(op)) + ' ' + valueText(op, x)))));
      if ((result.adjustments || []).some(a => a.target === selected && a.scope !== 'look'))
        ui.regionInfo.append(el('p', { class: 'fine' }, 'Includes your changes here.'));
    }
    const said = (answer?.walkthrough || []).filter(w => w.target === selected).flatMap(w => w.sources || []);
    if (said.length) ui.regionInfo.append(el('h3', null, 'Your change'), ...said.map(text => el('p', null, el('q', null, text))));
  }
  function sync() {
    if (!ui.objectList) return;
    changes.sync(previewSignature === photoSignature() ? answer : null);
    ui.consent.checked = !!assistantOptions().allow_cloud; if (globalThis.document?.activeElement !== ui.key) ui.key.value = assistantOptions().api_key || '';   // not under the typing
    paintAsk();
    const p = getPhoto(path), found = objects.some(o => o.name === selected && o.found !== false);
    ui.deselect.disabled = !selected;
    ui.ignore.disabled = !found;
    ui.ignore.textContent = found ? 'Ignore ' + nice(selected) + ' mask' : 'Ignore mask';
    ui.select.setAttribute('aria-pressed', String(mode === 'select'));
    for (const [name, control] of [['add', ui.add], ['subtract', ui.subtract]]) { control.disabled = !found; control.setAttribute('aria-pressed', String(mode === name)); }
    ui.regionTitle.textContent = selected ? nice(selected) : 'Choose an object';
    for (const [op, controls] of Object.entries(ui.regionControls)) {
      controls.input.disabled = !found; controls.input.value = (p.region_settings || {})[selected]?.[op] || 0;
      controls.value.textContent = valueText(op, +controls.input.value); controls.input.setAttribute('aria-valuetext', controls.value.textContent);
      markYours(controls.input, controls.value);
    }
    for (const [name, row] of rows) row.setAttribute('aria-pressed', String(name === selected));
    paintRegionInfo();
    const geo = currentGeometry(); ui.angle.value = geo.angle || 0; ui.angleValue.textContent = Number(geo.angle || 0).toFixed(1) + '°';
    const box = geo.crop || [0, 0, 1, 1];
    ui.cropNumbers.forEach((input, i) => { input.value = Math.round(box[i] * 1000) / 10; });
    if (proposal && photoSignature() !== proposalSignature) { proposal = null; ui.proposal.replaceChildren(); ui.assistStatus.textContent = 'The photo changed. Ask again for a suggestion based on this edit.'; }
    if (appliedSuggestion && photoSignature() === appliedSuggestion.before) ui.assistStatus.textContent = 'Suggestion undone. Your previous edit is restored.';
    else if (appliedSuggestion && photoSignature() === appliedSuggestion.after) ui.assistStatus.textContent = 'Applied to Your changes.';
    paintSelection();
  }
  async function decodeMask(alpha) {
    const image = new Image();
    try {
      image.src = alpha; await image.decode();
      const canvas = document.createElement('canvas'); canvas.width = image.naturalWidth; canvas.height = image.naturalHeight;
      const context = canvas.getContext('2d', { willReadFrequently: true }); context.drawImage(image, 0, 0);
      const pixels = context.getImageData(0, 0, canvas.width, canvas.height).data;
      const mask = { width: canvas.width, height: canvas.height, pixels, image, center: regionPin(pixels, canvas.width, canvas.height) };
      mask.contour = trace(mask);
      return mask;
    } catch (_) { return null; /* The keyboard list remains available when a mask image cannot be decoded. */ }
  }
  async function outlineRegions(names, overlays = []) {
    const generation = ++stepGeneration, masks = [];
    stepColors = regionColors(overlays.map(o => o.name));
    if (stepMasks.length) { stepMasks = []; paintSelection(); }
    for (const o of overlays.filter(o => names.includes(o.name) && IMAGE.test(o.alpha || ''))) {
      const mask = await decodeMask(o.alpha);
      if (mask) masks.push({ ...mask, name: o.name });
    }
    if (masks.length && active() && generation === stepGeneration) { stepMasks = masks; paintSelection(); }
  }
  async function decodeObjects(list, generation) {
    const masks = new Map();
    for (const object of list) {
      if (!active() || generation !== decodeGeneration) return;
      if (!IMAGE.test(object.alpha || '') || object.found === false) continue;
      const mask = await decodeMask(object.alpha);
      if (mask) masks.set(object.name, mask);
    }
    if (active() && generation === decodeGeneration) { decoded = masks; paintPins(); paintSelection(); }
  }
  function acceptPreview(j) {
    if (!active()) return;
    previewSignature = photoSignature();
    answer = j; sourceReady = j.coordinate_space === 'source' && displayed();
    definitions = j.editor?.sliders || definitions;
    objects = Array.isArray(j.objects) ? j.objects : [];
    if (finding && Object.hasOwn(getPhoto(path).region_settings || {}, finding)) {
      if (!objects.some(o => o.name === finding)) objects.push({ name: finding, label: finding, found: false });
      finding = '';
    }
    const stub = usingStub();
    ui.objectModeNote.hidden = ui.setup.hidden = !stub; ui.objectModeNote.textContent = stub ? 'These are rough regions. Precise outlines, and things you name, need SAM 3 on this computer.' : '';
    regionControls(); paintObjectList(); sync();
    decodeObjects(objects, ++decodeGeneration);
    if (sourceMode() && !sourceReady) note('Opening the uncropped photo…');
  }
  function point(event) {
    const rect = frame.getBoundingClientRect(); if (!rect.width || !rect.height) return null;
    return [round(clamp((event.clientX - rect.left) / rect.width, 0, 1)), round(clamp((event.clientY - rect.top) / rect.height, 0, 1))];
  }
  function hit(point) {
    for (const object of objects) {
      const mask = decoded.get(object.name); if (!mask) continue;
      const x = Math.min(mask.width - 1, Math.floor(point[0] * mask.width)), y = Math.min(mask.height - 1, Math.floor(point[1] * mask.height));
      if (mask.pixels[(y * mask.width + x) * 4 + 3] > 32) return object.name;
    }
    return '';
  }
  function clearBrush() { const ctx = brush.getContext('2d'); if (ctx) ctx.clearRect(0, 0, brush.width, brush.height); }
  function paintStroke() {
    if (!stroke) return;
    const rect = frame.getBoundingClientRect(); brush.width = Math.max(1, Math.round(rect.width)); brush.height = Math.max(1, Math.round(rect.height));
    const context = brush.getContext('2d'); context.lineWidth = stroke.radius * Math.min(brush.width, brush.height) * 2;
    context.strokeStyle = stroke.mode === 'add' ? '#54b47aaa' : '#db806faa'; context.lineCap = context.lineJoin = 'round';
    context.beginPath(); const first = stroke.points[0]; context.moveTo(first[0] * brush.width, first[1] * brush.height);
    for (const p of stroke.points) context.lineTo(p[0] * brush.width, p[1] * brush.height);
    if (stroke.points.length === 1) context.lineTo(first[0] * brush.width + .01, first[1] * brush.height); context.stroke();
  }
  function completeStroke() {
    if (!stroke) return;
    const refinements = { ...(getPhoto(path).mask_refinements || {}) }, current = refinements[selected] || [];
    if (current.at(-1)?.mode === 'ignore') { stroke = null; clearBrush(); return; }
    const allStrokes = Object.values(refinements).flat(), total = allStrokes.reduce((n, s) => n + (s.points?.length || 0), 0);
    if (current.length >= 100 || allStrokes.length >= 256 || new Set([...Object.keys(refinements), selected]).size > 32 || total + stroke.points.length > 8192) { note('This photo reached the brush limit. Undo or reset an object before adding more strokes.'); stroke = null; clearBrush(); return; }
    refinements[selected] = [...current, stroke]; stroke = null; clearBrush(); updatePhoto(path, { mask_refinements: refinements });
  }
  function paintCrop() {
    if (mode !== 'crop' || !sourceReady) { crop.hidden = true; return; }
    const box = cropDraft || currentGeometry().crop || [0, 0, 1, 1]; crop.hidden = false;
    Object.assign(crop.style, { left: box[0] * 100 + '%', top: box[1] * 100 + '%', width: (box[2] - box[0]) * 100 + '%', height: (box[3] - box[1]) * 100 + '%' });
  }
  function normalizedAspect() {
    const source = answer && answer.source, ratio = source ? source.width / source.height : frame.clientWidth / frame.clientHeight;
    return aspect ? aspect / ratio : 0;
  }
  function drawnCrop(start, end) {
    let width = Math.abs(end[0] - start[0]), height = Math.abs(end[1] - start[1]);
    const ratio = normalizedAspect(); if (ratio) { if (width / Math.max(height, .0001) > ratio) width = height * ratio; else height = width / ratio; }
    return [end[0] < start[0] ? start[0] - width : start[0], end[1] < start[1] ? start[1] - height : start[1],
      end[0] < start[0] ? start[0] : start[0] + width, end[1] < start[1] ? start[1] : start[1] + height].map(round);
  }
  function commitCrop(box) {
    if (!box || box[2] - box[0] < .02 || box[3] - box[1] < .02) { ui.cropNote.textContent = 'Keep both sides of the crop at least 2% of the photo.'; return; }
    updatePhoto(path, { photo_geometry: { ...currentGeometry(), crop: box.map(round) } });
    ui.cropNote.textContent = 'Crop saved in the project. Preview framing to see the final edges.';
  }
  function framingPanel() {
    ui.cropNote = el('p', { class: 'fine', role: 'status' });
    ui.aspect = el('select', { id: 'crop_aspect', on: { change: e => {
      aspect = +e.target.value;
      if (aspect) {
        const old = currentGeometry().crop || [0, 0, 1, 1], ratio = normalizedAspect();
        let w = old[2] - old[0], h = old[3] - old[1]; if (w / h > ratio) w = h * ratio; else h = w / ratio;
        const cx = (old[0] + old[2]) / 2, cy = (old[1] + old[3]) / 2; commitCrop([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2]);
      }
    } } }, ...[['0', 'Free'], ['1', 'Square'], [String(4 / 3), '4:3'], ['1.5', '3:2'], [String(16 / 9), '16:9'], ['.8', '4:5 portrait'], [String(9 / 16), '9:16 portrait']].map(([value, name]) => el('option', { value }, name)));
    ui.angle = el('input', { id: 'crop_angle', type: 'range', min: -15, max: 15, step: .1, value: 0 });
    ui.angleValue = el('output', { class: 'num' }, '0.0°');
    ui.angle.addEventListener('input', () => { ui.angleValue.textContent = Number(ui.angle.value).toFixed(1) + '°'; });
    ui.angle.addEventListener('change', () => updatePhoto(path, { photo_geometry: { ...currentGeometry(), angle: +ui.angle.value } }));
    ui.cropNumbers = ['Left', 'Top', 'Right', 'Bottom'].map((name, i) => el('input', { type: 'number', min: 0, max: 100, step: .1, value: i < 2 ? 0 : 100, 'aria-label': name + ' crop edge in percent',
      on: { change: () => { const values = ui.cropNumbers.map(n => +n.value / 100); if (values.every(Number.isFinite) && values.every(n => n >= 0 && n <= 1)) commitCrop(values); else sync(); } } }));
    return el('section', { class: 'editor-tool' }, el('h3', null, 'Crop & straighten'),
      el('label', { htmlFor: 'crop_aspect' }, 'Aspect'), ui.aspect,
      button('Draw crop on photo', () => setMode('crop'), { class: 'line' }), ui.cropNote,
      el('h3', null, 'Edges, in percent of the frame'),
      el('div', { class: 'editor-crop-edges' }, ...ui.cropNumbers.map((input, i) => el('label', null, ['Left %', 'Top %', 'Right %', 'Bottom %'][i], input))),
      el('div', { class: 'sl' }, el('div', { class: 'row' }, el('label', { htmlFor: 'crop_angle' }, 'Angle'), ui.angleValue), ui.angle),
      el('div', { class: 'editor-history' }, button('Preview framing', () => setMode('none'), { class: 'line' }),
        button('Reset framing', () => { updatePhoto(path, { photo_geometry: undefined }); ui.aspect.value = '0'; aspect = 0; setMode('none'); }, { class: 'link' })),
      el('p', { class: 'fine' }, 'Rotation trims the edges that have no picture. It does not fill them in.'),
      el('p', { class: 'fine' }, 'Fine-tune has its own crop, for that stage only.'));
  }
  function stop(event) { event.preventDefault(); event.stopImmediatePropagation(); }
  function down(event) {
    if (frame.dataset.inspect || event.button !== 0 || ['none', 'mark', 'neutral'].includes(mode) || event.target.closest?.('.editor-pin')) return;
    stop(event); if (!sameView()) { note('Wait for the current view before placing a selection.'); return; }
    const p = point(event); if (!p) return;
    if (mode === 'select') { const name = hit(p); if (name) choose(name); else note(decoded.size ? 'No detected object at this point. Choose from the list or try another area.' : 'The masks are still loading. You can select an object from the list.'); }
    else if (mode === 'detail') openDetail(p);
    else if (mode === 'crop') { cropStart = p; cropDraft = [p[0], p[1], p[0], p[1]]; frame.setPointerCapture(event.pointerId); }
    else if (selected && objects.some(o => o.name === selected && o.found !== false)) { stroke = { mode, radius: +ui.radius.value, points: [p] }; frame.setPointerCapture(event.pointerId); paintStroke(); }
  }
  function move(event) {
    if (!stroke && !cropStart) return; stop(event); const p = point(event); if (!p) return;
    if (cropStart) { cropDraft = drawnCrop(cropStart, p); paintCrop(); }
    else if (stroke.points.length < 512 && Math.hypot(p[0] - stroke.points.at(-1)[0], p[1] - stroke.points.at(-1)[1]) > .001) { stroke.points.push(p); paintStroke(); }
  }
  function up(event) {
    if (!stroke && !cropStart) return; stop(event);
    if (stroke) completeStroke();
    if (cropStart) { const box = cropDraft; cropStart = cropDraft = null; commitCrop(box); paintCrop(); }
  }
  function cancel() { stroke = cropStart = cropDraft = null; clearBrush(); paintCrop(); }
  function keys(event) {
    if (frame.dataset.inspect || event.target !== frame || ['none', 'mark', 'neutral'].includes(mode)) return;
    if (event.key === 'Escape') { stop(event); cancel(); setMode('none'); return; }
    const delta = { ArrowLeft: [-.01, 0], ArrowRight: [.01, 0], ArrowUp: [0, -.01], ArrowDown: [0, .01] }[event.key];
    if (mode === 'crop' && delta) {
      stop(event); const box = [...(currentGeometry().crop || [.1, .1, .9, .9])];
      if (event.shiftKey) { box[2] = clamp(box[2] + delta[0], box[0] + .02, 1); box[3] = clamp(box[3] + delta[1], box[1] + .02, 1); }
      else { const dx = clamp(delta[0], -box[0], 1 - box[2]), dy = clamp(delta[1], -box[1], 1 - box[3]); box[0] += dx; box[2] += dx; box[1] += dy; box[3] += dy; }
      commitCrop(box); return;
    }
    if (mode === 'select' && delta && objects.length) {
      stop(event); const found = objects.filter(o => o.found !== false), direction = delta[0] + delta[1] > 0 ? 1 : -1;
      if (found.length) choose(found[(Math.max(0, found.findIndex(o => o.name === selected)) + direction + found.length) % found.length].name);
    }
    if (event.key === 'Enter' && mode === 'crop') { stop(event); setMode('none'); }
    else if (event.key === 'Enter' && mode === 'detail') { stop(event); openDetail([.5, .5]); }
  }
  function openDetail(center = [.5, .5]) {
    if (mode !== 'detail') setMode('detail');
    const bodyRequest = request();
    openSheet('Native detail · 100%', (body) => {
      const status = el('p', { class: 'fine', role: 'status' }, 'Rendering full-resolution detail locally…');
      const before = el('img', { alt: 'Original native pixels' }), after = el('img', { alt: 'Edited native pixels' });
      const inputs = center.map((n, i) => el('input', { type: 'number', min: 0, max: 100, step: 1, value: Math.round(n * 100), 'aria-label': (i ? 'Vertical' : 'Horizontal') + ' detail position in percent' }));
      const update = button('Inspect this area', () => render(), { class: 'line' });
      let controller;
      const render = async () => {
        if (controller) controller.abort(); controller = nativeController = new AbortController(); const current = controller;
        const [x, y] = inputs.map(n => +n.value / 100);
        if (![x, y].every(n => Number.isFinite(n) && n >= 0 && n <= 1)) { status.textContent = 'Choose positions between 0 and 100%.'; return; }
        status.textContent = 'Rendering full-resolution detail locally…'; update.disabled = true;
        try {
          const j = await api('/detail', { ...bodyRequest, decider: 'rules', allow_cloud: false, x, y, size: 512 }, { signal: current.signal });
          if (!active() || current !== controller || !body.isConnected) return;
          if (j.scale !== 1 || !IMAGE.test(j.before || '') || !IMAGE.test(j.after || '')) throw new Error('The server did not return native-resolution detail.');
          before.src = j.before; after.src = j.after;
          status.textContent = `${j.crop.width} × ${j.crop.height} native pixels from ${j.full.width} × ${j.full.height}. One image pixel equals one displayed pixel; scroll each pane to inspect its edges.`;
        } catch (e) { if (e.name !== 'AbortError' && active() && current === controller) status.textContent = e.message; }
        finally { if (current === controller) update.disabled = false; }
      };
      body.append(status,
        el('div', { class: 'editor-detail-position' }, el('label', null, 'Across %', inputs[0]), el('label', null, 'Down %', inputs[1]), update),
        el('div', { class: 'editor-native-grid' }, el('section', null, el('h3', null, 'Original'), el('div', { class: 'editor-native-crop' }, before)),
          el('section', null, el('h3', null, 'Edited'), el('div', { class: 'editor-native-crop' }, after))));
      document.getElementById('sheet').addEventListener('close', () => controller?.abort(), { once: true }); render();
    });
  }
  function showProposal(response) {
    proposal = response;
    const selected = new Set(response.proposal.changes.map((_, i) => i));
    const apply = button('Apply selected', () => {
      if (!active() || proposal !== response || !selected.size) return;
      if (photoSignature() !== proposalSignature) {
        proposal = null; ui.proposal.replaceChildren();
        ui.assistStatus.textContent = 'Your edit changed. Ask again before applying.'; return;
      }
      let steps;
      try { steps = selectedChanges(getPhoto(path), response, selected); }
      catch (error) { ui.assistStatus.textContent = error.message; return; }
      const before = proposalSignature;
      proposal = null; appliedSuggestion = null;
      updatePhoto(path, { edit_steps: steps, local_only: true });
      appliedSuggestion = { before, after: photoSignature() };
      ui.assistStatus.textContent = 'Applied to Your changes.'; ui.proposal.replaceChildren();
    }, { class: 'primary', disabled: !selected.size });
    const rows = response.proposal.changes.map((change, index) => {
      const checkbox = el('input', { type: 'checkbox', checked: true, on: { change: event => {
        if (event.target.checked) selected.add(index); else selected.delete(index);
        apply.disabled = selected.size === 0;
      } } });
      const target = change.target === 'photo' ? 'Whole photo' : nice(change.target);
      const offsets = Object.entries(change.ops).map(([op, value]) =>
        (definitions.find(def => def.op === op)?.name || opName(op)) + ' ' + valueText(op, value));
      return el('li', null, el('label', { class: 'check' }, checkbox, change.label),
        el('small', null, target + ' · ' + offsets.join(', ')), change.why ? el('p', { class: 'fine' }, change.why) : null);
    });
    const dismiss = button('Dismiss', () => {
      proposal = null; ui.proposal.replaceChildren(); ui.assistStatus.textContent = 'Suggestion dismissed.';
    }, { class: 'line' });
    ui.proposal.append(el('p', null, response.proposal.explanation), el('ul', { class: 'editor-proposal-list' }, ...rows),
      el('div', { class: 'editor-history' }, apply, dismiss));
  }
  // Ask needs the tick and a key: one typed this session, or the server's own.
  function paintAsk() {
    const missing = [ui.consent.checked ? '' : 'tick the box above', assistantOptions().api_key || serverKey ? '' : 'add a Gemini API key'].filter(Boolean);
    ui.ask.disabled = asking || !!missing.length;
    ui.missing.hidden = !missing.length; ui.missing.textContent = missing.length ? 'To ask, ' + missing.join(' and ') + '.' : '';
  }
  function assistPanel() {
    const style = el('select', {id:'gemini-brief'}, el('option', {value:'standard'}, 'Simple'));
    const key = el('input', {id:'gemini-session-key', type:'password', autocomplete:'off',
      value:assistantOptions().api_key || '', on:{input:e => { setAssistantKey(e.target.value); paintAsk(); }}});
    ui.key = key;
    let catalogLoaded = false;
    const catalog = () => {
      if (catalogLoaded) return;
      catalogLoaded = true;
      api('/ai-edits').then(({styles,has_server_key}) => {
        if (!active()) return;
        style.replaceChildren(...styles.map(s => el('option', {value:s.id}, s.label)));
        key.placeholder = has_server_key ? 'Server key available' : 'Gemini API key';
        serverKey = !!has_server_key; paintAsk();
      }).catch(() => {catalogLoaded = false;});
    };
    style.addEventListener('focus', catalog);
    ui.assistPrompt = el('textarea', { id: 'assist_prompt', rows: 3, maxLength: 1200, placeholder: 'e.g. Keep the snow natural and warm the foreground', 'aria-label': 'Describe the edit you want' });
    ui.consent = el('input', { type: 'checkbox', checked: !!assistantOptions().allow_cloud, on: { change: e => { setAssistantConsent(e.target.checked); paintAsk(); } } });
    ui.missing = el('p', { class: 'fine' }, 'To ask, tick the box above and add a Gemini API key.');
    ui.assistStatus = el('p', { class: 'fine', role: 'status' }); ui.proposal = el('div', { class: 'editor-proposal' });
    ui.ask = button('Ask for suggestions', async () => {
      const prompt = ui.assistPrompt.value.trim();
      if (!ui.consent.checked) { ui.assistStatus.textContent = 'Allow the small preview to be sent before asking Gemini. Local controls remain available.'; return; }
      if (assistController) assistController.abort(); const controller = assistController = new AbortController();
      const settings = assistantOptions(), start = photoSignature(); asking = true; paintAsk(); ui.assistStatus.textContent = 'Asking Gemini for proposed adjustments…'; proposal = null; appliedSuggestion = null; ui.proposal.replaceChildren();
      try {
        const j = await api('/assist', { ...request(), assist_prompt: prompt, assist_style:style.value || 'standard', allow_cloud: true,
          ...(settings.api_key ? { gemini_api_key: settings.api_key } : {}) }, { signal: controller.signal });
        if (!active() || controller !== assistController) return;
        if (j.status !== 'ok' || !j.proposal) { ui.assistStatus.textContent = j.message || 'Gemini could not suggest changes. Your local edit is unchanged.'; return; }
        if (photoSignature() !== start) { ui.assistStatus.textContent = 'Your edit changed while Gemini was working. Ask again for the latest version.'; return; }
        proposalSignature = start; ui.assistStatus.textContent = 'Select the changes you want to apply.';
        showProposal(j);
      } catch (e) { if (e.name !== 'AbortError' && active() && controller === assistController) ui.assistStatus.textContent = e.message; }
      finally { if (active() && controller === assistController) { asking = false; paintAsk(); } }
    }, { class: 'line', disabled: true });
    catalog();
    const ask = el('section', { class: 'editor-tool' }, el('h3', null, '☁ Ask Gemini'),
      el('p', { class: 'fine' }, 'Sent: a stripped preview of at most 512 pixels, your typed direction and the chosen brief, the names of the objects found, and numbers about the edit.'),
      el('p', { class: 'fine' }, 'Never sent: full-resolution photos, paths, project data, the photo’s metadata.'),
      el('p', { class: 'fine' }, 'A failure leaves your edit as it is.'),
      el('label',{htmlFor:'gemini-brief'},'Photographic brief'), style,
      el('label',{htmlFor:'assist_prompt'},'Your direction (optional)'), ui.assistPrompt,
      el('label',{htmlFor:'gemini-session-key'},'Gemini API key'), key,
      el('label', { class: 'check' }, ui.consent, ' Send a small preview and editing measurements to Gemini when I ask, for this session'), ui.ask, ui.missing, ui.assistStatus, ui.proposal);
    return el('div', null, ask, generateSection({ el, tools: runTool, path, getOptions: request, getKey: () => assistantOptions().api_key || '',
      onKey: fn => key.addEventListener('input', fn), exportDir, show: showOnStage }));
  }
  // A generated picture over the stage, fitted, with its caption and a way back. null removes it.
  function showOnStage(url, caption, alt) {
    ui.stage?.remove(); ui.stage = null;
    if (!url) return;
    const back = button('Back to your edit', () => showOnStage(null), { class: 'line' });
    ui.stage = el('figure', { class: 'generate-stage' }, el('img', { src: url, alt }), el('figcaption', null, caption, ' ', back));
    frame.append(ui.stage);
  }

  const panels = [changes.panel, objectPanel(), framingPanel(), assistPanel()];
  ui.sourceNote = el('p', { class: 'fine editor-source-note', role: 'status' });
  for (const [name, fn] of [['pointerdown', down], ['pointermove', move], ['pointerup', up], ['pointercancel', cancel], ['keydown', keys]]) frame.addEventListener(name, fn, true);
  const resized = typeof ResizeObserver === 'function' ? new ResizeObserver(() => paintSelection()) : null;
  resized?.observe(frame);
  return {
    panels, sourceNote: ui.sourceNote, acceptPreview, sync, setMode, sourceMode, outlineRegions,
    get selected() { return selected; }, choose, deselect, ignore, checkStepCapacity,
    swapBrush() {
      if (mode === 'add' || mode === 'subtract') setMode(mode === 'add' ? 'subtract' : 'add');
    },
    get drawing() { return !!(stroke || cropStart); },
    startBrush(next) {
      if (ui.add.disabled) {
        setMode('select');
        note('Select a detected region before using a brush.');
        return;
      }
      setMode(next);
      ui.radius.scrollIntoView({ block: 'nearest' });
    },
    resizeBrush(direction) {
      if (mode !== 'add' && mode !== 'subtract') return;
      ui.radius.value = clamp(round(+ui.radius.value + direction * 3 * ui.radius.step), +ui.radius.min, +ui.radius.max);
      showRadius();
    },
    showMasks(on, open) { showAll = !!on; regionsOpen = !!open; ui.showAll.setAttribute('aria-pressed', String(showAll)); paintSelection(); },
    editMask,
    openObjects() {
      setMode('select');
      ui.objectName.focus({ preventScroll: true }); ui.objectSection.scrollIntoView({ block: 'nearest' });
    },
    imageReady() { sourceReady = !!answer && answer.coordinate_space === 'source' && displayed(); paintSelection(); if (sourceReady) paintObjectList(); },
    get mode() { return mode; }, get ready() { return !sourceMode() || sourceReady; },
    detailButton: () => button('Native detail', () => openDetail(), { class: 'line', title: 'Inspect matched original and edited pixels at native resolution' }),
    dispose() {
      disposed = true; ui.stage?.remove(); decodeGeneration++; resized?.disconnect(); nativeController?.abort(); assistController?.abort();
      for (const [name, fn] of [['pointerdown', down], ['pointermove', move], ['pointerup', up], ['pointercancel', cancel], ['keydown', keys]]) frame.removeEventListener(name, fn, true);
    },
  };
}

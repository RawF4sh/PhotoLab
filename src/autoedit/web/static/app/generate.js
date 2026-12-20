// "Generate a new version" (F152): Gemini makes a picture from the photo's edit, then AutoEdit carries it
// onto the full-size photo on this computer. All dependencies are injected so this runs without the page.
// The last result of each photo is kept in memory only; the key and the tick are never kept here.
const MAX_PROMPT = 12000;
const runs = new Map();            // photo path -> last answer of `generate` / `generate_transfer`
// The server's reasons for refusing before anything is sent; any other failure may have reached Google.
const NOT_SENT = ['opencv', 'consent', 'missing_key', 'invalid_prompt', 'invalid_image', 'budget'];
let remaining = null, limit = 10;  // generations left in this app session, as the server last said

const VIEWS = [['edit', 'Your edit', 'Your edit'], ['generated', "Gemini's picture", "Gemini's picture, as Gemini made it"],
  ['transferred', 'Full-size transfer', 'Full-size transfer: the change carried onto your photo']];

// deps: el, tools(name, body, onLog), path, getOptions() (the photo's request), getKey() (the typed key),
// onKey(fn) (calls fn when the typed key changes), exportDir() (where saved copies go), show(url|null, caption, alt) (a picture over the stage; null removes it)
export function generateSection({ el, tools, path, getOptions, getKey, onKey, exportDir, show }) {
  const ui = {};
  let busy = false, available = true, view = 'edit', n = 0;
  const button = (label, click, attrs) => el('button', { type: 'button', class: 'line', ...attrs, on: { click } }, label);
  const count = c => { if (c && typeof c.remaining_calls === 'number') { remaining = c.remaining_calls; limit = c.max_calls || limit; } };

  ui.prompt = el('textarea', { id: 'generate-prompt', rows: 3, maxLength: MAX_PROMPT, on: { input: () => paintMissing() } });
  ui.consent = el('input', { type: 'checkbox', id: 'generate-consent', on: { change: () => paintMissing() } });
  ui.left = el('p', { class: 'fine', role: 'status' });
  ui.go = button('Generate', () => generate(), { disabled: true });
  ui.missing = el('p', { class: 'fine' });
  ui.status = el('p', { class: 'fine', role: 'status' });
  ui.wait = el('p', { class: 'fine', hidden: true }, 'This can take a few minutes. A request that was sent cannot be stopped.');
  ui.result = el('div', { class: 'generate-result' });

  function missing() {
    if (remaining !== null && remaining < 1) return ['no generations are left in this session'];
    return [ui.consent.checked ? '' : 'tick the box', getKey() ? '' : 'type your Gemini API key above',
      ui.prompt.value.trim() ? '' : 'write what Gemini should change'].filter(Boolean);
  }
  function paintMissing() {
    const list = available ? missing() : [];
    ui.go.disabled = busy || !available || !!list.length;
    ui.missing.hidden = !list.length; ui.missing.textContent = list.length ? 'To generate, ' + list.join(' and ') + '.' : '';
    ui.left.textContent = remaining === null ? '' : remaining + ' of ' + limit + ' generations left in this session';
  }
  function paintAvailability() {
    ui.prompt.disabled = ui.consent.disabled = !available;
    ui.unavailable.hidden = available; paintMissing(); paintResult();
  }

  function pick(kind) {
    view = kind; const run = runs.get(path);
    const v = VIEWS.find(x => x[0] === kind);
    show(kind === 'edit' || !run ? null : '/api/v1/generate/' + run.id + '/' + kind + '?r=' + (++n), v[1], v[2]);
    for (const b of ui.views || []) b.setAttribute('aria-pressed', String(b.dataset.kind === kind));
  }
  async function save(run, kind, line) {
    try {
      const r = await tools('generate_save', { id: run.id, kind, out_dir: exportDir() });
      const parts = String(r.path || '').split(/[\\/]/);
      line.textContent = 'Saved as ' + parts.pop() + ' in ' + (parts.pop() || 'the export folder');
    } catch (e) { line.textContent = e.message; }
  }
  async function update(run, details, line) {
    line.textContent = 'Updating the transfer…';
    try { runs.set(path, await tools('generate_transfer', { id: run.id, generated_details: details }, m => { line.textContent = m; })); line.textContent = ''; view = 'edit'; show(null); }
    catch (e) { line.textContent = e.message; return; }
    paintResult();
  }

  function paintResult() {
    const run = runs.get(path);
    if (!run || run.status !== 'ok' || !available) { ui.result.replaceChildren(); ui.views = []; return; }
    const refused = run.transfer && run.transfer.status === 'refused';
    const kinds = VIEWS.filter(([k]) => !(k === 'transferred' && refused));
    ui.views = kinds.map(([k, label]) => button(label, () => pick(k), { 'aria-pressed': String(k === view), data: { kind: k } }));
    const saved = el('p', { class: 'fine', role: 'status' }), note = el('p', { class: 'fine', role: 'status' });
    const details = el('input', { type: 'checkbox', id: 'generate-details', checked: !!run.generated_details });
    ui.result.replaceChildren(...[
      refused ? el('p', { class: 'fine', role: 'status' }, run.transfer.message) : null,
      el('div', { class: 'editor-history', role: 'group', 'aria-label': 'Show a picture' }, ...ui.views),
      el('div', { class: 'editor-history' },
        refused ? null : button('Save full-size copy', () => save(run, 'transferred', saved)),
        button("Save Gemini's picture", () => save(run, 'generated', saved))), saved,
      el('label', { class: 'check', htmlFor: 'generate-details' }, details, " Use Gemini's detail"),
      el('div', { class: 'editor-history' }, button('Update the transfer', () => update(run, details.checked, note)),
        el('span', { class: 'fine' }, 'Runs on this computer and sends nothing.')), note].filter(Boolean));
  }

  async function generate() {
    if (busy || missing().length) return;
    busy = true; ui.wait.hidden = false; ui.status.textContent = 'Starting…'; paintMissing();
    let sent = true;
    try {
      const answer = await tools('generate', { ...getOptions(), prompt: ui.prompt.value, gemini_api_key: getKey(), allow_generate: true },
        m => { ui.status.textContent = m; });
      count(answer.count);
      if (answer.status === 'ok') { runs.set(path, answer); view = 'edit'; show(null); ui.status.textContent = answer.transfer?.status === 'refused' ? '' : 'Done.'; }
      else { sent = !NOT_SENT.includes(answer.reason); ui.status.textContent = answer.message || 'Gemini could not make a picture.'; }
    } catch (e) { ui.status.textContent = e.message; }
    if (sent) ui.consent.checked = false;     // each paid request is ticked by hand
    busy = false; ui.wait.hidden = true; paintMissing(); paintResult();
  }

  onKey?.(() => paintMissing());      // the key field is Ask Gemini's: typing it last must still enable Generate
  ui.unavailable = el('p', { class: 'fine', role: 'status', hidden: true }, 'Not available in this copy of AutoEdit: the full-size transfer needs OpenCV.');
  // `last`: this photo's last finished run, for a page that lost the answer (a reload, a lost connection).
  tools('generate_status', { file: path }).then(s => { available = s.available !== false; count(s.count); if (s.last && !runs.has(path)) runs.set(path, s.last); paintAvailability(); }).catch(() => {});
  paintAvailability();
  return el('section', { class: 'editor-tool generate-section' }, el('h3', null, 'Generate a new version'),
    el('p', { class: 'fine' }, 'Gemini makes a new picture from your edit. AutoEdit then carries that change onto your full-size photo on this computer.'),
    ui.unavailable,
    el('label', { htmlFor: 'generate-prompt' }, 'What should Gemini change?'), ui.prompt,
    el('label', { class: 'check', htmlFor: 'generate-consent' }, ui.consent,
      ' Send a copy of this photo, up to 2560 pixels, and my prompt to Google. One paid request on my key.'),
    ui.left, ui.go, ui.missing, ui.status, ui.wait, ui.result);
}

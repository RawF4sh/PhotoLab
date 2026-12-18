import { el, toast } from './main.js';
import { runTool } from './tools.js';

// Selection setup: the three steps to SAM 3, read from models_status. The status is read again when a job ends.
// A job outlives the sheet: it lives here, so a list built again shows it as running.
let job = null;       // { kind: 'install' | 'download', line, hadToken }, never the token itself
let outcome = null;   // { failed, kind } | { refused: 'empty' | 'token' } of the last job that ended
const views = new Set();   // { root, read, list?, forget? }: what repaints when a job ends

// Off the page views are let go; a list let go empties its token field. A list built again replaces
// the one before it: the sheet is rebuilt before its content is.
function keep(view) {
  for (const v of views) if (!v.root.isConnected) { if (v.forget) v.forget(); views.delete(v); }
  if (view) views.add(view);
}
// A closed sheet or section keeps its content on the page, unseen.
const seen = v => v.root.isConnected && !(v.root.closest && v.root.closest('dialog:not([open]), details:not([open])'));

const gb = n => (n / 1e9).toFixed(1) + ' GB';
const mb = n => (n / 1e6 >= 1000 ? gb(n) : Math.round(n / 1e6) + ' MB');
const REFUSED = {
  empty: 'Hugging Face refused the download. Accept the licence in step 2, then paste an access token of that account here.',
  token: "Hugging Face refused the download. Check that this token's account has accepted the licence in step 2 and that the whole token was pasted. If access has not been granted yet, try again later.",
};

function cardLine(m) {
  const steps = m.steps || [];
  if (m.restart) return 'Restart AutoEdit to finish the selection setup';
  if (steps.length) return 'To edit a thing you name, such as “the red jacket”, set up object selection: '
    + (steps.includes('packages') ? 'step 1 of 3, the packages' : 'step 2 of 3, the licence');
  return m.ready ? 'Object selection ready' : 'SAM 3 is installed but does not start here';
}

// An open photo asks for its edit again (photo.js): the region finder may be another one now.
const finderChanged = () => { if (typeof document !== 'undefined') document.dispatchEvent(new Event('regionfinder')); };

function startJob(kind, body) {
  job = { kind, line: kind === 'install' ? 'Starting pip…' : '', hadToken: 'token' in body };
  outcome = null;
  const ended = job;
  const note = () => views.forEach(v => { if (v.live) v.live(); });
  views.forEach(v => { if (v.repaint) v.repaint(); });
  return runTool(kind === 'install' ? 'models_install' : 'models_download', body, line => { ended.line = line; note(); })
    .then(r => { outcome = r && r.refused ? { refused: ended.hadToken ? 'token' : 'empty' } : null; return outcome ? REFUSED[outcome.refused] : null; },
      e => { outcome = { failed: e.message, kind }; return e.message; })
    .then(message => {
      job = null;
      keep();
      views.forEach(v => v.read());
      if (!message) finderChanged();
      if (![...views].some(v => v.list && seen(v))) toast(message || (kind === 'install' ? 'The SAM 3 packages are installed.' : 'The SAM 3 model is downloaded.'));
    });
}

export function setupSteps() {
  const root = el('div', { class: 'setup-steps' });
  const field = el('input', { type: 'password', id: 'hf-token', autocomplete: 'off', maxLength: 256 });
  field.spellcheck = false;   // el() skips false attributes
  let model = null, problem = '';
  const view = { root, list: true, read, forget: () => { field.value = ''; }, repaint: () => paint(),
    live: () => { if (liveLine && job) liveLine.textContent = job.line; } };
  let liveLine = null;
  keep(view);

  async function read() {
    try { model = await runTool('models_status', {}); problem = ''; } catch (e) { problem = e.message; }
    paint();
  }
  const steps = () => (model && model.steps) || [];
  const button = (key, text, onClick, disabled) =>
    el('button', { type: 'button', class: 'line', data: { key }, disabled: !!disabled, on: { click: onClick } }, text);
  const link = (href, text) => el('a', { href, target: '_blank', rel: 'noopener noreferrer' }, text);
  // Announced: what a job says as it runs and when it ends. A steady line is plain text.
  const status = (text, ...more) => el('p', { role: 'status', class: 'setup-line' }, text, ...more);
  const line = text => el('p', { class: 'setup-line' }, text);

  function packagesStep() {
    const m = model, plan = m.install || {};
    if (m.restart) return [status('Close AutoEdit and open it again to go on.')];
    if (job && job.kind === 'install') {
      liveLine = el('span', null, job.line);
      return [el('p', { role: 'status', class: 'setup-line' }, liveLine), button('install', 'Install', null, true)];
    }
    if (!steps().includes('packages')) return [line('Installed.')];
    if (plan.why === 'frozen') return [line('This build of AutoEdit cannot add packages.')];
    if (!plan.can) {
      const sentence = plan.why === 'no-pip'
        ? 'This environment has no pip, so AutoEdit cannot add the packages itself. Run this in a terminal, then open AutoEdit again:'
        : 'AutoEdit runs on a Python that other programs share, so it adds no packages there itself. Run this in a terminal, then open AutoEdit again:';
      const cmd = el('input', { type: 'text', readOnly: true, value: plan.command, class: 'setup-command', 'aria-label': 'Command to run in a terminal' });
      const note = el('span', { role: 'status' });
      return [el('p', null, sentence), cmd, button('copy', 'Copy', () => {
        const fallback = () => { cmd.select(); note.textContent = 'Selected. Press Ctrl or Cmd + C.'; };
        try { navigator.clipboard.writeText(plan.command).then(() => { note.textContent = 'Copied.'; }, fallback); } catch (e) { fallback(); }
      }), note];
    }
    const size = plan.gb != null ? `About ${plan.gb} GB on this disk.`
      : 'The size on this system has not been measured. pip names each download as it goes.';
    return [el('p', null, 'PyTorch and Transformers, from the Python package index. ' + size),
      outcome && outcome.failed && outcome.kind === 'install' ? status(outcome.failed) : null,
      button('install', 'Install', () => startJob('install', {}))];
  }

  function licenceStep() {
    if (!steps().includes('licence')) return [line('Done.')];
    return [el('p', null, "SAM 3 comes under Meta's own licence. Open its page, sign in to Hugging Face (an account is free) and accept the licence there. Only you can accept it; read it before commercial use."),
      link(model.licence_url, 'Open the licence page')];
  }

  function modelStep() {
    const m = model;
    if (!steps().includes('weights')) {
      return [line('Installed, ' + mb(m.size_bytes)), button('remove', 'Remove', async () => {
        if (!confirm('Remove the SAM 3 model from this computer?')) return;
        try { await runTool('models_remove', {}); finderChanged(); } catch (e) { toast(e.message); }
        read();
      })];
    }
    const g = m.weights_gb != null ? m.weights_gb : 3.4;
    if (job && job.kind === 'download') {
      return [status(`Downloading about ${g} GB. This can take a long while. You can close Settings and go on working.`),
        button('download', 'Download', null, true)];
    }
    const blocked = steps().includes('packages') || m.restart;
    const result = outcome && outcome.refused ? REFUSED[outcome.refused]
      : outcome && outcome.failed && outcome.kind === 'download' ? outcome.failed : '';
    return [el('p', null, `About ${g} GB from Hugging Face. Paste an access token of your account: it is used for this one download and saved nowhere. Leave the field empty if this computer is already signed in to Hugging Face. A download that stops goes on where it stopped.`),
      el('label', { htmlFor: 'hf-token' }, 'Hugging Face access token'), field,
      link(m.token_url, 'Make a token'),
      result ? status(result) : null,
      button('download', 'Download', () => {
        const t = field.value.trim(); field.value = '';   // empty before the request leaves
        startJob('download', t ? { token: t } : {});
      }, blocked)];
  }

  function paint() {
    const a = typeof document !== 'undefined' ? document.activeElement : null;
    const inside = a && root.contains && root.contains(a);
    const focusKey = inside && a.dataset ? a.dataset.key : null;
    const focusStep = inside && a.closest ? (a.closest('li') || {}).dataset?.step : null;
    liveLine = null;
    const intro = el('p', null, "Editing a thing you name needs Meta's SAM 3 model on this computer. Three steps set it up, once. Until then AutoEdit works with rough regions.");
    if (!model) { root.replaceChildren(intro, el('p', { role: 'status' }, problem || 'Reading…')); return; }
    const refused = !!(outcome && outcome.refused);
    const item = (n, title, key, body) => el('li', { class: refused && n === 2 ? 'current' : '', 'aria-current': refused && n === 2 ? 'step' : undefined, data: { step: key }, tabIndex: -1 },
      el('span', { class: 'step-number', 'aria-hidden': 'true' }, String(n)), el('div', { class: 'setup-body' }, el('strong', null, title), ...body));
    root.replaceChildren(...[intro, el('ol', null, item(1, 'Packages', 'packages', packagesStep()),
      item(2, 'Licence', 'licence', licenceStep()), item(3, 'Model', 'weights', modelStep())),
      !steps().length && !model.restart && !model.ready
        ? line('SAM 3 is installed, but it does not start on this computer. About › Check this computer says why.') : null,
    ].filter(Boolean));   // the DOM's replaceChildren writes a null as the text "null"
    if (focusKey || focusStep) {   // the focus stays in the step it was in
      const n = (focusKey && root.querySelector(`[data-key="${focusKey}"]`)) || root.querySelector(`[data-step="${focusStep}"]`);
      if (n) n.focus();
    }
  }

  paint();
  read();
  return root;
}

export function readinessCard(onSetup) {
  const detail = el('span', { role: 'status' }, 'Checking object selection…');
  const setup = el('button', { type: 'button', class: 'link', on: { click: onSetup } }, 'Selection setup');
  const card = el('div', { class: 'readiness-card' }, el('strong', null, 'Local editing ready'), detail, setup);
  const read = () => runTool('models_status', {}).then(model => {
    if (!card.isConnected) return;
    detail.textContent = cardLine(model);
    const open = !!(model.steps || []).length;   // unfinished, it looks like something to do
    setup.className = open ? 'line' : 'link'; setup.textContent = open ? 'Set up object selection' : 'Selection setup';
  }).catch(() => { if (card.isConnected) detail.textContent = 'Selection status unavailable'; });
  keep({ root: card, read });
  read();
  return card;
}

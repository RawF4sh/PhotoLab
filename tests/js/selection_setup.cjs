// Selection setup: each status of F67 section 6 as the page shows it, and a token that is kept nowhere.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const TOKEN = 'hf_' + 'Zq9'.repeat(11);
(async () => {
  const writes = [], toasts = [], calls = [], clipboard = [];
  let status, tool = {}, copyFails = false;
  function el(tag, attrs, ...kids) {
    const node = { tag, children: kids.flat().filter(c => c !== undefined && c !== null && c !== false),
      // As the DOM does: anything that is not a node becomes text, a null the text "null".
      append(...n) { this.children.push(...n.map(dom)); }, replaceChildren(...n) { this.children = n.map(dom); },
      select() { this.selected = true; }, isConnected: true };
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v === undefined || v === null || v === false) continue;
      if (k === 'on') Object.assign(node, { handlers: v }); else node[k] = v;
    }
    return node;
  }
  const dom = c => (c && typeof c === 'object' ? c : String(c));
  const text = n => typeof n === 'string' ? n : n.textContent !== undefined ? n.textContent : (n.children || []).map(text).join(' ');
  function all(n, ok, out = []) {
    if (n && typeof n === 'object') { if (ok(n)) out.push(n); (n.children || []).forEach(c => all(c, ok, out)); }
    return out;
  }
  const btn = (root, t) => all(root, n => n.tag === 'button' && text(n) === t)[0];
  const click = n => n.handlers.click();
  const flush = () => new Promise(r => setImmediate(r));
  const runTool = async (name, body, log) => {
    calls.push([name, JSON.parse(JSON.stringify(body))]);
    if (name === 'models_status') return status;
    const f = tool[name]; if (f) return f(body, log); return {};
  };
  const stores = { localStorage: { setItem: (...a) => writes.push(a), getItem: () => null },
    sessionStorage: { setItem: (...a) => writes.push(a), getItem: () => null } };
  const context = vm.createContext({ ...stores, confirm: () => true, console: { log: (...a) => writes.push(a), error: (...a) => writes.push(a) },
    navigator: { clipboard: { writeText: async t => { if (copyFails) throw new Error('no'); clipboard.push(t); } } } });
  const source = fs.readFileSync(path.resolve(__dirname, '../../src/autoedit/web/static/app/workflow.js'), 'utf8');
  const mod = new vm.SourceTextModule(source, { context });
  await mod.link(name => {
    const given = name === './main.js' ? { el, toast: m => toasts.push(m) } : { runTool };
    return new vm.SyntheticModule(Object.keys(given), function () { for (const [k, v] of Object.entries(given)) this.setExport(k, v); }, { context });
  });
  await mod.evaluate();
  const { setupSteps, readinessCard } = mod.namespace;

  const base = { cached: false, steps: ['packages', 'licence', 'weights'], restart: false, ready: false, size_bytes: 0,
    licence_url: 'https://huggingface.co/facebook/sam3', token_url: 'https://huggingface.co/settings/tokens', weights_gb: 3.4,
    install: { can: true, why: '', gb: 0.7, command: "python -m pip install 'torch>=2.4'" } };
  let open = null;   // the list in the sheet: opening it again takes the one before off the page first
  const show = async s => {
    status = s; if (open) open.isConnected = false;
    const root = open = setupSteps(); await flush();
    assert(!/\b(null|undefined|false)\b/.test(text(root)), 'no stray text: ' + text(root));
    return root;
  };

  // Can install: the size is said before any click.
  let root = await show(base);
  assert(text(root).includes('About 0.7 GB on this disk.'));
  assert(text(root).includes('About 3.4 GB from Hugging Face'));
  assert(btn(root, 'Install') && !btn(root, 'Copy'));
  assert(btn(root, 'Download').disabled, 'Download waits for step 1');
  assert(!calls.some(([n]) => n === 'models_install'));
  root = await show({ ...base, install: { ...base.install, gb: null } });
  assert(text(root).includes('The size on this system has not been measured.'));

  // Where the app may not install: the command in a read-only field and Copy, or a sentence alone.
  root = await show({ ...base, install: { can: false, why: 'shared', gb: 0.7, command: 'python -m pip install x' } });
  assert(text(root).includes('AutoEdit runs on a Python that other programs share'));
  const cmd = all(root, n => n.tag === 'input' && n.readOnly)[0];
  assert.equal(cmd.value, 'python -m pip install x'); assert(!btn(root, 'Install'));
  click(btn(root, 'Copy')); await flush();
  assert.deepEqual(clipboard, ['python -m pip install x']); assert(text(root).includes('Copied.'));
  copyFails = true; click(btn(root, 'Copy')); await flush(); copyFails = false;
  assert(cmd.selected && text(root).includes('Selected. Press Ctrl or Cmd + C.'));
  root = await show({ ...base, install: { can: false, why: 'no-pip', gb: null, command: 'uv pip install x' } });
  assert(text(root).includes('This environment has no pip')); assert(btn(root, 'Copy'));
  root = await show({ ...base, install: { can: false, why: 'frozen', gb: null, command: '' } });
  assert(text(root).includes('This build of AutoEdit cannot add packages.'));
  assert(!btn(root, 'Copy') && !btn(root, 'Install'));
  root = await show({ ...base, restart: true, steps: ['licence', 'weights'] });
  assert(text(root).includes('Close AutoEdit and open it again to go on.')); assert(btn(root, 'Download').disabled);

  // Links: from the status only, opened by the browser.
  root = await show(base);
  const links = all(root, n => n.tag === 'a');
  assert.deepEqual(links.map(l => [l.href, l.target, l.rel, text(l)]), [
    [base.licence_url, '_blank', 'noopener noreferrer', 'Open the licence page'],
    [base.token_url, '_blank', 'noopener noreferrer', 'Make a token']]);

  // Install runs, shows pip's line, and ends with a repaint.
  let release;
  tool.models_install = (b, log) => { log('Collecting torch'); return new Promise(r => { release = r; }); };
  click(btn(root, 'Install')); await flush();
  assert(text(root).includes('Collecting torch') && btn(root, 'Install').disabled);
  const typed = all(root, n => n.tag === 'input' && n.type === 'password')[0];
  typed.value = TOKEN;                                   // pasted, never sent
  const again = await show(base);                        // Settings opened again: still running
  assert(text(again).includes('Collecting torch'));
  assert.equal(typed.value, '', 'the list let go empties its token field');
  status = { ...base, steps: ['licence', 'weights'] }; release({ restart: false, replaced: [] }); await flush(); await flush();
  assert(text(again).includes('Installed.') && !btn(again, 'Download').disabled);
  assert.deepEqual(toasts, [], 'the list on the page shows the end');
  // Settings closed while it ran: the list is out of sight in the closed sheet, so a toast says the end.
  tool.models_install = async () => ({ restart: false, replaced: [] });
  root = await show(base);
  root.closest = sel => (sel.includes('dialog:not([open])') ? {} : null);
  click(btn(root, 'Install')); await flush(); await flush();
  assert.deepEqual(toasts, ['The SAM 3 packages are installed.']);
  tool.models_install = async () => { throw new Error('pip said:\nno wheel'); };
  status = base; root = await show(base); click(btn(root, 'Install')); await flush(); await flush();
  assert(text(root).includes('pip said:\nno wheel') && btn(root, 'Install'));

  // Download: the token leaves in the body only, and the field is empty before the request resolves.
  status = { ...base, steps: ['licence', 'weights'] };
  root = await show(status);
  const field = all(root, n => n.tag === 'input' && n.type === 'password')[0];
  assert.equal(field.autocomplete, 'off'); assert.equal(field.spellcheck, false); assert.equal(field.maxLength, 256);
  assert(all(root, n => n.tag === 'label' && n.htmlFor === field.id && text(n) === 'Hugging Face access token').length);
  assert(!all(root, n => n.tag === 'form').length);
  let seen, finish;
  tool.models_download = body => { seen = field.value; return new Promise(r => { finish = r; }); };
  field.value = ' ' + TOKEN + ' '; calls.length = 0;
  click(btn(root, 'Download'));
  assert.equal(field.value, ''); assert.equal(seen, '', 'field emptied before the request');
  assert.deepEqual(calls.find(([n]) => n === 'models_download')[1], { token: TOKEN });
  assert(text(root).includes('Downloading about 3.4 GB. This can take a long while.'));
  finish({ refused: true }); await flush(); await flush();
  assert(text(root).includes(REFUSED_WITH_TOKEN()) , 'refusal with a token');
  assert(!/pip|login|huggingface-cli|hf auth/.test(text(root)));
  assert(all(root, n => n['aria-current'] === 'step').length === 1 && text(all(root, n => n['aria-current'] === 'step')[0]).includes('Licence'));
  calls.length = 0; tool.models_download = async () => ({ refused: true });
  click(btn(root, 'Download')); await flush(); await flush();
  assert.deepEqual(calls.find(([n]) => n === 'models_download')[1], {}, 'no token field value: no token key');
  assert(text(root).includes('then paste an access token of that account here.'));
  assert(!/pip|login|huggingface-cli|hf auth/.test(text(root)));
  assert.equal(writes.length, 0, 'nothing written to storage or the console');
  assert(!text(root).includes(TOKEN));

  // A finished download tells an open photo that the finder changed; a refused or failed one does not (F151).
  let changed = 0;
  context.Event = class { constructor(type) { this.type = type; } };
  context.document = { activeElement: null, dispatchEvent: e => { if (e.type === 'regionfinder') changed++; } };
  click(btn(root, 'Download')); await flush(); await flush();
  assert.equal(changed, 0, 'refused');
  tool.models_download = async () => ({ path: '/weights' });
  click(btn(root, 'Download')); await flush(); await flush();
  assert.equal(changed, 1);
  // Done: the real size and Remove, which asks first.
  tool.models_remove = async () => ({});
  root = await show({ ...base, steps: [], cached: true, size_bytes: 3444996474, ready: true });
  assert(text(root).includes('Installed, 3.4 GB') && text(root).includes('Done.'));
  click(btn(root, 'Remove')); await flush();
  assert(calls.some(([n]) => n === 'models_remove')); assert.equal(changed, 2);
  root = await show({ ...base, steps: [], cached: true, size_bytes: 3444996474, ready: false });
  assert(text(root).includes('does not start on this computer'));

  // The card's four lines.
  const line = async s => { status = s; const c = readinessCard(() => {}); await flush(); return text(all(c, n => n.role === 'status')[0]); };
  assert.equal(await line({ ...base, restart: true }), 'Restart AutoEdit to finish the selection setup');
  assert.equal(await line(base), 'To edit a thing you name, such as “the red jacket”, set up object selection: step 1 of 3, the packages');
  assert.equal(await line({ ...base, steps: ['licence', 'weights'] }), 'To edit a thing you name, such as “the red jacket”, set up object selection: step 2 of 3, the licence');
  // Unfinished, the way to the setup is a button that says so; finished, a quiet link.
  const way = async s => { status = s; const c = readinessCard(() => {}); await flush(); const b = all(c, n => n.tag === 'button')[0]; return [b.className, b.textContent]; };
  assert.deepEqual(await way(base), ['line', 'Set up object selection']);
  assert.deepEqual(await way({ ...base, steps: [], ready: true }), ['link', 'Selection setup']);
  assert.equal(await line({ ...base, steps: [], ready: false }), 'SAM 3 is installed but does not start here');
  assert.equal(await line({ ...base, steps: [], ready: true }), 'Object selection ready');
  assert.equal(writes.length, 0);
  console.log('selection_setup ok');

  function REFUSED_WITH_TOKEN() { return "Check that this token's account has accepted the licence in step 2"; }
})().catch(e => { console.error(e); process.exit(1); });

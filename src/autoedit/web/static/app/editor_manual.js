// One native canvas per open photo. The local and teaching views keep their own
// preview surface so a lesson can show intermediate pixels without altering the edit.
export function createManualPanel({el, path, getStage, saveProject, onSaved, onExport, onDisplay, snapshot}) {
  const frame = el('iframe', {id:'photo-manual-adjust', class:'editor-manual-canvas', title:'Manual adjustments', inert:true});
  let active = false, ready = false, attention = false, shown = false, signature = '', opened, pending = null, waiting = null;
  const host = () => frame.contentWindow?.autoeditManual;
  const message = el('span', null, 'Opening LightCraft…');
  const retry = el('button', {type:'button', class:'line', hidden:true,
    on:{click:() => render().catch(failed)}}, 'Try again');
  const status = el('div', {class:'editor-manual-status', role:'status', hidden:true}, message, retry);
  function display(visible) {
    shown = visible;
    frame.inert = !(active && visible);
    frame.classList.toggle('visible', !frame.inert);
    frame.setAttribute('aria-hidden', String(frame.inert));
    status.hidden = !active || visible;
    onDisplay?.(visible);
  }
  function key() { return JSON.stringify(getStage()); }
  async function render() {
    if (!active || !ready) return;
    // An open that was asked for an older stage settles first; then the stage asked for now is compared with it.
    while (pending) await pending;
    const requested = key(), asked = snapshot?.();   // what this open is sent with, read when it starts
    if (requested === signature) { display(true); return; }
    display(false); retry.hidden = true; message.textContent = 'Opening LightCraft…';
    pending = (async () => {
      if (!await saveProject()) throw Error('Save the project before opening manual adjustments.');
      const {options, useAI} = JSON.parse(requested);
      const current = await host().open(path, options, useAI);
      onSaved(current.manual);
      signature = JSON.stringify({...JSON.parse(requested), manual:current.manual?.sha256 || null});
      opened = asked;
      display(true);
    })();
    try { await pending; } finally { pending = null; }
  }
  async function write() {
    try { await render(); } catch (error) { failed(error); throw error; }   // the stage could not be opened: Try again
    if (!active || !signature) throw Error('Not exported: Fine-tune was not open.');
    if (host().busy) throw Error('An editor action is already in progress.');
    const sent = opened;   // the stage's own choice: a pick made after it opened was not rendered
    const result = await host().exportPhoto();   // a failure from here on is shown by the host's own recovery view
    if (!result) throw Error('Not exported: Fine-tune returned no file. Try again.');
    await onExport(result, sent);
  }
  // Settles only when the file is written or cannot be. While LightCraft loads the export is put off; when it needs attention it is refused.
  function exportPhoto(putOff) {
    if (attention) return Promise.reject(Error(NEEDS_ATTENTION));
    if (ready) return write();
    if (!waiting) {
      waiting = {};
      waiting.promise = new Promise((resolve, reject) => Object.assign(waiting, {resolve, reject}));
    }
    putOff?.();
    return waiting.promise;
  }
  function take() { const asked = waiting; waiting = null; return asked; }
  const NEEDS_ATTENTION = 'Not exported: the Fine-tune editor needs your attention first. See Fine-tune.';
  const drop = why => take()?.reject(Error('Not exported: ' + why));
  function failed(error) {
    message.textContent = error.message || String(error);
    retry.hidden = false;
    if (active) display(false);
  }
  frame.addEventListener('manual-ready', async () => {
    ready = true; attention = false; signature = '';
    try {
      await render();
      const asked = take();
      if (asked) write().then(asked.resolve, asked.reject);
    } catch (error) { failed(error); take()?.reject(error); }
  });
  frame.addEventListener('manual-attention', () => {
    ready = false; attention = true; signature = ''; display(true);
    take()?.reject(Error(NEEDS_ATTENTION));
  });
  frame.addEventListener('manual-loading', () => { ready = false; attention = false; signature = ''; display(false); });
  frame.addEventListener('manual-saved', ({detail}) => {
    if (detail.path !== path) return;
    onSaved(detail.manual);
    if (signature) signature = JSON.stringify({...JSON.parse(signature), manual:detail.manual?.sha256 || null});
  });
  async function flush() {
    if (host().busy) throw Error('Wait for the editor action to finish.');
    await host().flush();
  }
  return {
    frame, status,
    async activate() {
      active = true; display(shown);
      if (!frame.getAttribute('src')) frame.src = '/editor/panel/';
      try { await render(); } catch (error) { failed(error); throw error; }
    },
    async save() {
      if (pending) await pending;
      if (!active || !ready || !signature || !shown) throw Error('Open Fine-tune fully before saving.');
      await flush();
    },
    async leave() {
      drop('Fine-tune was closed before it was ready.');
      if (pending) await pending.catch(() => {});
      if (ready && signature) await flush();
      active = false; display(shown);
    },
    exportPhoto, get active() { return active; }
  };
}

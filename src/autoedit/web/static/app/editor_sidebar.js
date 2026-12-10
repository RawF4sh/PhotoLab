// Tool navigation stays visible while each section uses its own part of the canvas.
const sections = [['ai','AI Edit'], ['isolate','Regions'], ['light','Light'], ['crop','Crop'], ['looks','Looks'],
  ['adjust','Fine-tune'], ['learn','Explain'], ['gemini','☁ Ask\u00a0Gemini']];   // the no-break space keeps the name on one line

export function createEditorSidebar(el, select) {
  const rail = el('nav', {class:'editor-rail', 'aria-label':'Editing tools'});
  const aside = el('aside', {class:'side editor-sidebar', 'aria-label':'Tool settings'});
  const panels = new Map();
  let active;
  function show(id) {
    active = id;
    for (const [key, {button, panel}] of panels) {
      const selected = id === key;
      button.setAttribute('aria-expanded', String(selected));
      panel.hidden = !selected;
    }
  }
  for (const [id,label] of sections) {
    const panel = el('section', {id:'editor-panel-' + id, class:'editor-section-content', 'aria-label':label});
    const button = el('button', {type:'button', class:'editor-section-tab', 'aria-controls':panel.id,
      on:{click:() => select(id)}}, label);
    panels.set(id,{button,panel});
    rail.append(button); aside.append(panel);
  }
  return {rail, aside, show, active:() => active, panel:id => panels.get(id).panel,
    button:id => panels.get(id).button};
}

// Optional rendered regression check. With Playwright and Chrome already available:
// node tests/browser/artwork.cjs. No server, network, profile or photographs required.
const assert = require('node:assert/strict');
const path = require('node:path');
const {chromium} = require('playwright');

async function exercise(browser) {
  const page = await browser.newPage({viewport:{width:320,height:780},colorScheme:'dark'});
  const errors = [];
  page.on('pageerror',error=>errors.push(error.message));
  const origin = 'http://127.0.0.1';
  const app = path.resolve(__dirname,'../../src/autoedit/web/static/app');
  await page.route('**/*', route=>{
    const url = new URL(route.request().url());
    if (url.origin!==origin) return route.abort();
    if (/^\/app\/[a-z0-9_-]+\.(html|css|js|woff2)$/.test(url.pathname))
      return route.fulfill({path:path.join(app,path.basename(url.pathname))});
    return route.fulfill({json:{}});
  });
  await page.goto(origin+'/app/index.html');
  await page.evaluate(async()=> (await import('/app/main.js')).showKeys());
  const keys=page.getByRole('dialog',{name:'Keyboard shortcuts'});
  const lookup=keys.getByRole('searchbox',{name:'Search shortcuts'});
  const feedback=keys.getByRole('status');
  await lookup.fill('export');
  assert.equal(await feedback.count(),1);
  assert.equal(await feedback.textContent(),'1 match. Export this photo. Ctrl/Cmd + S.');
  await lookup.fill('no-such-key');
  assert.equal(await feedback.textContent(),'No matching shortcuts.');
  assert.equal((await keys.ariaSnapshot()).match(/No matching shortcuts\./g)?.length,1,'Only one accessible empty state');
  await lookup.fill('photo');
  assert.match(await feedback.textContent(),/^\d+ matching shortcuts\.$/);
  assert.ok(await lookup.evaluate(n=>n===document.activeElement));
  await page.keyboard.press('Escape');
  assert.equal(await lookup.inputValue(),'');
  assert.equal(await feedback.textContent(),'');
  await page.keyboard.press('Escape');
  await keys.waitFor({state:'hidden'});
  await page.evaluate(async()=>{
    const {el}=await import('/app/main.js');
    const {openArtwork}=await import('/app/artwork.js');
    const layers=Array.from({length:24},(_,i)=>({
      name:'Disc '+(i+1),kind:'shape',shape:'ellipse',color:'#fc8452',width:30,height:30,
      angle:0,scale:1,visible:true,opacity:100,blend:'normal',x:30+i%6*48,y:20+Math.floor(i/6)*36,
      group:{id:1+Math.floor(i/6),name:'Row '+(1+Math.floor(i/6)),visible:true},
    }));
    const preview=document.createElement('canvas').toDataURL();
    openArtwork({el,path:'Grid.png',doc:{width:300,height:150,layers,preview,revision:'saved'}});
  });
  const modal=page.locator('.art-workspace[aria-busy=false]');
  const stage=modal.locator('canvas');
  await modal.waitFor();
  for (const [width,height] of [[320,540],[559,480],[560,320],[568,320],[320,780]]) {
    await page.setViewportSize({width,height});
    await page.waitForFunction(()=>document.querySelector('.art-stage canvas')?.clientWidth>=230,
      null,{timeout:3000});
    const overflow=await modal.locator('.art-rail, .art-context, aside').evaluateAll(nodes=>
      nodes.filter(n=>n.scrollWidth>n.clientWidth+1).map(n=>n.className||n.tagName));
    assert.deepEqual(overflow,[],width+' × '+height);
  }
  await modal.getByRole('button',{name:'Collapse Row 1'}).click();
  await stage.focus();
  await page.keyboard.press('Control+f');
  const search=modal.getByRole('searchbox');
  assert.ok(await search.evaluate(n=>n===document.activeElement));
  await search.fill('row 1');
  assert.ok(await search.evaluate(n=>{
    const style=getComputedStyle(n);
    const end=n.getBoundingClientRect().right+parseFloat(style.outlineOffset)+parseFloat(style.outlineWidth);
    return end<n.nextElementSibling.getBoundingClientRect().left;
  }),'Search focus ring must leave the match count clear');
  const matches=modal.locator('.art-results button');
  assert.equal(await matches.count(),6);
  assert.deepEqual(await matches.locator('.art-name').evaluateAll(nodes=>
    nodes.filter(n=>n.scrollHeight>n.clientHeight).map(n=>n.textContent)),[]);
  await page.keyboard.press('ArrowDown');
  await page.keyboard.press('ArrowDown');
  await page.keyboard.press('Delete');
  assert.equal(await matches.count(),6);
  await page.keyboard.press('Enter');
  const selected=modal.locator('.art-list button[aria-pressed=true]');
  assert.equal(await selected.textContent(),'Disc 5');
  assert.equal(await search.inputValue(),'');
  assert.ok(await stage.evaluate(n=>n===document.activeElement));
  assert.match(await stage.getAttribute('aria-label'),/Layer Disc 5 selected/);
  await page.keyboard.press('Alt+BracketLeft');
  assert.match(await stage.getAttribute('aria-label'),/Layer Disc 4 selected/);
  assert.equal(await modal.locator('.art-message').textContent(),'Layer Disc 4 selected.');
  await page.keyboard.press('Alt+BracketRight');
  assert.match(await stage.getAttribute('aria-label'),/Layer Disc 5 selected/);
  await page.keyboard.press('Meta+f');
  await search.fill('missing');
  await page.keyboard.press('Escape');
  assert.equal(await selected.textContent(),'Disc 5');
  assert.equal(await modal.locator('.art-state').textContent(),'Saved');
  for (const colorScheme of ['light','dark']) {
    await page.emulateMedia({colorScheme});
    // WebKit can suspend transitions while a native window is in the background.
    // Every frame must have the right foreground and background together.
    const states=await modal.locator('header .primary, .art-list button[aria-pressed=true]').evaluateAll(
      buttons=>buttons.map(button=>{
        const style=getComputedStyle(button);
        const swatch=document.createElement('span');
        swatch.style.color=button.matches('.primary')?'var(--accent)':'var(--hover)';
        button.append(swatch);
        const matches=style.backgroundColor===getComputedStyle(swatch).color;
        swatch.remove();
        return matches;
      }));
    assert.deepEqual(states,[true,true],colorScheme+' button backgrounds');
  }
  assert.deepEqual(errors,[]);
}

(async()=>{
  const browser=await chromium.launch({channel:'chrome'});
  try { await exercise(browser); }
  finally { await browser.close(); }
  console.log('Shortcut results, Artwork selection labels, navigation, layout and theme changes passed.');
})().catch(error=>{console.error(error);process.exitCode=1;});

// Reuse Photo's mounted canvas, history and permissions behind the Artwork workspace.
export async function switchBackground({el, api, openSheet, path, options, alive, reveal, close, mount}) {
  const send = (action,fields={}) => api('/artwork/'+action,{photo:path,...fields});
  const compare = openSheet('Artwork background', body => {
    body.append(el('p',{role:'status'},'Rendering a local copy of this photo…'));
  });
  const active = () => alive() && compare.isConnected && compare.closest('dialog')?.open;
  try {
    const [info, {openArtwork}] = await Promise.all([send('background',{options}), import('./artwork.js')]);
    if (!active()) return;
    const status=el('p',{role:'status'});
    const button=(name,click,attrs={})=>el('button',{type:'button', ...attrs, on:{click}},name);
    let busy = false;
    async function use(digest) {
      if (busy || !active()) return;
      busy=true;status.textContent='Opening artwork…';
      try {
        const doc = await send('accept',{digest,current:info.current});
        if (!active()) return;
        compare.closest('dialog').close();
        const localApi=(route,{path:unused,...body})=>api(route,{...body,photo:path});
        mount(openArtwork({el,api:localApi,path,doc,linked:true,reveal,onClose:close}));
      } catch(e) {status.textContent=e.message;}
      finally {busy=false;}
    }
    if (info.current===info.digest && !info.history.length) {compare.append(status);await use(info.digest);return;}
    const card=(title,pic,action,digest,primary)=>el('figure',null,el('img',{src:pic.preview,alt:title}),
      el('figcaption',null,title+' · '+pic.width+' × '+pic.height),button(action,()=>use(digest),{class:primary?'primary':'line'}));
    const grid=el('div',{class:'art-backgrounds'});
    if (info.previous) grid.append(card('Saved background',info.previous,'Keep saved',info.current,false));
    grid.append(card('Current local edit',info.proposed,info.previous?'Update background':'Open in Artwork',info.digest,true));
    const history=el('div',{class:'art-backgrounds'});
    const versions=el('select',{'aria-label':'Previous artwork backgrounds'},
      el('option',{value:''},'Earlier backgrounds…'),info.history.filter(id=>id!==info.digest).map((id,i)=>el('option',{value:id},'Previous '+(i+1))));
    versions.onchange=async()=>{
      history.replaceChildren();const id=versions.value;if(!id)return;
      try {
        const pic=await send('inspect',{digest:id});
        if (id===versions.value) history.append(card('Earlier background',pic,'Restore this version',id,false));
      }catch(e){status.textContent=e.message;}
    };
    const resized=info.previous && ['width','height'].some(k=>info.previous[k]!==info.proposed[k]);
    status.textContent=(info.previous?'New backgrounds keep layer positions. Earlier versions reopen their own saved layers. ':
      'Artwork uses a local render. The original and the photo controls stay editable. ')+
      (resized?'The frame size changed. Check layer positions and edges.':'');
    compare.replaceChildren(grid,status);
    if (versions.options.length>1) compare.append(versions,history);
    compare.append(button('Cancel',()=>compare.closest('dialog').close()));
  } catch(e) {
    if (active()) compare.replaceChildren(el('p',{role:'alert'},e.message));
  }
}

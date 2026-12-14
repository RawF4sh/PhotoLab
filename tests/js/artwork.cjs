/* Run with node --experimental-vm-modules tests/js/artwork.cjs. No browser or photos needed. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

async function load(name) {
  const file = path.join(__dirname,'../../src/autoedit/web/static/app',name+'.js');
  const module = new vm.SourceTextModule(fs.readFileSync(file,'utf8'));
  await module.link(() => {throw Error('Unexpected dependency');});
  await module.evaluate();
  return module.namespace;
}

(async()=>{
  const {historyFor, transform, adjusted, rectangle, modes, renderer, remainingImagePixels} = await load('art_canvas');
  const {readPlanes, unpack} = await load('art_psd');
  const {span,groupRange,ungrouped,reordered,freshGroups,moved,canMove,visibleRows,findLayers,stackCommand,relocated,
    moveLinked}=await load('art_groups');
  const {shown,groupFrame,transformedGroup,previewQueue,strokePressure}=await load('art_canvas');
  assert.equal(strokePressure({type:'pointerup',pointerType:'pen',pressure:0},.75),.75);
  assert.equal(strokePressure({type:'pointermove',pointerType:'pen',pressure:.28},.75),.28);
  assert.equal(strokePressure({type:'pointerup',pointerType:'mouse',pressure:0},.4),1);
  const frames=[],timers=[];
  let paints=0;
  const preview=previewQueue(()=>paints++,{
    requestAnimationFrame:f=>frames.push(f),setTimeout:f=>timers.push(f),
    cancelAnimationFrame(){},clearTimeout(){},
  });
  preview.request();preview.request();
  assert.equal(frames.length,1,'coalesce repeated redraws');
  timers[0]();
  assert.equal(paints,1,'a missing first frame must not leave a blank canvas');
  preview.request();frames[0]();
  assert.equal(paints,1,'ignore late callbacks even after another edit');
  frames[1]();timers[1]();
  assert.equal(paints,2,'normal frame renders just once');
  preview.request();preview.cancel();frames[2]();timers[2]();
  assert.equal(paints,2,'closing the editor cancels both pending callbacks');
  // Simulate a 50 MP base without allocating large buffers in CI.
  {
    let draws=0, encodes=0, png='data:image/png;base64,aQ==';
    const ctx={scale(){},translate(){},rotate(){},fillRect(){draws++;}};
    const tile={getContext:()=>ctx,toDataURL(){encodes++;return png;}};
    const full={kind:'shape',name:'Banner',x:5000,y:2500,width:10000,height:5000,angle:0,scale:1,visible:true};
    const hidden={...full,visible:false};
    const previous=global.document;
    try {
      global.document={createElement:()=>tile};
      const editor=renderer({getContext:()=>ctx},null,10000,5000,new Map());
      const extra={...full,width:1,height:1,x:-300,y:-300};
      assert.throws(()=>editor.export([full,hidden,extra]),/100 MP/,'one extra pixel, even with a hidden layer');
      assert.deepEqual([draws,encodes],[0,0],'reject before drawing or encoding');
      assert.equal(editor.export([full,hidden]).length,2,'exactly 100 MP is allowed');
      assert.deepEqual([draws,encodes,tile.width,tile.height],[2,2,1,1]);
      assert.equal(editor.export([full,{...full,scale:.1},extra]).length,3,'measure transformed, clipped tiles');
      png='data:,';
      assert.throws(()=>editor.export([full]),/Banner/);
      assert.deepEqual([tile.width,tile.height],[1,1],'release the tile even after an encoder error');
    } finally {
      if (previous===undefined) delete global.document;
      else global.document=previous;
    }
  }
  {
    const original={kind:'image',src:'one',width:10,scale:.1};
    const copies=[original,{...original,visible:false}];
    const images=new Map([['one',{naturalWidth:10000,naturalHeight:5000}],['other',{}],['failed',{}]]);
    assert.equal(remainingImagePixels([...copies,{kind:'paint'}],images),0);
    assert.ok(remainingImagePixels([...copies,original],images)<0,'a duplicate still counts at original size');
    const history=historyFor(copies);
    history.change([{...original,src:'other'}],0);
    history.undo();
    history.pruneImages(images);
    assert.deepEqual([...images.keys()],['one','other'],'drop failed placements, retain redo');
    history.redo();history.pruneImages(images);
    assert.ok(images.has('one'),'retain undo');
    history.undo();history.change([], -1);history.pruneImages(images);
    assert.deepEqual([...images.keys()],['one'],'drop a discarded redo branch');
    for (let i=0;i<60;i++) history.change([], -1);
    history.pruneImages(images);
    assert.equal(images.size,0,'release images when their undo history expires');
  }
  const plain=['A','B','C','D','E'].map((name,i)=>({name,x:i*10,y:30-i,visible:i!==1}));
  {
    const pair=[{x:50,y:30,link:'set'},{x:99999,y:-99999,link:'set',visible:false},
      {x:100000,y:-100000,link:'set',locked:true},plain[0]];
    assert.equal(moveLinked(pair,0,{x:60}),null,'reject the entire nudge beyond the save limit');
    assert.equal(moveLinked(pair,0,{y:28}),null);
    const edge=moveLinked(pair,0,{x:51,y:29});
    assert.deepEqual(edge.map(l=>[l.x,l.y]),[[51,29],[100000,-100000],[100000,-100000],[0,30]]);
    assert.equal(edge[2],pair[2]);assert.equal(edge[3],pair[3]);
    assert.equal(pair[1].x,99999,'original positions survive for undo');
  }
  const grouped=groupRange(groupRange(plain,1,2,'Ink'),3,4,'Ink');
  assert.deepEqual(findLayers(grouped,'  iNK '),[4,3,2,1],'front to back across duplicate groups');
  assert.deepEqual(findLayers(grouped,'b'),[1],'hidden layers are reachable');
  assert.deepEqual(findLayers(grouped,'  '),[]);
  assert.deepEqual(findLayers(grouped,'missing'),[]);
  const inner={name:'Title',kind:'text',group:{...grouped[1].group,parent:{name:'Cover'}}};
  assert.deepEqual(findLayers([inner,inner],'cover'),[1,0]);
  assert.deepEqual(findLayers([inner,inner],'text'),[1,0]);
  const names=items=>items.map(l=>l.name).join('');
  assert.deepEqual(span(grouped,2),{first:1,last:2});
  assert.deepEqual(span(grouped,1,false),{first:1,last:1});
  assert.throws(()=>groupRange(grouped,0,2,'Nested'));
  assert(!plain[1].group);
  assert(!canMove(grouped,2,false,1));
  assert.equal(reordered(grouped,1,false,-1),null);
  assert.equal(names(reordered(grouped,2,false,-1).layers),'ACBDE');
  const across=reordered(grouped,2,true,1);
  assert.equal(across.index,4);
  assert.equal(names(across.layers),'ADEBC');
  assert.deepEqual(reordered(across.layers,4,true,-1).layers,grouped);
  assert.equal(names(reordered(grouped,0,false,1).layers),'BCADE');
  assert.equal(names(reordered(grouped,0,false,1,true).layers),'BCDEA');
  assert.equal(names(reordered(grouped,4,true,-1,true).layers),'DEABC');
  assert.equal(names(reordered(grouped,2,false,-1,true).layers),'ACBDE');
  assert.deepEqual(visibleRows(grouped,new Set([1])).map(r=>[r.index,r.whole]),
    [[4,true],[4,false],[3,false],[2,true],[0,false]]);
  assert.deepEqual(stackCommand({code:'BracketRight',key:'}',metaKey:true,shiftKey:true}),
    {select:false,direction:1,edge:true});
  assert.deepEqual(stackCommand({code:'Comma',key:'≤',altKey:true}),{select:true,direction:-1,edge:true});
  assert.deepEqual(stackCommand({code:'BracketRight',key:'‘',altKey:true}),{select:true,direction:1,edge:false});
  assert.equal(stackCommand({code:'BracketRight',key:']',altKey:true,ctrlKey:true}),null);
  assert.equal(stackCommand({code:'BracketLeft',key:'['}),null);
  const imported=freshGroups(grouped,grouped);
  assert.deepEqual(imported.map(l=>l.group?.id),[undefined,3,3,4,4]);
  const hidden=grouped.map(l=>l.group?.id===1 ? {...l,group:{...l.group,visible:false}} : l);
  assert(!shown(hidden[2]) && hidden[2].visible);
  const one=index=>({index,whole:false}), folder=index=>({index,whole:true});
  const nested=grouped.map(l=>l.group ? {...l,group:{...l.group,parent:{id:3,name:'Parent',visible:false}}} : l);
  assert.equal(names(reordered(nested,0,false,1).layers),'BCDEA','move across the entire parent');
  assert.equal(names(reordered(nested,1,true,1).layers),'ADEBC','reorder child folders');
  assert.equal(reordered(nested,1,true,-1),null,'never split a parent at its boundary');
  assert.equal(names(relocated(nested,one(0),folder(2),'above').layers),'BCDEA');
  const extracted=relocated(nested,one(2),folder(2),'above');
  assert.equal(names(extracted.layers),'ABDEC');
  assert.equal(extracted.layers[4].visible,false,'leaving a hidden parent keeps artwork hidden');
  const clipStack=historyFor([plain[0],{...plain[2],clip:true}]);
  clipStack.change(clipStack.layers.slice(1),0);
  assert.equal(clipStack.current.clip,false);
  clipStack.undo();
  assert.equal(clipStack.current.clip,true);
  const joined=relocated(grouped,one(0),folder(2),'inside');
  assert.equal(names(joined.layers),'BCADE');
  assert.equal(joined.layers[2].group.id,1);
  const above=relocated(joined.layers,one(2),folder(2),'above');
  assert.equal(names(above.layers),'BCADE');
  assert(!('group' in above.layers[2]),'detaching the top member can preserve stack order');
  const detach=relocated(hidden,one(2),folder(2),'above');
  assert(!detach.layers[2].visible);
  assert.equal(names(relocated(grouped,folder(4),folder(2),'below').layers),'ADEBC');
  assert.equal(relocated(grouped,folder(2),folder(4),'inside'),null,'reject nesting');
  assert.equal(relocated(grouped,folder(2),one(4),'above'),null,'cannot split a folder');
  assert.equal(relocated(grouped,one(0),one(0),'above'),null,'self drop is a no-op');
  assert.deepEqual(ungrouped(hidden,1).map(l=>l.visible),[true,false,false,true,true]);
  assert.deepEqual(ungrouped(ungrouped(grouped,1),2),plain);
  const drag=moved(grouped,1,100,-100,40,40);
  assert.deepEqual(drag.map(l=>[l.x,l.y]),[[0,30],[30,1],[40,0],[30,27],[40,26]]);
  const stack=historyFor(grouped);
  stack.select(2,true);
  assert.equal(stack.current,undefined);
  stack.patch({x:500});
  assert.equal(stack.layers,grouped);
  stack.change(moved(grouped,1,1,0,40,40),2,'drag',true);
  stack.change(drag,2,'drag',true);
  stack.undo();
  assert.equal(stack.layers,grouped);
  assert.equal(stack.group.name,'Ink');
  stack.redo();
  assert.equal(stack.layers,drag);
  stack.select(1);
  assert(!stack.group);
  assert.equal(stack.current.name,'B');
  const pair=groupRange([
    {x:10,y:20,scale:1,angle:150,visible:true,opacity:80},
    {x:20,y:25,scale:2,angle:0,visible:false,opacity:90},
    {x:35,y:30,scale:.5,angle:0,visible:true,opacity:80},
  ],0,1,'Logo');
  const bounds=l=>({x:l.x-5,y:l.y-5,width:10,height:10});
  const frame=groupFrame(pair,1,bounds);
  assert.deepEqual(frame.origin,[10,20],'hidden members do not move the pivot');
  assert.equal(groupFrame(hidden,1,bounds),null);
  assert.equal(adjusted(frame,'scale',[20,20],[500,20]).scale,2.5);
  assert.equal(adjusted(frame,'scale',[20,20],[10,20]).scale,.05);
  const result=transformedGroup(pair,{...frame,x:11,y:22,scale:2,angle:90});
  assert.equal(result[0].angle,-120);
  assert.deepEqual([result[0].x,result[0].y],[11,22]);
  assert(Math.abs(result[1].x-1)<1e-9 && result[1].y===42 && result[1].scale===4);
  assert(!result[1].visible && result[2]===pair[2]);
  assert.deepEqual(transformedGroup(pair,frame),pair,'cancelling a draft preserves the original coordinates');
  const edit = historyFor([{name:'One',x:10,y:5,angle:90,scale:2}]);
  assert.equal(edit.dirty,false);
  assert.equal(edit.canUndo,false);
  for (let n=0;n<105;n++) edit.patch({x:n},'drag');
  const disk = edit.layers;
  edit.saved(disk);
  edit.undo();
  assert.equal(edit.current.x,10);
  assert.equal(edit.canUndo,false,'one pointer gesture is one change');
  assert(edit.dirty);
  edit.redo(); assert.equal(edit.dirty,false);
  edit.patch({name:'Two'});edit.undo();edit.patch({name:'Three'});
  assert.equal(edit.canRedo,false);
  assert.equal(disk[0].name,'One');
  edit.change([], -1);assert(!edit.current);edit.undo();assert.equal(edit.current.name,'Three');
  for (const angle of [-180,-43,0,90,157]) {
    const layer={...edit.current,angle};
    const xy=transform(layer,...transform(layer,15,-6),true);
    assert(Math.abs(xy[0]-15)<1e-9 && Math.abs(xy[1]+6)<1e-9);
  }
  assert.deepEqual(rectangle({x:5,y:2,angle:0,scale:1},[-10,-12,10,6],60,40),{x:0,y:0,width:17,height:10});
  assert.deepEqual(rectangle({x:0,y:0,angle:0,scale:1},[100,100,130,120],60,40),{x:59,y:39,width:1,height:1});
  const original={x:100,y:100,angle:0,scale:1};
  const large=adjusted(original,'scale',[120,100],[125,100]);
  assert.equal(large.scale,1.25);
  const rotated=adjusted(large,'rotate',[100,50],[145,101],true);
  assert.equal(rotated.angle,90);
  assert.equal(adjusted(large,'scale',[110,100],[999,100]).scale,5);
  assert.equal(adjusted(large,'scale',[110,100],[100,100]).scale,.05);
  assert.equal(adjusted(rotated,'rotate',[45,100],[100,50]).angle,-180);
  const stage=historyFor([original]);
  assert(!stage.dirty);
  stage.patch(rotated);
  stage.undo();
  assert(!stage.dirty);
  assert.equal(stage.current,original,'commit and undo the entire transform as one gesture');
  assert(modes.includes('screen'));
  assert.deepEqual([...unpack(Uint8Array.of(128,254,9,1,3,7),5)],[9,9,9,3,7]);
  for(const bad of [[3,0],[254],[2,3,4,5]]) assert.throws(()=>unpack(Uint8Array.from(bad),2));
  // Photoshop v1 header, no layers, then either raw or PackBits rows for two RGB pixels.
  const header=Buffer.alloc(38);
  header.write('8BPS');header.writeUInt16BE(1,4);header.writeUInt16BE(3,12);
  header.writeUInt32BE(1,14);header.writeUInt32BE(2,18);header.writeUInt16BE(8,22);header.writeUInt16BE(3,24);
  for (const planes of [[0,0,1,2,3,4,5,6],[0,1,0,3,0,3,0,3,1,1,2,1,3,4,1,5,6]]) {
    const file=Buffer.concat([header,Buffer.from(planes)]);
    const got=[];
    readPlanes(file,1,(layer,rgba,w,h)=>got.push([layer.name,w,h,...rgba]));
    assert.deepEqual(got,[['Background',2,1,1,3,5,255,2,4,6,255]]);
    assert.throws(()=>readPlanes(file,0,()=>{}));
    assert.throws(()=>readPlanes(file.subarray(0,file.length-1),1,()=>{}));
    file.writeUInt32BE(100000000,18);
    assert.throws(()=>readPlanes(file,1,()=>{}));
  }
  // Minimal folder boundaries and a one-pixel raster, in bottom-to-top PSD order.
  const u32=n=>{const b=Buffer.alloc(4);b.writeUInt32BE(n);return b;};
  const block=body=>Buffer.concat([u32(body.length),body]);
  function rec(divider,mode='pass',flags=0,opacity=255) {
    const data=Buffer.alloc(18);
    const channels=Buffer.alloc(divider?0:18);
    if (!divider) {
      data.writeUInt32BE(1,8);data.writeUInt32BE(1,12);data.writeUInt16BE(3,16);
      for(let i=0;i<3;i++){channels.writeInt16BE(i,6*i);channels.writeUInt32BE(3,6*i+2);}
    }
    const extra=[Buffer.alloc(8),Buffer.from([3,73,110,107])];
    if (divider) extra.push(Buffer.from('8BIMlsct'),block(Buffer.concat([u32(divider),Buffer.from('8BIM'+mode)])));
    return Buffer.concat([data,channels,Buffer.from('8BIMnorm'),Buffer.from([opacity,0,flags,0]),block(Buffer.concat(extra))]);
  }
  function decodeFolder(...items) {
    const planes=items.filter(item=>item===pixel).map(()=>Buffer.from([0,0,1,0,0,2,0,0,3]));
    const data=Buffer.concat([Buffer.from([0,items.length]),...items,...planes]);
    const file=Buffer.concat([header.subarray(0,34),block(block(data))]);
    const result=[];
    readPlanes(file,6,(r,rgba)=>result.push([r.group,r.visible,...rgba]));
    return result;
  }
  const start=rec(3), pixel=rec(0), end=rec(1,'pass',0x1a);
  {
    const rgb=Buffer.from([0,0,1,0,0,2,0,0,3]);
    const info=Buffer.concat([Buffer.from([0,2]),pixel,pixel,rgb,rgb]);
    const psd=Buffer.concat([header.subarray(0,34),block(block(info))]);
    let decoded=0;
    assert.throws(()=>readPlanes(psd,2,()=>decoded++,1),/100 MP/);
    assert.equal(decoded,0,'preflight every PSD layer against remaining document capacity');
    readPlanes(psd,2,()=>decoded++,2);
    assert.equal(decoded,2);
  }
  assert.deepEqual(decodeFolder(start,pixel,end),[[{id:1,name:'Ink',visible:false},true,1,2,3,255]]);
  assert.deepEqual(decodeFolder(start,pixel,rec(2)),[[{id:1,name:'Ink',visible:true},true,1,2,3,255]]);
  assert.deepEqual(decodeFolder(start,start,pixel,end,end)[0][0],
    {id:1,name:'Ink',visible:false,parent:{id:2,name:'Ink',visible:false}});
  const groups=decodeFolder(start,pixel,pixel,start,pixel,end,pixel,end).map(([folder])=>folder);
  assert.deepEqual(groups.map(g=>g.name),['Layers 1','Layers 1','Ink','Layers 2']);
  assert.deepEqual(groups.map(g=>g.id),[3,3,1,4]);
  assert(groups.every(g=>g.parent.id===2 && !g.parent.visible));
  assert.deepEqual(groups.map(g=>g.visible),[true,true,false,true]);
  for (const broken of [[start,end],[start,pixel],[pixel,end],[start,start,start,pixel,end,end,end],
    [start,pixel,rec(1,'norm')],[start,pixel,rec(1,'pass',0,100)],[start,pixel,rec(9)]])
    assert.throws(()=>decodeFolder(...broken));
  console.log('Artwork groups, folder records, history, coordinates, clipping, raw and PackBits PSD decoding pass.');
})().catch(e=>{console.error(e);process.exitCode=1;});

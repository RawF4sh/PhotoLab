/* Run with node --experimental-vm-modules tests/js/precision.cjs. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

async function load(name) {
  const file=path.join(__dirname,'../../src/autoedit/web/static/app',name+'.js');
  const module=new vm.SourceTextModule(fs.readFileSync(file,'utf8'));
  await module.link(()=>{throw Error('Unexpected dependency');});
  await module.evaluate();
  return module.namespace;
}

(async()=>{
  if(process.argv[2]) {
    const {readPlanes}=await load('art_psd');
    const layers=[];
    readPlanes(new Uint8Array(fs.readFileSync(process.argv[2])),24,(layer,pixels)=>layers.push({...layer,rgba:[...pixels.slice(0,4)]}));
    assert.deepEqual(layers.map(l=>l.name),['Background','Shape','Clip']);
    assert.equal(layers[2].group.name,'Title');
    assert.equal(layers[2].group.parent.name,'Poster');
    assert.equal(layers[2].clip,true);
    assert.deepEqual(layers[2].rgba,[0,0,255,255]);
  }
  const {modes,point,shape,maskSources,maskKey}=await load('selections');
  for(const [key,command] of Object.entries({w:'Pick',b:'Brush',e:'Erase',q:'Mask',x:'Swap',
    m:'Rectangle',l:'Freehand','[':'Smaller',']':'Larger'})){
    assert.equal(maskKey({key}),command);
    for(const target of [{tagName:'INPUT',type:'text'},{tagName:'SELECT'},{isContentEditable:true}]){
      assert.equal(maskKey({key,target}),undefined);
    }
    assert.equal(maskKey({key,isComposing:true}),undefined);
  }
  assert.equal(maskKey({key:'M',shiftKey:true}),'Ellipse');
  assert.equal(maskKey({key:'L',shiftKey:true}),'Polygon');
  assert.equal(maskKey({key:'I',shiftKey:true,metaKey:true}),'Invert');
  assert.equal(maskKey({key:'Enter',ctrlKey:true}),'Apply');
  assert.equal(maskKey({key:'Enter',ctrlKey:true,target:{tagName:'INPUT',type:'text'}}),undefined);
  assert.equal(maskKey({key:'z',ctrlKey:true,shiftKey:true}),undefined);
  const donor={id:'a',asset:'unchanged',on:false}, current={id:'b',asset:'unchanged'};
  assert.deepEqual(maskSources([donor,current,{id:'draft'}],'b'),[donor]);
  assert.deepEqual(modes,{Replace:'copy',Add:'source-over',Subtract:'destination-out',Intersect:'destination-in'});
  const rect={left:20,top:10,width:400,height:100};
  assert.deepEqual(point(220,60,rect,1600,400),[800,200]);
  assert.deepEqual(point(-22,120,rect,1600,400),[0,400]);
  const calls=[];
  const ctx=new Proxy({},{get:(t,k)=>(...args)=>calls.push([k,...args])});
  shape(ctx,'Ellipse',[[85,90],[25,40]]);
  assert.deepEqual(calls[1],['ellipse',55,65,30,25,0,0,2*Math.PI]);
  calls.length=0;
  shape(ctx,'Rectangle',[[12,10],[8,40]]);
  assert.deepEqual(calls[1],['rect',12,10,-4,30]);
  for(const type of ['Freehand','Polygon']){
    calls.length=0;shape(ctx,type,[[0,0],[4,0],[8,9]]);
    assert.deepEqual(calls.map(c=>c[0]),['beginPath','moveTo','lineTo','lineTo','closePath','fill']);
  }
  calls.length=0;shape(ctx,'Brush',[[6,6]],30);
  assert.equal(calls.at(-1)[0],'stroke');
  const {matchingCommands,navigatorArea,letterError,defaultLetters}=await load('studio');
  const commands=[{name:'Layout · Photography'},{name:'Layout · Minimal'}];
  assert.deepEqual(matchingCommands(commands,' MINI lay  '),[commands[1]]);
  assert.deepEqual(navigatorArea({scrollWidth:400,scrollHeight:160,clientWidth:200,clientHeight:80,
    scrollLeft:50,scrollTop:80}),[.125,.5,.5,.5]);
  assert(letterError({...defaultLetters,zoom:defaultLetters.focus}));
  assert(letterError({...defaultLetters,zoom:'m'}));
  assert(!letterError(defaultLetters));
  const {axes,dabs,rectangle,transform}=await load('art_canvas');
  const layer={x:40,y:70,angle:36.5,scale:1.5,scaleX:2,scaleY:.5,flipX:true};
  assert.deepEqual(axes(layer),[-3,.75]);
  const p=transform(layer,16,-8), q=transform(layer,...p,true);
  assert(Math.abs(q[0]-16)<1e-8 && Math.abs(q[1]+8)<1e-8);
  assert.equal(rectangle({...layer,angle:0},[-5,-5,5,5],100,100).width,34);
  const stamps=[];
  dabs({size:10,points:[[0,0],[2,0],[10,0]],dynamics:{spacing:50,pressure:[0,.2,1]}},(...d)=>stamps.push(d));
  assert.deepEqual(stamps,[[0,0,0],[5,0,.5],[10,0,1]]);
  const {proposals,changesForVersion,numericDelta,persistVersions,referenceSummary,previewCache}=await load('review');
  const original=[{name:'A'},{name:'B'}], file={versions:original};
  await assert.rejects(persistVersions(file,[original[1]],async()=>false),/Could not save/);
  assert.equal(file.versions,original,'failed removal restores every version');
  await assert.rejects(persistVersions(file,[],async()=>{throw Error('disk');}),/disk/);
  assert.equal(file.versions,original);
  await persistVersions(file,[original[1]],async()=>true);
  assert.deepEqual(file.versions,[{name:'B'}]);
  const a={brightness:.5,contrast:.3,color:.2,warmth:.1};
  assert.match(referenceSummary(a,{...a,brightness:.6,warmth:0}),/brighter, cooler/);
  assert.match(referenceSummary(a,{...a,color:.20001}),/match at this precision/);
  const controller=new AbortController();
  let requests=0;
  const preview=previewCache(async(path,body,{signal})=>{
    assert.equal(path,'/preview');
    assert.equal(signal,controller.signal);
    assert(body.local_only && !body.allow_cloud && body.decider==='rules' && body.translator==='off');
    if(++requests===1)throw Error('preview failed');
    return requests;
  },controller.signal);
  await assert.rejects(preview({}),/preview failed/);
  assert.deepEqual(await Promise.all([preview({}),preview({})]),[2,2]);
  assert.deepEqual(await Promise.all([preview({new:true}),preview({new:true})]),[3,3]);
  assert.equal(await preview({new:true}),3);
  const late=preview({late:true});
  controller.abort();
  await assert.rejects(late,{name:'AbortError'});
  await assert.rejects(preview({}),{name:'AbortError'});
  const defs=['exposure','contrast'].map(op=>({op,min:-2,max:2}));
  assert.deepEqual(proposals({exposure:1},{exposure:2,contrast:6},defs,{exposure:0}),
    [{op:'contrast',before:0,after:6,value:2}]);
  assert.equal(numericDelta(.5,.3),-.2);
  assert.deepEqual(changesForVersion({style:'warm',manual:{},history:[]},{look:'new',future:[]}),
    {look:'new',style:undefined});
  const {matches,distance,neighbours,deliverySummary}=await load('library');
  const variants=[{done:true},{}];
  assert.equal(deliverySummary(variants),'1 of 2 variants exported.');
  variants[1].done=true;
  assert.equal(deliverySummary(variants),'2 of 2 variants exported.');
  assert(matches({rating:4,pick:'Pick'},{rating:3,pick:'Pick'}));
  assert(!matches({rating:2},{rating:3}));
  assert(!matches({color:'Red'},{color:'Green'}));
  assert.equal(distance([0,255],[255,255]),.5);
  assert.equal(neighbours([.5,.3,.9,.3,.5].map(brightness=>({brightness,warmth:0})))[0].brightness,.9);
  console.log('Selection geometry, command search, viewport, brush replay, transforms, review, versions and filtering pass.');
})().catch(e=>{console.error(e);process.exitCode=1;});

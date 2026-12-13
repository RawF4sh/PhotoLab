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
  const {historyFor, transform, adjusted, rectangle, modes} = await load('art_canvas');
  const {readPlanes, unpack} = await load('art_psd');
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
  console.log('Artwork history, coordinates, clipping, raw and PackBits PSD decoding pass.');
})().catch(e=>{console.error(e);process.exitCode=1;});

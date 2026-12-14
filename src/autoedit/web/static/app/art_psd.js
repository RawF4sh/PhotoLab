// Local RGB PSD placement. Parse only bounded v1 raster planes. Never interpret paths,
// actions, thumbnails, text descriptors, smart objects or other embedded documents.
const keys = {norm:'normal','mul ':'multiply',scrn:'screen',over:'overlay',dark:'darken',lite:'lighten',diff:'difference'};
const check = (ok, message='This PSD is damaged or incomplete.') => { if (!ok) throw Error(message); };

function reader(bytes) {
  const data = new DataView(bytes.buffer,bytes.byteOffset,bytes.length);
  let cursor=0;
  function take(n) {
    check(n>=0 && n<=bytes.length-cursor);
    cursor+=n;
    return bytes.subarray(cursor-n,cursor);
  }
  function number(n,method) {
    const offset=cursor;take(n);
    return data[method](offset);
  }
  return {
    take, remaining:()=>bytes.length-cursor,
    byte:()=>number(1,'getUint8'), signed:()=>number(2,'getInt16'), short:()=>number(2,'getUint16'),
    int:()=>number(4,'getInt32'), size:()=>number(4,'getUint32'),
    key:()=>String.fromCharCode(...take(4)),
    block() {return reader(take(this.size()));},
  };
}

export function unpack(row, width) {
  const result = new Uint8Array(width);
  let i=0, j=0;
  while (i<row.length) {
    const tag=row[i++];
    if (tag===128) continue;
    const count=tag<=127 ? tag+1 : 257-tag;
    check(j+count<=width);
    if (tag<=127) {
      check(i+count<=row.length);
      result.set(row.subarray(i,i+count),j);i+=count;
    } else {
      check(i<row.length);
      result.fill(row[i++],j,j+count);
    }
    j+=count;
  }
  check(j===width);
  return result;
}

function planes(input, bands, pixels, w, h) {
  const mode=input.short();
  check(mode===0 || mode===1,'Choose a PSD saved with raw or RLE compression.');
  const counts=mode===1 ? Array.from({length:h*bands.length},()=>input.short()) : [];
  for (let i=0;i<bands.length;i++) {
    const band=bands[i]===-1 ? 3 : bands[i];
    for (let y=0;y<h;y++) {
      const row=mode ? unpack(input.take(counts[i*h+y]),w) : input.take(w);
      let offset=4*y*w+band;
      for (let x=0;x<w;x++,offset+=4) pixels[offset]=row[x];
    }
  }
}

function record(input) {
  const top=input.int(), left=input.int(), height=input.int()-top, width=input.int()-left;
  const count=input.short();
  check([0,3,4].includes(count),'Choose RGB pixel layers without masks.');
  const channels=Array.from({length:count},()=>({id:input.signed(),size:input.size()}));
  if (count) check(channels.map(c=>c.id).sort().join() === (count===4 ? '-1,0,1,2':'0,1,2'),'Unsupported PSD channels.');
  check(input.key()==='8BIM');
  const keyMode=input.key(), blend=keys[keyMode];
  const opacity=input.byte()*100/255;
  const clip=input.byte();check(clip<=1,'Unknown PSD clipping mode.');
  const flags=input.byte();input.byte();
  const extra=input.block();
  check(extra.size()===0,'Apply PSD masks before placing.');
  extra.block();
  const length=extra.byte();
  let name=new TextDecoder('macintosh').decode(extra.take(length));
  let divider, sectionMode;
  extra.take((3-length%4)%4);
  while (extra.remaining()>=12) {
    check(extra.key()==='8BIM');
    const key=extra.key(), size=extra.size(), value=reader(extra.take(size));
    if (size%2) extra.byte();
    if (key==='luni') {
      const chars=value.size();
      name=new TextDecoder('utf-16be').decode(value.take(Math.min(100,chars)*2));
    }
    if (key==='lsct' || key==='lsdk') {
      check(divider===undefined && [4,12,16].includes(size));
      divider=value.size();
      check(divider<=3);
      if (size>=12) {
        check(value.key()==='8BIM');
        sectionMode=value.key();
      }
      if (size===16) check(value.size()===0,'Convert PSD scene groups to pixel layers first.');
    }
    check(!['lrFX','lfx2','vmsk','vsms','SoLd','SoLE','TySh','tySh'].includes(key),
      'Convert effects, objects and type to pixel layers before placing.');
  }
  if (divider) {
    check(width===0 && height===0);
    if (divider!==3) check(opacity===100 && (sectionMode || keyMode)==='pass',
      'Set PSD groups to Pass Through at 100% opacity before placing.');
  } else {
    check(count && !(flags&16),'Convert adjustment layers to pixels first.');
    check(blend,'This PSD contains an unsupported blend mode.');
  }
  check(Math.abs(top)<=32768 && Math.abs(left)<=32768);
  return {name:name.replaceAll('\0','').slice(0,100)||'Layer',visible:!(flags&2),opacity,blend,
    top,left,width,height,channels,divider,...(clip?{clip:true}:{})};
}

function folders(records) {
  const stack=[];
  let id=0, wrapped=0;
  for (const [index,r] of records.entries()) {
    if (r.divider===3) {
      check(stack.length<2,'Reduce PSD folders to two levels before placing.');
      stack.push(index+1);
    } else if (r.divider) {
      const first=stack.pop();
      check(first!=null && index>first,'Remove empty or incomplete PSD groups before placing.');
      const group={id:++id,name:r.name.trim()||'Group',visible:r.visible};
      const children=records.slice(first,index).filter(item=>!item.divider);
      check(children.length);
      const nested=children.some(item=>item.group);
      // AutoEdit's parent folder contains groups. Wrap each uninterrupted run of
      // loose layers separately to keep the PSD's stacking and clipping order.
      let loose=null;
      for (const child of children){
        if(!nested)child.group=group;
        else if(child.group){
          loose=null;
          child.group={...child.group,parent:group};
        }else{
          if(!loose)loose={id:++id,name:'Layers '+(++wrapped),visible:true,parent:group};
          child.group=loose;
        }
      }
    }
  }
  check(!stack.length);
  return wrapped;
}

export function readPlanes(bytes, available, onLayer, remaining=100000000) {
  const input=reader(bytes);
  check(input.key()==='8BPS' && input.short()===1,'Choose a version 1 PSD.');
  input.take(6);
  const channels=input.short(), h=input.size(), w=input.size();
  check([3,4].includes(channels) && input.short()===8 && input.short()===3,'Choose an 8-bit RGB PSD.');
  const dimensions=(x,y)=>check(x>0 && y>0 && Math.max(x,y)<=16384 && x*y<=50000000,
    'Choose PSD layers up to 50 megapixels each.');
  dimensions(w,h);
  input.block();input.block();
  const mask=input.block();
  const info=mask.remaining() ? mask.block() : null;
  const count=info?.remaining() ? Math.abs(info.signed()) : 0;
  const full='This PSD has more layers than the document can hold.';
  check(Math.max(count,1)<=available*5,full);
  const records=count ? Array.from({length:count},()=>record(info)) :
    [{name:'Background',opacity:100,blend:'normal',visible:true,width:w,height:h,top:0,left:0}];
  check(records.filter(r=>!r.divider).length<=available,full);
  const wrapped=folders(records);
  // Check the whole stack before decoding or encoding even the first layer.
  // Other placed originals in the destination already consume part of the limit.
  for (const {divider,width,height} of records) {
    if (divider) continue;
    dimensions(width,height);
    remaining-=width*height;
    check(remaining>=0,'Placed images would exceed 100 MP. Remove a placed layer or choose a smaller PSD.');
  }
  for (const r of records) {
    if (r.divider) {
      for (const channel of r.channels) info.take(channel.size);
      continue;
    }
    const {width,height}=r;
    const pixels=new Uint8ClampedArray(width*height*4);
    pixels.fill(255);
    if (count) {
      for (const channel of r.channels) {
        const plane=reader(info.take(channel.size));
        planes(plane,[channel.id],pixels,width,height);
        check(plane.remaining()===0);
      }
    } else {
      check(channels===3,'Save a flattened PSD without extra channels.');
      planes(input,[0,1,2],pixels,w,h);
    }
    onLayer(r,pixels,w,h);
  }
  return wrapped;
}

export async function readPSD(file, w, h, available, remaining) {
  check(file.size<=192*1024*1024,'Place a PSD under 192 MB.');
  const result=[], canvas=document.createElement('canvas');
  let bytes=0;
  try {
    const wrapped=readPlanes(new Uint8Array(await file.arrayBuffer()),available,(r,pixels,sw,sh)=>{
      const scale=Math.min(1,w/sw,h/sh);
      canvas.width=r.width; canvas.height=r.height;
      canvas.getContext('2d').putImageData(new ImageData(pixels,r.width,r.height),0,0);
      const src=canvas.toDataURL('image/png');
      bytes+=src.length;
      check(src!=='data:,' && bytes<63*1024*1024,'The placed layers exceed the editable document size. Try a smaller PSD.');
      result.push({kind:'image',src,width:Math.max(1,r.width*scale),angle:0,scale:1,
        x:w/2+(r.left+r.width/2-sw/2)*scale,y:h/2+(r.top+r.height/2-sh/2)*scale,
        name:r.name,opacity:r.opacity,blend:r.blend,visible:r.visible,...(r.clip?{clip:true}:{}),...(r.group?{group:r.group}:{})});
    },remaining);
    return {layers:result,wrapped};
  } finally {canvas.width=canvas.height=1;}
}

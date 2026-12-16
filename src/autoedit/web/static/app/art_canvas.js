// The editor, history and exports share document pixels. Preview scaling only changes the canvas.
export const modes = ['normal','multiply','screen','overlay','darken','lighten','difference'];
export const limit = 24;
const pixelLimit = 100000000;
export const clamp = (x, lo, hi) => Math.min(hi, Math.max(lo, x));
export const shown = layer => !!layer?.visible && layer.group?.visible !== false && layer.group?.parent?.visible !== false;

// Save validates the original image on every layer, even when two layers
// share a decoded image or the visible copy has been scaled down.
export function remainingImagePixels(layers, images) {
  let remaining=pixelLimit;
  for (const l of layers) {
    if (l.kind!=='image') continue;
    const image=images.get(l.src);
    remaining-=image.naturalWidth*image.naturalHeight;
  }
  return remaining;
}

// Some desktop windows can suspend animation frames while an export is running.
// Draw the latest state once, even if the requested frame never arrives.
export function previewQueue(draw, clock=window) {
  let pending;
  function cancel() {
    if (!pending) return;
    clock.cancelAnimationFrame(pending.frame);
    clock.clearTimeout(pending.timer);
    pending=null;
  }
  function request() {
    if (pending) return;
    const task={};
    pending=task;
    function paint() {
      if (pending!==task) return;
      cancel();
      draw();
    }
    task.frame=clock.requestAnimationFrame(paint);
    task.timer=clock.setTimeout(paint,120);
  }
  return {request,cancel};
}

export function historyFor(layers) {
  let now = {layers, index:layers.length - 1}, saved = layers, lastBatch;
  const back = [], forward = [];
  function go(from, to) {
    lastBatch = null;
    if (!from.length) return;
    to.push(now);
    now = from.pop();
  }
  return {
    get layers() { return now.layers; },
    get index() { return now.index; },
    get current() { return now.whole ? undefined : now.layers[now.index]; },
    get group() { return now.whole ? now.layers[now.index]?.group : undefined; },
    get dirty() { return now.layers !== saved; },
    get canUndo() { return !!back.length; },
    get canRedo() { return !!forward.length; },
    select(index, whole=false) { lastBatch = null; now = {...now, index, whole}; },
    change(layers, index, batch, whole=false) {
      if (!batch || batch !== lastBatch) {
        back.push(now);
        if (back.length > 60) back.shift();
      }
      lastBatch = batch;
      forward.length = 0;
      // Deleting or reordering a clipping base can leave a clipped bottom layer.
      // Release it once so the preview and exported stack agree after another move.
      if (layers[0]?.clip) layers=[{...layers[0],clip:false},...layers.slice(1)];
      now = {layers, index, whole};
    },
    patch(props, batch) {
      if (!this.current) return;
      this.change(now.layers.map((l, i) => i === now.index ? {...l,...props} : l), now.index, batch);
    },
    undo() { go(back, forward); },
    redo() { go(forward, back); },
    pruneImages(images) {
      if (!images.size) return;
      const keep=new Set();
      for (const state of [now,...back,...forward])
        for (const layer of state.layers) if (layer.kind==='image') keep.add(layer.src);
      for (const key of images.keys()) if (!keep.has(key)) images.delete(key);
    },
    end() { lastBatch = null; },
    saved(layers) { saved = layers; lastBatch = null; },
  };
}

export function strokePressure(event,previous) {
  if(event.pointerType!=='pen')return 1;
  // Pen-up events arrive at zero pressure even when the last stroke was firm.
  if(event.type==='pointerup' && !event.pressure && previous!=null)return previous;
  return clamp(event.pressure,.05,1);
}

// Dabs are spaced by distance in layer coordinates, independent of event frequency.
export function dabs(stroke, stamp) {
  const {points, size, dynamics:d}=stroke;
  const interval=Math.max(.5,size*d.spacing/100);
  let left=interval, count=1;
  stamp(...points[0],d.pressure[0]);
  for(let i=1;i<points.length;i++){
    const [x,y]=points[i-1], dx=points[i][0]-x, dy=points[i][1]-y;
    const distance=Math.hypot(dx,dy);
    for(;left<=distance;left+=interval){
      if(++count>100000)throw Error('Use a shorter stroke or increase spacing.');
      const t=left/distance;
      stamp(x+dx*t,y+dy*t,d.pressure[i-1]*(1-t)+d.pressure[i]*t);
    }
    left-=distance;
  }
}

function strokePath(c,stroke){
  c.lineCap=c.lineJoin='round';
  c.strokeStyle=c.fillStyle=stroke.color;
  c.lineWidth=stroke.size;
  if(stroke.dynamics){
    const d=stroke.dynamics;
    c.save(); c.globalAlpha=d.opacity*d.flow/10000;
    dabs(stroke,(x,y,p)=>{
      const r=stroke.size*Math.max(.05,p)/2;
      if(d.hardness<100){
        const gradient=c.createRadialGradient(x,y,r*d.hardness/100,x,y,r);
        gradient.addColorStop(0,stroke.color);gradient.addColorStop(1,stroke.color+'00');
        c.fillStyle=gradient;
      }
      c.beginPath();c.arc(x,y,r,0,Math.PI*2);c.fill();
    });
    c.restore();
  }else{
    c.beginPath();
    if(stroke.points.length===1){c.arc(...stroke.points[0],stroke.size/2,0,Math.PI*2);c.fill();}
    else {c.moveTo(...stroke.points[0]);for(const pt of stroke.points.slice(1))c.lineTo(...pt);c.stroke();}
  }
}

function layerMask(c,layer){
  if (layer.maskOff || !layer.mask?.length)return;
  const matte=document.createElement('canvas');
  matte.width=c.canvas.width;matte.height=c.canvas.height;
  const m=matte.getContext('2d');
  m.fillStyle='#fff';m.fillRect(0,0,matte.width,matte.height);
  m.setTransform(c.getTransform());
  for(const stroke of layer.mask){
    m.globalCompositeOperation=stroke.erase?'destination-out':'source-over';
    strokePath(m,stroke);
  }
  c.save();c.resetTransform();c.globalCompositeOperation='destination-in';c.drawImage(matte,0,0);c.restore();
  matte.width=matte.height=1;
}

function effects(c,layer,scale){
  if(!Object.values(layer.effects||{}).some(f=>f.on))return;
  const alpha=document.createElement('canvas'), tmp=document.createElement('canvas');
  alpha.width=tmp.width=c.canvas.width;alpha.height=tmp.height=c.canvas.height;
  alpha.getContext('2d').drawImage(c.canvas,0,0);
  const g=tmp.getContext('2d');
  c.save(); c.resetTransform();
  for(const key of ['overlay','inner','outline','shadow']){
    const fx=layer.effects[key]; if(!fx?.on)continue;
    const r=Math.max(.5,fx.size*scale);
    g.globalCompositeOperation='source-over';g.clearRect(0,0,tmp.width,tmp.height);
    g.fillStyle=fx.color;
    if (key==='outline') {
      for(let i=0;i<24;i++)g.drawImage(alpha,r*Math.cos(i*Math.PI/12),r*Math.sin(i*Math.PI/12));
    } else if(key==='inner') {
      g.fillRect(0,0,tmp.width,tmp.height);
      g.globalCompositeOperation='destination-out';g.drawImage(alpha,r,r);
    } else g.drawImage(alpha,0,0);
    g.globalCompositeOperation='source-in';g.fillRect(0,0,tmp.width,tmp.height);
    c.globalAlpha=fx.opacity/100;
    c.globalCompositeOperation=['overlay','inner'].includes(key)?'source-atop':'destination-over';
    if(key==='shadow') {
      c.shadowColor=fx.color;c.shadowBlur=r;c.shadowOffsetX=r;c.shadowOffsetY=r;
    }
    c.drawImage(tmp,0,0);
  }
  c.restore();alpha.width=alpha.height=tmp.width=tmp.height=1;
}

export function axes(layer){
  return [layer.scale*(layer.scaleX??1)*(layer.flipX?-1:1),layer.scale*(layer.scaleY??1)*(layer.flipY?-1:1)];
}

export function transform(layer, x, y, inverse = false) {
  const angle = layer.angle * Math.PI / 180 * (inverse ? -1 : 1);
  const cos = Math.cos(angle), sin = Math.sin(angle);
  const [sx,sy]=axes(layer);
  if (inverse) { x -= layer.x; y -= layer.y; }
  else {x*=sx;y*=sy;}
  const a = x * cos - y * sin, b = x * sin + y * cos;
  return inverse ? [a/sx,b/sy] : [layer.x+a,layer.y+b];
}

export function adjusted(l, action, start, end, snap=false) {
  const [x,y] = start, [u,v] = end;
  if (action === 'scale') {
    const radius = Math.max(1,Math.hypot(x-l.x,y-l.y));
    const scale=Math.round(100*l.scale*Math.hypot(u-l.x,v-l.y)/radius)/100;
    return {...l,scale:clamp(scale,l.minScale??.05,l.maxScale??5)};
  }
  const delta = Math.atan2(v-l.y,u-l.x) - Math.atan2(y-l.y,x-l.x);
  const step = snap ? 15 : 1;
  const degrees = step*Math.round((l.angle+delta*180/Math.PI)/step);
  return {...l,angle:(degrees+900)%360-180};
}

function union(a,b) {
  if (!a) return b;
  const x=Math.min(a.x,b.x), y=Math.min(a.y,b.y);
  return {x,y,width:Math.max(a.x+a.width,b.x+b.width)-x,
    height:Math.max(a.y+a.height,b.y+b.height)-y};
}

export function groupFrame(layers,id,bounds) {
  const members=layers.filter(l=>l.group?.id===id);
  let rect;
  for (const l of members) {
    if (!shown(l) || !l.opacity || (l.kind==='paint' && !l.strokes.length)) continue;
    rect=union(rect,bounds(l));
  }
  if (!rect) return null;
  const {width,height}=rect, x=rect.x+width/2, y=rect.y+height/2;
  const scales=members.map(l=>l.scale);
  return {kind:'group',id,x,y,origin:[x,y],angle:0,scale:1,width,height,
    minScale:.05/Math.min(...scales),maxScale:5/Math.max(...scales)};
}

export function transformedGroup(layers,frame) {
  // Start from the unchanged anchors for each draft. No resampling or cumulative rounding.
  return layers.map(l=>{
    if (l.group?.id!==frame.id) return l;
    const [x,y]=transform(frame,l.x-frame.origin[0],l.y-frame.origin[1]);
    const angle=l.angle+frame.angle;
    return {...l,x,y,scale:clamp(l.scale*frame.scale,.05,5),
      angle:angle>180 ? angle-360 : angle< -180 ? angle+360 : angle};
  });
}

export function rectangle(l, [left,top,right,bottom], w, h) {
  const points = [[left,top],[right,top],[right,bottom],[left,bottom]].map(p => transform(l,...p));
  const xs = points.map(p => p[0]), ys = points.map(p => p[1]);
  const margin=Math.ceil(Math.max(2,layerPadding(l)));
  const x = clamp(Math.floor(Math.min(...xs))-margin,0,w-1), y = clamp(Math.floor(Math.min(...ys))-margin,0,h-1);
  return {x, y, width:clamp(Math.ceil(Math.max(...xs))+margin,x+1,w)-x,
    height:clamp(Math.ceil(Math.max(...ys))+margin,y+1,h)-y};
}

function layerPadding(l) {
  return Math.max(2,...['outline','shadow'].map(k=>l.effects?.[k]?.on?l.effects[k].size*(k==='shadow'?4:1)+2:0));
}

function setFont(c, l) {
  c.letterSpacing=(l.tracking||0)+'px';
  c.font = (l.bold ? '700' : '400') + ' ' + l.size + 'px "' + (l.font === 'mono' ? 'Geist Mono' : 'Instrument Sans') + '"';
  c.textBaseline = 'middle';
  c.textAlign = l.align;
  c.fillStyle = l.color;
}

// The same layout function measures and draws each layer. Everything is relative to its anchor.
function content(c, layer, images, draw) {
  const l = layer;
  if (l.kind==='shape'){
    const x=l.width/2,y=l.height/2, pad=l.shape==='line'?l.weight/2:0;
    if(draw){
      c.fillStyle=c.strokeStyle=l.color;
      if(l.shape==='ellipse'){c.beginPath();c.ellipse(0,0,x,y,0,0,2*Math.PI);c.fill();}
      else if(l.shape==='line'){c.lineWidth=l.weight;c.beginPath();c.moveTo(-x,0);c.lineTo(x,0);c.stroke();}
      else c.fillRect(-x,-y,l.width,l.height);
    }
    const bound=l.shape==='line'?pad:y;
    return [-x,-bound,x,bound];
  }
  if (l.kind === 'image') {
    const image = images.get(l.src);
    const w = l.width, h = w * image.naturalHeight / image.naturalWidth;
    if (draw) c.drawImage(image, -w/2, -h/2, w, h);
    return [-w/2,-h/2,w/2,h/2];
  }
  let left = Infinity, right = -Infinity, top = Infinity, bottom = -Infinity;
  const include = (x,y,r=0) => {
    left = Math.min(left,x-r); top = Math.min(top,y-r);
    right = Math.max(right,x+r); bottom = Math.max(bottom,y+r);
  };
  if (l.kind === 'text') {
    setFont(c,l);
    const lines = l.text.split('\n');
    lines.forEach((s,i) => {
      const y = (i-(lines.length-1)/2) * (l.leading??1.15) * l.size;
      if (draw) c.fillText(s,0,y);
      else {
        const m = c.measureText(s);
        include(-m.actualBoundingBoxLeft,y-m.actualBoundingBoxAscent);
        include(m.actualBoundingBoxRight,y+m.actualBoundingBoxDescent);
      }
    });
  } else {
    c.lineCap = c.lineJoin = 'round';
    for (const stroke of l.strokes) {
      if (!draw) {
        if (!stroke.erase) for (const [x,y] of stroke.points) include(x,y,stroke.size/2);
        continue;
      }
      c.globalCompositeOperation = stroke.erase ? 'destination-out' : 'source-over';
      strokePath(c,stroke);
    }
  }
  return left === Infinity ? [0,0,0,0] : [left,top,right,bottom];
}

export async function decode(src) {
  const image = new Image();
  image.src = src;
  await image.decode();
  if (Math.max(image.naturalWidth,image.naturalHeight) > 16384 ||
      image.naturalWidth * image.naturalHeight > 50000000) throw Error('Choose an image up to 50 megapixels.');
  return image;
}

export function renderer(canvas, photo, width, height, images) {
  const ctx = canvas.getContext('2d');
  const tile = document.createElement('canvas'), c = tile.getContext('2d');
  const bounds = l => rectangle(l,content(c,l,images,false),width,height);
  function raster(l, scale, clipBase=null, rect=bounds(l)) {
    tile.width = Math.ceil(rect.width * scale);
    tile.height = Math.ceil(rect.height * scale);
    c.scale(scale,scale);
    c.translate(l.x-rect.x,l.y-rect.y);
    c.rotate(l.angle * Math.PI / 180);
    c.scale(...axes(l));
    c.imageSmoothingQuality = 'high';
    content(c,l,images,true);
    layerMask(c,l);
    effects(c,l,scale);
    if(l.clip && clipBase){
      c.resetTransform();c.globalCompositeOperation='destination-in';
      c.globalAlpha=shown(clipBase.layer)?clipBase.layer.opacity/100:0;
      c.drawImage(clipBase.alpha,(clipBase.x-rect.x)*scale,(clipBase.y-rect.y)*scale);
    }
    return rect;
  }
  // Cache the preceding tile only when the following layer explicitly clips to it.
  function below(layers,i,rect){
    if(!layers[i+1]?.clip) return null;
    const alpha=document.createElement('canvas');
    alpha.width=tile.width;alpha.height=tile.height;
    alpha.getContext('2d').drawImage(tile,0,0);
    return {layer:layers[i],alpha,x:rect.x,y:rect.y};
  }
  const ratio = Math.min(1, 2048 / Math.max(width,height));
  canvas.width = Math.max(1,Math.round(width * ratio));
  canvas.height = Math.max(1,Math.round(height * ratio));
  const unit = () => width / Math.max(1,canvas.getBoundingClientRect().width);
  function handles(layer) {
    let [x,y,r,b] = layer.kind==='group'
      ? [-layer.width/2,-layer.height/2,layer.width/2,layer.height/2]
      : content(c,layer,images,false);
    const pad = 5*unit()/layer.scale;
    x-=pad; y-=pad; r+=pad; b+=pad;
    const corners = [[x,y],[r,y],[r,b],[x,b]].map(p=>transform(layer,...p));
    const mid = (x+r)/2;
    let stem = transform(layer,mid,y), knob = transform(layer,mid,y-5*pad);
    if (knob[0]<0 || knob[0]>width || knob[1]<0 || knob[1]>height) {
      stem = transform(layer,mid,b); knob = transform(layer,mid,b+5*pad);
    }
    return {corners,stem,knob};
  }
  function drawHandles(layer) {
    const {corners,stem,knob} = handles(layer), px=unit(), side=9*px;
    ctx.save();
    ctx.scale(ratio,ratio);
    ctx.beginPath(); ctx.moveTo(...corners[0]);
    for (const corner of corners.slice(1)) ctx.lineTo(...corner);
    ctx.closePath(); ctx.moveTo(...stem); ctx.lineTo(...knob);
    ctx.strokeStyle='#12161c'; ctx.lineWidth=3*px; ctx.stroke();
    ctx.strokeStyle='#fff';ctx.lineWidth=px;ctx.stroke();
    ctx.fillStyle='#fff';ctx.strokeStyle='#171a20';
    for (const [x,y] of corners) {
      ctx.fillRect(x-side/2,y-side/2,side,side);
      ctx.strokeRect(x-side/2,y-side/2,side,side);
    }
    ctx.beginPath();ctx.arc(...knob,side*.62,0,2*Math.PI);ctx.fill();ctx.stroke();
    ctx.restore();
  }
  return {
    frame(layers,id) {
      return groupFrame(layers,id,bounds);
    },
    handle(layer,x,y) {
      const {corners,knob}=handles(layer);
      const close=([a,b])=>Math.hypot(a-x,b-y)<=14*unit();
      return close(knob)?'rotate':corners.some(close)?'scale':'move';
    },
    pick(layers,x,y) {
      function hit(l) {
        if (!shown(l) || !l.opacity) return false;
        tile.width=tile.height=1;
        c.translate(l.x-Math.floor(x),l.y-Math.floor(y));
        c.rotate(l.angle*Math.PI/180); c.scale(...axes(l));
        content(c,l,images,true);
        layerMask(c,l);
        return c.getImageData(0,0,1,1).data[3]>0;
      }
      for (let i=layers.length-1;i>=0;i--) {
        if (!hit(layers[i])) continue;
        let base=i;
        while (base>0 && layers[base].clip) base--;
        if (base===i || hit(layers[base])) return i;
      }
      return -1;
    },
    sample(layers,x,y) {
      this.draw(layers,-1,false);
      const data=ctx.getImageData(clamp(Math.floor(x*ratio),0,canvas.width-1),
        clamp(Math.floor(y*ratio),0,canvas.height-1),1,1).data;
      return '#'+Array.from(data.slice(0,3),n=>n.toString(16).padStart(2,'0')).join('');
    },
    draw(layers, index, outline, draft, groupId) {
      ctx.drawImage(photo,0,0,canvas.width,canvas.height);
      let selected, base;
      layers.forEach((l,i) => {
        if (!shown(l) && !layers[i+1]?.clip) {base=null;return;}
        const rect = raster(l,ratio,base);
        if(!l.clip)base=below(layers,i,rect);
        if (!shown(l)) return;
        ctx.save();
        ctx.globalAlpha = l.opacity / 100;
        ctx.globalCompositeOperation = l.blend === 'normal' ? 'source-over' : l.blend;
        ctx.drawImage(tile,rect.x*ratio,rect.y*ratio);
        ctx.restore();
        if (groupId ? l.group?.id===groupId && l.opacity && (l.kind!=='paint' || l.strokes.length) : i===index)
          selected=union(selected,rect);
      });
      if (draft) drawHandles(draft);
      else if (outline && selected && selected.width > 5 && selected.height > 5) {
        const {x,y,width:w,height:h} = selected;
        ctx.save();
        ctx.scale(ratio,ratio);
        const px=unit(), pad=4*px;
        const border=[x-pad,y-pad,w+2*pad,h+2*pad];
        ctx.lineWidth = Math.max(1/ratio,px);
        ctx.strokeStyle = '#101316cc'; ctx.strokeRect(...border);
        ctx.setLineDash([5*px,4*px]);
        ctx.strokeStyle = '#fff'; ctx.strokeRect(...border);
        ctx.restore();
      }
    },
    export(layers) {
      let bytes = 0;
      try {
        // Mirror _rasters before allocating any full-size canvas. Hidden layers
        // also travel to the server. Use the exact clipped, padded rectangles.
        const rects = layers.map(bounds);
        const pixels = rects.reduce((n,r)=>n+r.width*r.height,0);
        if (pixels > pixelLimit)
          throw Error('Layers need '+pixels.toLocaleString()+' pixels. Reduce layer sizes or remove layers to fit 100 MP, including hidden layers.');
        return layers.map((l,i) => {
          const {name,opacity,blend,visible} = l;
          const {x,y}=raster(l,1,null,rects[i]);
          const png = tile.toDataURL('image/png');
          if (png === 'data:,') throw Error('Cannot render “'+name+'”. Reduce its size and try again.');
          bytes += png.length;
          if (bytes > 95*1024*1024)
            throw Error('Encoded layers exceed 95 MiB. Reduce layer sizes or remove layers and try again.');
          return {name,opacity,blend,visible,x,y,png,group:l.group,clip:i>0 && !!l.clip};
        });
      } finally { tile.width = tile.height = 1; }
    },
  };
}

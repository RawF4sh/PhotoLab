// The editor, history and exports share document pixels. Preview scaling only changes the canvas.
export const modes = ['normal','multiply','screen','overlay','darken','lighten','difference'];
export const limit = 24;
export const clamp = (x, lo, hi) => Math.min(hi, Math.max(lo, x));
export const shown = layer => !!layer?.visible && layer.group?.visible !== false;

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
      now = {layers, index, whole};
    },
    patch(props, batch) {
      if (!this.current) return;
      this.change(now.layers.map((l, i) => i === now.index ? {...l,...props} : l), now.index, batch);
    },
    undo() { go(back, forward); },
    redo() { go(forward, back); },
    end() { lastBatch = null; },
    saved(layers) { saved = layers; lastBatch = null; },
  };
}

export function transform(layer, x, y, inverse = false) {
  const angle = layer.angle * Math.PI / 180 * (inverse ? -1 : 1);
  const cos = Math.cos(angle), sin = Math.sin(angle);
  if (inverse) { x -= layer.x; y -= layer.y; }
  const a = x * cos - y * sin, b = x * sin + y * cos;
  return inverse ? [a / layer.scale, b / layer.scale] : [layer.x + a * layer.scale, layer.y + b * layer.scale];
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
  const x = clamp(Math.floor(Math.min(...xs))-2,0,w-1), y = clamp(Math.floor(Math.min(...ys))-2,0,h-1);
  return {x, y, width:clamp(Math.ceil(Math.max(...xs))+2,x+1,w)-x,
    height:clamp(Math.ceil(Math.max(...ys))+2,y+1,h)-y};
}

function setFont(c, l) {
  c.font = (l.bold ? '700' : '400') + ' ' + l.size + 'px "' + (l.font === 'mono' ? 'Geist Mono' : 'Instrument Sans') + '"';
  c.textBaseline = 'middle';
  c.textAlign = l.align;
  c.fillStyle = l.color;
}

// The same layout function measures and draws each layer. Everything is relative to its anchor.
function content(c, layer, images, draw) {
  const l = layer;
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
      const y = (i-(lines.length-1)/2) * 1.15 * l.size;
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
      c.strokeStyle = c.fillStyle = stroke.color;
      c.lineWidth = stroke.size;
      c.beginPath();
      if (stroke.points.length === 1) {
        c.arc(...stroke.points[0],stroke.size/2,0,Math.PI*2);
        c.fill();
      } else {
        c.moveTo(...stroke.points[0]);
        for (let i=1; i<stroke.points.length; i++) c.lineTo(...stroke.points[i]);
        c.stroke();
      }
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
  function raster(l, scale) {
    const rect = rectangle(l,content(c,l,images,false),width,height);
    tile.width = Math.ceil(rect.width * scale);
    tile.height = Math.ceil(rect.height * scale);
    c.scale(scale,scale);
    c.translate(l.x-rect.x,l.y-rect.y);
    c.rotate(l.angle * Math.PI / 180);
    c.scale(l.scale,l.scale);
    c.imageSmoothingQuality = 'high';
    content(c,l,images,true);
    return rect;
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
      return groupFrame(layers,id,l=>rectangle(l,content(c,l,images,false),width,height));
    },
    handle(layer,x,y) {
      const {corners,knob}=handles(layer);
      const close=([a,b])=>Math.hypot(a-x,b-y)<=14*unit();
      return close(knob)?'rotate':corners.some(close)?'scale':'move';
    },
    pick(layers,x,y) {
      for (let i=layers.length-1;i>=0;i--) {
        const l=layers[i];
        if (!shown(l) || !l.opacity) continue;
        tile.width=tile.height=1;
        c.translate(l.x-Math.floor(x),l.y-Math.floor(y));
        c.rotate(l.angle*Math.PI/180); c.scale(l.scale,l.scale);
        content(c,l,images,true);
        if (c.getImageData(0,0,1,1).data[3]) return i;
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
      let selected;
      layers.forEach((l,i) => {
        if (!shown(l)) return;
        const rect = raster(l,ratio);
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
      let pixels = 0, bytes = 0;
      try {
        return layers.map(l => {
          const {name,opacity,blend,visible} = l;
          const {x,y} = raster(l,1);
          pixels += tile.width * tile.height;
          const png = tile.toDataURL('image/png');
          bytes += png.length;
          if (png === 'data:,' || pixels > 100000000 || bytes > 95*1024*1024)
            throw Error('Layers are too large to export. Try a smaller image or fewer layers.');
          return {name,opacity,blend,visible,x,y,png,group:l.group};
        });
      } finally { tile.width = tile.height = 1; }
    },
  };
}

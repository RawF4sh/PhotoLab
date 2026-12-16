// A folder is a contiguous run in the bottom-to-top raster stack. Preserve child
// order and individual eye switches, including when the folder itself is hidden.
export function span(layers, index, whole=true) {
  const id = whole && layers[index]?.group?.id;
  let first=index, last=index;
  if (id) {
    while (layers[first-1]?.group?.id===id) first--;
    while (layers[last+1]?.group?.id===id) last++;
  }
  return {first,last};
}

// Only sibling folders may move inside a parent. Dropping an unrelated item above
// a nested stack must never split that parent into two disconnected runs.
export function outerSpan(layers, index) {
  const parent=layers[index]?.group?.parent?.id;
  if (!parent) return span(layers,index);
  let first=index, last=index;
  while (layers[first-1]?.group?.parent?.id===parent) first--;
  while (layers[last+1]?.group?.parent?.id===parent) last++;
  return {first,last};
}

function siblingBounds(layers,index) {
  const group=span(layers,index), parent=outerSpan(layers,index);
  return group.first!==parent.first || group.last!==parent.last ? parent : null;
}

export function nextId(layers) {
  const taken=new Set(layers.flatMap(l=>[l.group?.id,l.group?.parent?.id]));
  let id=1;
  while (taken.has(id)) id++;
  return id;
}

export function groupRange(layers, first, last, name) {
  if (first<0 || last<first || last>=layers.length || layers.slice(first,last+1).some(l=>l.group))
    throw Error('Choose adjacent layers outside existing groups.');
  const group={id:nextId(layers),name,visible:true};
  return layers.map((l,i)=>i>=first && i<=last ? {...l,group} : l);
}

export function ungrouped(layers, id) {
  return layers.map(l=>{
    if (l.group?.id!==id) return l;
    const {group,...child}=l;
    return {...child,visible:group.visible && group.parent?.visible!==false && child.visible};
  });
}

// A placed PSD or copied folder has its own ID space. Never join adjacent folders
// by accident, even when the source and destination use the same name and ID.
export function freshGroups(layers, items) {
  const groups=new Map(), parents=new Map(), used=layers.slice();
  return items.map(l=>{
    if (!l.group) return l;
    if (!groups.has(l.group.id)) {
      const group={...l.group,id:nextId(used)};
      if(group.parent){
        if(!parents.has(group.parent.id)) parents.set(group.parent.id,{...group.parent,id:nextId([...used,{group}])});
        group.parent=parents.get(group.parent.id);
      }
      groups.set(l.group.id,group);
      used.push({group});
    }
    return {...l,group:groups.get(l.group.id)};
  });
}

export function canMove(layers, index, whole, direction) {
  if (!layers[index]) return false;
  const {first,last}=span(layers,index,whole);
  const neighbor=direction>0 ? last+1 : first-1;
  const siblings=whole && siblingBounds(layers,index);
  if (siblings) return neighbor>=siblings.first && neighbor<=siblings.last;
  const parent=!whole && layers[index].group;
  return !!layers[neighbor] && (!parent || layers[neighbor].group?.id===parent.id);
}

export function reordered(layers, index, whole, direction, toEdge=false) {
  if (!canMove(layers,index,whole,direction)) return null;
  const {first,last}=span(layers,index,whole);
  const neighbor=direction>0 ? last+1 : first-1;
  const siblings=whole && siblingBounds(layers,index);
  const topLevel=!siblings && (whole || !layers[index].group);
  const across=topLevel ? outerSpan(layers,neighbor) : span(layers,neighbor,whole);
  const bounds=siblings || (topLevel ? {first:0,last:layers.length-1} : span(layers,index));
  const delta=toEdge ? (direction>0 ? bounds.last-last : bounds.first-first)
    : direction*(across.last-across.first+1);
  const copy=layers.slice();
  const picked=copy.splice(first,last-first+1);
  copy.splice(first+delta,0,...picked);
  return {layers:copy,index:index+delta};
}

// Find also reaches hidden layers and folded folders. Return document indices
// so duplicate names remain distinct and a jump never changes the stack order.
export function findLayers(layers, query) {
  const term=query.trim().toLowerCase(), matches=[];
  if (!term) return matches;
  for (let i=layers.length-1;i>=0;i--) {
    const l=layers[i];
    if ([l.name,l.kind,l.group?.name,l.group?.parent?.name].some(s=>s?.toLowerCase().includes(term)))
      matches.push(i);
  }
  return matches;
}

// The same list drives keyboard selection and the Layers panel, front to back.
export function visibleRows(layers, folded) {
  const rows=[];
  for (let index=layers.length-1;index>=0;index--) {
    const group=layers[index].group;
    if (group && layers[index+1]?.group?.id!==group.id) rows.push({index,whole:true});
    if (!group || !folded.has(group.id)) rows.push({index,whole:false});
  }
  return rows;
}

// Convert a drop into one splice, counting positions before removing the source.
// A folder row represents its complete run. Its middle accepts a single layer.
export function relocated(layers, from, to, where) {
  if (!layers[from.index] || !layers[to.index]) return null;
  const source=span(layers,from.index,from.whole);
  const siblings=from.whole && siblingBounds(layers,from.index);
  if (siblings && (to.index<siblings.first || to.index>siblings.last)) return null;
  const target=to.whole && !siblings && where!=='inside'
    ? outerSpan(layers,to.index) : span(layers,to.index,to.whole);
  const dest=layers[to.index].group;
  if (where==='inside' && (!to.whole || !dest || from.whole)) return null;
  if (from.whole && dest && !to.whole) return null;
  const group=(where==='inside' || !to.whole) ? dest : undefined;
  let at=where==='below' ? target.first : target.last+1;
  if (at>source.first && at<=source.last) return null;
  const result=layers.slice();
  const picked=result.splice(source.first,source.last-source.first+1);
  if (at>source.last) at-=picked.length;
  if (!from.whole && picked[0].group?.id!==group?.id) {
    const {group:prior,...layer}=picked[0];
    if (prior && (!prior.visible || prior.parent?.visible===false)) layer.visible=false;
    picked[0]=group ? {...layer,group} : layer;
  } else if (at===source.first) return null;
  result.splice(at,0,...picked);
  return {layers:result,index:at+picked.length-1,whole:from.whole};
}

export function rowDrags(state,apply) {
  let from;
  function clear() {
    if (from) delete from.item.dataset.drag;
    from=null;
  }
  return function bind(item,button,index,whole) {
    const to={index,whole};
    button.draggable=true;
    button.addEventListener('dragstart',e=>{
      from={index,whole,item,layers:state.layers};
      e.dataTransfer.effectAllowed='move';
      e.dataTransfer.setData('application/x-autoedit-layer',String(index));
      item.dataset.drag='true';
    });
    button.addEventListener('dragend',clear);
    function destination(e) {
      if (!from || from.layers!==state.layers) return null;
      const box=item.getBoundingClientRect(), y=(e.clientY-box.top)/box.height;
      const where=whole && !from.whole && y>.22 && y<.78 ? 'inside' : y>.5 ? 'below' : 'above';
      const result=relocated(state.layers,from,to,where);
      if (result) item.dataset.drop=where;
      else delete item.dataset.drop;
      return result;
    }
    item.addEventListener('dragover',e=>{
      if (!from) return;
      e.preventDefault();
      e.dataTransfer.dropEffect=destination(e)?'move':'none';
    });
    item.addEventListener('dragleave',e=>{
      if (!item.contains(e.relatedTarget)) delete item.dataset.drop;
    });
    item.addEventListener('drop',e=>{
      if (!from) return;
      e.preventDefault();e.stopPropagation();
      const result=destination(e);
      delete item.dataset.drop;
      clear();
      if (result) apply(result);
    });
  };
}

export function stackCommand(e) {
  const mod=e.ctrlKey || e.metaKey;
  // Option and Shift can turn a bracket into a quote or brace on macOS.
  const key=({BracketLeft:'[',BracketRight:']',Comma:',',Period:'.'})[e.code] || e.key;
  if (e.altKey && !mod && !e.shiftKey && ['[',']',',','.'].includes(key))
    return {select:true,direction:['[',','].includes(key)?-1:1,edge:key===',' || key==='.'};
  if (mod && !e.altKey && (key==='[' || key===']'))
    return {select:false,direction:key==='['?-1:1,edge:e.shiftKey};
  return null;
}

// Match the coordinate range accepted by the editable document. A linked
// sibling can already be far outside the canvas even if the active one fits.
export const coordinateLimit=100000;
export function validPositions(layers) {
  return layers.every(l=>Math.max(Math.abs(l.x),Math.abs(l.y))<=coordinateLimit);
}

export function moveLinked(layers, index, patch) {
  const current=layers[index];
  const dx=(patch.x??current.x)-current.x, dy=(patch.y??current.y)-current.y;
  const next=layers.map((l,i)=>{
    if (i===index) return {...l,...patch};
    if (!current.link || l.link!==current.link || l.locked) return l;
    return {...l,x:l.x+dx,y:l.y+dy};
  });
  return validPositions(next) ? next : null;
}

export function moved(layers, id, dx, dy, width, height) {
  const members=layers.filter(l=>l.group?.id===id);
  // Clamp the offset just once. Edge contact must never squeeze the group.
  function offset(key, amount, size) {
    const anchors=members.map(l=>l[key]);
    const low=Math.min(0,-Math.min(...anchors)), high=Math.max(0,size-Math.max(...anchors));
    return Math.min(Math.floor(high),Math.max(Math.ceil(low),Math.round(amount)));
  }
  const x=offset('x',dx,width), y=offset('y',dy,height);
  return layers.map(l=>l.group?.id===id ? {...l,x:l.x+x,y:l.y+y} : l);
}

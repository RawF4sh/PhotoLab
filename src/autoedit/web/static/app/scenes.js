// Scenes across a folder (F68): the names a photographer reads, and what a tile, the Scene filter and
// the inspector say about the scene an export used. No imports: Folder and Photo load this file.

// The Scene field's choices, in its order. '' lets AutoEdit detect the scene.
export const SCENES = [['', 'Detect automatically'], ['sunset', 'Sunset'], ['twilight', 'Twilight'], ['daylight', 'Daylight'],
  ['mist', 'Overcast or mist'], ['landscape', 'Landscape'], ['people', 'People'], ['other', 'Other']];
const NAMES = { ...Object.fromEntries(SCENES), night: 'Night' };
export const sceneName = scene => NAMES[scene || ''] || scene;

// How Auto reached a scene it was not sure of, the most doubtful first. The Unsure entry of the
// filter and the order inside a scene read this one list.
export const UNSURE = ['broader', 'default', 'neighbours'];
const HOW = {   // how the scene was reached: [on the tile, as a sentence]
  broader: ['unsure', 'Auto could not tell the light, so it used the broader scene.'],
  default: ['a guess', 'Nothing in the photo showed its light, so Auto took daylight.'],
  neighbours: ['from neighbours', 'The photo gave no sign of its own, so Auto took the scene of the photos taken around it.'],
  user: ['set by you', 'You set this scene.'],
};
const MADE = { true: 'Simple made the edit.', false: 'Auto made the edit.' };

// Keep on `file` what a job item or the answer of /run-one says about the export it made.
// With nothing given, the scene of the export is no longer known.
export function noteScene(file, from) {
  delete file.sceneUsed; delete file.sceneHow; delete file.autoSimple;
  if (!from || !from.scene) return file;
  file.sceneUsed = from.scene;
  if (from.scene_how) file.sceneHow = from.scene_how;
  if (typeof from.auto_simple === 'boolean') file.autoSimple = from.auto_simple;
  return file;
}

// What a tile says: {text, title}, or null when nothing is known. `chosen` is the scene saved for
// the photo. A scene reads as the export's own only when the export used it.
export function sceneLine(file, chosen) {
  const want = chosen || '', used = file.sceneUsed || '', mine = file.sceneHow === 'user';
  if (want ? !(mine && used === want) : mine) {
    return { pending: true, text: sceneName(want) + ' · not exported yet',
      title: (want ? 'Scene set to ' + sceneName(want) + ', not exported yet.' : 'The scene is detected again from the next edit on.')
        + (used ? ' The export used ' + sceneName(used) + (mine ? ', set by you.' : '.') : '') };
  }
  if (!used) return null;
  const how = HOW[file.sceneHow];
  return { text: sceneName(used) + (how ? ' · ' + how[0] : ''),
    title: ['Scene: ' + sceneName(used) + '.', how && how[1], MADE[file.autoSimple]].filter(Boolean).join(' ') };
}

export const isUnsure = file => UNSURE.includes(file.sceneHow);

// The Scene filter's entries: [value, label, count], counted over every photo given. '?unsure'
// and '?none' are not scenes; a scene's value is its name. The chosen entry stays when it is empty.
export function sceneOptions(files, chosen = '') {
  const counts = {};
  for (const f of files) if (f.sceneUsed) counts[f.sceneUsed] = (counts[f.sceneUsed] || 0) + 1;
  const ids = [...new Set([...SCENES.map(([id]) => id), ...Object.keys(counts).sort(), chosen])]
    .filter(id => id && id[0] !== '?' && (counts[id] || id === chosen));
  const none = files.filter(f => !f.sceneUsed).length;
  return [['', 'All scenes', files.length], ['?unsure', 'Unsure', files.filter(isUnsure).length],
    ...ids.map(id => [id, sceneName(id), counts[id] || 0]),
    ...(none || chosen === '?none' ? [['?none', 'No scene yet', none]] : [])];
}

export const sceneMatch = (file, filter) => !filter
  || (filter === '?unsure' ? isUnsure(file) : filter === '?none' ? !file.sceneUsed : file.sceneUsed === filter);

// For Array.prototype.sort, which is stable: the unsure photos first, the rest in the order given.
const rank = file => { const at = UNSURE.indexOf(file.sceneHow); return at < 0 ? UNSURE.length : at; };
export const unsureFirst = (a, b) => rank(a) - rank(b);

// The colour a region is drawn in, never the accent (F78): { name: 'var(--region-N)' }.
const REGION = new Map([['sky', 1], ['building', 2], ['trees', 3], ['foliage', 3], ['roof', 4], ['snow', 5], ['tower', 6], ['water', 7], ['skin', 8]]);
export function regionColors(names) {
  const taken = new Set(names.map(n => REGION.get(n))), all = [1, 2, 3, 4, 5, 6, 7, 8];
  const spare = all.filter(i => !taken.has(i)), pool = spare.length ? spare : all;
  // ponytail: past eight, two regions share a colour; their names tell them apart.
  let next = 0;
  return Object.fromEntries([...new Set(names)].map(n => [n, 'var(--region-' + (REGION.get(n) || pool[next++ % pool.length]) + ')']));
}

// Keep the centroid when it lies on the mask. For a gap between objects or a
// hole, use the nearest centre of a horizontal span inside the outline.
export function regionPin(pixels, width, height) {
  let sum = 0, x = 0, y = 0, peak = 0;
  for (let i = 3; i < pixels.length; i += 4) {
    const a = pixels[i]; if (!a) continue;
    const at = (i - 3) / 4;
    sum += a; x += a * (at % width + .5); y += a * (Math.floor(at / width) + .5);
    peak = Math.max(peak, a);
  }
  if (!sum) return null;
  x /= sum; y /= sum;
  const inside = (col, row) => pixels[(row * width + col) * 4 + 3] >= Math.min(128, peak);
  if (inside(Math.floor(x), Math.floor(y))) return [x / width, y / height];
  let best = Infinity, pin;
  for (let row = 0; row < height; row++) {
    for (let col = 0; col < width; col++) {
      if (!inside(col, row)) continue;
      const start = col;
      while (col < width && inside(col, row)) col++;
      const mid = (start + col) / 2;
      const distance = (mid - x) ** 2 + (row + .5 - y) ** 2;
      if (distance < best) { best = distance; pin = [mid / width, (row + .5) / height]; }
    }
  }
  return pin;
}

// The name a person reads for an engine op, wherever adjustments are listed.
const OP_NAMES = { temp: 'Temperature', shadows_ev: 'Shadow lift', burn_ev: 'Burn', curve: 'Tone curve', highlight_rolloff: 'Highlight roll-off',
  hsl_skin_sat: 'Skin saturation', hsl_green_sat: 'Green saturation', hsl_green_lum: 'Green luminance', hsl_blue_sat: 'Blue saturation',
  grade_shadows_temp: 'Shadow colour temperature', grade_shadows_tint: 'Shadow colour tint',
  grade_highlights_temp: 'Highlight colour temperature', grade_highlights_tint: 'Highlight colour tint',
  denoise: 'Noise reduction', denoise_stars: 'Noise reduction, stars spared', sharpen: 'Sharpening', sharpen_stars: 'Sharpening, stars spared',
  hot_pixels: 'Stuck pixels', lut: 'LUT' };
export const opName = op => {
  const t = OP_NAMES[op] || String(op).replaceAll('_', ' ').replace(/^bw\b/, 'B&W');
  return t.charAt(0).toUpperCase() + t.slice(1);
};

// Without SAM 3 the finder looks for a few fixed areas and nothing else (F151). `finds` is the list of
// them, null when it looks for any name. A name outside the list was not looked for: it may well be there.
export const unlooked = (finds, name) => !!finds && !finds.includes(name);
export const roughOnly = finds => 'Without SAM 3, AutoEdit finds only rough areas: '
  + finds.slice(0, -1).join(', ') + ' and ' + finds.at(-1) + '.';

// Scenes across a folder (F68): the names a photographer reads, and what a tile, the Scene filter and
// Automatic edit's result say about the scene an export used. No imports: three screens load this file.

// The Scene field's choices, in its order. '' lets AutoEdit detect the scene.
export const SCENES = [['', 'Detect automatically'], ['sunset', 'Sunset'], ['twilight', 'Twilight'], ['daylight', 'Daylight'],
  ['mist', 'Overcast or mist'], ['landscape', 'Landscape'], ['people', 'People'], ['other', 'Other']];
const NAMES = { ...Object.fromEntries(SCENES), night: 'Night' };
export const sceneName = scene => NAMES[scene || ''] || scene;

// How Auto reached a scene it was not sure of, the most doubtful first. The Unsure entry of the
// filter, the order inside a scene and Automatic edit's list all read this one list.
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
    return { text: sceneName(want) + ' · not exported yet',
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

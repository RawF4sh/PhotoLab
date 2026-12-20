# AutoEdit

A batch photo editor that recognises what a photo shows and edits it toward a goal for that kind
of photo. These are the words the product and its plans use.

## Photos

**Scene**:
The kind of photo, as the app recognises it: people, landscape or other, with finer scenes under
each (landscape: sunset, twilight, daylight, overcast or mist). Shown to the user, who can correct it.
Auto can be unsure of it: it guessed daylight, took the scene of the photos around it, or fell back
to the broader scene.
_Avoid_: image type, category, genre, kind

## Editing

**Generation**:
One request to Gemini's image model: a reduced copy of the photo's current edit and a prompt go out, one
new picture comes back. Paid, counted for the app session, and never repeated by itself.
_Avoid_: AI edit (that is the local edit), render

**Transfer**:
Carrying the change of a generated picture onto the full-size photo, on this computer. It can refuse a
picture that no longer matches the photo.
_Avoid_: upscale, export

**Goal**:
How a finished photo of one scene should look, held as measurements (brightness, contrast, sky and
shadow colour, saturation), not as slider values. Each photo is moved toward it by as much as it needs.
_Avoid_: target values, preset values

**Style**:
A named set of goals, one per scene. Built in, or saved by the user from their own fine-tuned edits.
_Avoid_: preset, look, profile

**Recipe**:
A fixed copy of one photo's settings, applied unchanged to other photos.
_Avoid_: preset, saved style

**Auto**:
The built-in style whose goals come from how good editors edit each scene, set bolder for
landscapes and subtle for portraits. Meant to become what the app gives when nothing is chosen.
_Avoid_: AI editor, automatic editor, smart edit

**Simple**:
The built-in light correction (exposure, shadows, highlights, a touch of contrast) that keeps a photo
looking as it was. The bar Auto must beat.
_Avoid_: Standard, Natural, Basic, default edit

## The app

**Projects**:
The start screen: the folders worked in, and the ways to open or edit one.
_Avoid_: Start, Home, Guided workspace

**Folder**:
The level of one folder: its grid, the settings for all its photos and its runs.
_Avoid_: Grid, Automatic edit

**Photo**:
The level of one photo, where it is edited and exported.
_Avoid_: Develop, Photo editor

**Installer build**:
AutoEdit as one file per system that brings its own Python: a `.dmg`, a Windows installer, an
AppImage. It holds the app and the stub; SAM 3 comes later, on a click.
_Avoid_: binary, bundle, frozen app

**Packages folder**:
The folder in the user's cache where an installer build keeps the SAM 3 packages it adds on a
click. Only AutoEdit imports from it.
_Avoid_: site-packages, venv

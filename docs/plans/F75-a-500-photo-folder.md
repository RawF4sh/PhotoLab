# F75. A walk through a folder of 500 photos

Status: closed 2026-12-07. Size S. Added 2026-12-07 from the review of 2026-12-06 (idea K,
ranked tenth; it needs nothing from the owner).

## Goal

F68 walked the app on folders of up to five photos. A wedding or a trip is hundreds. Finish line
B.3 of `PROJECT_ASSESSMENT.md` asks for at most 20 seconds per photo with SAM 3. Nothing has
measured the app on a large folder: whether its memory stays flat, whether the Folder view and the
result screen still load, and whether every photo gets its export and sidecar.

This is a check. It changes no code unless it finds a fault; a fault it finds is fixed under this
feature (if small) or written down here as a new feature (if not).

## The folder

500 generated landscapes, 4000 × 3000 (12 MP), JPEG quality 90, about 1.4 MB each: a sky with
clouds, a ridge, a meadow, a lake on half of them, up to six trees, 8 % of them dark (exposure
0.2 to 0.35). Every photo differs in its pixels, so no mask cache serves one photo for another,
and each has a capture time (a day of shots about a minute apart, a break every 40 photos). The
generator is a scratch script (`make_folder.py`, kept with the walk's notes outside the
repository): the photos are not committed. The EXIF description says "AutoEdit generated test
landscape; not a photograph".

## What is measured

The app is served from a frozen copy of the tree with `.venv/bin/python`, with Choose folder
answering the folder (no native dialog), and a scratch profile. The server's resident memory is
sampled every 5 seconds.

1. **Automatic edit, Simple, stub** (no model weights reachable, so `auto` resolves to the stub):
   choosing the folder, the export of 500, the result screen (its first tiles and **Show all**).
2. **The Folder view, stub:** opening the folder (its grid of 500), then **Edit 500 photos**.
3. **Automatic edit, Simple, SAM 3,** alone on the machine (one SAM 3 job at a time): the same
   export, with the time per photo.

For each: the time to open, the time per photo, the server's memory over the run (its first and
last hundred photos), that the export folder holds 500 exports and 500 sidecars, F74's batch
record while it runs (its size) and gone after, and what the result screen shows.

## Pass

- Memory flat: the server's memory over the last hundred photos is not above its first hundred by
  more than the swing within one hundred.
- Every one of the 500 photos has an export and a sidecar; the batch record is gone at the end.
- The result screen and the Folder view's grid load and scroll.
- SAM 3: at most 20 seconds per photo (B.3), on this machine.

## Decisions

### For the owner

None.

### Taken without the owner

None.

## Result

The machine was not quiet during the stub runs (load average 8 to 10, from other work of the same
run); the times per photo below are therefore upper bounds. Memory is the server's resident size,
sampled every 5 seconds.

### 1. Automatic edit, Simple, stub

- **Choosing the folder** of 500 took 0.5 s to show it.
- **The export** ran from 18:39:51 to 19:13:37: 4.05 s per photo (median 3.92 s).
- **Memory:** flat. The first hundred photos averaged 2.44 GB (1.60 to 3.53 GB), the last
  hundred 2.30 GB (1.50 to 3.66 GB); the highest sample of the run was 3.66 GB. The swing within a
  hundred (about 2 GB) is one 12 MP photo's working copies coming and going.
- **Files:** 500 exports and 500 sidecars. F74's record grew to 248 KB at 474 photos (about 0.5 KB
  a photo, rewritten after each photo as its `ponytail:` comment says: some 65 MB written over the
  batch) and was gone at the end.
- **The result screen:** "500 photos exported", the scenes (Landscape 278, People 107, Other 115),
  twelve tiles, **Show all 500 photos** (all 500 tiles in 60 ms; a page 43,441 px tall whose
  thumbnails load as they come into view, 320 px and about 4 KB each), and **Review 6 photos**.
  **Before** and **Why** work on the 500th tile.
- The stub called 107 generated landscapes "People". The stub's scene guess is not a classifier;
  with SAM 3 the scenes come from the regions it finds (part 3).

### 2. The Folder view, stub

- **Opening the folder** showed its grid in 152 ms. The grid is paged at 100 ("1–100 of 500",
  **Next page**). It scrolls: scrolled to its end, the last tile's thumbnail loads (thumbnails load
  as they come into view, 25 of 100 at that point), and **Next page** shows 101–200 of 500 (checked
  after part 3 on its server, where the grid opened in 263 ms).
- **Edit 500 photos** ran from 19:17:35 to 19:50:04: 3.90 s per photo (median 3.81 s). It
  exports straight into `AutoEdit Exports/`, beside part 1's subfolder, with a `run.json` of its
  own.
- **Memory:** flat. The first hundred photos averaged 2.50 GB (1.68 to 3.49 GB), the last hundred
  2.62 GB (1.87 to 3.53 GB); the highest sample was 3.72 GB. The server was part 1's, so it began
  where part 1 ended.
- **Files:** 500 exports and 500 sidecars; F74's record was gone at the end.
- **The done line:** "Done: 500 photos in AutoEdit Exports · 2 to look at", **Review queue · 2**,
  **Failed · 0**. The two were held for added highlight clipping (+0.52 % and +1.44 %). Part 1
  held six: the Folder view's export evens the folder's brightness (F68, item 5) and Automatic edit
  under Simple does not, so their edits differ. The scenes are part 1's.

### 3. Automatic edit, Simple, SAM 3

SAM 3 ran alone among this run's jobs. The machine's own daemons, a browser and a simulator still
ran (load average 5 to 8), and from about the 300th photo, for some 25 minutes, other apps also
kept the GPU busy (their graphics share of it read 29 to 81 %).

- **Choosing the folder** showed it in 107 ms.
- **The export** ran from 20:04:00 to 21:27:15: 9.98 s per photo (median 8.91 s), the slowest
  photo 15.4 s. B.3's bar of 20 s is met. SAM 3's own part, the segmenting, took 3.7 s a photo
  (median), and 8.0 s for the first, which loaded the model.
- **Time over the run:** 8.2 to 8.5 s a photo (the median of each fifty) for the first 300 photos;
  10.1 to 13.5 s for photos 301 to 450, while the segmenting took up to 7.8 s; 8.8 s again for the
  last fifty, in the same server. A slowdown inside the server would not have ended by itself.
  Afterwards five early photos segmented in 5.6 to 7.2 s in that server and in 4.0 to 5.0 s in a
  new process (after the photo that loaded the model), while the other apps' share of the GPU went
  from 15 to 81 %: too noisy to tell the two apart.
- **Memory:** flat. The resident size of the first hundred photos averaged 3.17 GB (2.21 to
  3.92 GB), of the last hundred 2.85 GB (1.82 to 3.51 GB); the highest sample was 3.92 GB. The
  resident size leaves out what SAM 3 keeps on the GPU. The process's footprint, which counts it
  (sampled every 30 s with `top`), stayed between 11 and 16 GB from the first photo to the last.
- **Files:** 500 exports and 500 sidecars, 1.1 GB (the sources are 1.0 to 1.4 MB, the exports at
  quality 95 about 2 MB). SAM 3's mask cache in the export folder, `.autoedit-masks`, holds 8.9 MB,
  about 18 KB a photo. F74's record listed the 500 photos at the start (99 KB), was 179 KB at 255
  photos, and was gone at the end.
- **The result screen:** "500 photos exported", **Landscape · 500 photos**, twelve tiles, **Show
  all 500 photos** (500 tiles in 10 ms; a page 43,403 px tall whose last thumbnail loads when
  scrolled to), and **Review 7 photos**. **Before** and **Why** work on the 500th tile; Why names
  the regions SAM 3 found (sky, mountain, grass) and the change to each.
- **Scenes:** Landscape for all 500. On the same photos the stub said Landscape 278, People 107 and
  Other 115 (part 1). The scene follows the regions found, and SAM 3 found sky, mountain, grass and
  water, and no skin or person.

### Pass

- Memory flat: yes, in all three parts. The last hundred photos were within 0.15 GB of the first
  hundred or below them, against a swing of 1.7 to 2 GB within a hundred.
- Every photo has an export and a sidecar, and the batch record is gone at the end: yes, 3 × 500.
- The result screen and the Folder view's grid load and scroll: yes.
- SAM 3 at most 20 s a photo: yes, 9.98 s (median 8.91 s), the slowest photo 15.4 s.

Nothing needed a fix, so F75 changed no code.

# F152: Generate a new version with Gemini, transferred to full size

Status: built on 2026-12-18 and walked in the browser against a stand-in for Gemini. Open, the owner's alone:
the first real request, and whether the installers carry OpenCV.

## Goal

On the Photo screen, one optional command sends a reduced copy of the photo and an English prompt
to Google's image model, receives an edited picture, and then carries that edit onto the full-size
photo on this computer. The photographer compares three pictures (their edit, Gemini's picture, the
full-size transfer) and saves the one they want as a new file.

The code comes from the owner's PhotoLab source bundle (a separate web app of theirs). Its Gemini
client and its transfer engine are reused. Its hosting parts are not.

## What exists

- AutoEdit: **Ask Gemini** (`decide/gemini.py`, `web/assist.py`, the panel in `photo_tools.js`)
  sends a 512-pixel preview and gets slider values back. It has the key field, a consent tick and a
  session cap of 20 calls and 0.25 USD. No picture ever comes back.
- The bundle: `gemini_image_api.py` (standard library only, one submission, no retry, no redirect,
  48 MiB answer cap, model `gemini-nano-banana-3` at `2K`) and the transfer engine
  `ai_transfer_v2.py` with `_common`, `_alignment` and `_detail` (about 1,500 lines, OpenCV and
  NumPy). The transfer registers Gemini's picture against the original, fits local light and colour
  on the original's pixel grid, and exports at the original's pixel dimensions. It refuses a pair
  whose scenes do not match.

## What is taken, and what is not

| From the bundle | Decision |
|---|---|
| Gemini image client | taken, as `decide/gemini_image.py`; the key comes in as an argument, as in `gemini.py` |
| Transfer engine, four files, and its three self-tests | taken unchanged, as the package `autoedit/transfer/` and `tests/test_transfer*.py` |
| Its own image import (`canonicalize_*`, `rendered_photo_input_*`, `color_managed_input.py`) | not taken; AutoEdit's decode and export already give an sRGB picture, RAW included |
| Auto mode, where a Codex CLI writes the prompt | not taken in this version; the photographer writes the prompt |
| Batch page, history, trash, workspaces per email | not taken; AutoEdit has projects and exports |
| Cloudflare Access, tunnel, launch agents | not taken; AutoEdit is a local app |
| SAM 3.1 masks for the transfer, region reconstruction, the language check | not taken in this version; the transfer runs on image structure, as the bundle does without SAM |

## Design

```text
Photo › Gemini › Generate a new version
  consent ticked, key present, OpenCV present, generations left
  render the photo's current edit at full size (the existing export path)   -> source.png
  reduce to at most 2560 px, sRGB JPEG quality 92                           -> input.jpg
  one request to Gemini (prompt + input.jpg)                                -> generated.jpg
  transfer(source.png, generated.jpg)  on this computer                     -> transferred.jpg
  show: Your edit | Gemini's picture | Full-size transfer
  Save writes a new file beside the exports; nothing is overwritten
```

- **Server.** `web/generate.py` holds the run: checks, the render, the request, the transfer. It
  runs as a background job, because a request can take a minute and a transfer of a 45-megapixel
  photo as long again. Routes under `/api/v1/generate`: start, status, the three pictures, redo the
  transfer with or without generated detail, save.
- **Consent.** The request must carry `allow_generate: true`. It is a different field from
  `allow_cloud`, so the tick for a 512-pixel preview never covers a 2560-pixel copy.
- **One request.** A run asks Gemini once. A timeout or a crash is never repeated by itself. Redoing
  the transfer is local and free.
- **Files.** A run's pictures live in a session folder that is cleared on shutdown. The photo's
  folder is untouched until **Save**, which writes `<name>-gemini.jpg` (and `-gemini-2`, …) in the
  export folder.
- **Not part of the edit stack.** The saved file is a finished picture. Sliders and regions do not
  apply to it afterwards.
- **OpenCV.** The transfer needs it. It is imported only inside `autoedit/transfer/`, on use.
  Without it the command says what is missing and sends nothing.

## Owner decisions (answered on 2026-12-18)

| # | Decision | Answer |
|---|---|---|
| O1 | Invariant 6 in `CLAUDE.md` says only a thumbnail and statistics leave the machine. This command sends a copy of up to 2560 pixels to Google. | Yes. Allowed for this one command, off until its own consent is ticked, with the size stated in the consent text. `CLAUDE.md` is reworded to say so. |
| O2 | How many generations one app session may send. Each is a paid request to an image model, and the existing 0.25 USD cap was made for text answers. | The owner gave no number and said: "don't use my key don't add my key". So: the key for this command comes only from the panel's field, for that app session. It is never read from the environment or a settings file, never stored, and no test or check sends a live request. The count stays at the proposed 10 a session until the owner names another. |
| O3 | What is sent: the photo with its current AutoEdit edit, or the untouched original. | The current edit. |
| O4 | The installers do not carry OpenCV. It is about 120 MB unpacked; the macOS installer is 42 MB today. | Not yet. The installed app shows the command with the reason it is unavailable; it works when AutoEdit runs from source with the `accel` extra. |

Taken without asking, and easy to change: the prompt is written by the photographer (no automatic
prompt); the model and size are the bundle's (`gemini-nano-banana-3`, `2K`).

## Tasks

| # | Task | Tier | Files | Proves it |
|---|---|---|---|---|
| T1 | Transfer engine in, with its self-tests as tests that skip without OpenCV | Builder | `src/autoedit/transfer/`, `tests/test_transfer*.py` | both test runners on the new files; `import autoedit.web.app` still works with OpenCV hidden |
| T2 | Gemini image client and its session count | Builder | `src/autoedit/decide/gemini_image.py`, `tests/test_gemini_image.py` | tests with a fake transport: request shape, one submission, no key in any message, answer cap, cap on the count |
| T3 | The run, its job and its routes | Builder, hard | `src/autoedit/web/generate.py`, `web/app.py`, `tests/test_generate.py`, the API contract test | fake provider: a run yields a transfer with the original's pixel dimensions; no consent, key, OpenCV or count left sends nothing; Save never overwrites |
| T4 | The panel | Builder | `photo_tools.js`, `photo.js`, `tests/js/generate.cjs` and its Python wrapper | JS test; the walk in the browser against the fake provider |
| T5 | Docs and wording | Tweaker | `README.md`, `APP_GUIDE.md`, `CHANGELOG.md`, `GLOSSARY.md`, `CLAUDE.md` (O1), `docs/FEATURE_PLAN.md` | `scripts/check_public_repo.py` |
| T6 | Check | Checker | read-only | the definition of done in `CLAUDE.md`; what leaves the computer, read from the code |

T1 and T2 do not share files and can run together. T3 needs both. T4 needs T3's routes.

## Results (2026-12-18)

- The four engine files are byte-for-byte the bundle's; its 64 self-test cases run as tests on both
  Python environments (OpenCV 4.13 and 5.0).
- Walked in the browser with a stand-in for Gemini on this computer, on a 22-megapixel photo: one
  request; the copy sent was 1707 x 2560 pixels with no EXIF; the transfer came back at 3840 x 5760;
  two saves made `-gemini.jpg` and `-gemini-2.jpg`; the originals stayed byte-for-byte the same;
  **Update the transfer** made no request; another photo showed no result.
- The walk found four faults, all fixed with a test each: the stage picture was hidden by the frame's
  own image rule, a stray "null" stood in the panel, the pressed view button did not change, and
  typing the key last left **Generate** off.
- The independent check found nothing to fix before the commit. Two of its notes were built: the panel
  asks the server for a photo's last finished run, so a page that lost the answer does not pay twice;
  and a test with a local server proves a redirect is never followed and the key travels only in its
  header.
- Left as they are: session folders of a crashed app stay in the system's temporary folder until the
  system clears it; the request follows the computer's proxy settings (over HTTPS).

## Acceptance

- Without consent, key, OpenCV or a generation left, the command gives the reason and the transport
  is never called (a test transport that fails when called).
- With the fake provider, one run makes exactly one request, and the transfer has the source's
  pixel dimensions.
- The original file and the existing exports are byte-for-byte unchanged after a run and a save.
- The key appears in no answer, log line, job record or file.
- The stub pipeline, both test suites and the public-repo check pass. No default pixel changes.
- Open, the owner's alone: one live generation, with the key typed by them, and the judgement of the result.

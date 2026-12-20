# Security and privacy

AutoEdit processes photos locally by default. The optional Anthropic decider requires
explicit cloud consent and a key; it sends a thumbnail and image statistics. SAM weights
are downloaded separately from Hugging Face. Those provider requests are subject to the
provider's policies.

**Generate a new version** (Photo › Gemini) is the one command that sends more than a thumbnail: one
copy of the photo of at most 2560 pixels, with no metadata, and your prompt go to Google's image model.
It asks for its own consent before every request, and it uses only a key typed into the app for that
session. The key is never read from the environment or a file, and it is not stored, logged or written
to any file. The picture that comes back is carried onto the full-size photo on this computer.

Selection setup (Settings › Object selection setup) reaches the network on two clicks. **Install**
runs pip in the app's own environment with a fixed list of packages; pip contacts the package
index it is configured for, with any credentials your pip configuration holds for it, and sends
its usual User-Agent (the versions of pip, Python, the operating system and a few build tools).
**Download** asks Hugging Face for the SAM 3 weights. A token pasted for it is sent to Hugging
Face as that download's authorization and is saved nowhere: not in a profile file, a log, the job
record, a response or the browser's storage. The Hugging Face library keeps it in the app's memory
until AutoEdit closes (a cache of its storage connections is keyed by the authorization header).
With the field empty, the library uses this computer's own Hugging Face sign-in, and may renew it
over the network first. Unless `HF_HUB_DISABLE_TELEMETRY` is set, the library's User-Agent also
names torch's version and any AI coding tool it detects, and once a day it fetches Hugging Face's
list of such tools (without a token) into its home folder. The app never accepts a licence for
you.

The installer builds (F69; none released yet) are made by a job from the source, each with a
`.sha256` file. Until a signing certificate is in use they are unsigned (on macOS: signed ad hoc),
so the operating system cannot say who made them: compare the checksum with the release page. An
installed AutoEdit adds the SAM 3 packages on a click with the pip that Python itself ships, from
the Python package index only (it reads no pip configuration), into a folder in your cache. That
code then runs inside AutoEdit, as after any install, and a signature on the app would not cover
it. On Linux the window is Qt WebEngine with Chromium's sandbox off, because an AppImage cannot
bring the system profile the sandbox needs. The window shows only what AutoEdit serves from this
computer: its own page, the pictures it makes and the editor it fetched (LightCraft), with the
photos opened in them. Programs AutoEdit opens from the window do not inherit that setting. There
is no update check.

The browser interface is intended for a trusted local machine, bound to loopback. Do not
host it as a public upload service or proxy it through Photo Lab without a separate
authentication, authorization, and storage design.

The edit history (`--history`, off by default) is `history.jsonl` in the profile folder, on this
computer only. A line holds the scene, the photo's statistics, the look's name (only a look the
library defines) and the user's own changes per target; never a path, a file name, pixels, a
typed sentence or a word the config files do not define. `autoedit history status` shows it and
`autoedit history clear --yes` deletes it.

A look file (`.aelook`, `autoedit looks export/import`) is TOML data and can never run code. Import
checks it whole before anything is written: known keys only, finite numbers inside each field's
limits, at most 16 kB, a plain name, habits only within `[limits]`, no `preserve_exposure`. It holds
no photos, paths or history. A look card (`looks card`) holds the pictures, the look's name and the
engine version, never file names.

A Style saved from your finished photos (`autoedit style save`) is two tables in the profile's
`styles.toml` and `targets.toml`. They hold numbers, the label you typed and the tables' names:
never a photo, a path or a file name. Measuring runs on this machine with the rules decider: no
language model is asked and nothing is sent. A profile file can come from someone else, so a saved Style
is checked whole before a run: a plain name, known keys only, finite numbers inside fixed limits,
goals only for landscape scenes, and either file over 256 kB is refused unread. A saved Style
holds no limits of its own: limits, fault checks and strength are Auto's.

Every file path in an API request must lie in a folder the user picked in the interface,
including a LUT file (`lut`). A `.cube` file is read as plain text by a strict reader: known
keywords only, a size limit, finite numbers; its error messages name the file, never its
content or folder.

## Sharing source and examples

- Keep API keys in your environment, outside source files. Never include them in issues,
  screenshots, command transcripts, or configuration committed to Git.
- Photos can contain GPS coordinates, camera serial numbers, owner names, and capture
  times. Sidecars and evaluation reports can contain filenames and absolute local paths.
  Publish deliberately reviewed copies with private metadata removed.
- Keep original photographs, RAW files, output galleries, assistant settings, private
  evaluation evidence, and model weights outside version control. Tests generate their
  fixtures locally.
- Run `python3 scripts/check_public_repo.py --history` and
  `gitleaks git . --log-opts=--all --redact=100` before a public release. These checks reduce
  accidental exposure; they do not prove that every kind of sensitive data is absent.
- A deletion commit does not remove earlier copies from Git history. If a credential was
  committed, revoke it before cleaning history. Existing clones must not push old history
  back after a cleanup.

## Reporting a problem

Use GitHub's private vulnerability reporting option on this repository when available.
If it is unavailable, open an issue asking for a private contact channel without posting
the exploit, credentials, photos, or personal data. Do not include sensitive material in
a public issue or pull request.

The MIT license covers the code. Photographs, third-party model weights, and external
services have separate permissions and terms.

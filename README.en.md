# GyroRoughCut

**English** ｜ [简体中文](README.zh-CN.md) · [中文+英文同页版](README.md) · [Usage Guide](docs/USAGE.en.md) · [FAQ](docs/FAQ.en.md)

![GyroRoughCut banner](docs/banner.svg)

> **Drop clips on your timeline → double-click one file → press Enter twice. In/out points cut automatically.**
> **115 4K clips finished in ~30–50 seconds in real-world tests. No AI, no internet, no video decoding, no rendering — original MP4 files are never modified.**

**Your gimbal keeps the shot steady; the gyroscope tells you which seconds are worth keeping.**
Built for **Sony camera shooters** covering events, weddings, tours and Vlogs — especially gimbal footage, where smooth start/stop camera moves show up cleanly in gyroscope data. Tripod shots work too (automatically keeps the calmest 4–6s in the middle).

Tested result (Sony A7S III, 4K 59.94fps, 115 clips): total duration **2225.8s → 500.2s kept (22.5%)**, 115/115 gyro hits, pure metadata reading took just **27–48 seconds**. It is a plain local program — deterministic Python, no AI models, no cloud.

![▶ 20-second demo: 115 clips auto rough-cut into a clean timeline](docs/media/demo.gif)

*▶ Above is a 20-second looping demo GIF (115 clips trimmed automatically). Want the 1080p original? [Download demo.mp4 (5 MB)](https://github.com/249859849-droid/gyro-roughcut/raw/main/docs/media/demo.mp4).*

---

## Which cameras work? (Read this before downloading)

- **Works out of the box: Sony cameras with in-body gyro recording** (the program reads the Sony `rtmd` track inside MP4 files; tested on **Sony A7S III** — full compatible model list below).
- **Non-Sony cameras (GoPro / DJI / Insta360 / Canon / smartphones) are NOT supported out of the box right now.** Those cameras also record gyro data, but in different container formats. If you run them here, their clips are tagged `no_gyro` and **kept at full original length** — safe, but not trimmed. (Developers can adapt the parser layer — see below.)
- **Tripod shots work.** Static clips keep the calmest **4–6s middle slice**, trimming off the fumbling before recording and reaching to press stop.
- **Transcoded / chat-app-compressed files** often lose the `rtmd` track. Those are also **kept at original length** — always use original camera-card MP4s.

---

## 3 steps to get started (double-click only, zero coding)

Regular users only ever need **one folder** in this repo: [`Start/`](Start). It contains just two files:

| Your computer | Double-click this file | Language |
|---|---|---|
| **Mac (macOS)** | **`Start/Mac.command`** | Menu follows your system language (press `L` inside the menu to switch zh / en anytime) |
| **Windows** | **`Start/Windows.bat`** | Same menu (defaults to English on English Windows) |

Everything inside `src/` is program internals — **you never need to open it**.

### Step 1: Download and unzip (no git required)

1. Click the green **`Code`** button at the top-right of this page → **`Download ZIP`** (or grab the latest release zip from [Releases](https://github.com/249859849-droid/gyro-roughcut/releases)).
2. Unzip it into a normal folder (e.g. `gyro-roughcut` on your Desktop).

(Git users can also run `git clone https://github.com/249859849-droid/gyro-roughcut.git`.)

### Step 2: Make sure Python 3 is installed (one-time check)

- **Windows:** Go to [python.org/downloads/windows/](https://www.python.org/downloads/windows/) and run **Windows installer (64-bit)**. On the **very first installer screen, tick `[x] Add python.exe to PATH`** at the bottom, then click `Install Now`.
  *(Without this checkbox, double-clicking `.bat` cannot find Python. The launcher window also explains this and opens the download page for you if Python is missing.)*
- **Mac:** macOS usually includes Python 3 — just try Step 3. If the window says Python 3 is missing, download the macOS installer from [python.org/downloads/macos/](https://www.python.org/downloads/macos/) and click Continue / Install.

**Python packages install themselves on first run.** If your computer is missing `numpy` (or `pycryptodome` for Jianying), the menu asks before installing. Type `y` + Enter and it installs automatically online. You only do this once.

### Step 3: Double-click and press Enter

#### 🎬 DaVinci Resolve

1. **Put your clips on a Resolve timeline** and make sure that timeline is open (not the Project Manager screen).
2. Enable Resolve's built-in scripting permission once (no plugin needed):
   Menu `DaVinci Resolve` → `Preferences` → `System` / `General` → set **"External scripting using" to "Local"** → **quit Resolve completely and reopen it**.
3. Double-click **`Start/Mac.command`** (or **`Start/Windows.bat`** on Windows):
   - Choose **`1` (DaVinci Resolve)** → Enter;
   - Choose a mode — **just press Enter to pick the default `1`: auto-backup your current timeline, then trim it in place (recommended)**.
4. After ~30–50s for ~115 clips, switch back to Resolve and press Space to review:
   - A backup timeline named `<name>_original_backup_HHMMSS(untrimmed)` is in your Media Pool — switch back to it anytime to undo.
   - In mode `1`, clip positions on the timeline stay unchanged. To close the gaps: select all → right-click `Delete Gaps` — or run mode **`2` (New compact timeline)** which builds a tightly packed timeline from scratch and leaves your original untouched.
   - Menu options `3` (in-place copy keeping BGM sync), `4` (CSV report only, zero changes) and `5` (export FCP7 XML for Resolve / Premiere Pro / Final Cut Pro) are also in the menu.

> **Mac blocks the first double-click? ("cannot be opened because the developer cannot be verified")**
> Open **Finder** → find `Start/Mac.command` → **right-click (or Control-click) → Open → click Open again** in the dialog. This whitelists it permanently.
> If macOS says you don't have permission to execute it, open **Terminal**, type `chmod +x ` (with a space at the end), drag `Mac.command` into the Terminal window, and press Enter. Then double-click as normal.

#### 🎞️ Jianying Pro (剪映专业版, China desktop app)

> **Note for international users:** This integration is for **Jianying Pro (剪映专业版)** — the mainland China desktop app. **International CapCut desktop is not guaranteed to use the same draft format.** Resolve users outside China get the full experience via the Resolve route above or FCP7 XML.

1. **Create your draft in Jianying Pro** and place clips on the main video track (clips can live in any folder or drive).
2. Double-click **`Start/Mac.command`** (or **`Start/Windows.bat`**):
   - Choose **`2` (Jianying Pro)** → Enter;
   - **First time: choose `1. Dry run`** (CSV report only — doesn't touch your draft and doesn't need to quit Jianying). Once you confirm it reads your clips properly, choose **`2. Apply rough cut`**;
   - The menu lists your drafts (most recently edited first): **press Enter for the most recent one, type its number for a specific one, or drag a draft folder into the window**;
   - **Draft not listed (custom folder / external drive)?** Drag its draft folder — or the parent folder holding all your drafts (e.g. `JianyingPro Drafts`) — straight into the window and press Enter. The program lists every draft inside and **remembers that folder** (saved in `~/.gyro_roughcut.json`) for next time. Inside the prompt, press `D` to open the default draft folder, `V` to open external drives, `S` for step-by-step instructions on finding your draft location in Jianying, or `Q` to go back.
   - Before writing, it asks for confirmation (`y`) and offers to quit Jianying completely for you (otherwise Jianying would overwrite your draft from memory). It automatically reopens Jianying when done.
   - Not happy with the result? Run again → `2` → **`3. Restore from backup`** to revert the draft to how it was before (see *Restoring a Jianying draft from backup* below).

> **How drafts are auto-discovered (cross-machine):** platform default folders → Jianying's own index files `root_meta_info.json` and `draft_folder_mappings.json` (picks up drafts on external drives or custom locations) → folders you previously dragged in (`~/.gyro_roughcut.json`) → common folders on mounted external drives → `JIANYING_DRAFT_ROOTS` env var or `--draft-root`. Both `draft_content.json` and `draft_info.json` main files are supported. Only **the main timeline** is modified (or a specific `Timelines/<id>` subfolder if you pass/drag that folder in) — sibling timelines in the same draft are **never overwritten**.

> **Jianying version compatibility (important):** draft decryption is only verified on **Jianying Pro 12.1.0 for macOS**. **Windows Jianying and other versions are untested** — always run **Dry run (option 1)** first. If decryption fails, the program stops safely with a clear message and **does not touch your original draft**. If it works on your version, please tell us the version number in [Issues](https://github.com/249859849-droid/gyro-roughcut/issues)!

---

## How it cuts each kind of shot

| Shot type / situation | Category | What it does |
|---|---|---|
| **Gimbal camera moves** (best use case) | `motion` | Trims walking-into-position and wrap-up (0.6s head / 0.5s tail insets by default); keeps **one best primary segment per clip** (~2–6s) |
| **Tripod / locked-off** | `static` | Keeps the **calmest 4–6s middle section**, removing camera handling at head/tail |
| **Very shaky handheld / whip-pans** | `shaky_review` | Conservatively keeps the calmest short slice (~1.5–2.8s) and flags it in CSV for your review |
| **No gyro / non-Sony / transcoded / 4K120 with no motion samples** | `no_gyro` | **Strictly kept at original in/out points — never cut** |
| **Missing source file / clip shorter than 2s** | `missing_file` / `too_short` | Left completely untouched |

- **One clip = one primary segment.** A 30-second clip with three moves gives you **one best segment**, not three tiny fragments — your timeline stays clean.
- **Timeline-bound only.** It only processes the clips you already placed on your timeline — it never scans random folders on your drive.

### Supported Sony `rtmd` camera models

Consistent with [Gyroflow's Sony camera support list](https://docs.gyroflow.xyz/app/getting-started/supported-cameras/sony):

- **Tested by the author:** **Sony α7S III (A7S III)**
- **Sony bodies recording `rtmd`:** α1, α7 IV, α7C / α7C II / α7CR, α7S III, α7R V, α9 III; FX3, FX6, FX9, FX30; ZV-E1, ZV-E10 / ZV-E10 II, ZV-1 / ZV-1 II / ZV-1F, a6700; RX0 II, RX100 VII, HXR-NX800.

*(Models other than A7S III have not been individually verified on the author's desk, but use the same `rtmd` track family — feedback welcome. Certain models in modes like 4K120 write an `rtmd` container with no motion samples; these are safely skipped.)*

### How does this relate to Gyroflow stabilization?

**They do different jobs and pair beautifully.**
- **Gimbal / [Gyroflow](https://gyroflow.xyz/)** solves *"is the image shaky?"* **GyroRoughCut** solves *"which seconds are worth keeping?"* It does **not** stabilize footage.
- Recommended pipeline: rough-cut with GyroRoughCut (~40s to cut away 70–80% of wasted footage) → run Gyroflow stabilization **only on the keeper clips**. Far less rendering.

---

## Requirements

| Component | Requirement | Notes |
|---|---|---|
| Python | **≥ 3.9** | macOS / Windows |
| Python packages | `numpy`, `pycryptodome` (Jianying only) | Auto-install offered on first run |
| DaVinci Resolve | **18–21** (tested on **21.2.2**) | Official `DaVinciResolveScript` API — no plugin needed. Requires "External scripting using: Local". |
| Jianying Pro | **macOS 12.1.0** (verified) | China desktop edition; Windows & other versions untested — dry-run first. |

---

## Advanced: command-line flags & tuning (optional — skip if you double-click)

Double-clicking files in `Start/` is enough for daily use. For scripts or fine-tuning, you can run the Python entry points in `src/` directly (`--lang en` forces English messages and English CSV filenames/headers/reasons; default follows system locale):

<details>
<summary><b>Click to expand CLI commands and tuning recipes</b></summary>

### DaVinci Resolve (`src/gyro_roughcut.py`)

```bash
# Dry run: CSV report only, never touches Resolve
python3 src/gyro_roughcut.py --lang en --dry-run

# Auto-backup current timeline, then trim it in place (default)
python3 src/gyro_roughcut.py --lang en --mode trim_backup

# Build a new tightly-packed timeline (original untouched)
python3 src/gyro_roughcut.py --lang en --mode new_compact

# Duplicate timeline and trim the copy (keeps positions & BGM sync)
python3 src/gyro_roughcut.py --lang en --mode inplace_copy

# Export FCP7 XML only (importable into Resolve / Premiere Pro / Final Cut Pro)
python3 src/gyro_roughcut.py --lang en --xml-only

# Offline folder scan (no Resolve needed) -> CSV or XML
python3 src/gyro_roughcut.py --folder /path/to/footage --dry-run --lang en
python3 src/gyro_roughcut.py --folder /path/to/footage --xml-only --lang en
```

**Safety guard against double-trimming:** if most clips on your timeline are already trimmed away from their original source bounds, write modes abort safely (exit code `3`) to prevent cutting clips shorter and shorter. Switch back to the untrimmed backup timeline before re-running.

Custom scripting API paths (only needed if auto-detection fails):

| OS | `RESOLVE_SCRIPT_API` | `RESOLVE_SCRIPT_LIB` |
|---|---|---|
| macOS | `/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting` | `/Applications/DaVinci Resolve/DaVinci Resolve.app/Contents/Libraries/Fusion/fusionscript.so` |
| Windows | `C:\Program Files\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting` | `C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll` |
| Linux | `/opt/resolve/Developer/Scripting` | `/opt/resolve/libs/fusionscript.so` |

### Jianying Pro (`src/jianying_gyro_roughcut.py`)

```bash
python3 src/jianying_gyro_roughcut.py --lang en --list                       # list readable drafts (up to 30)
python3 src/jianying_gyro_roughcut.py --index 2 --dry-run --lang en          # dry-run by list index
python3 src/jianying_gyro_roughcut.py "DraftName" --apply --lang en          # write by draft name (completely quit Jianying first)
python3 src/jianying_gyro_roughcut.py /path/to/draft_folder --apply --lang en
```

Drafts on custom locations or external drives are normally found automatically via Jianying's own index files. Otherwise pass the folder path directly, use `--draft-root`, or set `JIANYING_DRAFT_ROOTS` (separate multiple paths with `:` on macOS/Linux, `;` on Windows).

### Parameters & practical recipes

| Flag | Default | Meaning |
|---|---|---|
| `--lead-in` | `0.6` | Seconds to inset after motion starts |
| `--tail-out` | `0.5` | Seconds to advance out-point before motion ends |
| `--max-len` | `6.0` | Max kept seconds for a motion segment (does not affect tripod `static` length) |
| `--min-len` | `2.0` | Minimum candidate motion segment length |
| `--thr-in` | `2.2` | Enter-motion net angular rate threshold (deg/s) |
| `--thr-out` | `1.5` | Exit-motion net angular rate threshold (deg/s) |
| `--workers` | `2` | Parallel gyro-reading threads (2 is HDD-friendly) |
| `--track` | `1` | Resolve video track number (`1` = V1) |

Test with `--dry-run` first; remove `--dry-run` once happy:

| Scenario | Typical issue | Suggested flags | Note |
|---|---|---|---|
| **Slow gimbal push / pan** | Gentle moves fall below default threshold | `--thr-in 1.5 --thr-out 1.0 --lead-in 0.4 --tail-out 0.4` | Lower gate catches slow, smooth moves |
| **Fast event follow-cam** | Too much acceleration wobble; want the single cleanest segment | `--max-len 4.5 --lead-in 0.7 --tail-out 0.5` | Each clip already yields just one primary segment; this tightens it |
| **Handheld with whip-pans** | Unsteady start/end framing | `--lead-in 0.9 --tail-out 0.7` | Cuts deeper into both ends |
| **Tripod static shots too long** | Want shorter than 4–6s | Edit `static_min_len` / `static_max_len` in `DEFAULTS` inside `src/roughcut_decision.py` | Static length is controlled by these two values, not `--max-len` |

</details>

CSV reports are saved to your **Desktop** (UTF-8 with BOM — opens cleanly in Excel). A sample report is at [`examples/sample_report.csv`](examples/sample_report.csv).

---

## Restoring a Jianying draft from backup (one-click undo)

Every time the program writes a Jianying draft, it first backs up **all mirror files belonging to the timeline being processed** (other timelines are left untouched) into `.gyro_backup/` inside the draft root folder and saves a backup manifest.

### Easiest: one-click restore from the menu (no renaming files by hand)

1. Double-click `Start/Mac.command` (or `Start/Windows.bat` on Windows) → choose **`2` (Jianying Pro)**.
2. In the Jianying menu, choose **`3. Restore from backup`**.
3. Pick your draft as usual. The program lists available backups (newest first) — **type a number and press Enter**.
4. If Jianying is running, it offers to quit Jianying completely. Confirm (`y`) and the program **restores every mirror file back to its exact original filename in one shot** (it also saves the current state into `.gyro_backup/before_restore_*` first, just in case), then reopens Jianying on Mac.

Command line alternative (advanced):

```bash
# Preview available backups for a draft (read-only)
python3 src/jianying_gyro_roughcut.py --index 2 --restore --lang en

# Restore latest backup (completely quit Jianying first; --apply actually performs the write)
python3 src/jianying_gyro_roughcut.py --index 2 --restore --apply --lang en

# Restore a specific backup timestamp
python3 src/jianying_gyro_roughcut.py "DraftName" --restore 20261228_093000 --apply --lang en
```

<details>
<summary><b>Manual file-by-file restore (fallback only — click to expand)</b></summary>

The most reliable manual reference is `.gyro_backup/manifest_<timestamp>.json`, which maps each `"backup"` file to its exact `"target"`. Inside `.gyro_backup/`, backups are named as `<draft-relative path with _ instead of />.<timestamp>.bak` (example for a `draft_content.json` draft whose processed timeline ID is `<id>`):

| File inside `.gyro_backup` | Restore to (inside draft folder) |
|---|---|
| `draft_content.json.<timestamp>.bak` | `draft_content.json` |
| `draft_content.json.bak.<timestamp>.bak` | `draft_content.json.bak` |
| `template-2.tmp.<timestamp>.bak` | `template-2.tmp` |
| `Timelines_<id>_draft_content.json.<timestamp>.bak` | `Timelines/<id>/draft_content.json` (only the folder matching this timeline `id`) |
| `Timelines_<id>_template-2.tmp.<timestamp>.bak` | `Timelines/<id>/template-2.tmp` |

(For drafts using `draft_info.json`, the mirror names are `draft_info.json` and `draft_info.json.bak` instead.) **Always quit Jianying completely before manual restoring, and restore all backed-up mirrors of that timeline from the same run timestamp together** — restoring only one file lets un-restored stale mirrors of that same timeline overwrite your rollback. Using menu option `3` avoids this risk entirely.
</details>

> **Privacy note:** `.gyro_backup` also contains a decrypted `.plain.json` copy of your draft (with file paths and project contents). **Do not upload your `.gyro_backup` folder to public sites or attach it to GitHub Issues.**

---

## Project structure (clean root)

```
.
├── Start/                         # 👈 The ONLY folder regular users need: double-click to run
│   ├── Mac.command                # macOS double-click entry -> bilingual menu
│   └── Windows.bat                # Windows double-click entry -> bilingual menu
├── src/                           # Program code & internal modules (you don't need to open this)
│   ├── menu.py                    # Interactive Chinese/English menu
│   ├── gyro_roughcut.py           # Resolve API / offline folder scan / FCP7 XML export
│   ├── jianying_gyro_roughcut.py  # Jianying draft rough cut
│   ├── rtmd_gyro.py               # Sony rtmd gyroscope reader (read-only)
│   ├── roughcut_decision.py       # In/out decision engine (pure NumPy)
│   ├── gyro_i18n.py               # Chinese/English translation helper
│   └── jianying_draft_crypto.py   # Local Jianying draft encryption/decryption
├── docs/                          # Guides, FAQ and support pages (English + Chinese)
├── examples/                      # Sample CSV report
├── README.md                      # 首页说明：中文在前 + 英文在后
├── README.zh-CN.md                # 纯中文版 README
└── README.en.md                   # 纯英文版 English README
```

**Developers: want non-Sony cameras?** Only the data-reading layer is brand-specific. Parse gyro data from GoPro GPMF / DJI `djmd` / etc. (for example via [telemetry-parser](https://github.com/AdrianEddy/telemetry-parser)) and feed angular-rate + shake signals into `src/roughcut_decision.py` — the decision and output layers are brand-agnostic. PRs welcome; see [.github/CONTRIBUTING.md](.github/CONTRIBUTING.md).

---

## Quick FAQ ([full FAQ →](docs/FAQ.en.md))

- **Q: Do I need any Resolve plugin, internet access, or AI subscription?**
  No. Pure local Python using Resolve's built-in official API or reading local Jianying drafts. 100% offline.
- **Q: Will it modify or re-encode my original video files?**
  Never. Media files are opened read-only. Only timeline in/out points change, and backups are made first.
- **Q: I already shoot on a gimbal — is this still useful?**
  Yes — **gimbal footage is its best use case**. A gimbal removes hand tremor, leaving crystal-clear start/stop rotation signals, but it doesn't know you spent the first 8 seconds walking into position.
- **Q: How is this different from auto-editor or LosslessCut?**
  Those cut by audio volume or visual changes. GyroRoughCut cuts by **physical camera rotation**, unaffected by noisy rooms or lighting.

---

## Support the project

GyroRoughCut is **100% free and open source (MIT)** — no paywalls, no watermarks, no pro version.

- ⭐ Give it a **Star** on GitHub so more Sony gimbal shooters find it.
- 🧪 Open an [Issue](https://github.com/249859849-droid/gyro-roughcut/issues) with your **camera model + resolution/frame rate + gyro hit rate** — real compatibility reports are equally valuable to the project.
- ☕ If it saved you hours and you'd like to help cover the AI coding token bill (~300 million tokens burned while building it — voluntary, never required), the easiest way is **[Afdian (爱发电)](https://afdian.com/a/gyro_roughcut)** — monthly tiers from ¥6.6, or any custom one-time amount. Prefer WeChat Pay? Open **`donate-wechat.png` in the root of the ZIP or repository** directly. Totally optional — no features are ever locked. A ⭐ Star or a compatibility report in Issues is just as appreciated.

## License

[MIT](LICENSE)

**Disclaimer:** Use this tool only on footage and projects you own or are authorized to edit. Jianying Pro's draft format is undocumented and subject to change; always confirm `.gyro_backup` exists (or run a dry run first) before writing. Source media files are never altered by this tool.

# GyroRoughCut

**English** | [简体中文](README.zh-CN.md) · [Usage Guide](docs/USAGE.en.md) · [FAQ](docs/FAQ.en.md)

![GyroRoughCut banner](docs/banner.svg)

**Turn your camera's built-in gyroscope data into automatic in/out points, written straight into DaVinci Resolve or Jianying Pro timelines. Metadata-only reading, zero rendering, zero re-encoding, zero AI.**

> It never decodes a single video frame and never creates proxy files. Analyzing 115 4K clips takes roughly 30–50 seconds, and your original media files are opened strictly read-only.

**Your gimbal keeps the shot steady; the gyroscope tells you which seconds are worth keeping.** For events, weddings, conferences, food/shop tours, or Vlogs: the camera's IMU knows when the real camera move starts and stops — even before you ever press Play.

### Tested on Sony A7S III — built on gyroscope physics, so any gyro-equipped camera is worth a try

- **Proven on Sony α7S III (A7S3):** 115 real-world 4K59.94 clips went from **2225.80s → 500.19s (22.5% kept)** in **27–48s** of pure metadata reading, with 115/115 gyro hits.
- **Why other gyro cameras can try it too:** the core engine reads the camera's **angular velocity & frame-level shake**, not image content or brand-specific video settings. Any camera that records gyroscope/IMU motion telemetry is, in principle, a candidate — the logic is sensor-agnostic.
- **What works out of the box today:** the built-in parser reads **Sony's MP4 `rtmd` track**. So Sony bodies with in-body gyro recording work natively (full list below). For GoPro (GPMF), DJI (djmd), Insta360, Canon (CRM), etc., the container tags differ — they are **not parsed out of the box yet**, but the decision layer (`roughcut_decision.py`) can accept signals from a different parser layer (e.g. [telemetry-parser](https://github.com/AdrianEddy/telemetry-parser)) with minimal work.
- **Safe fallback:** any clip whose gyro track or motion data is missing is **kept at its original length (`no_gyro`) and never blindly cut** — it is clearly flagged in the CSV report.

---

## What problem does it solve?

When shooting events on a gimbal or filming Vlogs handheld, the slowest part is rarely the cutting itself — it is **scrubbing through 50–300 clips one by one to find where the "real camera move starts" and where the "wrap-up / walking back" begins**. The first few seconds are walking into position and framing; the last few seconds are dropping the gimbal or reaching for the shutter. Only 4–5 seconds in the middle may actually be usable.

GyroRoughCut reads the embedded **Sony `rtmd` 2000Hz 3-axis angular rate data**, detects the primary motion block from angular velocity and intra-frame shake, insets safe margins, and writes the in/out points into your editing timeline. **It never looks at pixels or listens to audio — only physical camera rotation.**

### How it handles different shooting styles

| How you shoot | Gyro signature | What GyroRoughCut does | Category |
|---|---|---|---|
| **Gimbal moves** (event follow-cam, wedding, tour, Vlog) | Clean net rotation while pushing the joystick/panning; minimal shake; crisp start/stop boundaries | Removes walking-into-position, test nudges, and wrap-up moves. Insets margins (default `0.6s` head / `0.5s` tail) and keeps the best `2.2–6s` segment | `motion` |
| **Handheld shooting** | Clear camera motion mixed with hand tremor, whip-pans, and abrupt reframing | Rejects sudden whip-pans (>28°/s) and high-shake moments to pick the cleanest motion block; if the whole clip is shaky, conservatively keeps the calmest short slice and marks it for review | `motion` / `shaky_review` |
| **Tripod / locked-off** | Near-zero angular rate, with bumps when touching the camera at the start/end | **Does NOT leave the whole clip untouched:** detects a static setup and trims the fumbling head/tail, keeping the calmest middle `4–6s` | `static` |
| **No gyro data** (e.g. certain 4K120 modes, transcoded files with `rtmd` stripped) | No valid angular velocity samples | **Safe skip — strictly keeps original in/out points, never cuts blindly** | `no_gyro` |

### Who is this for?

- **Event / wedding / conference editors:** hundreds of gimbal clips to turn around fast, without spending all night marking in/out points by hand.
- **Vlog / travel / street creators:** walking shots, push-ins, pull-outs, where the dead footage is longer than the usable footage.
- **Gyroflow users:** rough-cut first with gyro data, then run IMU stabilization ([Gyroflow](https://gyroflow.xyz/) or Sony Catalyst) only on the keepers — cutting stabilization render time by 70–80%. *GyroRoughCut does rough cutting only, not stabilization; the two pair well together.*

| Pipeline stage | Implementation |
|---|---|
| Data source | MP4 embedded `rtmd` track (read via `os.pread` — zero pixel decoding) |
| Decision logic | Smoothed net angular rate (0.45s window) + inst-rate whip-pan filter + frame shake dispersion + block bridging; picks one primary segment per clip |
| Output | Direct timeline in/out edits in Resolve (backup-first) or compact rebuild; optional FCP7 XML; per-clip CSV report |
| Rendering / network / AI | **None.** No transcoding, no proxies, no stabilization, no internet calls, deterministic offline Python + NumPy |

---

## Supported cameras

Native parser targets **Sony MP4 `rtmd` angular-rate packets**, matching the family of Sony bodies with in-body gyro recording (consistent with [Gyroflow's Sony camera support list](https://docs.gyroflow.xyz/app/getting-started/supported-cameras/sony)):

- **Tested by the author:** **Sony α7S III (A7S III)** — 115 clips, 4K59.94, 2225.80s → 500.19s.
- **Natively supported `rtmd` models:** α1, α7 IV, α7C / α7C II / α7CR, α7S III, α7R V, α9 III; FX3, FX6, FX9, FX30; ZV-E1, ZV-E10 / ZV-E10 II, ZV-1 / ZV-1 II / ZV-1F, a6700; RX0 II, RX100 VII, HXR-NX800.
- **Other gyro cameras:** the physics-based decision engine is brand-agnostic, so footage from other gyro-equipped cameras can be adapted by feeding its IMU streams into `decide_primary_segment()`. Out of the box, non-Sony brands are not parsed and will safely show up as `no_gyro` (untrimmed).
- **Important Sony note:** certain modes on some Sony bodies (such as **4K/120fps** on specific models) write an `rtmd` track container but **no motion samples** inside. Those clips are classified as `no_gyro` and **kept at their exact original length**.

---

## Requirements

| Component | Requirement | Notes |
|---|---|---|
| Python | **≥ 3.9** | macOS / Windows / Linux |
| Python packages | `numpy>=1.20` | Needed for `sliding_window_view` |
| Jianying script extra dep | `pycryptodome` | Only needed for `jianying_gyro_roughcut.py` (already in `requirements.txt`) |
| DaVinci Resolve | **18–21** (developed & tested on **21.2.2**) | Enable **Preferences → General → External scripting using: Local**. Uses Blackmagic's official `DaVinciResolveScript` API — **no plugin to install**. |
| Jianying Pro (剪映专业版) | **12.1.0 on macOS** (tested) | Reads/writes local project drafts offline. Jianying Pro is the **China desktop edition** of CapCut — *international CapCut desktop projects are not guaranteed to use the same encryption format*. Always run `--dry-run` first on untested versions. |

Jianying's draft encryption format is undocumented, so cross-version compatibility is **not guaranteed**. If your version cannot be decrypted, open an [Issue](https://github.com/249859849-droid/gyro-roughcut/issues) with your version number, or use the Resolve route / FCP7 XML export instead.

---

## Installation

```bash
git clone https://github.com/249859849-droid/gyro-roughcut.git
cd gyro-roughcut
python3 -m pip install -r requirements.txt
```

On Windows, use `py -3 -m pip install -r requirements.txt` if `python3` is not on PATH.

### Double-click launchers (no terminal needed)

- **English launchers (ASCII filenames & output — recommended for non-Chinese systems):**
  - macOS: double-click `.command` files in [`launchers/en/macOS/`](launchers/en/macOS/)
  - Windows: double-click `.bat` files in [`launchers/en/Windows/`](launchers/en/Windows/)
- **Chinese launchers:** `launchers/macOS/` (`.command`) and `launchers/Windows/` (`.bat`)

All launchers check dependencies on first run and offer to install missing packages for you (type `y`).

| English launcher | What it runs |
|---|---|
| `01_Resolve_Backup_And_Trim` | `--mode trim_backup` (auto-backs up timeline, then trims in place) |
| `02_Resolve_New_Compact_Timeline` | `--mode new_compact --yes` (builds a new timeline, original untouched) |
| `03_Resolve_Inplace_Copy_Keep_BGM` | `--mode inplace_copy --yes` (trims a duplicate timeline in place, keeps clip positions & BGM alignment) |
| `04_Resolve_Report_Only` | `--dry-run` (CSV report only, zero timeline changes) |
| `05_Resolve_Export_FCP7_XML` | `--xml-only` (exports FCP7 XML for Resolve / Premiere Pro / Final Cut Pro) |
| `06_Jianying_RoughCut` | Lists Jianying drafts, prompts for draft selection, auto-quits Jianying before writing (macOS), then reopens it |

---

## Language support (English / Chinese)

Both CLI entry points support `--lang`:

- `--lang en`: English help, terminal messages, CSV filename & headers, decision reasons, and timeline naming suffixes.
- `--lang zh`: Chinese output (the default when locale is Chinese or unset, preserving existing Chinese workflows).
- Auto-detection: without `--lang`, it checks `GYRO_LANG` env var, then `LC_ALL` / `LC_MESSAGES` / `LANG` system locale. So on an English macOS/Linux system it automatically speaks English.

```bash
python3 gyro_roughcut.py --lang en --help
GYRO_LANG=en python3 gyro_roughcut.py --dry-run   # persistent English without passing --lang every time
```

---

## Quick start

### Route A: DaVinci Resolve (official API, most reliable & cross-platform)

1. Drag your gyro-equipped clips onto a DaVinci Resolve timeline and keep that project/timeline active.
2. Turn on **Preferences → General → External scripting using: Local** (restart Resolve after changing it for the first time) and leave Resolve running.
3. Double-click an English launcher or run from the terminal:

```bash
# Dry run: analyze and save CSV to Desktop, touch nothing (try this first!)
python3 gyro_roughcut.py --lang en --dry-run

# Recommended: auto-backup current timeline, then trim it in place
python3 gyro_roughcut.py --lang en --mode trim_backup

# Build a new compact timeline from scratch, leaving original untouched
python3 gyro_roughcut.py --lang en --mode new_compact --yes

# Duplicate timeline and trim in place on the copy (keeps original spacing / BGM sync)
python3 gyro_roughcut.py --lang en --mode inplace_copy --yes

# Export FCP7 xmeml XML only -> import into Resolve, Adobe Premiere Pro, or Final Cut Pro
python3 gyro_roughcut.py --lang en --xml-only

# Offline folder scan: no Resolve needed, analyzes a footage folder into CSV / XML
python3 gyro_roughcut.py --lang en --folder /path/to/footage --dry-run
python3 gyro_roughcut.py --lang en --folder /path/to/footage --xml-only
```

**Safety guard against double-trimming:** if a timeline's clips have already been trimmed inside their original source bounds, a write run is blocked (exit code `3`) unless you explicitly pass `--yes` — so you never accidentally cut clips shorter and shorter. Switch back to the auto-created backup timeline (`<Timeline>_original_backup_HHMMSS(untrimmed)`) and run again.

If Resolve cannot be found automatically, point to Blackmagic's official scripting environment explicitly:

| OS | `RESOLVE_SCRIPT_API` | `RESOLVE_SCRIPT_LIB` |
|---|---|---|
| macOS | `/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting` | `/Applications/DaVinci Resolve/DaVinci Resolve.app/Contents/Libraries/Fusion/fusionscript.so` |
| Windows | `C:\Program Files\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting` | `C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll` |
| Linux | `/opt/resolve/Developer/Scripting` | `/opt/resolve/libs/fusionscript.so` |

### Route B: Jianying Pro / 剪映专业版 (timeline-bound drafts)

> **Note for international users:** this route is for **Jianying Pro (剪映专业版, China desktop app)**, whose local draft files are encrypted in a format specific to that app. It was verified on **Jianying Pro 12.1.0 for macOS**. International CapCut desktop or other Jianying versions may fail to decrypt — always run `--dry-run` first. It does **not** apply stabilization ("不增稳"); it only edits in/out points.

1. Clips can live in any folder or drive — just arrange them on the main Jianying timeline and save the draft. The script resolves each segment's absolute file path from the draft (`material_id`).
2. **Quit Jianying Pro completely** before writing (otherwise Jianying's in-memory state overwrites your draft).
3. Run:

```bash
# List readable drafts (shows index numbers for --index)
python3 jianying_gyro_roughcut.py --lang en --list

# Dry run on a draft by name or by index from --list
python3 jianying_gyro_roughcut.py "DraftName" --dry-run --lang en
python3 jianying_gyro_roughcut.py --index 2 --dry-run --lang en

# Write back into the draft (backs up all draft mirrors first)
python3 jianying_gyro_roughcut.py "DraftName" --apply --lang en
```

Custom draft locations (e.g. external SSD):

```bash
python3 jianying_gyro_roughcut.py /path/to/draft_folder --apply --lang en
export JIANYING_DRAFT_ROOTS="/Volumes/MyDrive/Drafts:/another/drafts/path"
```

**Backup & restore:** before writing, `.gyro_backup/` inside the draft folder receives the original encrypted `draft_content.json.<timestamp>.enc.bak`, a decrypted plain-text snapshot, and backups of all timeline mirror files. To restore, quit Jianying and copy the `.enc.bak` file(s) back over `draft_content.json` (and `Timelines/*/draft_content.json` mirrors).

---

## Tuning parameters

Both entry points share the same decision parameters:

| Flag | Default | Meaning |
|---|---|---|
| `--lead-in` | `0.6` | Seconds to inset after motion starts (skips initial wobble) |
| `--tail-out` | `0.5` | Seconds to advance the out-point before motion ends |
| `--max-len` | `6.0` | Max seconds kept per clip |
| `--min-len` | `2.0` | Minimum candidate segment length (shorter candidates are not kept alone unless source clip itself is tiny) |
| `--thr-in` | `2.2` | Net angular rate threshold (deg/s) to enter a motion state |
| `--thr-out` | `1.5` | Net angular rate threshold (deg/s) to exit a motion state |
| `--workers` | `2` | Parallel gyro-reading threads (2 is HDD-seek friendly) |
| `--track` | `1` | Video track number for Resolve (`1` = V1) |
| `--lang` | auto | `en` or `zh` |

### Practical tuning recipes by shooting scenario

Test with `--dry-run` first (append flags), and once happy, run the real write command with the same flags.

| Scenario | Typical issue | Suggested flags (Resolve example) | Why it works |
|---|---|---|---|
| **Slow gimbal push / pan** (moody b-roll) | Very gentle motion may fall below default `2.2°/s` threshold or get trimmed too short | `--thr-in 1.5 --thr-out 1.0 --lead-in 0.4 --tail-out 0.4` | Lowers enter/exit angular-rate gates so slow, smooth moves register as one clean block |
| **Fast event follow-cam** (weddings, trade shows) | Multiple moves in one clip; only want the cleanest 1–2 segments | `--max-len 4.5 --lead-in 0.7 --tail-out 0.5` | Shortens max clip length and insets start harder to remove acceleration wobble |
| **Handheld with noticeable whip-pans** | Unsteady start/end framing | `--lead-in 0.9 --tail-out 0.7` | Cuts deeper into both ends, protecting the calmest middle section |
| **Tripod talking-head + occasional b-roll** | Long static takes are left too long | Tripod needs no tuning — auto-picks calmest middle `4–6s` | Controlled by `static_min_len` (default `4s`) / `static_max_len` (default `6s`) in `roughcut_decision.py` `DEFAULTS` |

> **Design choice:** one clip = one primary segment ("one-shot one-block"). A long 30-second clip with three separate moves yields **one best segment**, not three tiny sub-clips — keeping your timeline clean and unfragmented.

---

## Output & sample report

Sample CSV: [`examples/sample_report.csv`](examples/sample_report.csv).

When run in English mode (`--lang en`), Resolve reports are saved to your Desktop as `gyro_roughcut_report_YYYYMMDD_HHMMSS.csv` (UTF-8 with BOM, so Excel opens it without garbled characters) with English headers:

- `Index`, `Clip name`, `Original span (s)`, source in/out frames (original & new), `New clip length (s)`, `Head trim (s)`, `Tail trim (s)`
- `Category` (human-readable label for `motion`, `static`, `shaky_review`, `no_gyro`, `missing_file`, `too_short`), `Confidence (0-1)`, `Decision reason` (motion block interval, net rotation °/s, shake value), `Source file path`.

Jianying's English report is saved as `jianying_gyro_roughcut_<draft>_<timestamp>.csv` with matching English columns.

---

## Project structure

```
.
├── gyro_roughcut.py            # Main program: Resolve direct API / offline folder scan / FCP7 XML export
├── rtmd_gyro.py                # Sony rtmd gyro metadata reader (os.pread, read-only)
├── roughcut_decision.py        # Core "one-shot one-primary-segment" decision engine (pure NumPy)
├── gyro_i18n.py                # Lightweight Chinese/English language helper (--lang / GYRO_LANG / locale)
├── jianying_gyro_roughcut.py   # Jianying Pro timeline rough cut (offline draft read/write, auto backup)
├── jianying_draft_crypto.py    # Jianying draft encryption/decryption + round-trip verification
├── launchers/
│   ├── en/macOS/               # English double-click launchers (.command, pure ASCII)
│   ├── en/Windows/             # English double-click launchers (.bat, ASCII + CRLF)
│   ├── macOS/                  # Chinese macOS launchers
│   └── Windows/                # Chinese Windows launchers
├── docs/
│   ├── USAGE.en.md             # English detailed usage guide (with optional coffee tip at the end)
│   ├── USAGE.md                # 中文详细使用说明
│   ├── FAQ.en.md / FAQ.md      # English / 中文 FAQ
│   └── SPONSOR.md              # Support info (bilingual, text-only)
├── README.md                   # English README (this page)
├── README.zh-CN.md             # 中文完整 README
└── examples/                   # Sample report CSV
```

---

## FAQ (short version — [full FAQ here](docs/FAQ.en.md))

**Q: Do I need any Resolve plugin, network connection, or AI API?**
No. The Resolve version calls Blackmagic's built-in official Python scripting API. Everything runs 100% offline and deterministically.

**Q: Does it modify my original video files?**
Never. Files are opened read-only and read with `os.pread`. Only timeline in/out metadata changes, and backups are made first.

**Q: I already use a gimbal so my footage is stable — why do I need this?**
A gimbal fixes *shake*, not *footage selection*. It doesn't know that your first 8 seconds were walking into position. Gimbal footage actually produces the cleanest gyro curves, which makes start/stop detection more accurate.

**Q: How is this different from auto-editor or LosslessCut?**
They cut by audio loudness or visual scene changes. GyroRoughCut cuts by **physical camera rotation** (gyro angular rate), so it works regardless of background noise or lighting.

**Q: Can I use this with GoPro / DJI / Insta360 / iPhone footage?**
Out of the box, no — those formats store gyro metadata in different containers (or none at all in standard camera MP4s). Non-Sony files safely remain untrimmed (`no_gyro`). The decision engine itself only needs angular-rate/shake arrays, so adapting another parser is straightforward (PRs welcome!).

---

## Support the project

GyroRoughCut is **100% free and open source (MIT)** — no feature locks, no trial limits, no watermarks.

- ⭐ Give it a **Star** on GitHub so more gimbal shooters find it.
- 🧪 Open an [Issue](https://github.com/249859849-droid/gyro-roughcut/issues) with your **camera model + resolution/frame rate + gyro hit rate** (tested or adapted cameras welcome).
- ☕ Want to buy the author a coffee? There is a voluntary tip QR code and a story about the **~300 million tokens** of AI coding it took to build this at the **bottom of the Usage Guide** — see [`docs/USAGE.en.md` → Support](docs/USAGE.en.md#support) / [`docs/USAGE.md`](docs/USAGE.md#support). No payment wall, ever.

---

## License

[MIT](LICENSE)

**Disclaimer:** Use this tool only on footage and projects you own or are authorized to edit. Jianying Pro's draft format is undocumented and subject to change across app updates; the author is not responsible for draft anomalies caused by third-party app updates or misuse. Always verify that the `.gyro_backup` backup has been created (or run `--dry-run` first).

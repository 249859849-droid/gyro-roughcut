# GyroRoughCut — Detailed Usage Guide

[English](USAGE.en.md) | [简体中文使用说明](USAGE.md) · [← Back to README](../README.md)

---

## 0. How it works in three sentences

1. Sony cameras with in-body gyro recording store **2000Hz 3-axis angular velocity + accelerometer** data in an `rtmd` metadata track inside each MP4.
2. This program reads only that metadata track (never decoding a single frame of video), finds each clip's **primary motion block**, and applies safety margins (`0.6s` in from start, `0.5s` out from end by default).
3. It writes those in/out points straight into your editing timeline. **Your original video files are not modified by a single byte.**

**Camera compatibility in one line:** **Sony bodies with `rtmd` gyro recording work out of the box** (tested on A7S III). Non-Sony cameras (GoPro / DJI / Insta360 / Canon / phones) and transcoded clips that lost `rtmd` use different or missing containers — they are safely tagged `no_gyro` and **kept at full original length** (not trimmed).

---

## 1. Easiest way: double-click a file in `Start/` (no commands needed)

Regular users only need the **`Start/`** folder at the top of the repository:

- **Mac:** double-click **`Start/Mac.command`**.
  - If macOS blocks the first launch ("developer cannot be verified"): in Finder, right-click it → **Open** → **Open** again.
  - If macOS says permission denied to execute: open **Terminal**, type `chmod +x ` (with a trailing space), drag `Mac.command` into Terminal, press Enter, then double-click again.
- **Windows:** double-click **`Start/Windows.bat`**.
  - If it says Python is not found: install Python 3 from [python.org/downloads/windows/](https://www.python.org/downloads/windows/). **On the very first installer screen, tick `Add python.exe to PATH`** before clicking Install.

Both open the **same interactive menu** (English or Chinese — press `L` inside the menu to switch language):

| Menu option | What it does |
|---|---|
| `1` DaVinci Resolve | Connects to your current Resolve timeline; then choose `1` auto-backup & trim current timeline (recommended), `2` new compact timeline, `3` duplicate & trim keeping BGM sync, `4` CSV report only, or `5` export XML |
| `2` Jianying Pro | Lists drafts so you can pick (Enter = most recent, number = index, or drag/paste a draft folder path); `1` Dry run (report only, safe), `2` Apply (backup + write) |
| `3` Scan a footage folder | Scans a folder of clips without opening an editor and saves a CSV report on your Desktop |

If `numpy` (or `pycryptodome` for Jianying) is missing on first run, the menu asks whether to install it online automatically — type `y` and press Enter (one-time setup).

### Environment details

- **Python ≥ 3.9.** To install packages manually instead of via the menu:
  ```bash
  # Run inside the unzipped project root (the folder containing Start/ and src/)
  python3 -m pip install -r requirements.txt
  # On Windows if `python3` is not on PATH, use: py -3 -m pip install -r requirements.txt
  ```
- **DaVinci Resolve 18–21 (tested on 21.2.2):** **Preferences → System / General → External scripting using → Local**. Restart Resolve after changing it the first time, and leave a timeline open while running. **No plugin installation needed.**
- **Jianying Pro (剪映专业版):** verified only on **12.1.0 on macOS** (China desktop edition; international CapCut format not guaranteed). On **Windows or other versions, always run menu option `1` (Dry run) first** to verify decryption before applying.

### Language selection (when running scripts manually)

Use `L` in the menu, or pass flags on the command line:

- `--lang en`: English help, progress, error messages, CSV filenames/headers, and decision reasons.
- `--lang zh`: Chinese output.
- Omitting `--lang`: checks `GYRO_LANG` environment variable, then system locale (`LC_ALL` / `LC_MESSAGES` / `LANG`), falling back to Chinese if undetectable.

---

## 2. Command line: DaVinci Resolve

Double-clicking `Start/` covers everyday use. All manual commands below run from the project root (scripts live in `src/`):

```bash
# Step 1: read-only analysis -> CSV report on Desktop, zero changes to Resolve
python3 src/gyro_roughcut.py --lang en --dry-run

# Step 2: auto-backup current timeline (<name>_original_backup_HHMMSS(untrimmed)), then trim current timeline
python3 src/gyro_roughcut.py --lang en --mode trim_backup
```

**If it aborts with exit code `3`:** your timeline already appears trimmed (most clips no longer touch original source bounds). Switch back to the backup timeline before re-running to avoid cutting clips shorter and shorter (only pass `--yes` if you deliberately want to override).

### All modes explained

| Flag (append `--lang en`) | What it does |
|---|---|
| `--mode trim_backup` | Default. Duplicates current timeline as backup, then trims current timeline in place (positions stay put; use *Delete Gaps* in Resolve to pack tight). Auto-saves project. |
| `--mode new_compact` | Builds a brand-new tightly packed timeline (`<name>_gyro_roughcut_HHMMSS`) with synced audio; original untouched. |
| `--mode inplace_copy` | Duplicates timeline and trims the copy in place, keeping original spacing and BGM sync. |
| `--mode inplace` | Directly edits the original timeline without creating a backup timeline. Protected: requires `--yes`. |
| `--dry-run` | CSV report only. Never modifies Resolve. |
| `--xml-only` | Exports FCP7 XML to Desktop (`gyro_roughcut_<timestamp>.xml` in English mode, `陀螺仪初剪_<时间戳>.xml` in Chinese mode). Import via **Resolve → File → Import → Timeline...**, **Adobe Premiere Pro**, or **Final Cut Pro**. |

### Run without opening Resolve at all

```bash
# Scan a footage folder offline -> CSV report
python3 src/gyro_roughcut.py --lang en --folder /path/to/footage --dry-run

# Scan a footage folder offline -> FCP7 XML on Desktop
python3 src/gyro_roughcut.py --lang en --folder /path/to/footage --xml-only
```

- Scans `.mp4` / `.MP4` / `.mov` / `.MOV` / `.mxf` inside the folder.
- Clips without gyro data stay untrimmed and show `no_gyro` in the CSV.

### If Resolve won't connect

1. Confirm Resolve is open **and a timeline is open** (not the Project Manager screen).
2. Set **Preferences → System / General → External scripting using → Local** and restart Resolve.
3. If auto-detection of Blackmagic's paths fails, set environment variables explicitly:
   - macOS: `RESOLVE_SCRIPT_API="/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting"`, `RESOLVE_SCRIPT_LIB="/Applications/DaVinci Resolve/DaVinci Resolve.app/Contents/Libraries/Fusion/fusionscript.so"`
   - Windows: `RESOLVE_SCRIPT_API="C:\Program Files\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting"`, `RESOLVE_SCRIPT_LIB="C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll"`

---

## 3. Jianying Pro workflow

### Core principle: timeline binding rules everything

Your footage files can sit in Folder A, Folder B, or on different drives, with any names and import order. Arrange them on Jianying's main video track — the script reads the absolute file path bound to each segment (`material_id`).

### Double-click menu steps (recommended)

1. Place clips on Jianying's main video track and save the draft.
2. Double-click `Start/Mac.command` (or `Start/Windows.bat` on Windows) → choose `2` (Jianying Pro).
3. Choose **`1` Dry run** first: pick a draft from the list (or press Enter for the most recent). This writes a CSV report on your Desktop **without modifying the draft** and without needing to quit Jianying.
4. Once the CSV looks right, run the menu again → `2` → **`2` Apply rough cut**:
   - Choose the draft and type `y` to confirm;
   - If Jianying is running, it offers to quit Jianying for you (writing while Jianying is open would be overwritten from memory);
   - On Mac it reopens Jianying automatically afterwards. The main video track is now trimmed and packed tightly; other video tracks are untouched.

### Command line

```bash
python3 src/jianying_gyro_roughcut.py --lang en --list
python3 src/jianying_gyro_roughcut.py "DraftName" --dry-run --lang en
python3 src/jianying_gyro_roughcut.py --index 2 --dry-run --lang en   # 1-based number from --list

# Write back (quit Jianying Pro completely first; script also refuses to write while Jianying runs)
python3 src/jianying_gyro_roughcut.py --index 2 --apply --lang en
```

If drafts live on external drives or custom folders, pass the folder path directly or set `JIANYING_DRAFT_ROOTS` (`:` separated on macOS/Linux, `;` on Windows):

```bash
export JIANYING_DRAFT_ROOTS="/Volumes/MyDrive/Drafts:/another/drafts/folder"
python3 src/jianying_gyro_roughcut.py --lang en --list

python3 src/jianying_gyro_roughcut.py "/path/to/draft_folder" --apply --lang en
```

*(In the interactive menu, you can drag a draft folder straight into the terminal window at the prompt and press Enter — path escaping is handled for you. Dragging a folder onto the `.command` icon in Finder does not work.)*

### Backups and restoring (easiest: one-click restore from the menu)

Before writing, the script backs up **every mirror file that exists** (`draft_content.json`, `draft_content.json.bak`, `template-2.tmp`, `Timelines/<id>/draft_content.json`, `Timelines/<id>/template-2.tmp`) into `.gyro_backup/` inside the draft folder, plus a manifest `manifest_<timestamp>.json` and a decrypted `.plain.json` reference copy.

**One-click restore (recommended — restores every mirror automatically):**
1. Double-click the launcher in `Start/` → `2` (Jianying Pro) → `3. Restore from backup`.
2. Pick the draft → pick the backup number (Enter = most recent) → confirm quitting Jianying and type `y`.
3. The program overwrites **all backed-up mirror files back to their exact original paths** in one shot (saving the current state into `.gyro_backup/before_restore_*` first as a safety net) and reopens Jianying on Mac.

Command line restore:
```bash
python3 src/jianying_gyro_roughcut.py --index 2 --restore --lang en            # read-only preview of what will be restored
python3 src/jianying_gyro_roughcut.py --index 2 --restore --apply --lang en    # perform restore of latest backup (quit Jianying first)
```

**Why shouldn't you just manually copy `.enc.bak` over `draft_content.json`?**
Because Jianying also reads `draft_content.json.bak`, `template-2.tmp` and other mirrors. If those are left at their modified state, Jianying can load stale mirrors and revert your rollback. For manual copying, open `.gyro_backup/manifest_<timestamp>.json` and copy each `"backup"` file to its matching `"target"` path (with Jianying completely quit).

> **Privacy warning:** `.gyro_backup` contains decrypted plaintext draft data (`.plain.json`) including your file paths. **Never upload the whole `.gyro_backup` folder to public sites or attach it to GitHub Issues.**

---

## 4. Reading the CSV report

Reports are saved to your **Desktop** (written on dry runs as well as real runs). CSV files use UTF-8 with BOM so Excel opens them cleanly without garbled characters.

In English mode (`--lang en`), columns include:
- `In point (s)` / `Out point (s)` (or `New source in/out` frames in Resolve CSV) — where to keep the clip in source time
- `New clip length (s)` — out point minus in point
- `Category` — `motion` (main camera move), `static` (tripod/locked-off calm middle), `shaky_review` (mostly shaky — human review suggested), `no_gyro` (no gyro motion data — kept untrimmed), `missing_file`, `too_short`
- `Decision reason` — numeric details (motion block range, net angular rate in °/s, shake value)
- In the Jianying report, the `Source` column shows `Gyro (rtmd)` for applied gyro cuts and `rtmd track without motion data (untrimmed)` or `No rtmd / missing file` for clips left untouched.

See [`../examples/sample_report.csv`](../examples/sample_report.csv) for a real sample.

---

## 5. Tuning tips

Pass these flags on the command line (the double-click menu uses the standard defaults):

| Symptom | Try adjusting |
|---|---|
| Kept segments still start/end with wobble | Increase `--lead-in 0.9` and/or `--tail-out 0.8` |
| Cuts feel too short or choppy | Lower `--thr-in 1.8` and `--min-len 1.5` |
| Slow, gentle gimbal moves are missed | Lower thresholds: `--thr-in 1.5 --thr-out 1.0` |
| Motion segments run too long (does NOT change tripod static shots) | Lower `--max-len 4.0` |
| Tripod static shots are too long / short | Edit `static_min_len` (default 4s) and `static_max_len` (default 6s) in `DEFAULTS` inside `src/roughcut_decision.py` — static lengths are independent of `--max-len` |

Other internal defaults live in `DEFAULTS` inside `src/roughcut_decision.py`.

---

## 6. Pairing with stabilization (Gyroflow / Catalyst)

This tool does rough cutting only — it does not stabilize footage.

1. Rough-cut your footage with GyroRoughCut to get trimmed timelines + CSV reports.
2. Stabilize only the kept clips using [Gyroflow](https://gyroflow.xyz/) (which natively reads Sony `rtmd`) or Sony Catalyst / Blackmagic's stabilization.
3. Because rough cutting typically removes **70–80% of wasted footage**, your stabilization render time drops dramatically too.

---

<a id="support"></a>

## Support the author — buy me a coffee ☕

GyroRoughCut is **100% free and open-source under the MIT license** — no paywalls, no locked features, no watermarks, and no "pro version." Tipping will never unlock anything extra; it's purely voluntary.

Here's the honest backstory: this little tool wasn't written by hand line-by-line — I built it together with AI coding assistants over countless late-night sessions of testing real gimbal footage, fixing edge cases, and debugging DaVinci Resolve and Jianying draft formats. All that back-and-forth burned through **roughly 300 million tokens** (a rough estimate, but a very real chunk of my AI subscription credits!).

If this tool just saved you from spending an entire evening marking in/out points on 100 clips, and you feel like helping me **earn back a little of that token bill**, any small tip is hugely appreciated.

Thank you so much for your support, and I sincerely hope GyroRoughCut makes your editing life a little easier. 🙏

**WeChat Pay (scan the QR code with WeChat — voluntary tip):**

> **Outside mainland China / don't have WeChat Pay?** No worries at all — WeChat Pay tipping mainly works for users with a verified mainland WeChat account. If you can't use it, leaving a ⭐ **Star** on GitHub, or sharing your **camera model + recording mode + gyro hit rate** in [GitHub Issues](https://github.com/249859849-droid/gyro-roughcut/issues) is **just as appreciated** — and helps other filmmakers find and use the tool!

![WeChat Pay QR Code](donate-wechat.webp)

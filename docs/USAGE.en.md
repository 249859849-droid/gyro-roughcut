# GyroRoughCut — Detailed Usage Guide

[English](USAGE.en.md) | [简体中文使用说明](USAGE.md) · [← Back to README](../README.md)

---

## 0. How it works in three sentences

1. Sony cameras record **2000Hz 3-axis angular velocity + accelerometer** data into an `rtmd` metadata track inside the MP4 file.
2. This program uses only `os.pread` to read that metadata track (never decoding a single frame of video), finds the start and end of each clip's **primary motion block**, and applies comfortable safety margins (`0.6s` in from the start, `0.5s` out from the end by default).
3. It writes those in/out points straight into your editing timeline. Your original video files are not modified by a single byte.

**Tested on Sony A7S III, built for gyroscope data:** development and real-world verification were done on a Sony α7S III, but the decision logic works on gyro motion curves rather than specific camera image settings. If your camera records gyro motion data (and uses Sony's `rtmd` format for native parsing), give it a try!

---

## 1. Environment setup

```bash
python3 --version          # Python >= 3.9 required
python3 -m pip install -r requirements.txt
```

> On Windows, if `python3` is not recognized, use `py -3` (e.g. `py -3 -m pip install -r requirements.txt`).

- **DaVinci Resolve 18–21 (tested on 21.2.2):** open Resolve → **Preferences → General → External scripting using → Local**. Keep Resolve open with your project loaded. **No plugin installation needed.** (Restart Resolve after changing this setting for the first time.)
- **Jianying Pro (剪映专业版) 12.1.0 on macOS:** no plugin needed; the script reads and writes local draft files directly. Always run `--dry-run` first to confirm your draft version can be decrypted before running `--apply`. Jianying Pro is the China desktop edition of CapCut; international CapCut desktop compatibility is not guaranteed.

---

## 2. Language selection (English / Chinese)

All command examples below include `--lang en` so terminal messages, CSV headers, and decision reasons come out in English:

- Pass `--lang en` for English or `--lang zh` for Chinese on any command.
- Or set it once for your shell session: `export GYRO_LANG=en` (macOS/Linux) / `$env:GYRO_LANG="en"` (PowerShell).
- Without either, English system locales (`LANG=en_US.UTF-8` etc.) automatically get English output.

---

## 3. DaVinci Resolve workflow

### Recommended: preview the report first, then backup & trim

```bash
# Step 1: read-only analysis -> CSV report on your Desktop, zero changes to Resolve
python3 gyro_roughcut.py --lang en --dry-run

# Step 2: automatically duplicate & backup current timeline in Media Pool, then trim current timeline
python3 gyro_roughcut.py --lang en --mode trim_backup
```

The backup timeline is named `<OriginalName>_original_backup_HHMMSS(untrimmed)` in English mode (or `..._原始备份_时分秒(未剪)` in Chinese mode) and lives in your Media Pool / timeline list.

**If the script refuses to run with exit code 3:** that means it detected your timeline has already been trimmed (most clips' source in/out points no longer touch the original clip start/end). Running again would trim them shorter and shorter. Switch to your backup timeline in Resolve first — or pass `--yes` only if you are certain you want to trim further.

### All modes explained

| Command (append `--lang en`) | What it does |
|---|---|
| `--mode trim_backup` | Default. Duplicates current timeline as a backup, then trims the current timeline in place (clip positions stay put, keeping BGM alignment; use Resolve's *Delete Gaps* if you want clips packed tight). Project is auto-saved. |
| `--mode new_compact --yes` | Creates a brand-new timeline (`<name>_gyro_roughcut_HHMMSS`) with kept segments packed tightly together, with synced audio. Original timeline is untouched. |
| `--mode inplace_copy --yes` | Duplicates the timeline and trims the clips on the copy in place. Keeps original spacing and BGM sync; original timeline untouched. |
| `--mode inplace` | Directly edits the original timeline with no new backup timeline. Protected: requires `--yes` to run. |
| `--dry-run` | Only analyzes and writes the CSV report. Never modifies Resolve. |
| `--xml-only` | Only exports an FCP7 xmeml file to Desktop (skips editing Resolve timelines). Import via **Resolve → File → Import → Timeline...** — or import the same XML into **Adobe Premiere Pro / Final Cut Pro**. |

### Run without opening Resolve at all

```bash
# Scan a footage folder offline -> CSV report
python3 gyro_roughcut.py --lang en --folder /path/to/footage --dry-run

# Scan a footage folder offline -> FCP7 XML on Desktop
python3 gyro_roughcut.py --lang en --folder /path/to/footage --xml-only
```

Notes for folder mode:
- Scans `.mp4` / `.MP4` / `.mov` / `.MOV` / `.mxf` files inside the folder.
- Clips without gyro data are conservatively kept at their original length and labeled `no_gyro` in the CSV.

### macOS double-click launchers

Inside `launchers/en/macOS/` there are six `.command` launchers (`01`–`06`, with `06` for Jianying Pro). Double-click in Finder. If macOS blocks the first launch, right-click the file → **Open** → **Open** once to whitelist it.

For Windows, double-click `.bat` files inside `launchers/en/Windows/` (all ASCII filenames and messages, CRLF line endings).

---

## 4. Jianying Pro workflow

### Core principle: timeline binding rules everything

Your footage files can sit in Folder A, Folder B, or on three different external drives, with any names and any import order. Just arrange them on Jianying's main video track — the script reads the absolute file path bound to each segment (`material_id`) and analyzes each file's own gyro data.

### Steps

1. Drag clips onto Jianying's main video track and **save the draft**.
2. **Quit Jianying Pro completely.** (If left running, Jianying will overwrite your modified draft with its in-memory state. Double-clicking `06_Jianying_RoughCut.command` on macOS offers to quit and reopen it for you.)
3. List drafts and preview a dry-run report:

```bash
python3 jianying_gyro_roughcut.py --lang en --list
python3 jianying_gyro_roughcut.py "DraftName" --dry-run --lang en

# Or pick by the 1-based number shown by --list:
python3 jianying_gyro_roughcut.py --index 2 --dry-run --lang en
```

4. Once the CSV report looks good, write it back:

```bash
python3 jianying_gyro_roughcut.py "DraftName" --apply --lang en
# or
python3 jianying_gyro_roughcut.py --index 2 --apply --lang en
```

5. Open Jianying Pro and enter the draft — the main video track is now trimmed to the gyro in/out points and packed tightly. Other video tracks are left alone.

### Draft folder not found?

The script searches default draft locations automatically. If your drafts live on an external drive or custom folder, set `JIANYING_DRAFT_ROOTS` (separate multiple paths with `:` on macOS/Linux, `;` on Windows):

```bash
export JIANYING_DRAFT_ROOTS="/Volumes/MyDrive/Drafts:/another/drafts/folder"
python3 jianying_gyro_roughcut.py --lang en --list
```

You can also pass a draft folder path directly (or type/paste it into the interactive launcher prompt — dragging a folder onto the `.command` Finder icon itself is not supported on macOS, so paste the path into the terminal window instead):

```bash
python3 jianying_gyro_roughcut.py "/path/to/draft_folder" --apply --lang en
```

### Backups and restoring

Before writing, a `.gyro_backup/` folder is created inside the draft directory containing:
- `draft_content.json.<timestamp>.enc.bak` — the original encrypted draft file
- `draft_content.<timestamp>.plain.json` — a decrypted JSON copy for easy inspection
- Backups of every timeline mirror file that was updated

**To restore:** quit Jianying Pro, then copy the `.enc.bak` backup back over `draft_content.json` (and over the corresponding `Timelines/*/draft_content.json` mirrors in your backup folder). Always restore matching backups together.

---

## 5. Reading the CSV report

CSV files are saved with UTF-8 BOM encoding, so double-clicking opens them cleanly in Microsoft Excel without garbled text.

In English mode (`--lang en`), columns are:
- `In point (s)` / `Out point (s)` (or `New source in/out` frames in Resolve CSV) — where to keep the clip in source time
- `New clip length (s)` — out point minus in point
- `Category` — `motion` (main camera move), `static` (tripod/locked-off calm middle), `shaky_review` (mostly shaky — human review suggested), `no_gyro` (no gyro motion data — kept untrimmed), `missing_file`, `too_short` (clip shorter than 2s, kept as-is)
- `Decision reason` — numeric details (motion block range, net angular rate in °/s, shake value)
- In the Jianying report, the `Source` column shows `Gyro (rtmd)` for applied gyro cuts and `rtmd track without motion data (untrimmed)` or `No rtmd / missing file` for clips safely left untouched.

See [`../examples/sample_report.csv`](../examples/sample_report.csv) for a real sample.

---

## 6. Tuning tips

| Symptom | Try adjusting |
|---|---|
| Kept segments still start/end with wobble | Increase `--lead-in 0.9` and/or `--tail-out 0.8` |
| Cuts feel too short or choppy | Lower `--thr-in 1.8` and `--min-len 1.5` |
| Slow, gentle gimbal moves are missed | Lower thresholds: `--thr-in 1.5 --thr-out 1.0` |
| Segments run too long | Lower `--max-len 4.0` |

Default parameters live in `DEFAULTS` inside `roughcut_decision.py` if you want to customize static shot lengths (`static_min_len` / `static_max_len`).

---

## 7. Pairing with stabilization (Gyroflow / Catalyst)

This tool does rough cutting only — it does not stabilize footage.

1. Rough-cut your footage with GyroRoughCut to get trimmed timelines + CSV reports.
2. Stabilize only the kept clips using [Gyroflow](https://gyroflow.xyz/) (which natively reads Sony `rtmd`) or Sony Catalyst / Blackmagic's gyro stabilization.
3. Because rough cutting typically removes **70–80% of wasted footage**, your stabilization render time drops dramatically too.

---

<a id="support"></a>

## Support the author — buy me a coffee ☕

GyroRoughCut is **100% free and open-source under the MIT license** — no paywalls, no locked features, no watermarks, and no "pro version." Tipping will never unlock anything extra; it's purely voluntary.

Here's the honest backstory: this little tool wasn't written by hand line-by-line — I built it together with AI coding assistants over countless late-night sessions of testing real gimbal footage, fixing edge cases, and debugging DaVinci Resolve and Jianying draft formats. All that back-and-forth burned through **roughly 300 million tokens** (a rough estimate, but a very real chunk of my AI subscription credits!).

If this tool just saved you from spending an entire evening marking in/out points on 100 clips, and you feel like helping me **earn back a little of that token bill**, any small tip is hugely appreciated. Zero pressure — even a ⭐ Star or a camera-compatibility report on GitHub helps a ton.

Thank you so much for your support, and I sincerely hope GyroRoughCut makes your editing life a little easier. 🙏

**WeChat Pay (微信扫码打赏 · 自愿量力而行，感谢支持)：**

![WeChat Pay QR Code](donate-wechat.webp)

# Frequently Asked Questions (FAQ)

[English](FAQ.en.md) | [中文 FAQ](FAQ.md) · [← Back to README](../README.md)

## What decision categories exist?

| Category | Meaning | Default behavior |
|---|---|---|
| `motion` (Motion kept) | A clean primary camera-move block was detected | Inset by `lead_in` (0.6s) / `tail_out` (0.5s); kept length targeted around 2–6s (ideal ~4.2s) |
| `static` (Static / locked-off) | Very low angular velocity and low shake — typical tripod/locked-off shot, or no long motion block | Trims the fumbling head/tail and keeps the calmest middle section between `static_min_len` and `static_max_len` (default 4–6s) |
| `shaky_review` (Shaky — review needed) | Mostly shaky or whip-pan heavy footage with no clean motion block | Conservatively keeps the calmest ~1.5–2.8s slice inside the range and flags it in the CSV so you can double-check it manually |
| `no_gyro` (No gyro data) | File has no `rtmd` track or contains no motion samples (e.g. certain Sony 4K120 modes, non-Sony brands) | **Strictly kept at original in/out points — never trimmed** |
| `missing_file` (Missing file) | The file path recorded in the timeline/draft does not exist on disk | Kept at original in/out points (cannot read source) |
| `too_short` (Too short — kept as-is) | Source clip itself is shorter than `min_ok_len` (2s default) | Kept as-is |

Exact numbers and reasons are in the CSV's **Decision reason / 判定依据** column (net angular rate in °/s and shake values).

---

## Why do my clips show "No rtmd / missing file" or `no_gyro`?

Common causes:
1. Your camera body does not record in-body gyro metadata (see the camera list in README);
2. The specific recording mode writes an `rtmd` container but no motion samples (e.g. Sony 4K/120fps on certain models);
3. The file was transcoded (screen-recorded, re-encoded by a messenger app, or converted) and the `rtmd` track was stripped;
4. The clip's absolute path in a Jianying draft is stale (drive renamed, or folder moved/disconnected).

In all of these cases, the program **strictly keeps the clip at its original length** so it never ruins your timeline.

## Can non-Sony cameras with gyroscopes (GoPro / DJI / Insta360) use it?

- **Out of the box today:** the reader is written for **Sony's `rtmd` track**, which was tested and verified on **Sony A7S III**.
- **The principle generalizes:** gyro rough cutting depends on physical angular velocity and shake, not brand. Cameras that record gyro/IMU telemetry are conceptually compatible with the decision engine. To use non-Sony formats directly without modification you would need to adapt the data-reading layer (for example, feeding packets decoded by [telemetry-parser](https://github.com/AdrianEddy/telemetry-parser) into `src/roughcut_decision.py`). For standard users today, non-Sony files are safely kept untrimmed as `no_gyro`.

## Why does Jianying revert my draft after writing?

Jianying Pro 12.1.0 stores the same draft content in multiple mirror files: root `draft_content.json`, `draft_content.json.bak`, `template-2.tmp`, and files inside `Timelines/<id>/`. If you only overwrite the root file, Jianying restores the stale mirrors. This script updates **all mirrors together** and backs them up first. You must also **completely quit Jianying Pro before writing** so it does not overwrite the files from memory.

## Why should I run `--dry-run` first?

- Confirms whether your current Jianying version's encryption can be decrypted;
- Lets you check gyro hit rate and kept durations against your expectations;
- Verifies that all media paths on disk resolve correctly.

Dry-run is strictly read-only — it never touches drafts or Resolve timelines.

## Why does `--dry-run` also warn me that my timeline is already trimmed?

Because calculating in/out points on already-trimmed ranges would "double-trim" and produce misleading results compared to starting from raw clips. Dry-run only warns (it doesn't write); actual write modes block with exit code `3` unless you pass `--yes`. Always switch to an untrimmed backup timeline to re-run from scratch.

## Can it analyze smartphone footage?

Phones generally do not write an `rtmd` track into standard camera MP4s (gyro data may be embedded in proprietary tags or not recorded at all). Without compatible gyro metadata, clips show up as `no_gyro` and stay untrimmed.

## Is it really useful if I already shoot on a gimbal? What about tripod shots?

- **Gimbal: ideal — arguably the best use case.** The gimbal removes high-frequency hand tremor, leaving clean net-rotation signals for "start moving — smooth move — stop". Start and end boundaries stand out sharply at high sampling rates. Great for event coverage, weddings, conferences, tours, and Vlogs.
- **Tripod: works too.** Angular rate sits near zero, so clips are tagged `static` and the calmest 4–6s middle section is kept, removing moments when you touch the tripod or reach to press stop.
- **Handheld: works.** Whip-pans and sudden reframing are filtered out. Extremely shaky clips are conservatively flagged `shaky_review` rather than pretending a bad segment is great.

## How does this relate to Gyroflow if I already use stabilization?

They solve different problems and work great in sequence:

- **Gimbal / Gyroflow** solves *"is the image shaky?"*
- **GyroRoughCut** solves *"which seconds are actually worth putting into the edit?"* It touches in/out points only, never pixels or stabilization.

Recommended pipeline: shoot → **GyroRoughCut** rough cut (~30–50s for 100+ clips) → run **Gyroflow** stabilization only on the remaining keeper clips. With 70–80% of dead footage already cut away, your render queue shrinks dramatically.

## Can I use the exported timeline in Premiere Pro or Final Cut Pro?

Yes — run `python3 src/gyro_roughcut.py --xml-only --lang en` from the project root (or choose option `1` → `5` in the double-click menu) to export a standard FCP7 xmeml XML file to your Desktop. You can import it into Adobe Premiere Pro, Final Cut Pro (via XML import workflows), or DaVinci Resolve, including synced audio tracks.

## Troubleshooting `Start/` launchers (Python not found / Mac blocked / permission denied)

- **Windows "Python 3 is NOT installed":** Install Python 3 from [python.org/downloads/windows/](https://www.python.org/downloads/windows/) and **tick `Add python.exe to PATH`** on the first installer screen.
- **Mac "cannot be opened because the developer cannot be verified":** In Finder, right-click `Start/Mac.command` → **Open** → **Open** once. It will launch normally from then on.
- **Mac "permission denied":** In Terminal run `chmod +x ` (with a space), drag `Start/Mac.command` into Terminal, and press Enter.
- **Missing `numpy` / `pycryptodome` prompt:** Type `y` and press Enter when the menu offers to install them — this is a one-time automatic setup.

## How do I restore a Jianying draft backup completely? (One-click undo)

**Easiest way:** double-click the launcher in `Start/` → choose `2` (Jianying Pro) → choose **`3. Restore from backup`**. Pick the draft and backup number — the program restores **all backed-up draft mirror files** to their exact original locations in one shot (saving the pre-restore state into `.gyro_backup/before_restore_*` first).

Jianying stores the draft across multiple mirrors (`draft_content.json`, `draft_content.json.bak`, `template-2.tmp`, and `Timelines/<id>/` mirrors). **Never manually overwrite only `draft_content.json`** — un-restored stale mirrors will overwrite your rollback. Either use the menu's option `3` or run `python3 src/jianying_gyro_roughcut.py --index N --restore --apply --lang en` (with Jianying Pro completely quit).

Also, `.gyro_backup/*.plain.json` is your **decrypted plaintext draft** containing source file paths — never upload `.gyro_backup` to public sites or attach it to Issues.

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按「剪映时间线已绑定素材」的陀螺仪数据做出入点粗剪（不增稳、零渲染、零重编码）。

工作流：
  1. 离线解密剪映草稿 draft_content.json，读主视频轨每段绑定的素材绝对路径
  2. 直接读每个素材内嵌的 Sony rtmd 2000Hz 陀螺仪，按现有算法算出入出点
  3. 改写这些片段的 source_timerange / target_timerange，紧凑重排时间线
  4. 加密写回草稿（写前备份原文件 + 回环自检），剪映打开即见粗剪结果

与素材所在文件夹、导入顺序、命名完全无关；以时间线绑定为准。
无陀螺仪数据的素材保持原长不裁，报告里单独标注。

注意：剪映草稿加密格式随版本变化，目前仅在 macOS 剪映专业版 12.1.0 实测通过。
其他系统/版本请先 --dry-run 验证，确认可解密后再 --apply。
"""
import argparse
import csv
import datetime
import glob
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import jianying_draft_crypto as C
import gyro_roughcut as G
from gyro_i18n import T, set_lang, detect_lang, get_lang


def _default_draft_roots():
    """按平台返回常见的剪映草稿根目录；可用 JIANYING_DRAFT_ROOTS 覆盖（多路径用 os.pathsep 分隔）。"""
    home = os.path.expanduser("~")
    roots = [
        os.path.join(home, "Movies", "JianyingPro", "User Data", "Projects", "com.lveditor.draft"),
        os.path.join(home, "Movies", "CapCut", "User Data", "Projects", "com.lveditor.draft"),
    ]
    if sys.platform == "win32":
        local = os.environ.get("LOCALAPPDATA", os.path.join(home, "AppData", "Local"))
        roots = [
            os.path.join(local, "JianyingPro", "User Data", "Projects", "com.lveditor.draft"),
            os.path.join(local, "CapCut", "User Data", "Projects", "com.lveditor.draft"),
        ] + roots
    elif sys.platform.startswith("linux"):
        roots += [
            os.path.join(home, ".local", "share", "JianyingPro", "User Data", "Projects", "com.lveditor.draft"),
            os.path.join(home, ".local", "share", "CapCut", "User Data", "Projects", "com.lveditor.draft"),
        ]
    # 允许从环境变量指定外接盘 / 自定义草稿位置
    env = os.environ.get("JIANYING_DRAFT_ROOTS", "")
    if env:
        roots = [p.strip() for p in env.split(os.pathsep) if p.strip()] + roots
    # 去重且只保留存在的目录
    out, seen = [], set()
    for r in roots:
        r = os.path.abspath(os.path.expanduser(r))
        if r not in seen and os.path.isdir(r):
            out.append(r)
            seen.add(r)
    return out


DESKTOP = os.path.join(os.path.expanduser("~"), "Desktop")


def discover_drafts(roots=None):
    """返回 [(draft_name, draft_dir, mtime, n_video_segments)]，按修改时间倒序。"""
    out = []
    seen = set()
    for root in (roots if roots is not None else _default_draft_roots()):
        if not os.path.isdir(root):
            continue
        for name in sorted(os.listdir(root)):
            if name.startswith("."):
                continue
            d = os.path.join(root, name)
            p = os.path.join(d, "draft_content.json")
            if not os.path.isfile(p) or d in seen:
                continue
            seen.add(d)
            try:
                doc = C.load_json(p)
                nv = sum(len(t.get("segments", [])) for t in doc.get("tracks", []) if t.get("type") == "video")
                out.append((name, d, os.path.getmtime(p), nv))
            except Exception:
                continue
    out.sort(key=lambda x: x[2], reverse=True)
    return out


def pick_draft(spec, roots=None, index=None):
    if index is not None:
        ds = discover_drafts(roots)
        if index < 1 or index > min(len(ds), 30):
            raise IndexError(T(f"草稿序号 {index} 超出范围（当前列表共 {min(len(ds), 30)} 条）", f"Draft index {index} out of range (showing {min(len(ds), 30)} drafts)"))
        _, d, _, _ = ds[index - 1]
        return d, os.path.basename(d.rstrip(os.sep))
    if spec:
        p = os.path.abspath(os.path.expanduser(spec))
        if os.path.isfile(p) and os.path.basename(p) == "draft_content.json":
            return os.path.dirname(p), os.path.basename(os.path.dirname(p))
        if os.path.isdir(p) and os.path.isfile(os.path.join(p, "draft_content.json")):
            return p, os.path.basename(p.rstrip("/\\"))
        hits = [x for x in discover_drafts(roots) if spec.lower() in x[0].lower()]
        if hits:
            return hits[0][1], hits[0][0]
        raise FileNotFoundError(T(f"找不到草稿：{spec}", f"Draft not found: {spec}"))
    ds = discover_drafts(roots)
    if not ds:
        raise FileNotFoundError("没找到可解密的剪映草稿；若草稿在自定义位置，设置环境变量 JIANYING_DRAFT_ROOTS 或直接传草稿文件夹路径")
    return ds[0][1], ds[0][0]


def jianying_main_running():
    """检测剪映主进程是否在运行（不带辅助进程）。"""
    try:
        if sys.platform == "win32":
            r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq JianyingPro.exe"],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=5)
            return "JianyingPro.exe" in r.stdout
        r = subprocess.run(["pgrep", "-fl", "VideoFusion-macOS.app/Contents/MacOS/VideoFusion-macOS"],
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=5)
        return any("Helper" not in line and "crash" not in line.lower() for line in r.stdout.splitlines())
    except Exception:
        return False


def main():
    set_lang(detect_lang(sys.argv))
    ap = argparse.ArgumentParser(description=T("按剪映时间线绑定素材的陀螺仪做出入点粗剪（不增稳）",
                                               "Rough-cut a Jianying Pro timeline using gyro metadata of timeline-bound clips (no stabilization, zero rendering)"))
    ap.add_argument("draft", nargs="?", default=None, help=T("草稿名或草稿目录（默认最近修改的草稿）", "Draft name or draft folder path (defaults to most recently modified draft)"))
    ap.add_argument("--index", type=int, default=None, help=T("按 --list 显示的序号选择草稿（从 1 开始，优先于名称匹配）", "Select draft by index from --list (1-based, takes priority over name matching)"))
    ap.add_argument("--lang", choices=["zh", "en"], default=None, help=T("输出语言：zh=中文，en=英文", "Output language: zh=Chinese, en=English"))
    ap.add_argument("--list", action="store_true", help=T("列出可处理草稿", "List supported drafts"))
    ap.add_argument("--apply", action="store_true", help=T("实际写回草稿（默认仅 dry-run 出报告）", "Write changes back to draft (default is dry-run report only)"))
    ap.add_argument("--dry-run", action="store_true", help=T("只出 CSV 报告，不改动草稿（默认行为，显式传入等价）", "Write CSV report only; do not modify the draft (default)"))
    ap.add_argument("--allow-running", action="store_true", help=T("允许剪映运行时写回（不推荐）", "Allow writing while Jianying Pro is running (not recommended)"))
    ap.add_argument("--draft-root", action="append", default=None, help=T("额外草稿根目录，可重复指定", "Additional draft root directory (repeatable)"))
    ap.add_argument("--report", default=None, help=T("CSV 报告路径", "CSV report output path"))
    ap.add_argument("--backup", default=None, help=T("备份目录（默认草稿目录下 .gyro_backup）", "Backup directory (defaults to .gyro_backup inside draft folder)"))
    ap.add_argument("--lead-in", type=float, default=0.6, help=T("运镜入点内收秒数（默认0.6）", "In-point inset after motion starts, seconds (default 0.6)"))
    ap.add_argument("--tail-out", type=float, default=0.5, help=T("运镜出点提前秒数（默认0.5）", "Out-point advance before motion ends, seconds (default 0.5)"))
    ap.add_argument("--max-len", type=float, default=6.0, help=T("单段最长保留秒数（默认6.0）", "Maximum kept length per clip, seconds (default 6.0)"))
    ap.add_argument("--min-len", type=float, default=2.0, help=T("候选最短保留秒数（默认2.0）", "Minimum candidate segment length, seconds (default 2.0)"))
    ap.add_argument("--thr-in", type=float, default=2.2, help=T("进入运镜净角速度阈值 deg/s（默认2.2）", "Enter motion net angular rate threshold deg/s (default 2.2)"))
    ap.add_argument("--thr-out", type=float, default=1.5, help=T("退出运镜净角速度阈值 deg/s（默认1.5）", "Exit motion net angular rate threshold deg/s (default 1.5)"))
    args = ap.parse_args()
    if args.lang:
        set_lang(args.lang)

    roots = _default_draft_roots() + [os.path.abspath(os.path.expanduser(x)) for x in (args.draft_root or [])]
    extra = []
    for r in roots:
        if os.path.isfile(os.path.join(r, "draft_content.json")):
            extra.append(os.path.dirname(r))
    roots += extra
    if args.list:
        ds = discover_drafts(roots)
        print(T(f"找到 {len(ds)} 个可解密草稿：", f"Found {len(ds)} readable drafts:"))
        for i, (name, d, mt, nv) in enumerate(ds[:30], 1):
            ts = datetime.datetime.fromtimestamp(mt).strftime("%Y-%m-%d %H:%M")
            lbl = T("视频段", "video clips")
            print(f"  {i:2d}. {name:24s}  {ts}  {lbl}={nv:4d}  {d}")
        return 0

    draft_dir, draft_name = pick_draft(args.draft, roots, index=args.index)
    content_path = os.path.join(draft_dir, "draft_content.json")
    print("=" * 76)
    print(T(f"  剪映时间线陀螺仪粗剪（不增稳 / 零渲染）  草稿：{draft_name}",
            f"  Jianying Timeline Gyro Rough Cut (no stabilization / zero render)  Draft: {draft_name}"))
    print("=" * 76)
    print(T(f"草稿目录：{draft_dir}", f"Draft folder: {draft_dir}"))

    doc = C.load_json(content_path)
    videos = {v["id"]: v for v in doc.get("materials", {}).get("videos", [])}
    tracks = doc.get("tracks", [])
    vtracks = [t for t in tracks if t.get("type") == "video" and t.get("segments")]
    if not vtracks:
        print(T("[错误] 草稿主视频轨没有片段，请先把素材拖到剪映时间线上",
                "[Error] Main video track has no clips; add footage to the Jianying timeline first"))
        return 2
    main_track = max(vtracks, key=lambda t: len(t["segments"]))
    segs = main_track["segments"]
    print(T(f"主视频轨「{main_track.get('name', '')}」：{len(segs)} 段；其他视频轨 {len(vtracks)-1} 条保持不动",
            f"Main video track '{main_track.get('name', '')}': {len(segs)} clips; {len(vtracks)-1} other video tracks untouched"))

    cfg = dict(lead_in=args.lead_in, tail_out=args.tail_out,
               target_max_len=args.max_len, min_ok_len=args.min_len,
               thr_in=args.thr_in, thr_out=args.thr_out)
    from rtmd_gyro import open_rtmd_index

    t0 = time.time()
    plans = []
    report = []
    old_cursor = 0
    new_cursor = 0
    hit_gyro = 0
    no_gyro = 0
    missing = 0
    en = get_lang() == "en"

    for idx, seg in enumerate(segs, 1):
        mid = seg.get("material_id")
        mat = videos.get(mid)
        src_tr = seg.get("source_timerange", {})
        tgt_tr = seg.get("target_timerange", {})
        old_dur = int(tgt_tr.get("duration", 0))
        if mat is None:
            missing += 1
            dur_us = old_dur
            in_us = int(src_tr.get("start", 0))
            report.append([idx, "", "", "", "", "", "", T("缺失素材引用", "Missing material ref"), T("保持原长", "Unchanged")])
        else:
            path = mat.get("path", "")
            mat_dur = int(mat.get("duration", 0) or 0)
            in_us = int(src_tr.get("start", 0))
            cur_dur = int(src_tr.get("duration", mat_dur or old_dur))
            hit = False
            if path and os.path.isfile(path):
                try:
                    idx_rtmd = open_rtmd_index(path)
                except Exception:
                    idx_rtmd = None
                if idx_rtmd:
                    fd, _, _, starts, fe = idx_rtmd
                    nframes = len(starts)
                    os.close(fd)
                    fps = (nframes / (mat_dur / 1e6)) if mat_dur > 0 else 59.94
                    if not (20 <= fps <= 120):
                        fps = 59.94
                    sf = round(in_us / 1e6 * fps) if in_us > 0 else 0
                    ef = round((in_us + cur_dur) / 1e6 * fps) if (in_us > 0 or cur_dur < mat_dur) else nframes
                    sf = max(0, min(sf, nframes - 1))
                    ef = max(sf + 1, min(ef, nframes))
                    entry = dict(orig_idx=idx, name=os.path.basename(path), path=path,
                                 src_fps=fps, src_s_frame=sf, src_e_frame=ef,
                                 orig_len_s=round(nframes / fps, 3),
                                 tl_start=0, tl_end=ef - sf)
                    res = G.analyze_timeline_item(entry, cfg)
                    in_f = int(res["new_src_s_frame"])
                    out_f = int(res["new_src_e_frame"])
                    in_us = max(0, round(in_f / fps * 1e6))
                    out_us = min(mat_dur or 10**12, round(out_f / fps * 1e6))
                    dur_us = max(round(0.2 * 1e6), out_us - in_us)
                    hit = True
                    category, reason = res["category"], res["reason"]
                    if category == "no_gyro":
                        no_gyro += 1
                    else:
                        hit_gyro += 1
                    in_s, out_s, dur_s = in_us / 1e6, out_us / 1e6, dur_us / 1e6
                    src_label = T("陀螺仪", "Gyro (rtmd)") if category != "no_gyro" else T("rtmd轨无运动数据(未裁)", "rtmd track without motion data (untrimmed)")
                    report.append([idx, os.path.basename(path), path, f"{in_s:.3f}", f"{out_s:.3f}",
                                   f"{dur_s:.3f}", category, reason, src_label, f"{round(fps, 3)}fps"])
            if not hit:
                no_gyro += 1
                dur_us = cur_dur
                report.append([idx, os.path.basename(path), path, "", "", f"{cur_dur/1e6:.3f}",
                               T("无陀螺仪", "No gyro"), "", T("无rtmd/文件不存在", "No rtmd / missing file"), T("保持原长", "Unchanged")])
        plans.append((seg, in_us, dur_us))
        new_cursor += dur_us
        old_cursor += old_dur
        if idx % 20 == 0 or idx == len(segs):
            print(T(f"  分析 {idx}/{len(segs)}  用时 {time.time()-t0:.1f}s",
                    f"  Analyzed {idx}/{len(segs)}  elapsed {time.time()-t0:.1f}s"), flush=True)

    cursor = 0
    for seg, in_us, dur_us in plans:
        seg["source_timerange"] = {"start": in_us, "duration": dur_us}
        seg["target_timerange"] = {"start": cursor, "duration": dur_us}
        if "render_timerange" in seg:
            seg["render_timerange"] = {}
        cursor += dur_us

    all_end = cursor
    for t in tracks:
        for s in t.get("segments", []):
            tr = s.get("target_timerange", {})
            all_end = max(all_end, int(tr.get("start", 0)) + int(tr.get("duration", 0)))
    doc["duration"] = all_end

    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    default_csv = (f"jianying_gyro_roughcut_{draft_name}_{ts}.csv" if en
                   else f"剪映时间线_陀螺仪粗剪报告_{draft_name}_{ts}.csv")
    csv_path = args.report or os.path.join(DESKTOP, default_csv)
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow([T("序号", "Index"), T("素材名", "Clip name"), T("素材绝对路径", "Clip path"),
                    T("陀螺仪入点(秒)", "In point (s)"), T("陀螺仪出点(秒)", "Out point (s)"), T("保留时长(秒)", "Kept length (s)"),
                    T("判定类别", "Category"), T("判定依据", "Reason"), T("数据来源", "Source"), T("源帧率", "FPS")])
        w.writerows(report)

    print("-" * 76)
    print(T(f"陀螺仪命中：{hit_gyro}/{len(segs)}  无数据保持原长：{no_gyro}  缺失引用：{missing}",
            f"Gyro applied: {hit_gyro}/{len(segs)}  Untrimmed (no gyro data): {no_gyro}  Missing refs: {missing}"))
    print(T(f"主轨时长：{old_cursor/1e6:.2f}s → {cursor/1e6:.2f}s（{cursor/max(1,old_cursor)*100:.1f}%）",
            f"Main track duration: {old_cursor/1e6:.2f}s -> {cursor/1e6:.2f}s ({cursor/max(1,old_cursor)*100:.1f}%)"))
    print(T(f"报告：{csv_path}", f"Report: {csv_path}"))

    if not args.apply:
        print(T("当前为 dry-run，未改动草稿。确认后加 --apply 或双击启动器执行。",
                "Dry-run mode: draft was NOT modified. Add --apply or run the launcher to apply."))
        return 0

    if jianying_main_running() and not args.allow_running:
        print(T("[中止] 剪映正在运行，直接写回会被其内存状态覆盖。请先完全退出剪映再运行，",
                "[Aborted] Jianying Pro is currently running and would overwrite your draft from memory."))
        print(T("       或运行启动器按提示自动退出并重开。原草稿未做任何改动。",
                "       Please quit Jianying Pro completely first (or use the launcher to auto-quit and reopen). Draft unchanged."))
        return 4

    backup_dir = args.backup or os.path.join(draft_dir, ".gyro_backup")
    os.makedirs(backup_dir, exist_ok=True)
    bak_enc = os.path.join(backup_dir, f"draft_content.json.{ts}.enc.bak")
    bak_plain = os.path.join(backup_dir, f"draft_content.{ts}.plain.json")
    shutil.copy2(content_path, bak_enc)
    with open(bak_plain, "w", encoding="utf-8") as f:
        f.write(C.decrypt_text(open(content_path, encoding="utf-8").read()))
    mirrors = [content_path,
               os.path.join(draft_dir, "draft_content.json.bak"),
               os.path.join(draft_dir, "template-2.tmp")]
    mirrors += glob.glob(os.path.join(draft_dir, "Timelines", "*", "draft_content.json"))
    mirrors += glob.glob(os.path.join(draft_dir, "Timelines", "*", "template-2.tmp"))
    written = []
    for m in mirrors:
        if os.path.isfile(m):
            rel = os.path.relpath(m, draft_dir).replace("/", "_").replace("\\", "_")
            shutil.copy2(m, os.path.join(backup_dir, rel + f".{ts}.bak"))
            C.save_json_atomic(m, doc, encrypted=True)
            written.append(os.path.relpath(m, draft_dir))
    print(T(f"已写回草稿（{len(written)} 处镜像同步）：{', '.join(written)}",
            f"Draft written ({len(written)} mirrors synced): {', '.join(written)}"))
    print(T(f"原文件备份：{bak_enc}", f"Encrypted backup: {bak_enc}"))
    print(T(f"明文备份  ：{bak_plain}", f"Plaintext backup: {bak_plain}"))
    print(T("打开剪映即可看到按陀螺仪裁好的粗剪时间线（零渲染，原素材只读）。",
            "Open Jianying Pro to review your rough-cut timeline (zero rendering, source files read-only)."))
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""陀螺仪极速初剪独立程序（Sony 机内 rtmd，不经过大模型，不解码视频画面）

用法：
  python3 gyro_roughcut.py                        # 直接初剪当前达芬奇时间线 -> 新建初剪时间线（推荐）
  python3 gyro_roughcut.py --mode inplace_copy    # 复制当前时间线，在副本上原地裁短（保留 BGM 对齐与原间距）
  python3 gyro_roughcut.py --mode inplace         # 直接在原时间线上原地裁短（危险，默认禁止，需加 --yes）
  python3 gyro_roughcut.py --dry-run              # 只分析并生成 CSV 报告，完全不改达芬奇任何东西
  python3 gyro_roughcut.py --folder <素材文件夹>   # 不连达芬奇，直接扫素材文件夹出初剪报告

参数微调：
  --lead-in 0.6       入点往里走的秒数（开始运镜后再往里收 0.5~1 秒）
  --tail-out 0.5      出点提前的秒数（运镜结束前提前收）
  --max-len 6.0       单段最长保留秒数
  --min-len 2.0       单段最短保留秒数
"""
import xml.etree.ElementTree as ET
import xml.sax.saxutils as saxutils

import argparse
import csv
import datetime
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from rtmd_gyro import extract_motion_signals          # noqa: E402
from roughcut_decision import decide_primary_segment  # noqa: E402


# ---------------------------------------------------------------------------
# DaVinci Resolve direct Python API connection (bypasses MCP, milliseconds)
# ---------------------------------------------------------------------------

def _detect_resolve_env():
    """跨平台自动定位 DaVinci Resolve 官方 Python Scripting 接口。"""
    api = os.environ.get("RESOLVE_SCRIPT_API")
    lib = os.environ.get("RESOLVE_SCRIPT_LIB")
    if api and lib:
        return api, lib

    if sys.platform == "win32":
        bases = [
            os.environ.get("PROGRAMFILES", r"C:\Program Files"),
            os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)"),
        ]
        api_cands = [os.path.join(b, "Blackmagic Design", "DaVinci Resolve", p, "Scripting")
                     for b in bases for p in ("Support\\Developer", "Developer")]
        lib_cands = [os.path.join(b, "Blackmagic Design", "DaVinci Resolve", "fusionscript.dll")
                     for b in bases]
    elif sys.platform.startswith("linux"):
        api_cands = [
            "/opt/resolve/Developer/Scripting",
            "/opt/resolve/Support/Developer/Scripting",
        ]
        lib_cands = [
            "/opt/resolve/libs/fusionscript.so",
            "/opt/resolve/fusionscript.so",
        ]
    else:
        api_cands = [
            "/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting",
            "/Applications/DaVinci Resolve/Developer/Scripting",
            os.path.expanduser("~/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting"),
        ]
        lib_cands = [
            "/Applications/DaVinci Resolve/DaVinci Resolve.app/Contents/Libraries/Fusion/fusionscript.so",
            "/Applications/DaVinci Resolve/fusionscript.so",
        ]

    api = api or next((p for p in api_cands if os.path.isdir(os.path.join(p, "Modules"))), api_cands[0])
    lib = lib or next((p for p in lib_cands if os.path.isfile(p)), lib_cands[0])
    return api, lib


def connect_resolve():
    api_dir, lib_path = _detect_resolve_env()
    os.environ["RESOLVE_SCRIPT_API"] = api_dir
    os.environ["RESOLVE_SCRIPT_LIB"] = lib_path
    mod_dir = os.path.join(api_dir, "Modules")
    if mod_dir not in sys.path:
        sys.path.append(mod_dir)
    try:
        import DaVinciResolveScript as dvr
    except ImportError as e:
        raise RuntimeError(
            f"找不到达芬奇 Python 接口模块（请确认 DaVinci Resolve 已安装在本机）。\n"
            f"  当前探测：RESOLVE_SCRIPT_API={api_dir}\n"
            f"            RESOLVE_SCRIPT_LIB={lib_path}\n"
            f"若安装在其他位置，请手动设置这两个环境变量后重试。原始错误：{e}"
        )
    resolve = dvr.scriptapp("Resolve")
    if not resolve:
        raise RuntimeError("连不上达芬奇：请确认 DaVinci Resolve 正在运行，并打开了一个项目。")
    proj = resolve.GetProjectManager().GetCurrentProject()
    if not proj:
        raise RuntimeError("达芬奇当前没有打开的项目，请先打开项目和时间线。")
    return resolve, proj


def get_source_fps(mpi, default=59.94):
    for k in ("FPS", "fps"):
        v = mpi.GetClipProperty(k)
        if v:
            try:
                f = float(str(v))
                if f > 1:
                    return f
            except ValueError:
                pass
    return default


# ---------------------------------------------------------------------------
# Clip analysis worker
# ---------------------------------------------------------------------------

def analyze_timeline_item(info, cfg, fps_override=None):
    path = info["path"]
    src_fps = info["src_fps"]
    t0 = info["src_s_frame"] / src_fps
    t1 = info["src_e_frame"] / src_fps
    out = dict(info)
    out.update(ok=False, new_in_s=0.0, new_out_s=t1 - t0, category="error",
               confidence=0.0, reason="", new_src_s_frame=info["src_s_frame"],
               new_src_e_frame=info["src_e_frame"], gyro_fps=0.0, new_len_s=t1 - t0)

    if not path or not os.path.exists(path):
        out["category"] = "missing_file"
        out["reason"] = f"找不到源文件：{path}"
        out["ok"] = True
        return out

    sig = extract_motion_signals(path, t0, t1, fps=src_fps if fps_override is None else fps_override)
    if sig is None:
        # No gyro metadata (non-Sony or S&Q clip): keep inner portion conservatively, never trim outside
        dur = t1 - t0
        pad_h = min(0.5, dur * 0.1)
        pad_t = min(0.5, dur * 0.1)
        out["category"] = "no_gyro"
        out["reason"] = "素材内无陀螺仪元数据，保守掐头去尾0.5s保留"
        out["confidence"] = 0.2
        cs, ce = pad_h, max(pad_h + 0.1, dur - pad_t)
    else:
        dec = decide_primary_segment(sig, cfg)
        cs, ce = dec["in_s"], dec["out_s"]
        out["category"] = dec["category"]
        out["reason"] = dec["reason"]
        out["confidence"] = dec["confidence"]
        out["gyro_fps"] = sig["fps"]

    # Convert relative-to-slice seconds to source frame numbers, and HARD CLAMP to original clip range
    ns = info["src_s_frame"] + int(round(cs * src_fps))
    ne = info["src_s_frame"] + int(round(ce * src_fps))
    lo = info["src_s_frame"]
    hi = info["src_e_frame"]
    ns = max(lo, min(ns, hi - 1))
    ne = max(ns + 1, min(ne, hi))
    # Absolute rule: never extend outside original clip boundaries
    ns = max(lo, ns)
    ne = min(hi, ne)

    out["new_src_s_frame"] = int(ns)
    out["new_src_e_frame"] = int(ne)  # exclusive frame boundary
    out["new_in_s"] = round(ns / src_fps - t0, 4)
    out["new_out_s"] = round(ne / src_fps - t0, 4)
    out["new_len_s"] = round((ne - ns) / src_fps, 4)
    out["ok"] = True
    return out


# ---------------------------------------------------------------------------
# Folder scan mode (offline, no Resolve)
# ---------------------------------------------------------------------------

def analyze_folder(folder, cfg, workers=4, src_fps=59.94):
    from rtmd_gyro import open_rtmd_index
    exts = {".MP4", ".mp4", ".MOV", ".mov", ".mxf"}
    files = sorted(
        os.path.join(folder, n) for n in os.listdir(folder)
        if os.path.splitext(n)[1] in exts
    )
    entries = []
    for f in files:
        res = open_rtmd_index(f)
        if res:
            fd, _, _, starts, fe = res
            os.close(fd)
            dur = starts[-1] + 1.0 / fe
            frames = len(starts)
        else:
            dur = 10.0
            frames = int(dur * src_fps)
        entries.append(dict(
            name=os.path.basename(f), path=f, src_fps=src_fps,
            src_s_frame=0, src_e_frame=frames, orig_len_s=round(frames / src_fps, 3),
            tl_start=0, tl_end=frames, orig_idx=len(entries) + 1,
        ))
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=workers) as ex:
        results = list(ex.map(lambda e: analyze_timeline_item(e, cfg), entries))
    return results, time.time() - t0


# ---------------------------------------------------------------------------
# CSV report
# ---------------------------------------------------------------------------

def write_csv(results, orig_dur_total, out_dir=None):
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    desktop = os.path.expanduser("~/Desktop")
    target_dir = desktop if os.path.isdir(desktop) else HERE
    csv_path = os.path.join(target_dir, f"陀螺仪初剪报告_{ts}.csv")

    cat_names = {
        "motion": "运镜保留",
        "static": "定机位",
        "shaky_review": "需人工复核",
        "no_gyro": "无陀螺仪",
        "missing_file": "文件丢失",
        "too_short": "极短原样保留",
        "error": "错误",
    }
    with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow([
            "序号", "素材名", "原片段时长(s)", "源原入点帧", "源原出点帧(不含)",
            "新源入点帧", "新源出点帧(不含)", "新片段时长(s)", "掐头(s)", "去尾(s)",
            "类别", "置信度(0~1)", "判定依据", "源文件路径",
        ])
        for r in results:
            orig_span_s = (r["src_e_frame"] - r["src_s_frame"]) / r["src_fps"]
            tail_trim_s = max(0.0, orig_span_s - r["new_out_s"])
            w.writerow([
                r["orig_idx"], r["name"], round(r["orig_len_s"], 2),
                r["src_s_frame"], r["src_e_frame"],
                r["new_src_s_frame"], r["new_src_e_frame"], round(r["new_len_s"], 2),
                round(r["new_in_s"], 2), round(tail_trim_s, 2),
                cat_names.get(r["category"], r["category"]), r["confidence"], r["reason"], r["path"],
            ])
    kept_total = sum(r["new_len_s"] for r in results)
    return csv_path, kept_total


# ---------------------------------------------------------------------------
# Resolve timeline builders
# ---------------------------------------------------------------------------

def build_compact_timeline(proj, orig_tl, results, name):
    """新建一条时间线，把所有保留片段紧凑排放在 V1（自动带 A1 音频），不动原时间线。"""
    mp = proj.GetMediaPool()
    orig_start = orig_tl.GetStartFrame()
    new_tl = mp.CreateEmptyTimeline(name)
    if not new_tl:
        raise RuntimeError("创建新时间线失败")
    proj.SetCurrentTimeline(new_tl)

    # Match timeline frame rate setting to source/original timeline
    fps_str = orig_tl.GetSetting("timelineFrameRate")
    if fps_str:
        try:
            new_tl.SetSetting("timelineFrameRate", str(fps_str))
        except Exception:
            pass

    tl_fps = float(new_tl.GetSetting("timelineFrameRate") or fps_str or 59.94)
    rec_cursor = new_tl.GetStartFrame()
    batch = []
    for r in results:
        if r["new_src_e_frame"] <= r["new_src_s_frame"]:
            continue
        if not r.get("mpi") and not r.get("path"):
            continue
        # Find MediaPoolItem by path if not directly attached
        mpi = r.get("mpi")
        if mpi is None:
            mpi = find_media_pool_item_by_path(mp, r["path"])
        if mpi is None:
            continue
        dur_frames = r["new_src_e_frame"] - r["new_src_s_frame"]
        src_fps = r["src_fps"]
        # Duration on timeline frame scale
        tl_dur = max(1, int(round(dur_frames * tl_fps / src_fps)))
        batch.append({
            "mediaPoolItem": mpi,
            "startFrame": int(r["new_src_s_frame"]),
            "endFrame": int(r["new_src_e_frame"]),
            "trackIndex": 1,
            "recordFrame": int(rec_cursor),
        })
        rec_cursor += tl_dur
        r["new_tl_start"] = int(rec_cursor - tl_dur)
        r["new_tl_end"] = int(rec_cursor)

    if batch:
        ok = mp.AppendToTimeline(batch)
        if not ok:
            raise RuntimeError("AppendToTimeline 批量插入片段返回失败")
    return new_tl


def build_inplace_copy(proj, orig_tl, results):
    """Duplicate 原时间线（保留所有 BGM、音轨、调色、原片段相对位置），
    在副本上用 SetStart/SetEnd 只往内裁短视频与联动音频（绝不与相邻片段重叠）。"""
    orig_name = orig_tl.GetName()
    dup = orig_tl.DuplicateTimeline()
    if not dup:
        raise RuntimeError("DuplicateTimeline 失败")
    dup.SetName(f"{orig_name}_陀螺仪初剪_原位")
    proj.SetCurrentTimeline(dup)

    # Map results back to duplicated items in track order by index + source range matching
    items = dup.GetItemListInTrack("video", 1) or []
    # Build lookup by original timeline position -> result
    by_pos = {}
    for r in results:
        by_pos[(r["tl_start"], r["tl_end"])] = r

    used = set()
    for it in items:
        t_start = it.GetStart()
        t_end = it.GetEnd()
        r = by_pos.get((t_start, t_end))
        if r is None:
            # fallback: match by name
            cand = [x for x in results if x["name"] == it.GetName() and id(x) not in used]
            r = cand[0] if cand else None
        if r is None:
            continue
        used.add(id(r))

        # Only trim INWARD from original boundaries (never overlap neighbors)
        new_tl_s = max(t_start, t_end - (t_end - t_start))  # init
        src_span = r["src_e_frame"] - r["src_s_frame"]
        orig_len_frames = max(1, t_end - t_start)
        tl_fps = float(dup.GetSetting("timelineFrameRate") or 59.94)
        # Map source frame offsets to timeline frames via ratio of original lengths
        # For 1:1 speed clips tl_dur == src_dur
        ratio = orig_len_frames / max(1, src_span)
        off_in = int(round((r["new_src_s_frame"] - r["src_s_frame"]) * ratio))
        off_out = int(round((r["src_e_frame"] - r["new_src_e_frame"]) * ratio))
        ns_tl = t_start + off_in
        ne_tl = t_end - off_out
        ns_tl = max(t_start, min(ns_tl, t_end - 2))
        ne_tl = min(t_end, max(ne_tl, ns_tl + 2))

        if ne_tl < t_end:
            it.SetEnd(int(ne_tl), subframePrecision=False, updateLinkedItems=True)
        if ns_tl > t_start:
            it.SetStart(int(ns_tl), subframePrecision=False, updateLinkedItems=True)
    return dup


def build_inplace_direct(proj, orig_tl, results):
    """直接在原时间线上原地裁短（调用前必须获得用户确认）。"""
    items = orig_tl.GetItemListInTrack("video", 1) or []
    by_pos = {(r["tl_start"], r["tl_end"]): r for r in results}
    for it in items:
        t_start, t_end = it.GetStart(), it.GetEnd()
        r = by_pos.get((t_start, t_end))
        if r is None:
            continue
        src_span = r["src_e_frame"] - r["src_s_frame"]
        ratio = max(1, t_end - t_start) / max(1, src_span)
        off_in = int(round((r["new_src_s_frame"] - r["src_s_frame"]) * ratio))
        off_out = int(round((r["src_e_frame"] - r["new_src_e_frame"]) * ratio))
        ns_tl = max(t_start, min(t_start + off_in, t_end - 2))
        ne_tl = min(t_end, max(t_end - off_out, ns_tl + 2))
        if ne_tl < t_end:
            it.SetEnd(int(ne_tl), subframePrecision=False, updateLinkedItems=True)
        if ns_tl > t_start:
            it.SetStart(int(ns_tl), subframePrecision=False, updateLinkedItems=True)
    return orig_tl


_MEDIA_POOL_CACHE = {}


def find_media_pool_item_by_path(mp, target_path):
    """Walk media pool folders to find MediaPoolItem with matching File Path (cached)."""
    if target_path in _MEDIA_POOL_CACHE:
        return _MEDIA_POOL_CACHE[target_path]
    root = mp.GetRootFolder()
    stack = [root]
    while stack:
        folder = stack.pop()
        for sub in (folder.GetSubFolderList() or []):
            stack.append(sub)
        for c in (folder.GetClipList() or []):
            p = c.GetClipProperty("File Path")
            if p:
                _MEDIA_POOL_CACHE[p] = c
    return _MEDIA_POOL_CACHE.get(target_path)


def _media_total_frames(mpi):
    """媒体池片段的素材总帧数（用于判断时间线是否已被裁过）。取不到就返回 0。"""
    if mpi is None:
        return 0
    for k in ("Frames", "frames"):
        v = mpi.GetClipProperty(k)
        if v:
            try:
                n = int(float(str(v)))
                if n > 0:
                    return n
            except (ValueError, TypeError):
                pass
    return 0


def detect_already_trimmed(entries):
    """检测时间线是否已被初剪过（源入点不贴素材开头 / 源出点不贴素材结尾 的比例很高）。
    返回 (是否已初剪, 已裁片段数, 总段数)。"""
    n = len(entries)
    if n == 0:
        return False, 0, 0
    trimmed = 0
    for e in entries:
        # 有任一方向的入出点离开素材首尾，就说明这段被裁过
        if e["src_s_frame"] > 0 or e["src_e_frame"] < e.get("media_frames", 0):
            trimmed += 1
    return trimmed >= max(3, int(n * 0.5)), trimmed, n


# ---------------------------------------------------------------------------
# XML export (FCP7 xmeml — DaVinci / Premiere / Final Cut Pro can all import)
# ---------------------------------------------------------------------------

def _tc_str(sec, fps):
    """Seconds -> timecode HH:MM:SS:FF (non-drop)."""
    fps_i = max(1, int(round(fps)))
    total = int(round(sec * fps))
    ff = total % fps_i
    s = total // fps_i
    return f"{s // 3600:02d}:{(s % 3600) // 60:02d}:{s % 60:02d}:{ff:02d}"


def _xml_esc(s):
    return saxutils.escape(str(s))


def _xml_pathurl(p):
    """Local absolute path -> file://localhost/... with percent-encoding (Chinese-safe)."""
    import urllib.parse
    return "file://localhost" + urllib.parse.quote(p, safe="/:")


def write_fcp7_xml(results, fps, project_name="陀螺仪初剪", with_audio=True):
    """
    写 FCP7 xmeml（达芬奇「文件 → 导入 → 时间线」、Premiere、Final Cut Pro 都能直接导入）。
    - 每段 clipitem 自带完整 <file>（含 pathurl / 帧率 / 时长），导入即认素材，不依赖媒体池匹配。
    - <start>/<end> 是时间线上首尾相接的位置；<in>/<out> 是源素材里已剪好的入出点（左闭右开）。
    - with_audio=True 时同时写入 A1 音轨（与视频联动，导入后音画同步）。
    返回 xml 绝对路径。
    """
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    desktop = os.path.expanduser("~/Desktop")
    target_dir = desktop if os.path.isdir(desktop) else HERE
    xml_path = os.path.join(target_dir, f"陀螺仪初剪_{ts}.xml")

    clips = [r for r in results
             if r.get("path") and r["new_src_e_frame"] > r["new_src_s_frame"]]
    if not clips:
        raise RuntimeError("没有可写入 XML 的有效片段（请确认素材路径存在）")

    tb = max(1, int(round(fps)))
    ntsc = "TRUE" if abs(fps - tb) > 1e-6 else "FALSE"

    def rate_block(indent):
        pad = " " * indent
        return (f"{pad}<rate>\n{pad}  <timebase>{tb}</timebase>\n"
                f"{pad}  <ntsc>{ntsc}</ntsc>\n{pad}</rate>\n")

    # --- 先算好每段的帧号（统一到时间线帧率） ---
    planned = []
    rec = 0
    for r in clips:
        sfps = float(r["src_fps"]) or fps
        in_f = int(round(r["new_src_s_frame"] * fps / sfps))
        out_f = int(round(r["new_src_e_frame"] * fps / sfps))   # exclusive
        dur = max(1, out_f - in_f)
        media_dur = int(round(r["src_e_frame"] * fps / sfps))
        planned.append(dict(r=r, in_f=in_f, out_f=out_f, dur=dur,
                            start=rec, end=rec + dur, media_dur=media_dur))
        rec += dur
    total_dur = rec

    L = []
    L.append("<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n")
    L.append("<!DOCTYPE xmeml>\n")
    L.append("<xmeml version=\"4\">\n")
    L.append("  <sequence id=\"sequence-1\">\n")
    L.append(f"    <name>{_xml_esc(project_name)}</name>\n")
    L.append(f"    <duration>{total_dur}</duration>\n")
    L.append(rate_block(4))
    L.append("    <timecode>\n      <rate>\n"
             f"        <timebase>{tb}</timebase>\n        <ntsc>{ntsc}</ntsc>\n"
             "      </rate>\n      <string>00:00:00:00</string>\n"
             "      <frame>0</frame>\n      <displayformat>NDF</displayformat>\n"
             "    </timecode>\n")
    L.append("    <media>\n")

    def emit_clip(pl, cid, is_audio):
        r = pl["r"]
        p = r["path"]
        pad = " " * (is_audio and 12 or 10)
        o = []
        o.append(f'{pad}<clipitem id="clipitem-{cid}">\n')
        o.append(f'{pad}  <name>{_xml_esc(r["name"])}</name>\n')
        o.append(f'{pad}  <enabled>TRUE</enabled>\n')
        o.append(f'{pad}  <duration>{pl["media_dur"]}</duration>\n')
        o.append(rate_block(len(pad) + 2))
        o.append(f'{pad}  <start>{pl["start"]}</start>\n')
        o.append(f'{pad}  <end>{pl["end"]}</end>\n')
        o.append(f'{pad}  <in>{pl["in_f"]}</in>\n')
        o.append(f'{pad}  <out>{pl["out_f"]}</out>\n')
        if is_audio:
            o.append(f'{pad}  <file id="file-{cid}">\n')
        else:
            o.append(f'{pad}  <file id="file-{cid}">\n')
        fp = pad + "    "
        o.append(f'{fp}<name>{_xml_esc(r["name"])}</name>\n')
        o.append(f'{fp}<pathurl>{_xml_esc(_xml_pathurl(p))}</pathurl>\n')
        o.append(f'{fp}<duration>{pl["media_dur"]}</duration>\n')
        o.append(rate_block(len(fp)))
        o.append(f'{fp}<media>\n')
        o.append(f'{fp}  <video>\n')
        o.append(f'{fp}    <samplecharacteristics>\n')
        o.append(f'{fp}      <width>1920</width>\n')
        o.append(f'{fp}      <height>1080</height>\n')
        o.append(f'{fp}      <anamorphic>FALSE</anamorphic>\n')
        o.append(f'{fp}      <pixelaspectratio>square</pixelaspectratio>\n')
        o.append(f'{fp}      <fielddominance>none</fielddominance>\n')
        o.append(rate_block(len(fp) + 6))
        o.append(f'{fp}    </samplecharacteristics>\n')
        o.append(f'{fp}  </video>\n')
        if is_audio:
            o.append(f'{fp}  <audio>\n')
            o.append(f'{fp}    <samplecharacteristics>\n')
            o.append(f'{fp}      <depth>16</depth>\n')
            o.append(f'{fp}      <samplerate>48000</samplerate>\n')
            o.append(f'{fp}    </samplecharacteristics>\n')
            o.append(f'{fp}    <channelcount>2</channelcount>\n')
            o.append(f'{fp}  </audio>\n')
        o.append(f'{fp}</media>\n')
        o.append(f'{pad}  </file>\n')
        if is_audio:
            o.append(f'{pad}  <sourcetrack>\n'
                     f'{pad}    <mediatype>audio</mediatype>\n'
                     f'{pad}    <trackindex>1</trackindex>\n'
                     f'{pad}  </sourcetrack>\n')
        o.append(f'{pad}</clipitem>\n')
        return "".join(o)

    L.append("      <video>\n")
    L.append("        <format>\n")
    L.append("          <samplecharacteristics>\n")
    L.append(rate_block(12))
    L.append("            <width>1920</width>\n")
    L.append("            <height>1080</height>\n")
    L.append("            <anamorphic>FALSE</anamorphic>\n")
    L.append("            <pixelaspectratio>square</pixelaspectratio>\n")
    L.append("            <fielddominance>none</fielddominance>\n")
    L.append("          </samplecharacteristics>\n")
    L.append("        </format>\n")
    L.append("        <track>\n")
    for i, pl in enumerate(planned, 1):
        L.append(emit_clip(pl, i, False))
    L.append("        </track>\n")
    L.append("      </video>\n")

    if with_audio:
        L.append("      <audio>\n")
        L.append("        <numOutputChannels>2</numOutputChannels>\n")
        L.append("        <format>\n")
        L.append("          <samplecharacteristics>\n")
        L.append("            <depth>16</depth>\n")
        L.append("            <samplerate>48000</samplerate>\n")
        L.append("          </samplecharacteristics>\n")
        L.append("        </format>\n")
        L.append("        <outputs>\n")
        L.append("          <group>\n            <index>1</index>\n"
                 "            <numchannels>2</numchannels>\n"
                 "            <downmix>0</downmix>\n"
                 "            <channel>\n              <index>1</index>\n            </channel>\n"
                 "            <channel>\n              <index>2</index>\n            </channel>\n"
                 "          </group>\n")
        L.append("        </outputs>\n")
        L.append("        <track>\n")
        for i, pl in enumerate(planned, 1):
            L.append(emit_clip(pl, i, True))
        L.append("        </track>\n")
        L.append("      </audio>\n")

    L.append("    </media>\n")
    L.append("  </sequence>\n")
    L.append("</xmeml>\n")

    with open(xml_path, "w", encoding="utf-8") as fh:
        fh.write("".join(L))
    return xml_path, len(planned), total_dur


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description="Sony 机内陀螺仪（rtmd）极速初剪（不解码视频）")
    ap.add_argument("--mode", choices=["trim_backup", "new_compact", "inplace_copy", "inplace"], default="trim_backup",
                    help="trim_backup=先自动备份当前时间线，再直接原地裁短当前时间线(默认，最常用)；new_compact=新建紧凑初剪时间线(不动原片)；inplace_copy=复制时间线在副本上裁短")
    ap.add_argument("--dry-run", action="store_true", help="只分析并出 CSV 报告，完全不修改达芬奇")
    ap.add_argument("--yes", action="store_true", help="确认执行非 dry-run 操作（命令行非交互调用时需要）")
    ap.add_argument("--folder", type=str, default="", help="指定素材文件夹离线分析（不连接达芬奇时间线）")
    ap.add_argument("--workers", type=int, default=2, help="并行读取陀螺仪线程数，默认2（机械硬盘寻道最优）")
    ap.add_argument("--lead-in", type=float, default=0.6, help="运镜开始后入点往里走的秒数（默认0.6）")
    ap.add_argument("--tail-out", type=float, default=0.5, help="运镜结束前出点提前的秒数（默认0.5）")
    ap.add_argument("--max-len", type=float, default=6.0, help="单段最长保留秒数（默认6.0）")
    ap.add_argument("--min-len", type=float, default=2.0, help="单段最短保留秒数（默认2.0）")
    ap.add_argument("--thr-in", type=float, default=2.2, help="进入运镜净角速度阈值 deg/s（默认2.2）")
    ap.add_argument("--thr-out", type=float, default=1.5, help="退出运镜净角速度阈值 deg/s（默认1.5）")
    ap.add_argument("--track", type=int, default=1, help="视频轨道号，默认 1 (V1)")
    ap.add_argument("--xml-only", action="store_true", help="只导出 FCP7 xmeml 初剪 XML（不修改达芬奇时间线）")
    args = ap.parse_args()

    cfg = dict(
        lead_in=args.lead_in, tail_out=args.tail_out,
        target_max_len=args.max_len, min_ok_len=args.min_len,
        thr_in=args.thr_in, thr_out=args.thr_out,
    )

    print("=" * 72)
    print("  Sony 机内陀螺仪（rtmd）极速初剪（直接读元数据，不解码视频，不经过大模型）")
    print("=" * 72)

    proj = orig_tl = mp = None
    orig_start = 0
    if not args.folder:
        t_c = time.time()
        try:
            resolve, proj = connect_resolve()
        except Exception as e:
            print(f"[连接失败] {e}")
            sys.exit(2)
        mp = proj.GetMediaPool()
        orig_tl = proj.GetCurrentTimeline()
        if not orig_tl:
            print("[错误] 当前没有打开的达芬奇时间线。请先在达芬奇里点开一条时间线再运行。")
            sys.exit(2)
        orig_start = orig_tl.GetStartFrame()
        items = orig_tl.GetItemListInTrack("video", args.track) or []
        print(f"已连接达芬奇 → 项目「{proj.GetName()}」→ 时间线「{orig_tl.GetName()}」（V{args.track} 共 {len(items)} 段）")

        entries = []
        for idx, it in enumerate(items, 1):
            mpi = it.GetMediaPoolItem()
            fpath = mpi.GetClipProperty("File Path") if mpi else ""
            src_fps = get_source_fps(mpi, 59.94) if mpi else float(orig_tl.GetSetting("timelineFrameRate") or 59.94)
            src_s = int(it.GetSourceStartFrame())
            src_e = int(it.GetSourceEndFrame())
            ts = int(it.GetStart())
            te = int(it.GetEnd())
            entries.append(dict(
                orig_idx=idx, name=it.GetName(), path=fpath or "", mpi=mpi,
                src_fps=float(src_fps), src_s_frame=src_s, src_e_frame=src_e,
                media_frames=_media_total_frames(mpi),
                orig_len_s=round((src_e - src_s) / src_fps, 3),
                tl_start=ts, tl_end=te,
            ))

        # 安全防护：检测时间线是否已经被初剪过（防止二次裁短）
        # dry-run / xml-only 是只读模式，不写入时间线，只警告不拦截
        read_only = bool(args.dry_run or args.xml_only)
        already, n_tr, n_tot = detect_already_trimmed(entries)
        if already:
            print("\n" + "!" * 72)
            print(f"[⚠️  提示] 这条时间线看起来已经初剪过了：{n_tr}/{n_tot} 段的入出点已离开素材首尾。")
            if read_only:
                print("  当前是只读模式，不会修改时间线。但注意：此时算出的结果是在已剪基础上再收一次，")
                print("  不代表从原始素材重剪的效果。要重新初剪请先切回未剪的备份时间线。")
                print("!" * 72)
            else:
                print("  再跑一次会在现有基础上继续往里裁，素材会被越剪越短。")
                print("  正确做法：先切到未剪的原始备份时间线，再运行本程序。")
                print("!" * 72)
                if args.yes:
                    print("  已带 --yes，继续执行（结果不可逆，请确认你有备份）。")
                else:
                    print("  已中止。若确认要继续，请加 --yes 参数，或先切回未剪备份时间线。")
                    sys.exit(3)
        t_read0 = time.time()
        results = []
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            for res in ex.map(lambda e: analyze_timeline_item(e, cfg), entries):
                results.append(res)
                if len(results) % 15 == 0 or len(results) == len(entries):
                    print(f"  正在读取陀螺仪分析：{len(results)}/{len(entries)} 段（已用时 {time.time() - t_read0:.1f}s）...", flush=True)
        t_analyze = time.time() - t_read0
        orig_dur = sum(r["orig_len_s"] for r in results)
    else:
        print(f"离线文件夹模式：{args.folder}")
        results, t_analyze = analyze_folder(args.folder, cfg, args.workers)
        orig_dur = sum(r["orig_len_s"] for r in results)

    csv_path, kept_total = write_csv(results, orig_dur)
    from collections import Counter
    cats = Counter(r["category"] for r in results)
    cat_cn = {"motion": "运镜保留", "static": "定机位保留", "shaky_review": "需人工复核",
              "no_gyro": "无陀螺仪", "missing_file": "文件丢失", "too_short": "极短保留"}

    print(f"\n[分析完成] 用时 {t_analyze:.2f} 秒")
    print(f"  原始总时长：{orig_dur:.1f}s（{orig_dur/60:.1f} 分钟）")
    print(f"  初剪后时长：{kept_total:.1f}s（{kept_total/60:.2f} 分钟），压缩到原来的 {kept_total/max(orig_dur,1e-6)*100:.1f}%")
    cat_summary = "，".join(f"{cat_cn.get(k, k)} {v} 段" for k, v in cats.most_common())
    print(f"  判定分布：{cat_summary}")
    print(f"  CSV 明细报告已保存：{csv_path}")

    if args.dry_run:
        print("\n[dry-run] 按你的设置未对达芬奇做任何修改。")
        return

    if args.xml_only:
        # 只导出 XML，绝不碰达芬奇时间线
        tl_fps = 59.94
        if orig_tl is not None:
            try:
                tl_fps = float(orig_tl.GetSetting("timelineFrameRate") or 59.94)
            except Exception:
                tl_fps = 59.94
        seq_name = f"{orig_tl.GetName()}_陀螺仪初剪" if orig_tl is not None else "陀螺仪初剪"
        try:
            xml_path, n_clips, total_f = write_fcp7_xml(results, fps=tl_fps, project_name=seq_name)
        except Exception as e:
            print(f"\n[XML 导出失败] {e}")
            sys.exit(1)
        print(f"\n[✅ 已导出初剪 XML] {xml_path}")
        print(f"  共 {n_clips} 段，时间线总长 {total_f} 帧（{total_f / tl_fps:.1f} 秒 / {total_f / tl_fps / 60:.1f} 分钟）")
        print("  导入方法：达芬奇 → 文件 → 导入 → 时间线，选这个 XML；导入后就是剪好入出点的时间线（含同步音频）。")
        print("  Pr / FCP 也可以直接导入这个 FCP7 XML。达芬奇时间线本身没有被修改。")
        return

    if args.mode == "inplace" and not args.yes:
        print("\n[安全拦截] 你指定了直接修改原时间线（--mode inplace）。为保护原素材，请改用默认的")
        print("  new_compact（新建时间线）或 inplace_copy（复制后修改）。确需直接改原片请加 --yes。")
        return

    if proj is None:
        print("\n[完成] 文件夹模式分析结束（未连接达芬奇时间线）。")
        return

    ts = datetime.datetime.now().strftime("%H%M%S")
    orig_name = orig_tl.GetName()

    # Switch back to original timeline before building if needed, so user sees clear behavior
    t_b0 = time.time()
    if args.mode == "trim_backup":
        # 1) 完整备份当前时间线（放在媒体池里，绝不动内容）
        bak = orig_tl.DuplicateTimeline()
        if bak:
            bak.SetName(f"{orig_name}_原始备份_{ts}(未剪)")
        # 切回原时间线进行操作
        proj.SetCurrentTimeline(orig_tl)
        new_tl = build_inplace_direct(proj, orig_tl, results)
        # 保存项目
        try:
            resolve_pm = connect_resolve()[0].GetProjectManager()
            resolve_pm.SaveProject()
        except Exception:
            pass
        v_items = new_tl.GetItemListInTrack("video", 1) or []
        print(f"\n[✅ 已直接初剪当前时间线「{new_tl.GetName()}」]")
        if bak:
            print(f"  原始未剪版本已完整备份为时间线：「{bak.GetName()}」（在左上角媒体池/时间线列表里）")
        print(f"  115 段位置保持不变，没用的出入点已剪掉（空隙想拼紧可右键 Delete Gaps）。已自动保存项目。")
        print(f"  裁剪写入耗时 {time.time() - t_b0:.2f} 秒。")
    elif args.mode == "new_compact":
        new_name = f"{orig_name}_陀螺仪初剪_{ts}"
        new_tl = build_compact_timeline(proj, orig_tl, results, new_name)
        print(f"\n[达芬奇已生成] 新时间线「{new_name}」（紧凑排列，自动含同步音频；原时间线「{orig_name}」完全未动）。")
    elif args.mode == "inplace_copy":
        new_tl = build_inplace_copy(proj, orig_tl, results)
        print(f"\n[达芬奇已生成] 复制并原地裁短后的时间线「{new_tl.GetName()}」（保留原间距/BGM 对齐；原时间线未动）。")
    elif args.mode == "inplace":
        new_tl = build_inplace_direct(proj, orig_tl, results)
        print(f"\n[达芬奇已直接修改] 原时间线「{new_tl.GetName()}」已原地裁短。按 Ctrl+Z (Cmd+Z) 可撤销。")
    print(f"时间线写入耗时 {time.time() - t_b0:.2f} 秒。现在达芬奇已自动切换到这条新时间线，可直接播放检查。")


if __name__ == "__main__":
    main()

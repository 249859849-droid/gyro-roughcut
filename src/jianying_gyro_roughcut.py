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

草稿位置自动查找顺序：
  1. 各平台默认草稿目录（JianyingPro / CapCut，含非系统盘用户目录）
  2. 剪映自己的草稿总清单 root_meta_info.json（自动带出外置硬盘/自定义位置的草稿）
  3. 用户配置 ~/.gyro_roughcut.json 里记住的自定义草稿根目录（菜单里拖入一次即自动记住）
  4. 已挂载外置卷 / 移动硬盘的常见目录（macOS /Volumes/*，Windows 各盘符根目录浅扫）
  5. 环境变量 JIANYING_DRAFT_ROOTS 及命令行 --draft-root

草稿主文件同时兼容 draft_content.json（12.x 常见）与 draft_info.json（部分新版草稿）。
多时间线保护：只读写当前主时间线（drafts_meta/project.json 或 Timelines/project.json 的 main_timeline_id）
对应的镜像文件，绝不把某一条时间线的内容覆盖到其他时间线上。

注意：剪映草稿加密格式随版本变化，目前仅在 macOS 剪映专业版 12.1.0 实测通过。
其他系统/版本请先 --dry-run 验证，确认可解密后再 --apply。
"""
import argparse
import csv
import datetime
import glob
import json
import os
import plistlib
import shutil
import string
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import jianying_draft_crypto as C
from gyro_i18n import T, set_lang, detect_lang, get_lang

# NOTE: gyro_roughcut (and numpy) are imported lazily inside main() only when analyzing footage.
# This keeps --list / draft selection / --restore working even before numpy is installed.


# Content file names used across Jianying Pro desktop versions (prefer draft_content.json if both exist).
CONTENT_FILENAMES = ("draft_content.json", "draft_info.json")
# Mirror names inside a single timeline directory.
MIRROR_NAMES = (
    "draft_content.json", "draft_content.json.bak",
    "draft_info.json", "draft_info.json.bak",
    "template-2.tmp",
)
USER_CONFIG_PATH = os.path.join(os.path.expanduser("~"), ".gyro_roughcut.json")


def find_content_file(draft_dir):
    """Return the primary timeline file path in draft_dir, or None."""
    for fn in CONTENT_FILENAMES:
        p = os.path.join(draft_dir, fn)
        if os.path.isfile(p):
            return p
    return None


def _load_user_config():
    try:
        with open(USER_CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_user_draft_roots(paths):
    """Persist user-added draft root folders to ~/.gyro_roughcut.json. Returns merged list."""
    cfg = _load_user_config()
    existing = [x for x in cfg.get("jianying_draft_roots", []) if isinstance(x, str)]
    merged = []
    for p in list(paths) + existing:
        rp = os.path.abspath(os.path.expanduser(p))
        if rp not in merged:
            merged.append(rp)
    cfg["jianying_draft_roots"] = merged
    try:
        with open(USER_CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except Exception:
        pass
    return merged


def _platform_draft_roots():
    """Pure platform default folders (regardless of whether they currently exist)."""
    home = os.path.expanduser("~")
    bases = [
        os.path.join(home, "Movies", "JianyingPro"),
        os.path.join(home, "Movies", "CapCut"),
    ]
    if sys.platform == "win32":
        local = os.environ.get("LOCALAPPDATA", os.path.join(home, "AppData", "Local"))
        roaming = os.environ.get("APPDATA", os.path.join(home, "AppData", "Roaming"))
        bases = [
            os.path.join(local, "JianyingPro"),
            os.path.join(local, "CapCut"),
            os.path.join(roaming, "JianyingPro"),
            os.path.join(home, "Documents", "JianyingPro"),
            os.path.join(home, "Documents", "CapCut"),
        ] + bases
    elif sys.platform.startswith("linux"):
        bases += [
            os.path.join(home, ".local", "share", "JianyingPro"),
            os.path.join(home, ".local", "share", "CapCut"),
        ]
    roots = []
    for b in bases:
        roots.append(os.path.join(b, "User Data", "Projects", "com.lveditor.draft"))
        roots.append(os.path.join(b, "Projects", "com.lveditor.draft"))
        roots.append(os.path.join(b, "User Data", "Projects"))
    # Common custom/default "JianyingPro Drafts" folders on Desktop/Documents/Downloads
    for parent in (os.path.join(home, "Documents"), os.path.join(home, "Movies"),
                   os.path.join(home, "Desktop"), home):
        roots.append(os.path.join(parent, "JianyingPro Drafts"))
    return roots


def _looks_like_draft_root(r):
    """A draft root contains subdirectories that hold draft_content.json or draft_info.json, or root_meta_info.json."""
    if not os.path.isdir(r):
        return False
    if os.path.isfile(os.path.join(r, "root_meta_info.json")):
        return True
    try:
        entries = sorted(os.listdir(r))[:2000]
    except Exception:
        return False
    for name in entries:
        if name.startswith("."):
            continue
        d = os.path.join(r, name)
        if os.path.isdir(d) and find_content_file(d):
            return True
    return False


def _index_file_candidates(default_roots):
    """All known Jianying index / mapping files that record draft paths."""
    cands = []
    seen = set()

    def _add(p):
        ap = os.path.abspath(p)
        if ap not in seen:
            seen.add(ap)
            cands.append(ap)

    # Directories where User Data may live (so Config/LocalDraftFolder sits next to Projects)
    user_data_dirs = []
    for dr in default_roots:
        norm = dr.replace("\\", "/")
        if "/Projects/" in norm:
            ud = dr[:norm.index("/Projects/")]
            if ud not in user_data_dirs:
                user_data_dirs.append(ud)
    for ud in user_data_dirs:
        _add(os.path.join(ud, "Config", "LocalDraftFolder", "draft_folder_mappings.json"))
        _add(os.path.join(ud, "Projects", "com.lveditor.draft", "root_meta_info.json"))
        _add(os.path.join(ud, "Projects", "root_meta_info.json"))
    for dr in default_roots:
        _add(os.path.join(dr, "root_meta_info.json"))
        _add(os.path.join(os.path.dirname(dr), "root_meta_info.json"))
        _add(os.path.join(dr, "com.lveditor.draft", "root_meta_info.json"))
    # Also check default LocalDraftFolder locations explicitly even if base root doesn't exist
    home = os.path.expanduser("~")
    local_ud = os.path.join(os.environ.get("LOCALAPPDATA", os.path.join(home, "AppData", "Local")),
                            "JianyingPro", "User Data") if sys.platform == "win32" else \
        os.path.join(home, "Movies", "JianyingPro", "User Data")
    _add(os.path.join(local_ud, "Config", "LocalDraftFolder", "draft_folder_mappings.json"))
    _add(os.path.join(local_ud, "Projects", "com.lveditor.draft", "root_meta_info.json"))
    return cands


def _roots_from_root_meta(default_roots):
    """Read Jianying's own root_meta_info.json and draft_folder_mappings.json to find cross-drive drafts."""
    found = []

    def _add(p):
        if p and p not in found:
            found.append(p)

    for idx_path in _index_file_candidates(default_roots):
        if not os.path.isfile(idx_path):
            continue
        try:
            with open(idx_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            continue
        if not isinstance(data, dict):
            continue
        draft_paths = []
        if isinstance(data.get("all_draft_store"), list):
            for it in data["all_draft_store"]:
                if isinstance(it, dict) and it.get("draft_fold_path"):
                    draft_paths.append(it["draft_fold_path"])
        if isinstance(data.get("mappings"), list):
            for it in data["mappings"]:
                if isinstance(it, dict) and it.get("draftPath"):
                    draft_paths.append(it["draftPath"])
        if isinstance(data.get("root_path"), str) and os.path.isdir(data["root_path"]):
            rp = data["root_path"]
            if _looks_like_draft_root(rp):
                _add(rp)
        for fp in draft_paths:
            if not fp or ".recycle_bin" in fp or ".Trash" in fp:
                continue
            fp = os.path.abspath(os.path.expanduser(fp))
            # fp may itself be the draft folder, or a container folder holding drafts
            if not os.path.isdir(fp):
                continue
            if find_content_file(fp):
                _add(fp)
                parent = os.path.dirname(fp)
                if _looks_like_draft_root(parent):
                    _add(parent)
            elif _looks_like_draft_root(fp):
                _add(fp)
    return found


def _roots_from_external_volumes():
    """Shallow scan of external/removable volumes for common draft root folders."""
    found = []
    search_rel = [
        "JianyingPro Drafts", "JianyingPro/User Data/Projects/com.lveditor.draft",
        "JianyingPro/User Data/Projects", "剪映草稿", "剪映专业版草稿",
        "剪映数据/JianyingPro Drafts", "剪映数据",
    ]
    mount_bases = []
    if sys.platform == "darwin":
        vol_dir = "/Volumes"
        if os.path.isdir(vol_dir):
            for n in os.listdir(vol_dir):
                if n == "Macintosh HD":
                    continue
                mount_bases.append(os.path.join(vol_dir, n))
    elif sys.platform == "win32":
        for letter in string.ascii_uppercase:
            drive = f"{letter}:\\"
            if os.path.isdir(drive):
                mount_bases.append(drive)
    for base in mount_bases:
        for rel in search_rel:
            cand = os.path.join(base, rel)
            if os.path.isdir(cand) and _looks_like_draft_root(cand) and cand not in found:
                found.append(cand)
    return found


def _default_draft_roots(extra=None, include_external=True):
    """Return ordered, deduplicated draft root directories that exist and contain drafts (or index)."""
    base_roots = _platform_draft_roots()
    # Also check parent 'Projects' directories explicitly
    roots = list(base_roots)
    for r in list(base_roots):
        if r.endswith("com.lveditor.draft"):
            if r not in roots:
                roots.insert(0, r)

    ordered = []
    def _add(p):
        p = os.path.abspath(os.path.expanduser(p))
        if p in ordered or not os.path.isdir(p):
            return
        # Only keep directories that look like a draft container (avoid scanning random folders)
        if _looks_like_draft_root(p) or os.path.isfile(os.path.join(p, "draft_content.json")) or find_content_file(p):
            ordered.append(p)

    # 1. Env variable first (explicit user override)
    env = os.environ.get("JIANYING_DRAFT_ROOTS", "")
    if env:
        for p in env.split(os.pathsep):
            if p.strip():
                _add(p.strip())
    # 2. CLI extra roots
    for p in (extra or []):
        if p:
            _add(p)
    # 3. Saved user config roots
    for p in _load_user_config().get("jianying_draft_roots", []):
        _add(p)
    # 4. Platform default roots + roots discovered via Jianying's root_meta_info.json
    for p in base_roots:
        _add(p)
    for p in _roots_from_root_meta(base_roots):
        _add(p)
    # 5. External volume scan (best-effort, fast shallow scan)
    if include_external:
        for p in _roots_from_external_volumes():
            _add(p)
    return ordered


DESKTOP = os.path.join(os.path.expanduser("~"), "Desktop")


def _is_direct_timeline_mirror(p):
    """True if p is a direct child draft_content.json of a draft (not inside Timelines/<id>/ or subdraft/)."""
    return os.path.basename(p) in CONTENT_FILENAMES and os.path.isfile(p)


def discover_drafts(roots=None):
    """返回 [(draft_name, draft_dir, mtime, n_video_segments)]，按修改时间倒序，去重。

    与 scan_drafts_with_status 共用同一套遍历逻辑，确保 --list 序号与 --index N 严格一一对应。
    """
    return scan_drafts_with_status(roots)[0]


def _append_draft(out, seen_real, d, errors=None):
    real = os.path.realpath(d)
    if real in seen_real:
        return
    p = find_content_file(d)
    if not p:
        return
    name = os.path.basename(d.rstrip("/\\"))
    seen_real.add(real)
    try:
        doc = C.load_json(p)
        nv = sum(len(t.get("segments", [])) for t in doc.get("tracks", []) if t.get("type") == "video")
        if nv == 0 and not doc.get("tracks"):
            if errors is not None:
                errors.append((name, d, "empty"))
            return
        # Use effective modification time: main_timeline project.json update_time or draft_meta_info
        mt = max(
            [os.path.getmtime(p)]
            + [os.path.getmtime(f) for f in (
                os.path.join(d, "Timelines", "project.json"),
                os.path.join(d, "draft_meta_info.json"),
            ) if os.path.isfile(f)]
        )
        out.append((name, d, mt, nv))
    except Exception as e:
        if errors is not None:
            errors.append((name, d, f"{type(e).__name__}: {str(e)[:120]}"))


def scan_drafts_with_status(roots):
    """Return (readable_drafts, unreadable_items). Used to distinguish wrong path vs unsupported encryption."""
    readable = []
    errors = []
    seen_real = set()
    use_roots = roots if roots is not None else _default_draft_roots()
    for root in use_roots:
        if not root:
            continue
        root = os.path.abspath(os.path.expanduser(root))
        if os.path.isfile(root):
            if _is_direct_timeline_mirror(root):
                d = os.path.dirname(root)
                if os.path.realpath(d) not in seen_real:
                    _append_draft(readable, seen_real, d, errors)
            continue
        if not os.path.isdir(root):
            continue
        if find_content_file(root):
            if os.path.realpath(root) not in seen_real:
                _append_draft(readable, seen_real, root, errors)
            continue
        try:
            names = sorted(os.listdir(root))
        except Exception:
            continue
        for name in names:
            if name.startswith(".") or name in ("Timelines", "drafts_meta", "subdraft", "Resources", ".recycle_bin"):
                continue
            d = os.path.join(root, name)
            if not os.path.isdir(d):
                continue
            if find_content_file(d) and os.path.realpath(d) not in seen_real:
                _append_draft(readable, seen_real, d, errors)
    readable.sort(key=lambda x: x[2], reverse=True)
    return readable, errors


def _all_candidate_roots_for_picker(extra_roots=None):
    """Used by menu to explain which folders were searched and to resolve user-dropped paths."""
    base = _platform_draft_roots()
    saved = _load_user_config().get("jianying_draft_roots", [])
    meta = _roots_from_root_meta(base)
    return saved, base, meta, (extra_roots or [])


def get_main_timeline_id(draft_dir):
    """Return main_timeline_id from Timelines/project.json (or drafts_meta/project.json) if present, else None."""
    for rel in (os.path.join("Timelines", "project.json"), os.path.join("drafts_meta", "project.json")):
        p = os.path.join(draft_dir, rel)
        if os.path.isfile(p):
            try:
                with open(p, "r", encoding="utf-8") as f:
                    data = json.load(f)
                mid = data.get("main_timeline_id")
                if isinstance(mid, str) and mid.strip():
                    return mid.strip()
            except Exception:
                pass
    return None


def _timeline_dir_for_id(draft_dir, tid):
    """Locate the Timelines/<sub> directory whose timeline id == tid."""
    for base_name in ("Timelines", "drafts_meta"):
        base = os.path.join(draft_dir, base_name)
        if not os.path.isdir(base):
            continue
        direct = os.path.join(base, tid)
        if os.path.isdir(direct):
            return direct
        try:
            subs = os.listdir(base)
        except Exception:
            continue
        for s in subs:
            sp = os.path.join(base, s)
            if not os.path.isdir(sp):
                continue
            for fn in CONTENT_FILENAMES:
                fp = os.path.join(sp, fn)
                if os.path.isfile(fp):
                    try:
                        doc = C.load_json(fp)
                        if doc.get("id") == tid:
                            return sp
                    except Exception:
                        pass
    return None


def _file_matches_timeline(path, expected_id):
    """True if `path` belongs to timeline `expected_id` (by id field, or filename stem)."""
    if not os.path.isfile(path):
        return False
    # template.tmp is a temp file, often stale/empty; skip if not matching
    try:
        doc = C.load_json(path)
        fid = doc.get("id")
        if fid:
            return fid == expected_id
        return False
    except Exception:
        # If encrypted with unknown scheme, never blindly overwrite it — leave untouched.
        return False


def resolve_draft_context(draft_dir):
    """Given a draft folder (or a Timelines/<uuid> subfolder), return (project_root_dir, content_path, label).

    project_root_dir is where .gyro_backup lives and against which relative backup paths are computed.
    label is human-friendly ("草稿名" or "草稿名 / 时间线名").
    """
    draft_dir = os.path.abspath(draft_dir)
    parent_dir = os.path.dirname(draft_dir)
    if os.path.basename(parent_dir) in ("Timelines", "drafts_meta"):
        project_root = os.path.dirname(parent_dir)
        tid = os.path.basename(draft_dir)
        tl_name = None
        pj = os.path.join(parent_dir, "project.json")
        if os.path.isfile(pj):
            try:
                pdata = json.load(open(pj, "r", encoding="utf-8"))
                for t in pdata.get("timelines", []):
                    if t.get("id") == tid:
                        tl_name = t.get("name")
                        break
            except Exception:
                pass
        base_label = os.path.basename(project_root.rstrip("/\\"))
        label = f"{base_label} / {tl_name}" if tl_name else f"{base_label} / {tid}"
        content_path = find_content_file(draft_dir)
        return project_root, content_path, label
    return draft_dir, find_content_file(draft_dir), os.path.basename(draft_dir.rstrip("/\\"))


def collect_timeline_mirror_files(project_root, content_path, doc):
    """Collect ONLY mirror files belonging to THIS timeline (never overwrite sibling timelines).

    project_root: top-level draft folder (where draft_content.json lives for the main timeline).
    Returns a list of file paths to keep in sync with `doc`.
    """
    tid = doc.get("id")
    main_tid = get_main_timeline_id(project_root)
    targets = []

    def _add_if_matches(p):
        if not os.path.isfile(p):
            return
        if os.path.abspath(p) == os.path.abspath(content_path):
            if p not in targets:
                targets.append(p)
            return
        if _file_matches_timeline(p, tid):
            if p not in targets:
                targets.append(p)

    # 1. Root-level files mirror main_timeline_id. Only sync them if this IS the main timeline.
    if main_tid is None or tid == main_tid:
        for fn in MIRROR_NAMES:
            _add_if_matches(os.path.join(project_root, fn))

    # 2. The matching Timelines/<sub>/ directory for this timeline id (never touch other timeline ids).
    sub_dir = _timeline_dir_for_id(project_root, tid)
    if sub_dir is None and os.path.basename(os.path.dirname(content_path)) in ("Timelines", "drafts_meta"):
        sub_dir = os.path.dirname(content_path)
    if sub_dir:
        for fn in MIRROR_NAMES:
            _add_if_matches(os.path.join(sub_dir, fn))

    # 3. Ensure content_path itself is present
    if content_path not in targets:
        targets.insert(0, content_path)
    return targets


def _build_search_roots(extra_roots=None):
    """Single source of truth for root ordering so --list and --index N always agree."""
    extra = [os.path.abspath(os.path.expanduser(x)) for x in (extra_roots or []) if x]
    return _default_draft_roots(extra=extra)


def pick_draft(spec, roots=None, index=None, extra_roots=None):
    search_roots = list(roots) if roots is not None else _build_search_roots(extra_roots)
    if index is not None:
        ds = discover_drafts(search_roots)
        if index < 1 or index > min(len(ds), 30):
            raise IndexError(T(f"草稿序号 {index} 超出范围（当前列表共 {min(len(ds), 30)} 条）", f"Draft index {index} out of range (showing {min(len(ds), 30)} drafts)"))
        _, d, _, _ = ds[index - 1]
        return d, os.path.basename(d.rstrip(os.sep))
    if spec:
        p = os.path.abspath(os.path.expanduser(spec.strip().strip('"').strip("'")))
        if os.path.isfile(p) and os.path.basename(p) in MIRROR_NAMES:
            return os.path.dirname(p), os.path.basename(os.path.dirname(p))
        if os.path.isdir(p) and find_content_file(p):
            # Exact draft folder (or a specific Timelines/<uuid> folder) passed directly.
            return p, os.path.basename(p.rstrip("/\\"))
        if os.path.isdir(p):
            # User passed a parent folder that contains multiple drafts: pick most recently edited inside it
            # only after registering that folder so subsequent runs auto-discover it.
            sub_ds = discover_drafts([p])
            if sub_ds:
                save_user_draft_roots([p])
                all_ds = discover_drafts([p] + search_roots)
                return all_ds[0][1], all_ds[0][0]
        hits = [x for x in discover_drafts(search_roots) if spec.lower() in x[0].lower()]
        if hits:
            return hits[0][1], hits[0][0]
        raise FileNotFoundError(T(
            f"找不到草稿：{spec}（该路径下未找到可读取的 draft_content.json / draft_info.json）",
            f"Draft not found: {spec} (no readable draft_content.json or draft_info.json in that folder)"))
    ds = discover_drafts(search_roots)
    if not ds:
        _, errs = scan_drafts_with_status(search_roots)
        if errs:
            raise FileNotFoundError(T(
                f"找到了 {len(errs)} 个草稿文件夹，但全部无法离线解密（例如：{errs[0][0]}，{errs[0][1]}）。当前剪映版本的草稿加密格式可能尚未支持，草稿未被改动。",
                f"Found {len(errs)} draft folder(s) but none could be decrypted (e.g. {errs[0][0]} at {errs[0][1]}). This Jianying version's encryption may not be supported yet. Draft was NOT modified."))
        raise FileNotFoundError(T(
            "没找到剪映草稿（自动查找了默认目录、剪映索引和外置盘常见目录）。请在菜单里把草稿文件夹拖进来，或在剪映设置里查看草稿保存位置。",
            "No Jianying drafts found (searched default folders, Jianying's index, and external drives). Use the menu to drag your draft folder in, or check Jianying Settings for its draft location."))
    return ds[0][1], ds[0][0]


def find_backup_timestamps(backup_dir):
    """Return sorted (desc) timestamps that have draft_content backups."""
    stamps = set()
    for p in glob.glob(os.path.join(backup_dir, "draft_content.json.*.enc.bak")):
        base = os.path.basename(p)
        ts = base[len("draft_content.json."):-len(".enc.bak")]
        if re_full_ts(ts):
            stamps.add(ts)
    for p in glob.glob(os.path.join(backup_dir, "manifest_*.json")):
        ts = os.path.basename(p)[len("manifest_"):-len(".json")]
        if re_full_ts(ts):
            stamps.add(ts)
    return sorted(stamps, reverse=True)


def re_full_ts(ts):
    if len(ts) != 15 or ts[8] != "_":
        return False
    return (ts[:8] + ts[9:]).isdigit()


def restore_draft(backup_dir, project_root, ts):
    """Restore all mirror files from one backup batch. Returns (written_paths, missing_targets)."""
    manifest_path = os.path.join(backup_dir, f"manifest_{ts}.json")
    entries = []
    if os.path.isfile(manifest_path):
        with open(manifest_path, "r", encoding="utf-8") as mf:
            data = json.load(mf)
        for item in data.get("files", []):
            entries.append((item["backup"], item["target"]))
    else:
        # Fallback for backups created before manifest files existed: match known mirror locations
        rels = list(MIRROR_NAMES)
        for base_name in ("Timelines", "drafts_meta"):
            for tp in glob.glob(os.path.join(project_root, base_name, "*")):
                if not os.path.isdir(tp):
                    continue
                sub = os.path.relpath(tp, project_root).replace(os.sep, "/")
                for fn in MIRROR_NAMES:
                    rels.append(f"{sub}/{fn}")
        for target_rel in rels:
            key = target_rel.replace("/", "_").replace("\\", "_")
            bak_name = f"{key}.{ts}.bak"
            if os.path.isfile(os.path.join(backup_dir, bak_name)):
                entries.append((bak_name, target_rel))
        # Also support legacy .enc.bak naming
        legacy = f"draft_content.json.{ts}.enc.bak"
        if not entries and os.path.isfile(os.path.join(backup_dir, legacy)):
            entries.append((legacy, "draft_content.json"))

    restored, missing = [], []
    safety_ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    safety_dir = os.path.join(backup_dir, f"before_restore_{safety_ts}")
    for bak_name, target_rel in entries:
        src = os.path.join(backup_dir, bak_name)
        dst = os.path.normpath(os.path.join(project_root, target_rel))
        # Ensure target stays inside project_root (guard against malicious manifest paths)
        if os.path.commonpath([os.path.abspath(dst), os.path.abspath(project_root)]) != os.path.abspath(project_root):
            continue
        if not os.path.isfile(src):
            missing.append(bak_name)
            continue
        # Safety copy of current file before overwriting
        if os.path.isfile(dst):
            os.makedirs(safety_dir, exist_ok=True)
            safe_rel = target_rel.replace("/", "_").replace("\\", "_")
            shutil.copy2(dst, os.path.join(safety_dir, safe_rel))
            tmp_out = dst + ".gyro_restore_tmp"
            shutil.copy2(src, tmp_out)
            os.replace(tmp_out, dst)
        else:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
        restored.append(target_rel)
    return restored, missing


def jianying_main_running():
    """检测剪映主进程是否在运行（排除后台托盘助手 TrayHelper 等）。"""
    try:
        if sys.platform == "win32":
            r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq JianyingPro.exe"],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=5)
            return "JianyingPro.exe" in r.stdout
        r = subprocess.run(["pgrep", "-fl", "VideoFusion-macOS.app/Contents/MacOS/VideoFusion-macOS"],
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=5)
        return any("Helper" not in line and "Tray" not in line and "crash" not in line.lower()
                   for line in r.stdout.splitlines())
    except Exception:
        return False


def main():
    set_lang(detect_lang(sys.argv))
    ap = argparse.ArgumentParser(description=T("按剪映时间线绑定素材的陀螺仪做出入点粗剪（不增稳）",
                                               "Rough-cut a Jianying Pro timeline using gyro metadata of timeline-bound clips (no stabilization, zero rendering)"))
    ap.add_argument("draft", nargs="?", default=None, help=T("草稿名或草稿目录（默认最近修改的草稿）", "Draft name or draft folder path (defaults to most recently modified draft)"))
    ap.add_argument("--index", type=int, default=None, help=T("按 --list 显示的序号选择草稿（从 1 开始，优先于名称匹配）", "Select draft by index from --list (1-based, takes priority over name matching)"))
    ap.add_argument("--lang", choices=["zh", "en"], default=None, help=T("输出语言：zh=中文，en=英文", "Output language: zh=Chinese, en=English"))
    ap.add_argument("--restore", nargs="?", const="latest", default=None,
                    help=T("从备份还原草稿（不带值=最近一次备份；或指定时间戳如 20261228_093000）",
                           "Restore draft from backup (no value = latest backup, or a timestamp like 20261228_093000)"))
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

    roots = _build_search_roots(args.draft_root)
    if args.list:
        ds, errs = scan_drafts_with_status(roots)
        print(T(f"找到 {len(ds)} 个可读取草稿：", f"Found {len(ds)} readable drafts:"))
        for i, (name, d, mt, nv) in enumerate(ds[:30], 1):
            ts = datetime.datetime.fromtimestamp(mt).strftime("%Y-%m-%d %H:%M")
            lbl = T("视频段", "video clips")
            print(f"  {i:2d}. {name:24s}  {ts}  {lbl}={nv:4d}  {d}")
        if errs and any("pycryptodome" in str(e[2]).lower() for e in errs):
            print(T("\n[缺少运行组件] 已找到草稿文件，但当前 Python 缺少 pycryptodome，暂时无法读取草稿内容。",
                    "\n[Missing package] Draft files were found, but pycryptodome is not installed for this Python."))
            print(T("请运行：python3 -m pip install --user pycryptodome   （Windows 用：python -m pip install pycryptodome）",
                    "Run: python3 -m pip install --user pycryptodome   (Windows: python -m pip install pycryptodome)"))
        elif errs:
            print(T(f"\n另外找到 {len(errs)} 个草稿文件夹但无法离线解密（不列入上方可选序号）：",
                    f"\nAlso found {len(errs)} draft folder(s) that cannot be decrypted offline (not selectable above):"))
            for name, d, err in errs[:8]:
                print(f"  - {name}: {err}")
                print(f"    {d}")
        print(T("提示：可用 --index 序号 选择上面任意草稿；若列表里没有你的草稿，可把草稿文件夹路径直接作为第一个参数传入，或用 --draft-root 指定总目录。",
                "Tip: pass --index N to pick one above. If yours is missing, pass its folder path directly or use --draft-root to point to its parent folder."))
        if not ds:
            print(T("\n已搜索以下位置（均未发现可解密的草稿）：", "\nSearched the following locations (no decryptable drafts found):"))
            for r in roots:
                print("  -", r)
            print(T("提示：若草稿在自定义位置/移动硬盘，可把草稿总文件夹路径作为参数传入，例如 --draft-root \"D:\\草稿\"。",
                    "Tip: if your drafts live in a custom location/drive, pass --draft-root \"/path/to/drafts\"."))
        return 0

    draft_dir, _ = pick_draft(args.draft, roots, index=args.index)
    project_root, content_path, draft_name = resolve_draft_context(draft_dir)

    if args.restore is not None:
        # Backup location: prefer the project_root .gyro_backup; fallback to draft_dir/.gyro_backup if different
        candidates_b = [os.path.join(project_root, ".gyro_backup")]
        if os.path.realpath(project_root) != os.path.realpath(draft_dir):
            candidates_b.append(os.path.join(draft_dir, ".gyro_backup"))
        backup_dir = args.backup or next((b for b in candidates_b if find_backup_timestamps(b)), candidates_b[0])
        stamps = find_backup_timestamps(backup_dir)
        if not stamps:
            raise FileNotFoundError(T(f"草稿「{draft_name}」下没有找到备份（{backup_dir}）",
                                      f"No backups found for draft '{draft_name}' in {backup_dir}"))
        ts_use = stamps[0] if args.restore == "latest" else args.restore
        if ts_use not in stamps:
            raise FileNotFoundError(T(
                f"找不到时间戳 {ts_use} 的备份。可用备份时间：{', '.join(stamps)}",
                f"Backup timestamp {ts_use} not found. Available: {', '.join(stamps)}"))
        print(T(f"准备从备份还原草稿「{draft_name}」  备份时间：{ts_use}（{stamps.index(ts_use)+1}/{len(stamps)} 个可用备份）",
                f"Restoring draft '{draft_name}' from backup timestamp {ts_use} ({stamps.index(ts_use)+1} of {len(stamps)} backups)"))
        if not args.apply:
            print(T("当前为只读预览（未改动文件）。确认后加 --apply 执行还原（或加 --apply 一起使用）。",
                    "Read-only preview (nothing changed). Add --apply to perform the restore."))
            mpath = os.path.join(backup_dir, f"manifest_{ts_use}.json")
            if os.path.isfile(mpath):
                data = json.load(open(mpath, encoding="utf-8"))
                for it in data.get("files", []):
                    print("  -", it["target"])
            else:
                print(T(f"  备份目录：{backup_dir}", f"  Backup dir: {backup_dir}"))
            return 0
        if jianying_main_running() and not args.allow_running:
            print(T("[中止] 剪映正在运行，还原会被其内存状态覆盖。请先完全退出剪映再运行。",
                    "[Aborted] Jianying Pro is running and would overwrite the restored draft. Please quit Jianying Pro completely first."))
            return 4
        restored, missing = restore_draft(backup_dir, project_root, ts_use)
        print(T(f"已成功还原 {len(restored)} 个草稿文件：{', '.join(restored)}",
                f"Successfully restored {len(restored)} draft files: {', '.join(restored)}"))
        if missing:
            print(T(f"注意：有 {len(missing)} 个备份文件缺失未还原：{', '.join(missing)}",
                    f"Warning: {len(missing)} backup files were missing: {', '.join(missing)}"))
        print(T("还原前的当前版本已另存于 .gyro_backup/before_restore_* 文件夹，可放心打开剪映检查。",
                "The pre-restore state was also saved under .gyro_backup/before_restore_*. You can now open Jianying Pro to check."))
        return 0

    if not content_path or not os.path.isfile(content_path):
        print(T(f"[错误] 在 {draft_dir} 下未找到 draft_content.json 或 draft_info.json",
                f"[Error] Neither draft_content.json nor draft_info.json found in {draft_dir}"))
        return 1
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
    import gyro_roughcut as G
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

    backup_dir = args.backup or os.path.join(project_root, ".gyro_backup")
    os.makedirs(backup_dir, exist_ok=True)
    bak_enc = os.path.join(backup_dir, f"{os.path.basename(content_path)}.{ts}.enc.bak")
    bak_plain = os.path.join(backup_dir, f"{os.path.splitext(os.path.basename(content_path))[0]}.{ts}.plain.json")
    shutil.copy2(content_path, bak_enc)
    with open(bak_plain, "w", encoding="utf-8") as f:
        f.write(C.decrypt_text(open(content_path, encoding="utf-8").read()))
    # Only sync mirror files belonging to THIS timeline (never overwrite sibling timelines).
    mirrors = collect_timeline_mirror_files(project_root, content_path, doc)
    written = []
    manifest_files = []
    for m in mirrors:
        if os.path.isfile(m):
            rel_fs = os.path.relpath(m, project_root)
            # Backup using clean relative-path filename so manifest restore works for any folder depth
            bak_name = rel_fs.replace("/", "_").replace("\\", "_") + f".{ts}.bak"
            shutil.copy2(m, os.path.join(backup_dir, bak_name))
            # Preserve whether original mirror was plaintext or encrypted
            was_enc = C.is_encrypted(m)
            C.save_json_atomic(m, doc, encrypted=was_enc)
            written.append(rel_fs)
            manifest_files.append({"backup": bak_name, "target": rel_fs})
    manifest_path = os.path.join(backup_dir, f"manifest_{ts}.json")
    with open(manifest_path, "w", encoding="utf-8") as mf:
        json.dump({"ts": ts, "files": manifest_files}, mf, ensure_ascii=False, indent=2)
    print(T(f"已写回草稿「{draft_name}」（同步 {len(written)} 个本时间线镜像文件，其他时间线未触碰）：{', '.join(written)}",
            f"Draft '{draft_name}' written ({len(written)} mirrors of THIS timeline synced; other timelines untouched): {', '.join(written)}"))
    print(T(f"原文件备份：{bak_enc}", f"Encrypted backup: {bak_enc}"))
    print(T(f"明文备份  ：{bak_plain}", f"Plaintext backup: {bak_plain}"))
    print(T("打开剪映即可看到按陀螺仪裁好的粗剪时间线（零渲染，原素材只读）。",
            "Open Jianying Pro to review your rough-cut timeline (zero rendering, source files read-only)."))
    return 0


def _run():
    try:
        return main()
    except KeyboardInterrupt:
        print(T("\n已取消，草稿未改动。", "\nCancelled. Draft unchanged."))
        return 130
    except FileNotFoundError as e:
        print("\n" + "!" * 60)
        print(T("[未找到草稿] ", "[Draft not found] ") + str(e))
        print(T("如果你确认草稿存在，请把草稿文件夹（或存放草稿的总文件夹）路径作为参数传入，或在菜单中拖入路径。",
                "If you know your drafts exist, pass the draft folder (or parent folder of drafts) as an argument, or drag it into the menu prompt."))
        print("!" * 60)
        return 1
    except Exception as e:
        print("\n" + "!" * 60)
        print(T("[出错，未修改草稿] ", "[Error - draft was NOT modified] ") + f"{type(e).__name__}: {e}")
        print(T("提示：剪映草稿加密格式目前仅在 macOS 剪映专业版 12.1.0 实测通过；其他版本/Windows 可能无法离线解密，可先试 --dry-run 验证。",
                "Note: draft decryption is only verified on Jianying Pro 12.1.0 (macOS). Other versions / Windows drafts may not be decryptable. Please verify with --dry-run first."))
        print("!" * 60)
        return 1


if __name__ == "__main__":
    sys.exit(_run())

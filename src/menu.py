#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Unified interactive menu for GyroRoughCut (launched by Start/Mac.command or Start/Windows.bat)."""
import os
import platform
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from gyro_i18n import T, set_lang, detect_lang, get_lang  # noqa: E402


def clean_path(s):
    s = (s or "").strip()
    if len(s) >= 2 and s.startswith('"') and s.endswith('"'):
        s = s[1:-1]
    elif len(s) >= 2 and s.startswith("'") and s.endswith("'"):
        s = s[1:-1]
    # macOS Terminal drag-and-drop escapes spaces/parens with backslashes
    if "\\ " in s or "\\(" in s or "\\)" in s or "\\'" in s:
        out, i = [], 0
        while i < len(s):
            if s[i] == "\\" and i + 1 < len(s) and not (platform.system() == "Windows"):
                out.append(s[i + 1])
                i += 2
            else:
                out.append(s[i])
                i += 1
        s = "".join(out)
    if len(s) > 3 and s.endswith(("\\", "/")) and not s.endswith(":\\"):
        s = s.rstrip("/\\")
    return s.strip()


class _ExitMenu(Exception):
    pass


def ask(prompt, default=""):
    try:
        raw = input(prompt).strip()
    except EOFError:
        # Input stream closed (pipe ended / terminal closed): exit cleanly, NEVER loop on default!
        print("\n" + T("输入已关闭，程序安全退出。", "Input stream closed. Exiting safely."))
        raise _ExitMenu()
    except KeyboardInterrupt:
        print("\n" + T("已按 Ctrl+C 退出。", "Interrupted by Ctrl+C. Exiting."))
        raise _ExitMenu()
    return raw if raw != "" else default


def confirm(prompt):
    # Never treat EOF or default as confirmation — ask directly with empty default
    try:
        raw = input(T(prompt + "（输入 y 确认，其他取消）：", prompt + " (type y to confirm, anything else to cancel): ")).strip()
    except (EOFError, KeyboardInterrupt):
        print("\n" + T("未确认，已取消。", "Not confirmed. Cancelled."))
        return False
    return raw.lower() == "y"


def ensure_numpy():
    try:
        import numpy  # noqa: F401
        return True
    except ImportError:
        pass
    print(T("运行计算需要安装小组件 numpy（只需安装这一次，以后直接用）。",
            "This tool needs the Python package numpy (one-time setup)."))
    if not confirm(T("现在自动联网安装？", "Install it automatically online now?")):
        print(T("已取消。你可以手动运行：python -m pip install -r requirements.txt",
                "Cancelled. Manual command: python -m pip install -r requirements.txt"))
        return False
    req = os.path.join(ROOT, "requirements.txt")
    for cmd in (
        [sys.executable, "-m", "pip", "install", "--user", "-r", req],
        [sys.executable, "-m", "pip", "install", "--break-system-packages", "-r", req],
        [sys.executable, "-m", "pip", "install", "-r", req],
    ):
        try:
            if subprocess.run(cmd).returncode == 0:
                import importlib
                importlib.invalidate_caches()
                import numpy  # noqa: F401
                print(T("小组件已装好！", "Packages installed!"))
                return True
        except Exception:
            continue
    print(T("[安装失败] 请把上面的报错截图反馈给作者。", "[Install failed] Please send a screenshot of the error to the author."))
    return False


def run_py(script, args):
    cmd = [sys.executable, os.path.join(HERE, script)] + args
    print("\n" + "-" * 60, flush=True)
    try:
        p = subprocess.run(cmd)
        rc = p.returncode
    except KeyboardInterrupt:
        print(T("\n已中断。", "\nInterrupted."))
        return 130
    print("-" * 60, flush=True)
    return rc


def ensure_jy_packages():
    try:
        from Crypto.Cipher import AES  # noqa: F401
        import numpy  # noqa: F401
        return True
    except ImportError:
        pass
    print(T("剪映模式需要安装小组件 pycryptodome（只需安装这一次）。",
            "Jianying mode needs the package pycryptodome (one-time setup)."))
    if not confirm(T("现在自动联网安装？", "Install it automatically online now?")):
        return False
    for cmd in (
        [sys.executable, "-m", "pip", "install", "--user", "pycryptodome"],
        [sys.executable, "-m", "pip", "install", "--break-system-packages", "pycryptodome"],
        [sys.executable, "-m", "pip", "install", "pycryptodome"],
    ):
        try:
            if subprocess.run(cmd).returncode == 0:
                import importlib
                importlib.invalidate_caches()
                from Crypto.Cipher import AES  # noqa: F401
                return True
        except Exception:
            continue
    print(T("[安装失败] 请手动运行：python -m pip install pycryptodome 后重试。",
            "[Install failed] Please run manually: python -m pip install pycryptodome"))
    return False


def run_resolve_precheck():
    """Return True if Resolve is reachable, otherwise print friendly guidance."""
    code = (
        "import sys; sys.path.insert(0, r'%s'); "
        "import gyro_roughcut as G; G.connect_resolve()"
    ) % HERE.replace("\\", "\\\\")
    r = subprocess.run([sys.executable, "-c", code], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if r.returncode == 0:
        return True
    err = (r.stderr or b"").decode("utf-8", errors="replace").strip().splitlines()
    detail = err[-1] if err else ""
    print("")
    print(T("暂时连不上达芬奇，请检查以下 3 点：", "Cannot connect to DaVinci Resolve yet. Please check these 3 points:"))
    print(T("  1. 达芬奇正在运行，并且已经打开了一条时间线（不要停在项目管理器页面）。",
            "  1. Resolve is running and a timeline is open (not just the Project Manager page)."))
    print(T("  2. 菜单 DaVinci Resolve → 偏好设置（Preferences）→ 系统 / 常规（System / General）→ "
            "「外部脚本使用」（External scripting using）选为「本地」（Local）。",
            "  2. Menu: DaVinci Resolve -> Preferences -> System / General -> 'External scripting using' -> set to 'Local'."))
    print(T("  3. 第一次改完这个设置后，完全退出（Cmd+Q / 右上角叉）并重启达芬奇。",
            "  3. If you just changed this setting, quit Resolve completely and reopen it."))
    if detail:
        print(T("  详细原因：", "  Details: ") + detail[:200])
    return False


def jianying_running():
    try:
        if sys.platform == "win32":
            r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq JianyingPro.exe"],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=8)
            return "JianyingPro.exe" in (r.stdout or "")
        r = subprocess.run(["pgrep", "-fl", "VideoFusion-macOS.app/Contents/MacOS/VideoFusion-macOS"],
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=8)
        return any("Helper" not in line and "crash" not in line.lower() for line in (r.stdout or "").splitlines())
    except Exception:
        return False


def quit_jianying():
    print(T("正在请求剪映退出…", "Asking Jianying Pro to quit..."))
    try:
        if sys.platform == "win32":
            subprocess.run(["taskkill", "/IM", "JianyingPro.exe"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(3)
        else:
            subprocess.run(["osascript", "-e", 'tell application "VideoFusion-macOS" to quit'],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass
    for _ in range(15):
        if not jianying_running():
            return True
        time.sleep(1)
    return not jianying_running()


def open_jianying():
    try:
        if sys.platform == "win32":
            # Best-effort launch via common executable name / Start Menu; user can also open manually.
            pass
        else:
            for target in ("VideoFusion-macOS", "/Applications/VideoFusion-macOS.app"):
                r = subprocess.run(["open", "-a", target], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                if r.returncode == 0:
                    return True
    except Exception:
        pass
    return False


def pick_jy_draft_args(lang):
    print(T("\n正在查找电脑上的剪映草稿（按最近修改排序，最多显示 30 个）…",
            "\nSearching for Jianying drafts (most recent first, up to 30 shown)..."))
    run_py("jianying_gyro_roughcut.py", ["--lang", lang, "--list"])
    print(T("（若上方列表为 0 条：可能草稿在自定义位置，或当前剪映版本加密格式不支持离线解密。）",
            "(If the list above is 0: drafts may be in a custom location, or your Jianying version's encryption isn't supported.)"))
    print(T("\n选择要剪的草稿：", "\nChoose the draft to rough cut:"))
    print(T("  - 直接按回车：使用最近修改的草稿", "  - Press Enter directly : most recently edited draft"))
    print(T("  - 输入上面序号（如 2）：选择对应草稿", "  - Type a number (e.g. 2) : pick from the list above"))
    print(T("  - 粘贴草稿文件夹路径（或把文件夹拖进来）：处理指定草稿",
            "  - Paste folder path (or drag a folder here): exact draft folder"))
    raw = clean_path(ask(T("你的选择：", "Your choice: ")))
    if not raw:
        return []
    if raw.isdigit():
        return ["--index", raw]
    return [raw]


def menu_resolve():
    print("\n【DaVinci Resolve】" if get_lang() == "zh" else "\n[DaVinci Resolve]")
    print(T("  1. 初剪当前时间线（自动备份原时间线，推荐；片段位置不变）",
            "  1. Trim current timeline (auto-backup first, recommended; positions preserved)"))
    print(T("  2. 新建一条紧凑初剪时间线（原时间线完全不动）",
            "  2. Create a new tightly-packed timeline (original timeline untouched)"))
    print(T("  3. 复制一条时间线在副本上裁短（保留 BGM 对齐与原间距）",
            "  3. Duplicate timeline and trim the copy (keeps BGM alignment & spacing)"))
    print(T("  4. 只出 CSV 报告，不改时间线（先试试效果）",
            "  4. CSV report only, no timeline changes (test run)"))
    print(T("  5. 导出 XML（不改达芬奇；可导入达芬奇 / Premiere / Final Cut）",
            "  5. Export FCP7 XML (no Resolve edits; importable into Resolve / Premiere / FCP)"))
    print(T("  0. 返回上一级", "  0. Back"))
    c = ask(T("请输入数字后按回车（直接回车 = 选 1 推荐项）：", "Number + Enter (Enter = 1 recommended): "), "1")
    mapping = {
        "1": ["--mode", "trim_backup"],
        "2": ["--mode", "new_compact"],
        "3": ["--mode", "inplace_copy"],
        "4": ["--dry-run"],
        "5": ["--xml-only"],
    }
    if c == "0":
        return
    if c not in mapping:
        print(T("输入无效，已取消本次操作。", "Invalid input. Nothing was run."))
        return
    lang = get_lang()
    if not ensure_numpy():
        return
    if not run_resolve_precheck():
        return
    print(T("已连上达芬奇，开始读取陀螺仪（115 条 4K 素材实测约 30–50 秒）…",
            "Connected. Reading gyroscope data (115 4K clips took ~30-50s in our test)..."))
    rc = run_py("gyro_roughcut.py", mapping[c] + ["--lang", lang])
    print("")
    if rc == 3:
        print(T("【已安全中止，未改动时间线】程序检测到当前时间线大部分片段已经剪过了。",
                "[Stopped safely - nothing changed] Most clips in this timeline already look trimmed."))
        print(T("为防止越剪越短，请在达芬奇左上角切回未剪的原始时间线（或备份时间线），再重新运行本程序。",
                "To avoid cutting clips shorter and shorter, switch back to an untrimmed original (or backup) timeline in Resolve, then run again."))
    elif rc == 0:
        print(T("处理完成！详细清单 CSV 已保存在桌面。", "Done! The detailed CSV report is saved on your Desktop."))
    else:
        print(T("未能完成写入（退出码 %s），原始素材文件不会被修改。" % rc,
                "Did not finish writing (exit code %s). Your source media files are never modified." % rc))


def menu_jianying_restore():
    """Interactive restore helper: list backups for chosen draft and restore selected one."""
    print("\n" + T("【剪映草稿还原】", "[Restore Jianying Draft]"))
    if not ensure_jy_packages():
        return
    # Let user pick draft the same way (reuses --list)
    draft_args = pick_jy_draft_args(get_lang())

    # Find draft dir & backups via Python directly for rich listing
    sys.path.insert(0, HERE)
    import jianying_gyro_roughcut as JY
    roots = JY._default_draft_roots()
    # include custom root env if set
    for r in [os.path.abspath(os.path.expanduser(x)) for x in (roots)]:
        if r not in roots:
            roots.append(r)
    try:
        # Reuse pick_draft with spec/index extracted from draft_args
        spec, index = None, None
        if draft_args[:1] == ["--index"]:
            index = int(draft_args[1])
        elif draft_args:
            spec = draft_args[0]
        draft_dir, draft_name = JY.pick_draft(spec, roots, index=index)
    except Exception as e:
        print(T(f"找不到草稿：{e}", f"Draft not found: {e}"))
        return

    backup_dir = os.path.join(draft_dir, ".gyro_backup")
    stamps = JY.find_backup_timestamps(backup_dir)
    if not stamps:
        print(T("这个草稿还没有自动备份文件（.gyro_backup 为空）。", "No backups found for this draft (.gyro_backup is empty or missing)."))
        return

    print(T(f"\n草稿：{draft_name}  可用备份（从新到旧）：", f"\nDraft: {draft_name}  Available backups (newest first):"))
    for i, ts in enumerate(stamps, 1):
        tag = T("  （最近一次）", "  (latest)") if i == 1 else ""
        label = f"{ts[:4]}-{ts[4:6]}-{ts[6:8]} {ts[9:11]}:{ts[11:13]}:{ts[13:15]}"
        print(f"  {i}. {label}{tag}")
    sel = ask(T("\n选要还原的备份序号（直接回车 = 1 最近那次）：", "\nBackup number to restore (Enter = 1 latest): "), "1")
    if not sel.isdigit() or not (1 <= int(sel) <= len(stamps)):
        print(T("序号无效，已取消，草稿未改动。", "Invalid number. Cancelled — draft unchanged."))
        return
    ts_use = stamps[int(sel) - 1]

    # Check Jianying running before confirming write
    print(T("\n还原会用备份覆盖当前草稿（覆盖前程序也会把当前状态另存一份到 .gyro_backup/before_restore_* 以防万一）。",
            "\nRestore will overwrite current draft files with the backup (the current state is also saved to .gyro_backup/before_restore_* first, just in case)."))
    if jianying_running():
        print(T("剪映正在运行。还原前必须完全退出剪映，否则还原会被剪映内存里的旧数据覆盖回去。",
                "Jianying is running and must quit before restoring, otherwise Jianying will overwrite the restore."))
        if not confirm(T("现在自动退出剪映？", "Quit Jianying automatically now?")):
            return
        if not quit_jianying():
            print(T("剪映仍在运行，请先手动退出剪映后再试。", "Jianying is still running. Please quit it manually first."))
            return
    if not confirm(T(f"确认把草稿还原到备份 {ts_use} 吗？", f"Restore draft to backup {ts_use} now?")):
        print(T("已取消，草稿未改动。", "Cancelled. Draft unchanged."))
        return

    rc = _run_restore_cli(draft_dir, ts_use)
    if rc == 0:
        if sys.platform == "darwin":
            open_jianying()
        print(T("\n还原完成！请打开剪映进入该草稿检查。",
                "\nRestore complete! Open Jianying Pro and check the draft."))
    else:
        print(T("\n还原未完成（原因见上方提示）。", "\nRestore did not complete (see messages above)."))


def _run_restore_cli(draft_dir, ts_use):
    cmd = [sys.executable, os.path.join(HERE, "jianying_gyro_roughcut.py"),
           draft_dir, "--restore", ts_use, "--apply", "--lang", get_lang()]
    print("\n" + "-" * 60, flush=True)
    rc = subprocess.run(cmd).returncode
    print("-" * 60, flush=True)
    return rc


def menu_jianying():
    print("\n[Jianying Pro]")
    if not ensure_jy_packages():
        return
    if sys.platform != "darwin":
        print(T("⚠️ 注意：剪映草稿直写目前仅在 macOS 剪映专业版 12.1.0 实测通过，Windows 及其他版本尚未验证。",
                "WARNING: Direct draft writing is only verified on macOS Jianying Pro 12.1.0. Windows and other versions are untested."))
    else:
        print(T("说明：草稿直写在 macOS 剪映专业版 12.1.0 实测通过；其他版本建议先选 1 试运行。",
                "Note: Verified on macOS Jianying Pro 12.1.0. On other versions, please run option 1 (dry run) first."))
    print(T("  1. 先试运行：只出 CSV 报告，不修改草稿（不用关闭剪映）",
            "  1. Dry run: CSV report only, draft untouched (no need to quit Jianying)"))
    print(T("  2. 正式粗剪：自动备份后写回草稿并紧凑排列（需先退出剪映）",
            "  2. Apply rough cut: auto-backup then write draft (quits Jianying first)"))
    print(T("  3. 还原草稿：从之前的自动备份恢复（万一剪坏了，一键撤回）",
            "  3. Restore from backup: revert draft to a previous backup (one-click undo)"))
    print(T("  0. 返回上一级", "  0. Back"))
    c = ask(T("请输入数字后按回车（直接回车 = 选 1 安全试运行）：", "Number + Enter (Enter = 1 safe dry run): "), "1")
    if c == "0":
        return
    if c == "3":
        menu_jianying_restore()
        return
    if c not in ("1", "2"):
        print(T("输入无效，已取消本次操作。", "Invalid input. Nothing was run."))
        return
    lang = get_lang()
    draft_args = pick_jy_draft_args(lang)

    if not ensure_numpy():
        return

    if c == "1":
        rc = run_py("jianying_gyro_roughcut.py", draft_args + ["--dry-run", "--lang", lang])
        print("")
        if rc == 0:
            print(T("试运行完成！草稿没有改动，CSV 报告已保存（路径见上方）。",
                    "Dry run complete! Your draft was NOT modified. CSV path is shown above."))
            print(T("如果「陀螺仪命中」数量符合预期，再次运行本程序选「2. 正式粗剪」即可写回剪映。",
                    "If gyro hit counts look right, run this tool again and choose option 2 to apply."))
        else:
            print(T("本次未能读取草稿（草稿未被改动）。最常见原因：剪映版本加密格式不同，或草稿不在默认目录。",
                    "Could not read this draft (draft was NOT changed). Common causes: unsupported Jianying version encryption, or custom draft location."))
        return

    # Apply
    print(T("\n【写回前确认】程序会先自动备份原草稿到草稿目录下的 .gyro_backup 文件夹，再写回。",
            "\n[Confirm before writing] Original files will be backed up into .gyro_backup inside the draft folder first."))
    if not confirm(T("确认开始正式写入？", "Start writing now?")):
        print(T("已取消，草稿未做任何改动。", "Cancelled. Draft unchanged."))
        return

    if jianying_running():
        print(T("检测到剪映正在运行。写回前必须完全退出剪映，否则剪映会用内存里的旧内容覆盖结果。",
                "Jianying is currently running. It must quit completely first, or it will overwrite our changes from memory."))
        if not confirm(T("现在自动帮你退出剪映？", "Quit Jianying automatically now?")):
            print(T("已取消。你也可以手动完全退出剪映后再运行本程序。", "Cancelled. Quit Jianying manually and run this again."))
            return
        if not quit_jianying():
            print(T("剪映仍未完全退出，请手动按 Cmd+Q（Windows 在任务栏右键退出）彻底关闭后再运行。",
                    "Jianying is still running. Please quit it completely manually, then run this again."))
            return
    elif sys.platform == "darwin":
        # Even if main process check missed it, pass nothing special; script itself guards running state.
        pass

    rc = run_py("jianying_gyro_roughcut.py", draft_args + ["--apply", "--lang", lang])
    print("")
    if rc == 0:
        if sys.platform == "darwin":
            open_jianying()
            print(T("写回完成！已为你重新打开剪映，请进入刚才的草稿查看粗剪结果。",
                    "Done! Jianying Pro has been reopened. Open the draft to review your rough cut."))
        else:
            print(T("写回命令已完成。请手动打开剪映，进入刚才的草稿查看效果。",
                    "Write command finished. Please open Jianying manually and review the draft."))
        print(T("原草稿已备份在该草稿目录的 .gyro_backup 文件夹中（还原方法见 USAGE 文档）。",
                "Original draft backups are inside .gyro_backup in that draft's folder (see USAGE for how to restore)."))
    else:
        print(T("草稿未写入（原因见上方提示），原草稿保持不变。",
                "Draft was NOT written (see reason above). Your original draft is unchanged."))


def menu_folder():
    print("\n" + (T("【素材文件夹扫描】不用打开剪辑软件，扫描一个素材文件夹，在桌面生成 CSV 初剪报告。",
                       "[Footage Folder Scan] Scan a folder of clips without opening an editor; writes a CSV report on your Desktop.")))
    print(T("把素材文件夹拖进窗口（或粘贴路径）后按回车：",
            "Drag your footage folder into this window (or paste its path), then press Enter:"))
    folder = clean_path(ask("> "))
    if not folder or not os.path.isdir(folder):
        print(T("路径无效（不是存在的文件夹），未做任何操作。", "Invalid folder path. Nothing was done."))
        return
    if not ensure_numpy():
        return
    rc = run_py("gyro_roughcut.py", ["--folder", folder, "--dry-run", "--lang", get_lang()])
    if rc == 0:
        print(T("\n扫描完成！CSV 报告已保存在桌面。", "\nScan complete! CSV report saved to your Desktop."))


def main():
    set_lang(detect_lang(sys.argv))
    while True:
        print("\n" + "=" * 60)
        print(T("  GyroRoughCut · 陀螺仪自动粗剪（索尼机内陀螺仪）",
                "  GyroRoughCut - Auto Rough Cut from Sony In-Body Gyroscope"))
        print(T("  零渲染 · 不用 AI · 纯本地运行 · 绝不修改原视频素材",
                "  Zero rendering · No AI · Offline local program · Original MP4s never modified"))
        print("=" * 60)
        print(T("适用机型：索尼带机内陀螺仪的相机（如 A7S III 等）直接可用；非索尼机型或转码丢失陀螺仪的文件会自动跳过保持原长。",
                "Camera support: Sony bodies with in-body gyro (e.g. A7S III) work out of the box. Non-Sony / stripped files are safely skipped."))
        print("")
        print(T("请选择你使用的软件：", "What are you using?"))
        print(T("  1. 达芬奇 DaVinci Resolve（先把素材拉进时间线）", "  1. DaVinci Resolve (put clips on a timeline first)"))
        print(T("  2. 剪映专业版 Jianying Pro（先在剪映里建好草稿）", "  2. Jianying Pro (create a draft in Jianying first)"))
        print(T("  3. 还没拉时间线：先扫一个素材文件夹出报告", "  3. No timeline yet: scan a footage folder for a CSV report"))
        lang_label = ("中文" if get_lang() == "zh" else "English")
        print(T(f"  L. 切换语言（当前：{lang_label}）",
                f"  L. Switch language (current: {lang_label})"))
        print(T("  Q. 退出程序", "  Q. Quit"))
        c = ask(T("\n输入选项后按回车（直接回车 = 选 1）：", "\nType option and press Enter (Enter = 1): "), "1")
        cl = c.lower()
        if cl == "1":
            menu_resolve()
        elif cl == "2":
            menu_jianying()
        elif cl == "3":
            menu_folder()
        elif cl == "l":
            set_lang("en" if get_lang() == "zh" else "zh")
            continue
        elif cl == "q":
            return 0
        else:
            print(T("请输入 1、2、3 或 Q。", "Please enter 1, 2, 3, or Q."))
            continue
        ask(T("\n按回车键返回主菜单（或输入 Q 退出）：", "\nPress Enter to return to main menu (or Q to quit): "), "")


if __name__ == "__main__":
    try:
        sys.exit(main())
    except _ExitMenu:
        sys.exit(0)
    except KeyboardInterrupt:
        print("\n" + T("已退出。", "Exited."))
        sys.exit(0)

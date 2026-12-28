#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Unified interactive menu for GyroRoughCut (launched by Start/Mac.command or Start/Windows.bat)."""
import glob
import json
import os
import platform
import shutil
import string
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
        # Exclude TrayHelper and other helper daemons — only the main editor process counts
        return any("Helper" not in line and "Tray" not in line and "crash" not in line.lower()
                   for line in (r.stdout or "").splitlines())
    except Exception:
        return False


def quit_jianying():
    print(T("正在请求剪映退出…", "Asking Jianying Pro to quit..."))
    try:
        if sys.platform == "win32":
            for img in ("JianyingPro.exe", "CapCut.exe"):
                subprocess.run(["taskkill", "/IM", img], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(2)
            if jianying_running():
                for img in ("JianyingPro.exe", "CapCut.exe"):
                    subprocess.run(["taskkill", "/F", "/IM", img], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            subprocess.run(["osascript", "-e", 'tell application id "com.lemon.lvpro" to quit'],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(1)
            if jianying_running():
                subprocess.run(["osascript", "-e", 'tell application "VideoFusion-macOS" to quit'],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass
    for _ in range(15):
        if not jianying_running():
            return True
        time.sleep(1)
    return not jianying_running()


def _find_jianying_exe_windows():
    """Locate JianyingPro.exe on Windows via registry uninstall keys, common install paths, and PATH."""
    candidates = []
    local = os.environ.get("LOCALAPPDATA", os.path.join(os.path.expanduser("~"), "AppData", "Local"))
    for sub in ("Apps\\JianyingPro.exe", "JianyingPro.exe"):
        candidates.append(os.path.join(local, "JianyingPro", sub))
    candidates += glob.glob(os.path.join(local, "JianyingPro", "Apps", "*", "JianyingPro.exe"))
    candidates.append(os.path.join(os.environ.get("PROGRAMFILES", r"C:\Program Files"), "JianyingPro", "JianyingPro.exe"))
    # Registry lookup
    try:
        import winreg  # noqa: F401
        for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
            for subkey in (
                r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall",
                r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall",
            ):
                try:
                    with winreg.OpenKey(hive, subkey) as k:
                        i = 0
                        while True:
                            try:
                                name = winreg.EnumKey(k, i)
                            except OSError:
                                break
                            i += 1
                            if "jianying" not in name.lower() and "剪映" not in name:
                                continue
                            try:
                                with winreg.OpenKey(k, name) as sk:
                                    val, _ = winreg.QueryValueEx(sk, "InstallLocation")
                                    if val:
                                        candidates.append(os.path.join(val, "JianyingPro.exe"))
                                        candidates.append(os.path.join(val, "Apps", "JianyingPro.exe"))
                            except Exception:
                                pass
                except Exception:
                    continue
    except Exception:
        pass
    which = shutil.which("JianyingPro.exe")
    if which:
        candidates.append(which)
    for c in candidates:
        if c and os.path.isfile(c):
            return c
    return None


def open_jianying():
    try:
        if sys.platform == "win32":
            exe = _find_jianying_exe_windows()
            if exe:
                subprocess.Popen([exe], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return True
            # Try shell app paths registration
            for cmd in (["cmd", "/c", "start", "", "JianyingPro.exe"],
                        ["powershell", "-NoProfile", "-Command", "Start-Process JianyingPro"]):
                try:
                    if subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=8).returncode == 0:
                        return True
                except Exception:
                    continue
            return False
        else:
            for args in (
                ["open", "-b", "com.lemon.lvpro"],
                ["open", "-a", "VideoFusion-macOS"],
                ["open", "/Applications/VideoFusion-macOS.app"],
            ):
                r = subprocess.run(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                if r.returncode == 0:
                    return True
            # Search installed .app bundles by bundle identifier
            for app in glob.glob("/Applications/*.app") + glob.glob(os.path.expanduser("~/Applications/*.app")):
                plist = os.path.join(app, "Contents", "Info.plist")
                if os.path.isfile(plist):
                    r = subprocess.run(["defaults", "read", plist[:-6], "CFBundleIdentifier"],
                                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
                    if (r.stdout or "").strip() == "com.lemon.lvpro":
                        if subprocess.run(["open", app], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
                            return True
    except Exception:
        pass
    return False


def print_jy_path_guide(lang):
    en = lang == "en"
    print("\n" + "=" * 60)
    print(T("【怎么找到你电脑上的剪映草稿文件夹？】", "[How to find your Jianying draft folder]"))
    if en:
        print("Method A — from inside Jianying Pro (works for ANY version / custom folder):")
        print("  1. Open Jianying Pro (剪映专业版). On the home screen click the gear icon")
        print("     (右上角齿轮「设置」) → Global Settings / Draft settings (全局设置).")
        print("  2. Look for \"Draft save location\" (草稿位置 / 草稿保存位置).")
        print("  3. Copy that path — or open that folder and DRAG it straight into this window.")
        print("Method B — open a draft in Finder (macOS):")
        print("  In Jianying's draft list right-click a draft → \"Open draft folder\" (打开草稿所在文件夹),")
        print("  or open Finder and search (Cmd+F) for:  draft_content.json")
        print("  (On newer versions the file may be named draft_info.json.)")
        print("Method C — custom location / external drive:")
        print("  Drag the parent folder that holds all your drafts (e.g. JianyingPro Drafts) into this")
        print("  window. The program lists every draft inside it and remembers that folder for next time.")
    else:
        print("方法一【最推荐，任何版本都通用】从剪映设置里看草稿位置：")
        print("  1. 打开剪映专业版，在草稿首页右上角点齿轮图标「设置」→「全局设置」。")
        print("  2. 找到「草稿位置」（或「草稿保存位置」），那里显示的就是你所有草稿的总文件夹。")
        print("  3. 把那个总文件夹复制路径，或者直接把这个文件夹拖进本窗口按回车即可。")
        print("方法二【从访达 / 资源管理器找】：")
        print("  - Mac：在剪映草稿首页右键某个草稿 →「在访达中显示 / 打开草稿所在文件夹」；")
        print("    或打开访达按 Cmd+F 搜索文件名：draft_content.json（部分新版叫 draft_info.json）。")
        print("  - Windows：打开资源管理器「此电脑」，在右上角搜索框输入：draft_content.json")
        print("方法三【草稿在外置硬盘 / 移动硬盘】：")
        print("  直接把外置盘里放草稿的那个总文件夹（例如「JianyingPro Drafts」文件夹）拖进本窗口，")
        print("  程序会自动列出里面所有草稿供你选，并且记住这个位置，下次不用重复拖。")
    print("=" * 60)


def _open_path_in_file_manager(path):
    try:
        if sys.platform == "win32":
            os.startfile(path)  # noqa: F821
            return True
        subprocess.run(["open", path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except Exception:
        return False


def _default_jy_draft_dir():
    home = os.path.expanduser("~")
    if sys.platform == "win32":
        return os.path.join(os.environ.get("LOCALAPPDATA", os.path.join(home, "AppData", "Local")),
                            "JianyingPro", "User Data", "Projects", "com.lveditor.draft")
    return os.path.join(home, "Movies", "JianyingPro", "User Data", "Projects", "com.lveditor.draft")


def _describe_drafts_in_folder(folder, lang):
    """Inspect a user-dropped folder. Returns (kind, message, drafts_list)."""
    import jianying_gyro_roughcut as JY
    en = lang == "en"
    folder = os.path.abspath(os.path.expanduser(folder))
    if not os.path.exists(folder):
        return "missing", T(f"这个路径不存在：{folder}\n请检查外置硬盘是否已插好、路径有没有多空格或打错字。",
                            f"This path does not exist: {folder}\nCheck the external drive is connected and the path is typed correctly."), []
    if os.path.isfile(folder):
        bn = os.path.basename(folder)
        if bn in JY.MIRROR_NAMES:
            return "draft", T("识别到草稿文件所在文件夹。", "Found the draft folder containing this file."), [(os.path.basename(os.path.dirname(folder)), os.path.dirname(folder), os.path.getmtime(folder), 0)]
        return "not_draft", T(f"你拖进来的是一个普通文件（{bn}），不是草稿文件夹。\n请拖「装着草稿的文件夹」，不要拖单个文件。",
                              f"You dropped a file ({bn}), not a draft folder.\nPlease drag the folder that holds your drafts, not a file."), []

    # Folder:
    if JY.find_content_file(folder):
        try:
            doc = JY.C.load_json(JY.find_content_file(folder))
            nv = sum(len(t.get("segments", [])) for t in doc.get("tracks", []) if t.get("type") == "video")
            return "draft", T(f"这是单个草稿文件夹，里面有 {nv} 段视频。", f"This is a single draft folder ({nv} video clips)."), [
                (os.path.basename(folder.rstrip("/\\")), folder, os.path.getmtime(folder), nv)
            ]
        except Exception as e:
            return "undecryptable", T(
                f"找到了草稿文件，但当前剪映版本的加密格式暂时解不开（{type(e).__name__}）。\n草稿未被改动。这是版本兼容问题，不是路径找错了。",
                f"Draft file found, but this Jianying version's encryption cannot be decrypted yet ({type(e).__name__}).\nDraft untouched. This is a version compatibility issue, not a wrong path."), []

    # Parent container folder?
    ds = JY.discover_drafts([folder])
    if ds:
        return "container", T(f"在这个总文件夹下找到了 {len(ds)} 个草稿！（已为你记住这个目录，下次自动搜索）",
                              f"Found {len(ds)} draft(s) inside this folder! (Saved this folder so it is auto-searched next time.)"), ds

    # Check common mistakes: user dragged Videos/Media folder, or root drive
    entries = []
    try:
        entries = [x for x in os.listdir(folder) if not x.startswith(".")][:15]
    except Exception:
        pass
    hint = T(f"这个文件夹里看到的内容有：{', '.join(entries) if entries else '（空文件夹）'}",
             f"Contents seen here: {', '.join(entries) if entries else '(empty folder)'}")
    return "not_draft", T(
        f"在这个文件夹里没找到剪映草稿（找不到 draft_content.json 或 draft_info.json）。\n{hint}\n注意：要拖「存草稿的文件夹」，不是拖你的视频素材文件夹！",
        f"No Jianying drafts found in this folder (no draft_content.json or draft_info.json).\n{hint}\nNote: drag the DRAFTS folder, not your raw video footage folder!"), []


def pick_jy_draft_args(lang):
    """Interactive draft picker with guided troubleshooting. Returns CLI args list, or None to cancel."""
    sys.path.insert(0, HERE)
    set_lang(lang)
    import jianying_gyro_roughcut as JY

    extra_roots = []
    first_pass = True
    while True:
        if first_pass:
            print(T("\n正在自动查找电脑上的剪映草稿（默认目录 + 剪映草稿索引 + 已挂载外置硬盘）…",
                    "\nAutomatically searching for Jianying drafts (default folders + Jianying index + external drives)..."))
        roots = JY._build_search_roots(extra_roots)
        ds, errs = JY.scan_drafts_with_status(roots)
        shown = ds[:30]

        if shown:
            print(T(f"\n找到 {len(ds)} 个可读取草稿（显示前 {len(shown)} 个，按最近修改排序）：",
                    f"\nFound {len(ds)} readable draft(s) (showing top {len(shown)}, most recent first):"))
            print("-" * 60)
            for i, (name, d, mt, nv) in enumerate(shown, 1):
                ts = time.strftime("%Y-%m-%d %H:%M", time.localtime(mt))
                print(f"  {i:2d}. {name}  [{ts}]  {T('视频段', 'clips')}={nv}  {d}")
            if errs:
                print(T(f"（另有 {len(errs)} 个草稿文件夹因加密版本不支持无法读取，未列出。）",
                        f"({len(errs)} other draft folder(s) skipped due to unsupported encryption.)"))
            print("-" * 60)
            print(T("\n请选择草稿：", "\nChoose a draft:"))
            print(T("  - 直接回车：使用最近修改的草稿", "  - Press Enter : most recently modified draft"))
            print(T("  - 输入序号（如 2）：选择上面列出的草稿", "  - Type a number (e.g. 2) : pick from the list above"))
            print(T("  - 列表里没有你要的草稿？直接把它的「草稿文件夹」或「装草稿的总文件夹」拖进本窗口回车",
                    "  - Not in the list? Drag its draft folder (or the parent folder of drafts) here and press Enter"))
            print(T("    （也可输入 D 打开默认草稿目录、V 打开外置硬盘目录、S 查看找路径步骤）",
                    "    (Or type D to open default draft folder, V for external drives, S for how-to-find guide)"))
        else:
            if errs and not extra_roots:
                # Draft files exist somewhere, but decryption failed — do NOT send user hunting wrong folders.
                print(T(f"\n找到了 {len(errs)} 个剪映草稿，但当前剪映版本的草稿加密格式暂时无法离线解密：",
                        f"\nFound {len(errs)} Jianying draft(s), but this Jianying version's encryption cannot be decrypted offline yet:"))
                for name, d, err in errs[:5]:
                    print(f"  - {name}  {d}")
                print(T("这不是路径找错了，而是剪映版本兼容性问题。你的草稿不会被修改。",
                        "This is a version compatibility issue, not a wrong path. Your drafts will not be modified."))
                print(T("你可以按 Q 返回上级菜单（或改用「3. 先扫一个素材文件夹出报告」功能，无需解密草稿也能出粗剪报告）。",
                        "Press Q to go back (or use menu option 3 'Scan a footage folder' which needs no draft decryption)."))
                print(T("输入其他任意字符回车可重试扫描；也可输入其他剪映草稿目录路径试一下。",
                        "Type anything else + Enter to retry scan, or type another Jianying draft folder path."))
            else:
                print(T("\n暂未自动找到剪映草稿。", "\nCould not auto-locate your Jianying drafts yet."))
                if extra_roots:
                    print(T(f"你刚指定的目录：{extra_roots[-1]}", f"Folder you just provided: {extra_roots[-1]}"))
                print_jy_path_guide(lang)
                print(T("现在你可以：", "What you can do now:"))
                print(T("  1. 把「草稿文件夹」或「装草稿的总文件夹」直接拖进本窗口，然后按回车（最省事）",
                        "  1. Drag your draft folder (or the parent folder holding drafts) into this window and press Enter"))
                print(T("  2. 输入 D 回车：打开剪映默认草稿目录帮你找；输入 V 回车：打开外置硬盘目录",
                        "  2. Type D + Enter: open default draft folder in Finder/Explorer; type V + Enter: open external drives folder"))
                print(T("  3. 输入 S 回车：再看一遍「怎么在剪映里查草稿位置」图文步骤",
                        "  3. Type S + Enter: show step-by-step guide to find draft path in Jianying settings"))
                print(T("  4. 输入 Q 回车：返回上一级菜单（不修改任何草稿）",
                        "  4. Type Q + Enter: go back to previous menu (nothing modified)"))

        prompt_txt = T("你的选择（序号 / 拖入路径 / D / V / S / Q）：",
                       "Your choice (# / drag path / D / V / S / Q): ") if shown else \
            T("输入路径或选项后回车（Q=返回）：", "Enter path or option + Enter (Q=back): ")
        raw = clean_path(ask(prompt_txt))
        up = raw.upper()

        if up in ("Q", "0") or (not raw and not shown):
            return None

        if up in ("S", "设置", "指南", "HELP", "H", "？"):
            print_jy_path_guide(lang)
            continue
        if up == "D":
            p = _default_jy_draft_dir()
            if os.path.isdir(p):
                _open_path_in_file_manager(p)
                print(T(f"已为你打开文件夹窗口：{p}\n请看看你的草稿是不是在这里。找好后把路径拖进下面窗口即可。",
                        f"Opened folder window: {p}\nLook for your drafts here, then drag the path into the prompt below."))
            else:
                print(T(f"你的电脑上没有默认草稿目录（{p} 不存在）。\n说明你的草稿很可能改到了其他盘或自定义文件夹！",
                        f"Default draft folder does not exist on this computer ({p}).\nYour drafts are likely saved in a custom folder or on another drive!"))
                print_jy_path_guide(lang)
            continue
        if up in ("V", "盘符", "磁盘"):
            p = "/Volumes" if sys.platform == "darwin" else None
            if p and os.path.isdir(p):
                _open_path_in_file_manager(p)
                print(T(f"已打开外置磁盘目录：{p}。也可以手动把外置盘里的草稿文件夹拖进本窗口。",
                        f"Opened external volumes folder: {p}. You can also drag a draft folder from your external drive into this window."))
            else:
                drives = [f"{letter}:\\" for letter in string.ascii_uppercase if os.path.isdir(f"{letter}:\\")]
                print(T(f"电脑上当前可见的磁盘盘符：{', '.join(drives)}",
                        f"Drive letters visible on this computer: {', '.join(drives)}"))
                if drives and sys.platform == "win32":
                    _open_path_in_file_manager(drives[0])
            continue
        if shown and not raw:
            return []

        if shown and raw.isdigit():
            idx = int(raw)
            if 1 <= idx <= len(shown):
                return ["--index", str(idx)]
            print(T(f"序号无效：请输入 1 到 {len(shown)} 之间的数字。",
                    f"Invalid number: please enter a number between 1 and {len(shown)}."))
            continue

        if not raw:
            # Empty input when nothing found: re-scan
            first_pass = False
            continue

        # User typed/pasted a path
        kind, msg, sub_ds = _describe_drafts_in_folder(raw, lang)
        print("\n" + msg)
        if kind == "missing" or kind == "not_draft":
            first_pass = False
            continue
        if kind == "undecryptable":
            # Still let them proceed? No — it cannot decrypt, would just fail later. Offer retry.
            first_pass = False
            continue
        if kind == "draft":
            folder = sub_ds[0][1]
            # If user dropped a single draft folder, pass it directly (no --index ambiguity)
            return [folder]
        if kind == "container":
            JY.save_user_draft_roots([os.path.abspath(os.path.expanduser(raw))])
            # Show drafts inside that folder and let user choose by number, or press Enter for newest in it
            print(T("请选择这个文件夹里要剪的草稿：", "Now choose which draft to use from this folder:"))
            for i, (name, d, mt, nv) in enumerate(sub_ds[:30], 1):
                ts = time.strftime("%Y-%m-%d %H:%M", time.localtime(mt))
                print(f"  {i:2d}. {name}  [{ts}]  {T('视频段', 'clips')}={nv}")
            sel = clean_path(ask(T("序号（直接回车 = 第 1 个最近修改的；输入 Q 重新选目录）：",
                                   "Number (Enter = #1 most recent; Q = choose another folder): "), "1"))
            if sel.upper() in ("Q", "0"):
                extra_roots.insert(0, os.path.abspath(os.path.expanduser(raw)))
                first_pass = False
                continue
            if sel.isdigit() and 1 <= int(sel) <= min(len(sub_ds), 30):
                chosen_dir = sub_ds[int(sel) - 1][1]
                return [chosen_dir]
            print(T("输入无效，返回草稿选择界面。", "Invalid input. Returning to draft list."))
            extra_roots.insert(0, os.path.abspath(os.path.expanduser(raw)))
            first_pass = False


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
    lang = get_lang()
    draft_args = pick_jy_draft_args(lang)
    if draft_args is None:
        print(T("已返回上一级菜单。", "Back to previous menu."))
        return

    sys.path.insert(0, HERE)
    import jianying_gyro_roughcut as JY
    try:
        spec, index = None, None
        if draft_args[:1] == ["--index"]:
            index = int(draft_args[1])
        elif draft_args:
            spec = draft_args[0]
        draft_dir, _ = JY.pick_draft(spec, JY._build_search_roots(None), index=index)
        project_root, _, draft_name = JY.resolve_draft_context(draft_dir)
    except Exception as e:
        print(T(f"找不到草稿：{e}", f"Draft not found: {e}"))
        return

    candidates_b = [os.path.join(project_root, ".gyro_backup")]
    if os.path.realpath(project_root) != os.path.realpath(draft_dir):
        candidates_b.append(os.path.join(draft_dir, ".gyro_backup"))
    backup_dir = next((b for b in candidates_b if JY.find_backup_timestamps(b)), candidates_b[0])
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
        if not confirm(T("现在自动完全退出剪映？", "Completely quit Jianying now?")):
            return
        if not quit_jianying():
            print(T("剪映仍在运行，请先手动完全退出剪映后再试。", "Jianying is still running. Please quit Jianying completely first."))
            return
    if not confirm(T(f"确认把草稿还原到备份 {ts_use} 吗？", f"Restore draft to backup {ts_use} now?")):
        print(T("已取消，草稿未改动。", "Cancelled. Draft unchanged."))
        return

    rc = _run_restore_cli(draft_dir, ts_use)
    if rc == 0:
        if open_jianying():
            print(T("\n还原完成！已为你重新打开剪映，请进入该草稿检查。",
                    "\nRestore complete! Jianying Pro has been reopened — check the draft."))
        else:
            print(T("\n还原完成！请手动打开剪映进入该草稿检查（如未看到变化，确认剪映已完全重启）。",
                    "\nRestore complete! Please open Jianying Pro manually to check the draft."))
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
    print(T("  2. 正式粗剪：自动备份后写回草稿并紧凑排列（需先完全退出剪映）",
            "  2. Apply rough cut: auto-backup then write draft (completely quits Jianying first)"))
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
    if draft_args is None:
        print(T("已取消本次操作，返回上一级菜单。", "Cancelled. Back to previous menu."))
        return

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
            print(T("本次未能读取草稿（草稿未被改动）。请查看上方具体提示：若是「未找到草稿」，重跑时把草稿文件夹直接拖进窗口；若是加密报错，说明当前剪映版本暂不支持离线解密。",
                    "Could not read this draft (draft was NOT changed). See message above: if 'Draft not found', drag the draft folder into the prompt next time; if encryption error, this Jianying version is not yet supported."))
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
        if not confirm(T("现在自动帮你完全退出剪映？", "Completely quit Jianying now?")):
            print(T("已取消。你也可以手动完全退出剪映后再运行本程序。", "Cancelled. Quit Jianying completely manually and run this again."))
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
        if open_jianying():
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

# Release Notes / 发布说明

## v1.1.0 — 极简双击版 · 中英双语统一菜单

**English**
- **One folder, two files:** all double-click entry points are now in `Start/` (`Mac.command` for macOS, `Windows.bat` for Windows). The old 20-launcher folders are gone.
- **Unified bilingual menu:** pick DaVinci Resolve, Jianying Pro, or footage-folder scan, then press Enter twice. Press `L` to switch Chinese/English anytime; menu auto-detects system language.
- **Source code tucked into `src/`:** project root is clean — no confusion over which `.py` is "the program".
- **Jianying safe dry-run first:** Jianying menu offers a no-write dry-run report first, highlights untested versions/Windows clearly, auto-quits & reopens Jianying on Mac when applying, and catches decryption errors with plain-language messages (no raw traceback).
- **Full English coverage:** `--lang en` now also translates previously missed exception messages (including Jianying crypto module errors with cross-platform `pip` hints). English CSV filenames, headers and reasons.
- **Bug fix:** `no_gyro` clips (missing gyro samples, non-Sony formats, transcoded files) are strictly kept at their original length.
- **Safety guard preserved in menu:** already-trimmed timelines are still blocked from double-trimming (exit code 3) in all menu modes.
- **One-click Jianying draft restore:** menu option `2` → `3` (or `--restore --apply`) reverts all backed-up draft mirror files automatically to their exact original filenames (with a pre-restore safety copy).
- **Docs:** step-by-step Download ZIP + Python install (+ `Add python.exe to PATH`) + Mac Gatekeeper right-click Open instructions; corrected Jianying multi-mirror restore instructions and `.plain.json` privacy note.

**中文**
- **只有一个入口文件夹、两个双击图标**：所有双击启动统一放进 `Start/`（Mac 用 `Mac.command`，Windows 用 `Windows.bat`），删掉了原来 20 个启动器文件。
- **统一中英文菜单**：双击后选「达芬奇 / 剪映 / 扫素材文件夹」，再按两步回车就能跑。菜单自动跟随系统语言，按 `L` 随时切换中英文。
- **内部代码收进 `src/`**：根目录不再摆一堆 `.py` 让人分不清哪个是主程序。
- **剪映更安全**：菜单默认建议先试出报告（不改草稿）；明确提示仅 macOS 剪映 12.1.0 实测过、Windows 及其他版本需先试运行；正式写入自动询问退出并重开剪映（Mac），解不开草稿时给人话提示而不是一堆报错代码。
- **英文补全**：`--lang en` 补上了之前漏翻的异常报错（含剪映解密报错和跨平台 pip 安装提示），英文 CSV 文件名/表头/理由齐全。
- **修复**：无陀螺仪数据 / 非索尼 / 转码丢轨的素材严格保持原长，不乱裁。
- **安全保护**：菜单所有模式都保留「防止在已剪时间线上二次裁切」的拦截。
- **剪映一键还原**：菜单选「2 剪映」→「3 还原草稿」（或 `--restore --apply`），自动把全部镜像备份按原名精确恢复，不用手动改文件名，还原前还会再存一份当前状态保险。
- **文档**：首页改成小白三步上手（Download ZIP 解压、Python 安装勾 PATH、Mac 右键打开），修正剪映多镜像完整还原步骤和 `.plain.json` 隐私提醒。

> 历史版本 `v1.0.0` 为最初公开版（仅旧版中文界面，无英文 `--lang` 与 `src/` 目录）。请下载上方最新 Release 或 `main` 分支源码 ZIP。

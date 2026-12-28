# Release Notes / 发布说明

## v1.1.2 — 赞赏码放到压缩包根目录 · 首页 README 直接展示

**English**
- **Tip QR code right in the ZIP root:** the WeChat Pay tip QR code is now saved as a standard PNG image at `donate-wechat.png` in the root folder of the ZIP — double-click it locally to scan, no Markdown viewer or WebP support needed.
- **Shown directly on the homepage README:** both `README.md` and `README.zh-CN.md` now display the QR code inline in their Support section and point to `donate-wechat.png`. Updated `docs/SPONSOR.md` and both Usage Guides to reference the same PNG.
- **Includes all v1.1.1 Jianying fixes:** cross-drive draft auto-discovery, guided draft-folder lookup, remembered drag-in folders, `draft_info.json` support, multi-timeline write protection, and "completely quit Jianying" (`完全退出剪映`) prompts.

**中文**
- **赞赏码直接放在压缩包最外层根目录**：微信赞赏码转为通用 PNG 图片 `donate-wechat.png`，直接放在压缩包最外层（与 `README`、`Start/` 同级），本地解压后双击图片即可扫码，不依赖文档阅读器，也不怕 `.webp` 打不开。
- **首页 README 末尾直接显示二维码**：`README.zh-CN.md` 与 `README.md` 的「支持这个项目 / Support the project」小节直接展示二维码图片，并明确写出根目录文件名；同步更新 `docs/SPONSOR.md` 和两份《使用说明》末尾的引用与本地查看提示。
- **包含 v1.1.1 全部剪映修复**：跨盘 / 外置硬盘草稿自动识别、找不到草稿时的路径引导、拖入目录自动记忆、`draft_info.json` 兼容、多时间线互不覆盖保护，以及全部「完全退出剪映」提示文案。

---

## v1.1.1 — 剪映跨盘草稿识别 · 找不到时路径引导 · 多时间线保护

**English**
- **Cross-drive & custom-folder draft auto-discovery:** now reads Jianying's own index files (`root_meta_info.json` and `draft_folder_mappings.json`) plus mounted external drives, not just `~/Movies`. Drafts relocated in Jianying Settings or on external disks are found automatically.
- **Guided fallback when drafts aren't found:** the menu prints step-by-step instructions to locate your Jianying draft folder (Settings -> Draft location, right-click draft -> Open in folder, or drag the folder in). Shortcuts: `D` open default folder, `V` open external drives, `S` reprint guide, `Q` go back. Even when drafts ARE listed, you can drag in any other folder at any time.
- **Drag once, remembered next time:** dropping a parent folder of drafts (e.g. `JianyingPro Drafts`) lists every draft inside and saves that folder to `~/.gyro_roughcut.json` for automatic discovery next run.
- **Supports `draft_info.json` + multi-timeline safety:** handles both `draft_content.json` and `draft_info.json`. Only mirrors belonging to the target timeline (matched by `main_timeline_id` and timeline `id`) are written and restored — **sibling timelines inside `Timelines/<other-id>/` are never overwritten**. Pass/drag a specific `Timelines/<id>` folder to process that timeline only.
- **Clearer prompts & cross-platform fixes:** all Jianying quit prompts now explicitly say "completely quit Jianying" (`完全退出剪映`); distinguishes "draft folder not found" from "encryption version not supported"; `numpy` no longer required just to list drafts or restore backups; `pycryptodome` missing message gives exact install command; Windows Jianying auto-quit/reopen supported via registry & standard install paths.

**中文**
- **跨盘 / 外置硬盘 / 自定义目录草稿自动识别**：新增读取剪映官方草稿索引（`root_meta_info.json` 和 `draft_folder_mappings.json`）以及已挂载外置硬盘常见目录，不再只搜系统盘默认目录——在剪映「设置 → 草稿位置」改到任何盘的草稿都能自动找出来。
- **识别不到时一步步引导客户找草稿地址**：菜单自动给出查找草稿位置的具体步骤（剪映设置→全局设置→草稿位置、草稿列表右键打开所在文件夹、搜索草稿文件名、拖入文件夹），并提供 `D` 打开默认目录、`V` 打开外置硬盘、`S` 查看指南、`Q` 返回。就算列表里已经有几个草稿但「你要的那个不在里面」，也可以随时直接拖入草稿文件夹或总目录。
- **拖一次，下次自动记住**：把装着草稿的总文件夹（如 `JianyingPro Drafts`）拖进窗口，程序自动列出里面的所有草稿供选择，并把该目录保存到 `~/.gyro_roughcut.json`，下次打开自动搜索。
- **兼容 `draft_info.json` 并修复多时间线覆盖隐患**：同时支持 `draft_content.json` 和 `draft_info.json` 两种主文件。只备份、写回和还原「当前处理的这条时间线」自己的镜像文件，**绝不再把其他 `Timelines/<id>` 子时间线覆盖成主时间线的内容**（想剪某条子时间线，直接拖入它对应的 `Timelines/<id>` 目录即可）。
- **提示更清晰、跨平台体验更稳**：所有剪映退出提示统一改为「完全退出剪映」（英文 `completely quit Jianying`）；严格区分「没找到草稿路径」与「剪映版本加密不支持」；没装 `numpy` 也能列出草稿和还原备份；缺 `pycryptodome` 时直接给出安装命令；Windows 支持自动结束并重新打开 `JianyingPro.exe`。

---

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

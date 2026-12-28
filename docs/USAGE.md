# 详细使用说明

[简体中文](USAGE.md) | [English Usage Guide](USAGE.en.md) · [← 返回中文 README](../README.zh-CN.md) · [English README](../README.md)

## 0. 三句话原理

1. 索尼带机内陀螺仪的机型在拍视频时，会把 **2000Hz 三轴角速度 + 加速度计**写进 MP4 的 `rtmd` 元数据轨。
2. 本程序只读这条轨（不解码视频画面），算出每条素材「主运镜块」的起止时间，再按经验往内收 `0.6s` / 提前 `0.5s`。
3. 把算出的入出点直接写进剪辑软件的时间线，**原视频文件一个字节都不改**。

> **适用机型一句话**：**索尼机内陀螺仪（`rtmd`）机型开箱即用**（作者实测 A7S III，机型列表见 README）。非索尼品牌（GoPro / 大疆 / 影石 / 佳能 / 手机）和转码丢轨的素材，当前格式读不出来，会统一归为 `no_gyro` **严格保持原长不裁**。

---

## 1. 最快的用法：双击 `Start`（不用看下面的命令行）

普通用户只需要打开仓库里的 **`Start/`** 文件夹：

- **Mac**：双击 **`Start/Mac.command`**。
  - 首次若被 macOS 拦截：在访达里右键它 → 「打开」→ 再点「打开」。
  - 若提示无执行权限：打开「终端」，输入 `chmod +x `（带空格），把 `Mac.command` 拖进去回车，再双击。
- **Windows**：双击 **`Start/Windows.bat`**。
  - 若提示找不到 Python：先去 [python.org/downloads/windows/](https://www.python.org/downloads/windows/) 安装 Python 3，**安装第一屏务必勾选 `Add python.exe to PATH`**。

双击后弹出统一菜单（中文 / 英文，按 `L` 可切换语言）：

| 菜单选项 | 干什么 |
|---|---|
| `1` 达芬奇 DaVinci Resolve | 连达芬奇当前时间线；再选 `1` 自动备份后初剪（推荐）、`2` 新建紧凑时间线、`3` 副本保留 BGM 对齐裁短、`4` 只出报告、`5` 导出 XML |
| `2` 剪映专业版 Jianying Pro | 列出草稿让你选（回车=最近草稿，数字=序号，也可拖文件夹路径进来）；`1` 先试运行只出报告、`2` 正式备份并写回 |
| `3` 扫描素材文件夹 | 不开剪辑软件，选一个素材文件夹生成桌面 CSV 报告 |

第一次运行若缺 `numpy` 或剪映所需的 `pycryptodome`，窗口会询问是否自动联网安装，输入 `y` 回车即可（只装一次）。

### 环境准备细节

- **Python ≥ 3.9**。不想通过菜单自动安装时，也可手动执行：
  ```bash
  # 进入解压后的项目根目录（含 Start/ 和 src/ 的那一层）
  python3 -m pip install -r requirements.txt
  # Windows 若 python3 不在 PATH，改用：py -3 -m pip install -r requirements.txt
  ```
- **DaVinci Resolve 18–21**：偏好设置 → 系统 / 常规 → 外部脚本使用 → 选「本地」，改完重启一次达芬奇，并保持达芬奇打开且已点开一条时间线。**不需要安装任何插件**。
- **剪映专业版**：仅 **macOS 12.1.0** 实测通过（中国大陆版，海外版 CapCut 格式不保证一致）。其他版本和 Windows 请先选菜单里的「1. 先试运行」，确认能读出草稿再写入。

### 中英文切换（命令行手动跑脚本时）

菜单里按 `L` 即可切换。手动调 `src/` 里的脚本时：

- 加 `--lang en`：帮助、进度提示、报错说明、CSV 文件名与表头、判定依据全部输出英文。
- 加 `--lang zh`：全部输出中文。
- 不传 `--lang` 时，依次读取环境变量 `GYRO_LANG`、系统 `LC_ALL` / `LC_MESSAGES` / `LANG`；识别不到时默认中文。

---

## 2. 命令行用法：DaVinci Resolve

日常双击 `Start` 即可；下面是手动敲命令时的完整参数（所有命令在项目根目录运行，脚本路径前缀 `src/`）：

```bash
# 步骤 1：只读分析，桌面生成 CSV 报告，不动时间线
python3 src/gyro_roughcut.py --dry-run

# 步骤 2：自动备份当前时间线（命名 xxx_原始备份_时分秒(未剪)），再裁当前时间线
python3 src/gyro_roughcut.py --mode trim_backup --lang zh
```

如果运行第二次被拦截（退出码 `3`），说明检测到这条时间线大部分片段已经剪过了。切回媒体池里的原始备份时间线再跑，避免越剪越短（确需强行继续才显式加 `--yes`）。

### 全部模式对照

| 参数（可叠加 `--lang en`） | 效果 |
|---|---|
| `--mode trim_backup` | 默认。先复制一条原时间线备份，再裁当前时间线（片段位置不变，空隙可在达芬奇里右键 Delete Gaps） |
| `--mode new_compact` | 新建紧凑排列的初剪时间线，原时间线完全不动 |
| `--mode inplace_copy` | 复制时间线后在副本上原位裁短，保留原间距和 BGM 对齐 |
| `--mode inplace` | 直接在原时间线上原地裁短（危险、不自动建备份，必须加 `--yes`） |
| `--dry-run` | 只分析并写 CSV 报告，绝不修改达芬奇 |
| `--xml-only` | 只导出桌面 FCP7 XML（中文模式 `陀螺仪初剪_时间戳.xml`；英文模式 `gyro_roughcut_时间戳.xml`），可导入达芬奇 / Premiere Pro / Final Cut Pro |

### 不打开达芬奇也能跑（离线扫描素材文件夹）

```bash
python3 src/gyro_roughcut.py --folder /path/to/footage --dry-run
python3 src/gyro_roughcut.py --folder /path/to/footage --xml-only --lang en
```

- 扫描文件夹内的 `.mp4` / `.MP4` / `.mov` / `.MOV` / `.mxf` 文件。
- 无有效陀螺仪数据的片段保持原长并在 CSV 标为 `no_gyro`。

### 连不上达芬奇的排查

1. 确认达芬奇在运行且**已点开某条时间线**（不是项目列表页）。
2. 菜单 `DaVinci Resolve → 偏好设置 → 系统 / 常规 → External scripting using` 设为 `Local`，改完重启达芬奇。
3. 若仍找不到接口路径，显式设置环境变量：
   - macOS：
     ```bash
     export RESOLVE_SCRIPT_API="/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting"
     export RESOLVE_SCRIPT_LIB="/Applications/DaVinci Resolve/DaVinci Resolve.app/Contents/Libraries/Fusion/fusionscript.so"
     ```
   - Windows：`RESOLVE_SCRIPT_API="C:\Program Files\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting"`，`RESOLVE_SCRIPT_LIB="C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll"`。

---

## 3. 剪映专业版使用流程

### 关键原则：以时间线绑定为准

素材可以放在不同文件夹、不同硬盘，命名任意。只要拖到了剪映主时间线上，程序就读取每个片段 `material_id` 对应的素材绝对路径，各自读陀螺仪。

### 双击菜单操作步骤（推荐）

1. 把素材拖到剪映主视频轨并保存草稿。
2. 双击 `Start/Mac.command`（Windows 为 `Start/Windows.bat`）→ 选 `2`（剪映专业版）。
3. 首次先选 `1. 先试运行`：列出草稿后选序号/回车，生成桌面 CSV 报告（不改草稿，无需退出剪映）。
4. 确认报告正常后，重新双击 → `2` → `2. 正式粗剪`：
   - 选好草稿，输入 `y` 确认写入；
   - 如果剪映正在运行，按提示输入 `y` 自动退出剪映（写回时开着剪映会被内存状态反覆盖）；
   - 写回成功后 Mac 自动重开剪映，进入刚才的草稿检查即可（主视频轨按入出点裁好并紧凑排列，其他视频轨不动）。

### 命令行方式

```bash
# 1. 列出可读取草稿（最多显示最近修改的 30 个）
python3 src/jianying_gyro_roughcut.py --list --lang zh

# 2. 试运行（支持按草稿名、--index 序号或直接传路径）
python3 src/jianying_gyro_roughcut.py "草稿名" --dry-run
python3 src/jianying_gyro_roughcut.py --index 2 --dry-run

# 3. 正式写回（写前请完全退出剪映，程序自身也会拦截运行中的剪映）
python3 src/jianying_gyro_roughcut.py --index 2 --apply --lang zh
```

草稿不在默认目录时：

```bash
export JIANYING_DRAFT_ROOTS="/Volumes/MyDrive/Drafts:/另一个/草稿目录"
python3 src/jianying_gyro_roughcut.py --list
# 或直接传草稿文件夹路径（也可以把文件夹拖进弹出的终端窗口输入提示里再回车）：
python3 src/jianying_gyro_roughcut.py "/Volumes/MyDrive/草稿文件夹" --apply
```

### 备份与还原（推荐直接用菜单「3. 还原草稿」一键恢复）

写回前，程序会把剪映的**所有存在的镜像文件**（`draft_content.json`、`draft_content.json.bak`、`template-2.tmp`、`Timelines/<id>/draft_content.json`、`Timelines/<id>/template-2.tmp`）逐一备份到草稿目录的 `.gyro_backup/`，并生成备份清单 `manifest_<时间戳>.json`。

**一键还原步骤（推荐，全自动覆盖全部镜像，不会漏文件）：**
1. 双击 `Start` 里的启动器 → `2`（剪映专业版）→ `3. 还原草稿`。
2. 选择草稿 → 选择要还原的备份序号（默认最近那次）→ 按提示退出剪映并输入 `y` 确认。
3. 程序自动把本次备份的全部镜像**按原文件名覆盖回去**（覆盖前还会把当前状态备份到 `.gyro_backup/before_restore_*`），并在完成后重新打开剪映。

命令行手动还原：
```bash
python3 src/jianying_gyro_roughcut.py --index 2 --restore            # 只读预览有哪些可还原文件
python3 src/jianying_gyro_roughcut.py --index 2 --restore --apply    # 执行还原最近一次（需先退出剪映）
```

**为什么不要只手动覆盖 `.enc.bak` 一个文件？**
因为剪映同时读 `draft_content.json.bak`、`template-2.tmp` 等多个镜像。只覆盖 `draft_content.json`，剪映会用剩下没还原的旧镜像把修改反覆盖回去。如果一定要手动拷文件，请参照 `.gyro_backup/manifest_<时间戳>.json` 清单里的 `"backup"` 和 `"target"` 字段一一对应覆盖（且先完全退出剪映）。

> **隐私提醒**：`.gyro_backup` 内含明文草稿 `.plain.json`，记录了你的素材路径和草稿内容。请勿把整个 `.gyro_backup` 文件夹上传公开网络或附在 GitHub Issues 里。

---

## 4. 读懂 CSV 报告

报告默认保存在**桌面**（写回前无论试运行还是正式跑都会生成一份）。UTF-8 带 BOM，Excel 直接双击打开不乱码。

| 列（中文模式） | 说明 |
|---|---|
| 陀螺仪入点(秒) / 出点(秒) 或 新源入点帧/出点帧 | 在原素材中的保留区间 |
| 保留时长 / 新片段时长(s) | 出点 − 入点 |
| 类别 / 判定类别 | `motion` 运镜块；`static` 定机位；`shaky_review` 需复核；`no_gyro` 无陀螺仪保持原长；其余见 FAQ |
| 判定依据 | 运镜块区间、净角速度、抖动值等数值依据 |
| 数据来源（剪映报告） | `陀螺仪` = 应用了陀螺仪裁切；`rtmd轨无运动数据(未裁)` / `无rtmd/文件不存在` = 严格保持原长 |

加 `--lang en` 时列名和标签变为英文（如 `Category`、`Decision reason`、`Motion`、`No gyro (untrimmed)` 等）。

---

## 5. 调参建议

以下命令行参数直接加在命令末尾即可（双击菜单默认用标准参数）：

| 现象 | 调整 |
|---|---|
| 起手/收尾还带抖动 | 增大 `--lead-in 0.9`、`--tail-out 0.8` |
| 切得太碎、每段太短 | 减小 `--thr-in 1.8`、减小 `--min-len 1.5` |
| 慢速运镜没识别到 | 降低 `--thr-in 1.5 --thr-out 1.0` |
| 运镜段太长想更紧凑（不影响三脚架定机位） | 减小 `--max-len 4.0` |
| 想改三脚架定机位保留长度 | 定机位长度由 `src/roughcut_decision.py` 的 `DEFAULTS` 中 `static_min_len`（默认 4s）/ `static_max_len`（默认 6s）控制，不受 `--max-len` 影响 |

其他内部参数也在 `src/roughcut_decision.py` 的 `DEFAULTS` 里集中定义。

---

## 6. 与增稳工具配合

本工具不做增稳。如需真·IMU 增稳：

1. 先用本工具粗剪，得到入出点和时间线；
2. 用 [Gyroflow](https://gyroflow.xyz/) 对保留片段做稳定（它原生支持 Sony `rtmd`），或用 Sony Catalyst / 达芬奇自带增稳。

这样只渲染真正需要的素材，比全片先稳再剪省大量时间。

---

<a id="support"></a>

## 支持作者：如果觉得好用，请作者喝杯咖啡 ☕

这个工具**完全免费、MIT 开源**：不收费、不锁功能、没有试用期、不加水印，赏不赏都不影响你完整使用。

写这个项目说实话没少折腾——为了让它在真实稳定器素材上切得准、达芬奇和剪映草稿写回不出岔子，我跟 AI 编程助手来回对话、改代码、测素材、修 bug，磨了无数个深夜，**粗略算下来大概烧掉了约 3 亿个 Token**（约数，但确实是真金白银的订阅额度和算力砸出来的）。

如果它真的帮你把原本要熬一晚上的拉入出点的活儿省下来了，让你觉得“这玩意儿真香”，欢迎扫下面的微信码随手赏一点，帮我**回回血、补贴点烧掉的 Token 钱**。纯属自愿、量力而行，一分钱不赏也照样随便用、随便改、随便商用！

就算不打赏，去 GitHub 给我点个 ⭐ **Star**、或者在 Issues 里贴一下你的「相机型号 + 分辨率帧率 + 陀螺仪命中率」，对我来说也是特别实在的支持。**谢谢大家支持，真心希望这个小软件对你们有用、剪片少熬夜！** 🙏

**微信支付（微信扫码即可，自愿打赏）：**

![微信赞赏码](donate-wechat.webp)

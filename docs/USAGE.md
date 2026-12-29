# 详细使用说明

[简体中文](USAGE.md) | [English Usage Guide](USAGE.en.md) · [← 返回中文 README](../README.md)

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
| `2` 剪映专业版 Jianying Pro | 自动查找并列出草稿（回车=最近草稿，数字=序号，也可把草稿文件夹或草稿总目录拖进窗口）；找不到时给出查找步骤引导。`1` 先试运行只出报告、`2` 正式备份并写回、`3` 还原草稿 |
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
   - 如果剪映正在运行，按提示输入 `y` 自动完全退出剪映（写回时开着剪映会被内存状态反覆盖）；
   - 写回成功后程序自动重开剪映（Windows 找不到安装路径时会提示你手动打开），进入刚才的草稿检查即可（当前主视频轨按入出点裁好并紧凑排列，其他视频轨不动）。

### 草稿位置自动识别（跨盘 / 外置硬盘 / 自定义目录通用）

程序按以下顺序自动找草稿，不用手动配置：

1. 平台默认草稿目录（`JianyingPro` / `CapCut` 常见位置）；
2. 剪映自己的草稿索引文件 `root_meta_info.json`（`all_draft_store.draft_fold_path`）和 `draft_folder_mappings.json`（`mappings.draftPath`）——**你在剪映「全局设置 → 草稿位置」里改到任何硬盘，或外置盘上的草稿，都会从这里自动带出来**；
3. 你曾经手动拖入过并被记住的目录：保存在用户主目录的 `~/.gyro_roughcut.json` 里的 `jianying_draft_roots`；
4. 已挂载外置硬盘 / 移动硬盘根目录下的常见草稿文件夹（macOS `/Volumes/*`，Windows 各盘符，浅层查找常见目录名如 `JianyingPro Drafts`、`剪映草稿` 等，不做全盘递归扫）；
5. 环境变量 `JIANYING_DRAFT_ROOTS` 或命令行 `--draft-root`。

主文件同时支持 **`draft_content.json` 和 `draft_info.json`**。

### 自动找不到草稿时的引导（菜单内自助完成）

- **列表为 0 时**：菜单会打印「怎么找到你电脑上的剪映草稿文件夹」步骤，并提供快捷键：
  - 直接把草稿文件夹（或装着所有草稿的总文件夹，如 `JianyingPro Drafts`）**拖进窗口回车**——如果拖的是总文件夹，程序会列出里面所有草稿让你挑序号，并**自动记入 `~/.gyro_roughcut.json`**，下次直接自动搜到；
  - `D` 回车：打开默认草稿目录（若默认目录不存在，会明确告诉你草稿很可能改到了自定义位置，不会新建空文件夹误导你）；
  - `V` 回车：打开外置磁盘目录（macOS `/Volumes`）或列出 Windows 可见盘符；
  - `S` 回车：再显示一遍查找步骤（三种找法：①剪映首页右上角齿轮 →「设置 → 全局设置 → 草稿位置」；②剪映草稿首页右键草稿 →「在访达中显示 / 打开草稿所在文件夹」，或在访达/资源管理器搜索 `draft_content.json` / `draft_info.json`；③直接拖外置盘草稿总目录进窗口）；
  - `Q` 回车：返回上一级菜单，不修改任何文件。
- **列表不为 0，但你要剪的草稿不在里面**：同样可以直接拖入另一个目录或按 `S` 看指南，不必局限于列表前几项。
- **拖错了文件夹**（比如拖成了视频素材文件夹）：程序会列出该文件夹里实际看到的内容，并提示「要拖存草稿的文件夹，不是拖你的视频素材文件夹」。
- **找到了草稿但解不开**：会明确提示「这是剪映版本加密兼容问题，不是路径找错了，草稿未被改动」，并建议改用主菜单 `3`（扫素材文件夹出报告，无需解密草稿）。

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

草稿不在默认目录时（一般已能被自动识别带出，也可手动指定）：

```bash
export JIANYING_DRAFT_ROOTS="/Volumes/MyDrive/Drafts:/另一个/草稿目录"
python3 src/jianying_gyro_roughcut.py --list
# 或指定草稿总目录 / 草稿文件夹路径：
python3 src/jianying_gyro_roughcut.py --draft-root "/Volumes/MyDrive/Drafts" --list
python3 src/jianying_gyro_roughcut.py "/Volumes/MyDrive/草稿文件夹" --apply
```

注意：`--index N` 和 `--list` 显示的序号严格一一对应（共用同一个根目录列表和排序）。拖入或传入的如果是「装着多个草稿的总目录」，程序会把它记入 `~/.gyro_roughcut.json` 并取其中最近修改的草稿。

### 多时间线草稿保护（重要）

新版剪映的一个草稿文件夹里可以有多条独立时间线（`Timelines/project.json` 里记录了 `main_timeline_id` 和所有时间线列表，`Timelines/<时间线UUID>/` 下各有自己的草稿文件）。

- 直接选某个草稿时，程序**只处理 `main_timeline_id` 对应的主时间线**（根目录的镜像文件也是主时间线的镜像）。
- 同步写回的镜像只包括：**属于该时间线 ID（解密后 JSON 的 `id` 字段一致）**的文件——根目录下的 `draft_content.json` / `draft_info.json` 及其 `.bak`、`template-2.tmp`（仅限主时间线时），以及 `Timelines/<对应UUID>/` 下的同名文件。
- **其他时间线的 `Timelines/<其他UUID>/` 里的文件一个字节都不会碰**，不会出现把子时间线覆盖成主时间线的毁草稿问题。
- 想处理草稿里的某一条非主时间线：直接把那个 `Timelines/<时间线UUID>` 子目录路径传给程序（或在菜单里拖入该目录），程序只会读写该子目录内的镜像文件，并在界面标题里显示「草稿名 / 时间线名」。
- 每个镜像文件写回时**保持原来的加密/明文状态**（原来是密文就写回密文，是明文就写回明文）。

### 备份与还原（推荐直接用菜单「3. 还原草稿」一键恢复）

写回前，程序会把**本次处理的这条时间线**对应的所有镜像文件（`draft_content.json` 或 `draft_info.json`、对应 `.bak`、`template-2.tmp`，以及当前时间线目录下 `id` 匹配的同名文件）逐一备份到草稿根目录的 `.gyro_backup/`（文件名取「相对路径 `/` 换 `_` + `.<时间戳>.bak`」），并生成备份清单 `manifest_<时间戳>.json`（记录精确的 `"backup"` → `"target"` 映射）。同一草稿下的其他时间线不做备份也不改动。

**一键还原步骤（推荐，全自动覆盖全部镜像，不会漏文件）：**
1. 双击 `Start` 里的启动器 → `2`（剪映专业版）→ `3. 还原草稿`。
2. 选择草稿 → 选择要还原的备份序号（默认最近那次）→ 按提示完全退出剪映并输入 `y` 确认。
3. 程序按备份清单自动把本次备份的文件**按原文件名精确覆盖回去**（覆盖前还会把当前状态备份到 `.gyro_backup/before_restore_*`），并在完成后重新打开剪映（找不到安装位置时提示手动打开）。

命令行手动还原：
```bash
python3 src/jianying_gyro_roughcut.py --index 2 --restore            # 只读预览有哪些可还原文件
python3 src/jianying_gyro_roughcut.py --index 2 --restore --apply    # 执行还原最近一次（需先完全退出剪映）
```

**为什么不要只手动覆盖一个文件？**
因为同一条时间线在剪映里同时对应多个镜像（如 `draft_content.json`、`draft_content.json.bak`、`template-2.tmp`）。只覆盖 `draft_content.json`，剪映可能用这条时间线剩下没还原的旧镜像把修改反覆盖回去。如果一定要手动拷文件，请参照 `.gyro_backup/manifest_<时间戳>.json` 清单里的 `"backup"` 和 `"target"` 字段一一对应覆盖（且先完全退出剪映）。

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

如果它真的帮你把原本要熬一晚上的拉入出点的活儿省下来了，让你觉得“这玩意儿真香”，欢迎到 **[爱发电主页](https://afdian.com/a/gyro_roughcut)** 随手支持一点（6.6 元/月「请我喝杯咖啡」、19.9 元/月「更新通知 + 优先答疑」，也可以自选金额单次赞助），帮我**回回血、补贴点烧掉的 Token 钱**。纯属自愿、量力而行，一分钱不赏也照样随便用、随便改、随便商用！

就算不打赏，去 GitHub 给我点个 ⭐ **Star**、或者在 Issues 里贴一下你的「相机型号 + 分辨率帧率 + 陀螺仪命中率」，对我来说也是特别实在的支持。**谢谢大家支持，真心希望这个小软件对你们有用、剪片少熬夜！** 🙏

**自愿打赏方式：**
- **首选 · 爱发电：** [https://afdian.com/a/gyro_roughcut](https://afdian.com/a/gyro_roughcut)（支持微信 / 支付宝，可单次也可包月）
- **备用 · 微信赞赏码：** 图片保存在 **`donate-wechat.png`**（压缩包最外层根目录 / 仓库根目录），解压后双击这张图、用微信扫码即可。

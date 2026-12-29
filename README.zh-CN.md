# GyroRoughCut

**简体中文** ｜ [English](README.en.md) · [中英同页版](README.md) · [详细使用说明](docs/USAGE.md) · [常见问题 FAQ](docs/FAQ.md)

![GyroRoughCut banner](docs/banner.svg)

> **把素材拖进时间线 → 双击一个图标 → 按两步回车，入出点自动剪好。**
> **115 条 4K 素材实测约 30–50 秒跑完。不用 AI、不联网、不解码画面、不渲染、不改原视频文件。**

**稳定器负责让画面不抖，陀螺仪负责告诉你哪几秒值得留。**
专为用**索尼相机**拍活动、婚礼、探店、Vlog 的人打造——尤其是上稳定器运镜的素材，起幅和落幅在陀螺仪数据里非常干净，掐头去尾一剪一个准。

实测（Sony A7S III，4K 59.94fps，115 条素材）：总时长 **2225.8 秒 → 初剪保留 500.2 秒（22.5%）**，115/115 命中陀螺仪，纯元数据读取仅 **27–48 秒**。它只是一个在本地跑的小程序，不调大模型、不联网。

![▶ 20 秒效果演示：115 条素材自动粗剪成干净时间线](docs/media/demo.gif)

*▶ 上面是 20 秒自动循环演示 GIF（115 条素材自动掐头去尾）。想看 1080p 原片：[下载 demo.mp4（5 MB）](https://github.com/249859849-droid/gyro-roughcut/raw/main/docs/media/demo.mp4)。*

---

## 支持什么相机？（买定离手前先看这段）

- **开箱直接能用：索尼带机内陀螺仪的机型**（程序读取索尼 MP4 里的 `rtmd` 角速度轨，实测机型为 **Sony A7S III**；兼容型号见下文列表）。
- **非索尼相机（GoPro / 大疆 / 影石 / 佳能 / 苹果手机）当前不能直接识别**：虽然这些相机也有陀螺仪，但数据存放格式不同。拿它们的素材直接跑，程序会把片段判为「无陀螺仪（`no_gyro`）」并**保持原长不裁**——不会剪坏片子，但也不会帮你剪短。
- **三脚架拍也能用**：画面不动的定机位会自动截取**中间最平稳的 4–6 秒**，把开拍前碰三脚架、调水平仪和拍完伸手关机的头尾掐掉。
- **转码过 / 微信压缩过的视频**：陀螺仪轨通常会丢，这类素材也会**保持原长不裁**。请直接用相机卡里的原始 MP4。

---

## 三步上手（全程双击，不用敲代码）

普通用户在这个仓库里**只需要打开一个文件夹**：[`Start/`](Start)。里面干干净净只有两个文件：

| 你的电脑 | 双击这个文件 | 界面语言 |
|---|---|---|
| **Mac（macOS）** | **`Start/Mac.command`** | 自动按系统语言出中文或英文菜单，菜单里按 `L` 可一键切换 |
| **Windows** | **`Start/Windows.bat`** | 同上（纯英文系统默认出英文菜单） |

`src/` 文件夹里装的只是程序内部零件，**平时不用打开**。

### 第 1 步：下载 ZIP 解压（不需要装 git）

1. 点本页右上角绿色 **`Code`** 按钮 → **`Download ZIP`**（或者去右侧 [Releases](https://github.com/249859849-droid/gyro-roughcut/releases) 下载最新版本压缩包）。
2. 解压成一个普通文件夹（比如桌面上的 `gyro-roughcut`）。

（会用 git 的话也可以 `git clone https://github.com/249859849-droid/gyro-roughcut.git`。）

### 第 2 步：电脑里要有 Python 3（只需检查/安装这一次）

- **Windows**：打开 [python.org/downloads/windows/](https://www.python.org/downloads/windows/)，下载 **Windows installer (64-bit)** 运行。**安装第一屏最下方一定勾选 `[x] Add python.exe to PATH`**，再点 `Install Now`。
  （没勾这一项，双击 `.bat` 会提示找不到 Python；程序窗口里也会给出这个安装网页的引导。）
- **Mac**：macOS 通常自带 Python 3，直接双击第 3 步试试。若窗口提示「未找到 Python 3」，去 [python.org/downloads/macos/](https://www.python.org/downloads/macos/) 下载安装包，一路点「继续 / 安装」即可。

**Python 小组件（依赖包）不用提前手动装**：第一次正式处理时如果电脑里缺 `numpy`（或剪映需要的 `pycryptodome`），菜单窗口会问你「现在自动联网安装？」，输入 `y` 回车就自动装好了，以后再用不用重装。

### 第 3 步：双击运行，按两步回车

#### 🎬 用达芬奇 DaVinci Resolve

1. **把素材拉到时间线上**，在达芬奇里点开这条时间线（不要停在项目管理页面）。
2. 第一次使用先开官方脚本权限（只设这一次，不用装任何插件）：
   菜单 `DaVinci Resolve` → `偏好设置 (Preferences)` → `系统 / 常规 (System / General)` → **「外部脚本使用 (External scripting using)」选为「本地 (Local)」** → **完全退出并重启一次达芬奇**。
3. 双击 **`Start/Mac.command`**（Windows 双击 **`Start/Windows.bat`**）：
   - 选 **`1`（达芬奇）** 回车；
   - 再选剪法，**直接按回车默认选 `1`：自动备份当前时间线，再初剪当前时间线（最推荐）**。
4. 等几十秒提示完成，切回达芬奇直接播放检查：
   - 左上角媒体池里会多出一条 `xxx_原始备份_HHMMSS(未剪)`（或英文 `xxx_original_backup_HHMMSS(untrimmed)`）时间线，原片完全没动，后悔随时切回去。
   - 初剪后的片段位置保持不变，想把空隙拼紧：全选后右键 `Delete Gaps`；或者直接选菜单里的 **`2. 新建一条紧凑初剪时间线`**（自动紧排好，原时间线完全不动）。
   - 菜单里还有 `3`（保留 BGM 对齐的副本裁短）、`4`（只出 CSV 报告不改时间线）、`5`（导出 XML，可导入达芬奇 / Premiere / Final Cut）。

> **Mac 第一次双击提示「无法打开 / 来自身份不明的开发者」怎么办？**
> 打开**访达（Finder）**，找到 `Start/Mac.command` → **右键（或按住 Control 点击）→ 选「打开」→ 弹窗里再点「打开」**。放行这一次，以后双击就正常了。
> 若提示「没有权限执行」，打开「终端」输入 `chmod +x `（注意后面有个空格），把 `Mac.command` 拖进终端窗口，按回车后再双击即可。

#### 🎞️ 用剪映专业版 Jianying Pro（中国大陆桌面版）

1. **先在剪映里把草稿建好、把素材拉到主视频轨**（素材放在哪个文件夹、哪块盘都无所谓，程序按时间线上绑定的素材路径读）。
2. 双击 **`Start/Mac.command`**（Windows 双击 **`Start/Windows.bat`**）：
   - 选 **`2`（剪映专业版）** 回车；
   - **第一次用先选 `1. 先试运行`**：只生成 CSV 报告，不改草稿，也不需要关剪映。确认报告里能读到你的陀螺仪数据后，再选 **`2. 正式粗剪`**；
   - 程序会按最近修改时间自动列出草稿：**直接回车剪最近那个，输入序号（如 `2`）回车剪指定那个，或者把草稿文件夹拖进窗口回车**；
   - **草稿在别的盘 / 自定义目录没自动列出来？** 直接把它的草稿文件夹（或装着所有草稿的总文件夹，如 `JianyingPro Drafts`）拖进窗口回车即可——程序会自动列出里面的草稿供你挑，并**记住这个位置**（保存在 `~/.gyro_roughcut.json`），下次不用再拖。窗口里按 `D` 打开默认草稿目录、`V` 打开外置硬盘目录、`S` 查看「怎么在剪映里查草稿位置」的图文步骤、`Q` 返回；
   - 正式写回前会请你确认（输入 `y`）。剪映如果开着，会问你是否帮你完全退出剪映；写完后会自动帮你重新打开剪映。
   - 万一写回后效果不满意：再双击运行选 `2` → `3. 还原草稿`，就能一键把草稿撤回写回前的样子（见下文「剪映草稿写坏了怎么还原」）。

> **自动识别草稿的顺序（任何电脑通用）**：默认草稿目录 → 剪映自己的草稿索引 `root_meta_info.json` 和 `draft_folder_mappings.json`（自动带出外置硬盘/改位置后的草稿）→ 你曾经拖入并记住的目录（`~/.gyro_roughcut.json`）→ 已挂载外置硬盘常见目录 → 环境变量 `JIANYING_DRAFT_ROOTS` 或 `--draft-root`。同时兼容 `draft_content.json` 和 `draft_info.json` 两种主文件，只处理草稿的**主时间线**（也可拖入某个 `Timelines/<id>` 子目录处理指定那条时间线），**绝不覆盖同一草稿下其他时间线的内容**。

> **剪映兼容性重要提醒**：剪映草稿加密格式只在 **macOS 剪映专业版 12.1.0** 实测通过（海外版 **CapCut 国际版格式不保证兼容**）。**Windows 版剪映和其他版本均未实测验证**——所以第一次请务必先选「1. 先试运行」。解不开时程序会直接提示失败并退出，**不会改动你的原草稿**。如果你的版本能成功跑通，欢迎到 [Issues](https://github.com/249859849-droid/gyro-roughcut/issues) 报个版本号造福大家！

---

## 不同拍法，它会怎么处理？

| 拍法 / 情况 | 判定类别 | 处理结果 |
|---|---|---|
| **稳定器运镜**（首选场景） | `motion` 运镜保留 | 掐掉起手走位、调构图和落幅收镜（默认头收 0.6s、尾收 0.5s），**一条素材只留最顺的一个主段**（目标 2–6 秒） |
| **三脚架 / 定机位** | `static` 定机位 | 自动取**中段最平稳的 4–6 秒**，去掉碰机器的前后片段 |
| **手持拍摄偏抖、甩镜多** | `shaky_review` 需人工复核 | 保守留最稳的一小段（约 1.5–2.8 秒），在 CSV 报告里标注提醒你人工看一眼 |
| **无陀螺仪 / 非索尼 / 转码丢轨 / 部分机型 4K120 无样本** | `no_gyro` 无陀螺仪 | **严格保持原长不裁**，绝不乱剪 |
| **文件找不到 / 素材本身不足 2 秒** | `missing_file` / `too_short` | 保持原样不动 |

- **一镜一主段**：程序不会把一条 30 秒素材拆成三四条碎段，而是挑出最顺的那一段，时间线干干净净。
- **以时间线为准**：只处理你时间线上已经摆好的素材，不会乱扫你硬盘上其他文件夹。

### 索尼 `rtmd` 兼容机型列表

与 [Gyroflow Sony 支持列表](https://docs.gyroflow.xyz/app/getting-started/supported-cameras/sony) 记录范围一致：

- **作者真机实测**：Sony α7S III（A7S3）
- **原生写入 `rtmd` 的索尼机型**：α1、α7 IV、α7C / α7C II / α7CR、α7S III、α7R V、α9 III；FX3、FX6、FX9、FX30；ZV-E1、ZV-E10 / ZV-E10 II、ZV-1 / ZV-1 II / ZV-1F、a6700；RX0 II、RX100 VII、HXR-NX800

（除 A7S III 外其他机型未在作者手上逐台实测，理论上 `rtmd` 轨一致即可用，欢迎反馈机型与命中率。部分机型在 4K120 模式下只写 `rtmd` 空壳、无运动样本，会被安全跳过。）

### 和 Gyroflow 增稳是什么关系？

**不冲突，先粗剪再增稳最省钱省时间。**
- 稳定器 / [Gyroflow](https://gyroflow.xyz/) 解决「画面晃不晃」；GyroRoughCut 解决「哪几秒值得留」。本工具不做增稳。
- 推荐流程：粗剪（40 秒砍掉七八成废片）→ 只对留下的精华片段跑 Gyroflow 增稳 → 增稳要处理的素材量直接少一大半。

---

## 环境要求

| 组件 | 要求 | 说明 |
|---|---|---|
| Python | ≥ 3.9 | Mac / Windows 均可 |
| Python 包 | `numpy`、`pycryptodome`（仅剪映需要） | 首次运行时窗口会询问并自动安装 |
| DaVinci Resolve | 18–21（实测 21.2.2） | 官方 `DaVinciResolveScript` 接口，无需插件；需开「外部脚本使用：本地」 |
| 剪映专业版 | **macOS 12.1.0（实测）** | 中国大陆桌面版；Windows 及其他版本未实测，请先试运行 |

---

## 进阶：命令行参数与调参（不想看可跳过）

日常双击 `Start` 就够了。需要写批处理脚本或微调参数时，可以直接调 `src/` 下的入口（命令行加 `--lang en` 输出英文提示和英文 CSV；不加时按系统语言自动判断）：

<details>
<summary><b>点击展开命令行参数与实战调参表</b></summary>

### 达芬奇（`src/gyro_roughcut.py`）

```bash
# 只出 CSV 报告，不改达芬奇
python3 src/gyro_roughcut.py --dry-run

# 自动备份后初剪当前时间线（默认）
python3 src/gyro_roughcut.py --mode trim_backup

# 新建紧凑排列的初剪时间线（原时间线不动）
python3 src/gyro_roughcut.py --mode new_compact

# 复制当前时间线并在副本上裁短（保留 BGM 对齐与原间距）
python3 src/gyro_roughcut.py --mode inplace_copy

# 只导出 FCP7 XML（可导入达芬奇 / Premiere Pro / Final Cut Pro）
python3 src/gyro_roughcut.py --xml-only

# 不连达芬奇，直接扫素材文件夹出报告 / XML（加 --lang en 用英文界面与报告名）
python3 src/gyro_roughcut.py --folder /素材文件夹路径 --dry-run --lang en
python3 src/gyro_roughcut.py --folder /素材文件夹路径 --xml-only --lang en
```

**防二次裁切保护**：如果检测到时间线大部分片段已经离开素材原始首尾（说明剪过了），写入模式默认拦截并退出（退出码 `3`），防止越剪越短。重剪请切回未剪的原始备份时间线。

如自动探测不到达芬奇接口，可手动设置环境变量：

| 系统 | `RESOLVE_SCRIPT_API` | `RESOLVE_SCRIPT_LIB` |
|---|---|---|
| macOS | `/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting` | `/Applications/DaVinci Resolve/DaVinci Resolve.app/Contents/Libraries/Fusion/fusionscript.so` |
| Windows | `C:\Program Files\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting` | `C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll` |
| Linux | `/opt/resolve/Developer/Scripting` | `/opt/resolve/libs/fusionscript.so` |

### 剪映（`src/jianying_gyro_roughcut.py`）

```bash
python3 src/jianying_gyro_roughcut.py --list                          # 列出可读取的草稿（最多 30 条）
python3 src/jianying_gyro_roughcut.py --index 2 --dry-run             # 按序号试运行（只出报告）
python3 src/jianying_gyro_roughcut.py "草稿名" --apply                # 按名称写回（需先完全退出剪映）
python3 src/jianying_gyro_roughcut.py /路径/草稿文件夹 --apply --lang en
```

草稿在自定义位置/外接盘时，程序会自动读取剪映草稿索引和常见外置盘目录；仍找不到可直接传路径、用 `--draft-root` 指定总目录，或设置 `JIANYING_DRAFT_ROOTS`（多目录用 `:` / `;` 分隔）。

### 参数表与实战配方

| 参数 | 默认 | 含义 |
|---|---|---|
| `--lead-in` | `0.6` | 开始运镜后入点往里收的秒数 |
| `--tail-out` | `0.5` | 运镜结束前出点提前的秒数 |
| `--max-len` | `6.0` | 运镜单段最长保留秒数（不影响三脚架定机位的 4–6s） |
| `--min-len` | `2.0` | 候选运镜段最短保留秒数 |
| `--thr-in` | `2.2` | 进入运镜的净角速度阈值（°/s） |
| `--thr-out` | `1.5` | 退出运镜的净角速度阈值（°/s） |
| `--workers` | `2` | 并行读取陀螺仪线程数 |
| `--track` | `1` | 达芬奇处理的视频轨道号（`1` = V1） |

先试效果请加 `--dry-run`，满意后去掉 `--dry-run` 再正式写入：

| 场景 | 典型问题 | 建议参数 | 说明 |
|---|---|---|---|
| **稳定器慢推 / 慢摇** | 云台推得柔，默认阈值易漏判 | `--thr-in 1.5 --thr-out 1.0 --lead-in 0.4 --tail-out 0.4` | 调低门槛，让慢推被识别为完整运镜块 |
| **活动跟拍 / 快速转场** | 起步加减速多，只想留最顺的一段 | `--max-len 4.5 --lead-in 0.7 --tail-out 0.5` | 每条素材本就只出一个主段，此参数让这段更紧 |
| **手持甩镜明显** | 起幅落幅手不稳 | `--lead-in 0.9 --tail-out 0.7` | 两头多掐一点，保住最稳中段 |
| **三脚架定机位嫌太长** | 默认 4–6s 想缩短 | 修改 `src/roughcut_decision.py` 中 `DEFAULTS` 的 `static_min_len` / `static_max_len` | 定机位长度由这两个内置值决定，不受 `--max-len` 控制 |

</details>

CSV 报告默认保存在**桌面**（UTF-8 带 BOM，用 Excel 双击直接打开不乱码）。脱敏样例见 [`examples/sample_report.csv`](examples/sample_report.csv)。

---

## 剪映草稿写坏了怎么还原？（一键撤回）

程序每次正式写回剪映前，都会把**本次处理的那条时间线所属的全部镜像文件**自动备份到草稿根目录下的 `.gyro_backup` 文件夹（其他时间线完全不动），并记录一份备份清单。

### 最简单：在菜单里一键还原（推荐，不用自己改文件名）

1. 双击 `Start/Mac.command`（Windows 双击 `Start/Windows.bat`）→ 选 **`2`（剪映专业版）**。
2. 在剪映菜单里选 **`3. 还原草稿：从之前的自动备份恢复`**。
3. 像平时一样选择要还原的那个草稿，然后程序会列出它的历史备份（如新到旧排列的时间），**选一个序号回车**。
4. 如果剪映开着，菜单会帮你完全退出剪映；确认（输入 `y`）后，程序会**一次性把全部镜像文件按原名精确还原**（覆盖前还会把当前状态另存一份到 `.gyro_backup/before_restore_*` 以防万一），并在完成后重新打开剪映。

手动命令行方式（进阶）：

```bash
# 预览草稿可还原的备份列表（只读，不改文件）
python3 src/jianying_gyro_roughcut.py --index 2 --restore

# 还原最近一次备份（写回前请完全退出剪映；--apply 才会真正执行）
python3 src/jianying_gyro_roughcut.py --index 2 --restore --apply

# 还原指定时间戳的备份
python3 src/jianying_gyro_roughcut.py "草稿名" --restore 20261228_093000 --apply
```

<details>
<summary><b>手动文件覆盖还原（备用，不推荐）——点击展开</b></summary>

如果哪天不用菜单、只想手动拷文件：最准的办法是直接打开 `.gyro_backup/manifest_<时间戳>.json`，照里面的 `"backup"` → `"target"` 一一对应覆盖。`.gyro_backup` 里每个文件按「草稿相对路径里的 `/` 换成 `_` + `.<时间戳>.bak`」命名（以 `draft_content.json` 格式、主时间线 ID 为 `<id>` 为例）：

| `.gyro_backup` 里的备份文件名 | 覆盖回草稿文件夹里的位置 |
|---|---|
| `draft_content.json.<时间戳>.bak` | `draft_content.json` |
| `draft_content.json.bak.<时间戳>.bak` | `draft_content.json.bak` |
| `template-2.tmp.<时间戳>.bak` | `template-2.tmp` |
| `Timelines_<id>_draft_content.json.<时间戳>.bak` | `Timelines/<id>/draft_content.json`（仅限 `id` 匹配的当前时间线目录） |
| `Timelines_<id>_template-2.tmp.<时间戳>.bak` | `Timelines/<id>/template-2.tmp` |

若草稿使用的是 `draft_info.json` 主文件，对应镜像名换成 `draft_info.json`、`draft_info.json.bak` 即可。**手动还原前必须完全退出剪映**，且要把本次时间戳该时间线的所有镜像备份**一起还原**（只还原其中一个文件，会被同一条时间线剩下没还原的旧镜像反覆盖回去！）。用上面菜单的一键还原就不会有这个问题。
</details>

> **隐私提醒**：`.gyro_backup` 里还有一份 `.plain.json` 明文草稿副本，包含你的素材路径和工程信息。**提 Issue 或发给别人看时，请勿上传整个 `.gyro_backup` 文件夹。**

---

## 目录结构

```
.
├── Start/                         # 👈 用户只需打开这个文件夹：双击即用
│   ├── Mac.command                # macOS 双击入口（进入中英文菜单）
│   └── Windows.bat                # Windows 双击入口（进入中英文菜单）
├── src/                           # 程序内部代码（普通用户不用打开）
│   ├── menu.py                    # 统一交互菜单（中英文）
│   ├── gyro_roughcut.py           # 达芬奇直连 / 文件夹扫描 / FCP7 XML
│   ├── jianying_gyro_roughcut.py  # 剪映草稿粗剪
│   ├── rtmd_gyro.py               # 索尼 rtmd 陀螺仪只读解析
│   ├── roughcut_decision.py       # 出入点判定算法
│   ├── gyro_i18n.py               # 中英文翻译辅助
│   └── jianying_draft_crypto.py   # 剪映草稿本地加解密
├── docs/                          # 详细说明 / FAQ / 支持说明（中英双语）
├── examples/                      # 脱敏示例报告
├── README.md                      # 首页说明：中文在前 + 英文在后
├── README.zh-CN.md                # 纯中文版 README
└── README.en.md                   # 纯英文版 English README
```

**开发者想扩展到非索尼相机？** 只需把其他品牌的陀螺仪数据解析出来（例如用 [telemetry-parser](https://github.com/AdrianEddy/telemetry-parser) 解 GoPro GPMF / DJI `djmd`），把角速度数组喂给 `src/roughcut_decision.py`，后面的判定与输出层都不用改。欢迎 PR，详见 [.github/CONTRIBUTING.md](.github/CONTRIBUTING.md)。

---

## 常见问题速查（[完整 FAQ →](docs/FAQ.md)）

- **Q：要装达芬奇插件、联网或买 AI 会员吗？**
  都不用。纯本地 Python 程序，用达芬奇官方自带接口或读写剪映本地草稿，离线可复现。
- **Q：会改原视频文件吗？**
  不会。视频文件全程只读，不转码、不渲染、不生成代理文件。
- **Q：我已经用稳定器了，画面很稳，还需要它吗？**
  需要。**稳定器素材恰恰是它最准的场景**——陀螺仪曲线只剩干净的「开始转—平稳运镜—停下」，比手持更好找准起止点。稳定器不会帮你省掉前 8 秒走位。
- **Q：和 auto-editor / LosslessCut 有什么区别？**
  它们按声音大小或画面变化切；本工具按**相机物理角速度**切，不受现场嘈杂人声和光线变化影响。

---

## 支持这个项目

完全免费开源（MIT），不收费、不锁功能、不加水印。如果它帮你省下了熬夜拉入出点的时间：

- ⭐ 点个 **Star**，让更多用索尼拍活动 / Vlog 的朋友搜到它；
- 🧪 在 [Issues](https://github.com/249859849-droid/gyro-roughcut/issues) 留下「相机型号 + 分辨率帧率 + 命中率」，真实的兼容反馈同样非常宝贵；
- ☕ 想请作者喝杯咖啡、补贴开发烧掉的 Token 算力费（纯自愿）：首选 **[爱发电主页](https://afdian.com/a/gyro_roughcut)**（6.6 元/月「请我喝杯咖啡」、19.9 元/月「更新通知 + 优先答疑」，也可以自选金额单次赞助）；不想走平台的话，微信赞赏码单独放在**压缩包根目录的 `donate-wechat.png`**（仓库根目录也有同名文件）——解压后直接双击这张图片即可扫码。不打赏随便用、随便改。

## License

[MIT](LICENSE)

免责声明：请只在你拥有或获授权处理的素材和草稿上使用本工具。剪映草稿格式为非公开实现，可能随软件更新变化；写回前请确认程序已生成 `.gyro_backup` 备份（或先试运行）。

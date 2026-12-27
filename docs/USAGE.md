# 详细使用说明

[简体中文](USAGE.md) | [English Usage Guide](USAGE.en.md) · [← 返回中文 README](../README.zh-CN.md) · [English README](../README.md)

## 0. 三句话原理

1. 索尼等机型在拍视频时会把 **2000Hz 三轴角速度 + 加速度计**写进 MP4 的 `rtmd` 元数据轨。
2. 本程序只用 `os.pread` 读这条轨，不解码视频画面，算出每条素材"主运镜块"的起止时间，再按经验往内收 `0.6s` / 提前 `0.5s`。
3. 把算出的入出点直接写进剪辑软件的时间线，原素材一个字节都不改。

> **关于测试机型与通用性**：作者实测用的是索尼 **A7S III（α7S III）**，115 条素材命中率 115/115。但算法判断的是陀螺仪角速度与抖动，不是特定机型的画质参数——**只要你的相机带陀螺仪记录，都可以拿来跑一跑试试**。目前解析器原生支持索尼 `rtmd` 格式（机型列表见 README），无有效陀螺仪数据的片段会严格保持原长不裁。

---

## 1. 环境准备

```bash
python3 --version          # >= 3.9（Windows 找不到 python3 可用 py -3）
python3 -m pip install -r requirements.txt
```

- **DaVinci Resolve 18–21**：偏好设置 → 常规 → 外部脚本使用 → 选「本地」，保持 Resolve 打开并载入项目（首次改完建议重启达芬奇）。**不需要安装任何插件**。
- **剪映专业版 12.1.0（macOS）**：无需插件，直接读写本地草稿。先 `--dry-run` 确认能解密你的草稿，再 `--apply`。指中国大陆桌面版剪映专业版，海外版 CapCut 国际版桌面端草稿加密格式不保证一致。

---

## 1.5 中英文切换（给外国朋友或英文系统用）

- 默认中文（表头、文件名、提示全中文，老用户习惯不变）。
- 加 `--lang en` 后：帮助文档、进度提示、报错说明、CSV 文件名与表头、判定依据全部输出英文。
- 也可以设置环境变量 `export GYRO_LANG=en` 固定英文输出，英文 macOS/Linux 系统会自动识别为英文。

---

## 2. DaVinci Resolve 使用流程

### 推荐：先预览报告，再自动备份并初剪

```bash
# 步骤 1：只读分析，桌面生成 CSV 报告，不动时间线
python3 gyro_roughcut.py --dry-run

# 步骤 2：自动备份当前时间线到媒体池（命名为 xxx_原始备份_时分秒(未剪)），再裁当前时间线
python3 gyro_roughcut.py --mode trim_backup
```

如果运行第二次被拦截（错误码 3），说明这条时间线已经剪过了。切回媒体池里的原始备份时间线再跑，避免越剪越短（确认要继续可显式加 `--yes`）。

### 其他模式

| 命令 | 效果 |
|---|---|
| `--mode new_compact --yes` | 新建紧凑排列的初剪时间线，原时间线完全不动 |
| `--mode inplace_copy --yes` | 复制时间线后在副本上原位裁短，保留原时间线位置，适合有 BGM 对齐的项目 |
| `--mode inplace --yes` | 直接在原时间线上原地裁短（不建新备份时间线，需 `--yes` 确认） |
| `--xml-only` | 只导出桌面上的 FCP7 xmeml（中文模式 `陀螺仪初剪_时间.xml`，英文模式对应英文名），可导入 Resolve / Premiere Pro / Final Cut Pro |

### 不打开达芬奇也能跑

```bash
python3 gyro_roughcut.py --folder /path/to/footage --dry-run
python3 gyro_roughcut.py --folder /path/to/footage --xml-only
```

### macOS / Windows 双击入口

- 中文启动器：`launchers/macOS/` 下 01–05 对应达芬奇五种常用模式，双击即可；Windows 对应 `launchers/Windows/` 的 `.bat`。首次运行若缺依赖会询问输入 `y` 自动安装。
- 纯英文启动器：在 `launchers/en/macOS/` 和 `launchers/en/Windows/` 下，文件名全英文，双击后自动以英文模式运行。
- macOS 首次双击 `.command` 若提示无法验证开发者，右键文件 →「打开」→ 弹窗里再点「打开」即可放行。

---

## 3. 剪映专业版使用流程

### 关键原则：以时间线绑定为准

素材可以放在文件夹 A、文件夹 B、不同硬盘，命名任意，导入顺序任意。你只需要把它们拖到剪映主时间线上，程序会读取每个片段 `material_id` 对应的绝对路径，各自读陀螺仪。

### 操作步骤

1. 把素材拖到剪映主时间线并保存草稿。
2. **完全退出剪映**（不退出会被其内存状态覆盖写回结果；双击 `06_剪映_按时间线粗剪(不增稳).command` 会自动询问并退出/重开）。
3. 预览报告（支持按草稿名、按 `--index` 序号）：

```bash
python3 jianying_gyro_roughcut.py --list
python3 jianying_gyro_roughcut.py "草稿名" --dry-run
python3 jianying_gyro_roughcut.py --index 2 --dry-run
```

4. 确认结果后写回：

```bash
python3 jianying_gyro_roughcut.py "草稿名" --apply
# 或按 --list 的序号：
python3 jianying_gyro_roughcut.py --index 2 --apply
```

5. 打开剪映，进入该草稿，时间线主视频轨已按入出点裁好并紧凑排列（其他视频轨不动）。

### 草稿路径找不到？

程序会搜索系统默认草稿目录（也支持 `JIANYING_DRAFT_ROOTS` 环境变量自动识别剪映和 CapCut 目录）。如果草稿在外接盘或自定义位置：

```bash
export JIANYING_DRAFT_ROOTS="/Volumes/MyDrive/Drafts:/另一个/草稿目录"
python3 jianying_gyro_roughcut.py --list
```

在 macOS 上直接传草稿文件夹路径给脚本最稳（注意：把文件夹直接拖到 Finder 里的 `.command` 图标上并不会把路径传进脚本，请把路径粘贴到终端命令行或启动器的输入提示里）：

```bash
python3 jianying_gyro_roughcut.py "/Volumes/MyDrive/草稿文件夹" --apply
```

### 备份与还原

写回前会在草稿目录下生成 `.gyro_backup/`，包含：
- `draft_content.json.<时间戳>.enc.bak`（原加密文件）
- `draft_content.<时间戳>.plain.json`（解密后的明文，方便检查）
- 时间线全部镜像的原件备份

要还原，先完全退出剪映，再把 `.enc.bak` 覆盖回 `draft_content.json` 及 `Timelines/*/draft_content.json` 等对应镜像即可。

---

## 4. 读懂 CSV 报告

| 列（中文模式） | 说明 |
|---|---|
| 陀螺仪入点(秒) / 出点(秒) 或 新源入点帧/出点帧 | 在原素材中的保留区间 |
| 保留时长 / 新片段时长(s) | 出点 − 入点 |
| 类别 / 判定类别 | `motion` 运镜块；`static` 定机位；`shaky_review` 需复核；`no_gyro` 无陀螺仪保持原长；其余见 FAQ |
| 判定依据 | 运镜块区间、净角速度、抖动值等数值依据 |
| 数据来源（剪映报告） | `陀螺仪` = 应用了陀螺仪裁切；`rtmd轨无运动数据(未裁)` / `无rtmd/文件不存在` = 严格保持原长 |

用 `--lang en` 时上述列名与类别标签自动变为英文（如 `Category`, `Decision reason`, `Motion (kept)`, `No gyro data (untrimmed)` 等）。CSV 已带 UTF-8 BOM，Excel 直接双击打开不乱码。

---

## 5. 调参建议

| 现象 | 调整 |
|---|---|
| 起手/收尾还带抖动 | 增大 `--lead-in 0.9`、`--tail-out 0.8` |
| 切得太碎、每段太短 | 减小 `--thr-in 1.8`、减小 `--min-len 1.5` |
| 慢速运镜没识别到 | 降低 `--thr-in 1.5 --thr-out 1.0` |
| 单段太长想更紧凑 | 减小 `--max-len 4.0` |
| 想改三脚架定机位保留长度 | 定机位长度由 `roughcut_decision.py` 的 `static_min_len`（默认 4s）/`static_max_len`（默认 6s）控制 |

其他参数在 `roughcut_decision.py` 的 `DEFAULTS` 里集中定义，可按需改源码。

---

## 6. 与增稳工具配合

本工具不做增稳。如需真·IMU 增稳：

1. 先用本工具粗剪，得到入出点和时间线；
2. 用 [Gyroflow](https://gyroflow.xyz/) 对保留片段做稳定（它原生支持 Sony `rtmd`），或用 Sony Catalyst Browse 官方插件在 Resolve 内稳定。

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

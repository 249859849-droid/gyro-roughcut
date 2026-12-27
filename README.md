# GyroRoughCut

![GyroRoughCut banner](docs/banner.svg)

**用相机机内陀螺仪数据自动找入出点，直接写回 DaVinci Resolve / 剪映时间线。只读元数据、零渲染、零重编码、零 AI 依赖。**

> 不解码一帧画面，不生成一个临时视频。115 条 4K 素材分析只需约 30–50 秒，原片完全不动。

---

## 它解决什么问题

手持拍摄的素材里，真正能用的是"开始稳定运镜 → 运镜结束"那几秒。人工一条条找入出点是粗剪里最枯燥的活。

本工具直接读视频文件里内嵌的 **Sony `rtmd` 2000Hz 三轴角速度数据**，用角速度与帧内抖动判定主运镜块，自动往内收边距，再把结果写进剪辑软件的时间线：

| 环节 | 做法 |
|---|---|
| 数据来源 | MP4 内嵌 `rtmd` 轨（只读 `os.pread`，不解码像素） |
| 判定逻辑 | 0.5s 净角速度 + 0.2s 平滑 + 抖动离散度 + 桥接合并，取每条素材的主运镜块 |
| 输出 | 直接修改时间线片段的入出点并紧凑排列；同步导出逐条 CSV 判定依据 |
| 渲染 | **无**。不转码、不生成代理、不增稳 |

实测（115 条 Sony A7S3 素材，59.94fps）：**2225.80s → 500.19s（22.5%）**，115/115 命中陀螺仪，纯元数据读取 27–48 秒。

如果你想要的是**真·IMU 增稳**（而不是粗剪），请用 [Gyroflow](https://gyroflow.xyz/)；本工具只负责找入出点，两者不冲突，可先用本工具粗剪再对保留片段做增稳。

---

## 特性

- **零渲染**：不解码视频、不重编码、不占磁盘；原素材只读。
- **不依赖 AI / MCP / 插件**：纯 Python + NumPy，离线运行，可复现。
- **以时间线为准**：剪映版读取时间线上已绑定素材的绝对路径，素材分散在任意文件夹、顺序任意都能跑。
- **安全回退**：无陀螺仪数据、文件缺失、或该模式未记录运动数据的片段保持原长，并在 CSV 报告中单独标注。
- **可解释**：CSV 里逐条给出入点、出点、判定类别和数值依据（净转速、抖动值、运镜块区间）。
- **参数可调**：入点内收、出点提前、单段最长/最短、触发阈值全部命令行可调。
- **自动备份**：写回前备份原草稿（含明文副本与时间线全部镜像），一键还原。

---

## 支持的相机

目前解析的是 **Sony MP4 `rtmd` 轨中的角速度包**，适用于索尼带机内陀螺仪记录的机型（与 [Gyroflow Sony 支持列表](https://docs.gyroflow.xyz/app/getting-started/supported-cameras/sony) 一致）：

- α1、α7 IV、α7C / α7C II / α7CR、α7S III、α7R V、α9 III
- FX3、FX6、FX9、FX30
- ZV-E1、ZV-E10 / ZV-E10 II、ZV-1 / ZV-1 II / ZV-1F、a6700
- RX0 II、RX100 VII、HXR-NX800

**重要限制**：
- 不是"A7S3 专用"，但也**不支持 GoPro / DJI / Insta360 / Canon**（它们用 GPMF / djmd / CRM 等不同格式）。想扩展全品牌，可把 `rtmd_gyro.py` 换成 [telemetry-parser](https://github.com/AdrianEddy/telemetry-parser) 作为数据层，后续算法与输出层无需改动。
- 部分索尼机型在 **4K/120fps** 等模式下会写入 `rtmd` 轨但不写运动数据。此类文件会被安全识别为"无陀螺仪"并保持原长，不会误裁。

---

## 环境要求

| 组件 | 要求 | 说明 |
|---|---|---|
| Python | ≥ 3.9 | macOS / Windows / Linux |
| Python 包 | `numpy>=1.20` | `sliding_window_view` 所需 |
| 剪映直写版额外依赖 | `pycryptodome` | 仅 `jianying_gyro_roughcut.py` 需要 |
| DaVinci Resolve | **18–21**（开发实测 21.2.2） | 需开启「偏好设置 → 常规 → 外部脚本使用：本地」；使用官方 `DaVinciResolveScript` 接口，**不需要装任何插件** |
| 剪映专业版 | **12.1.0（macOS，实测）** | 直接读写本地草稿；其他版本加密格式可能不同，请先 `--dry-run` 验证 |

剪映草稿加密格式属于非公开实现，**不承诺跨版本兼容**；若你的版本解不开，请提 Issue 并附上版本号，或改用官方 OTIOZ 通道导入预先算好的入出点。

---

## 安装

```bash
git clone https://github.com/249859849-droid/gyro-roughcut.git
cd gyro-roughcut
python3 -m pip install -r requirements.txt
```

macOS 用户可直接双击 `launchers/macOS/` 里的 `.command`；Windows 用户双击 `launchers/Windows/` 里的 `.bat`。首次运行会检查依赖并给出安装提示。

---

## 快速开始

### 路线 A：DaVinci Resolve（官方接口，最稳）

1. 把带陀螺仪的素材拖到 DaVinci 时间线，打开该项目。
2. 开启 Resolve 的本地外部脚本权限，保持 Resolve 运行。
3. 双击对应启动器，或命令行运行：

```bash
# 只出 CSV 报告，完全不动时间线（建议先跑这个）
python3 gyro_roughcut.py --dry-run

# 自动备份当前时间线后，直接裁当前时间线（推荐）
python3 gyro_roughcut.py --mode trim_backup

# 新建一条紧凑排列的初剪时间线，完全不动原时间线
python3 gyro_roughcut.py --mode new_compact --yes

# 只导出 FCP7 xmeml，可导入 Resolve / Premiere / FCP
python3 gyro_roughcut.py --xml-only

# 不连达芬奇，直接扫素材文件夹出报告
python3 gyro_roughcut.py --folder /path/to/footage --dry-run
```

如果脚本连不上 Resolve，可显式指定官方接口路径：

```bash
export RESOLVE_SCRIPT_API="/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting"
export RESOLVE_SCRIPT_LIB="/Applications/DaVinci Resolve/DaVinci Resolve.app/Contents/Libraries/Fusion/fusionscript.so"
```

Windows：`RESOLVE_SCRIPT_LIB="C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll"`；Linux：`/opt/resolve/libs/fusionscript.so`。

### 路线 B：剪映专业版（以时间线绑定素材为准）

1. 素材可以分散在文件夹 A、B、不同盘，按自己的习惯拖到剪映主时间线。
2. **完全退出剪映**（避免内存中的旧状态写回覆盖结果）。
3. 运行（macOS 可直接双击 `launchers/macOS/06_剪映_按时间线粗剪(不增稳).command`，会自动退出/重开剪映）：

```bash
# 列出可处理草稿
python3 jianying_gyro_roughcut.py --list

# 先 dry-run，只出 CSV 报告
python3 jianying_gyro_roughcut.py "草稿名" --dry-run

# 写回草稿（自动备份全部镜像）
python3 jianying_gyro_roughcut.py "草稿名" --apply
```

草稿不在默认目录时，指定路径或设置环境变量：

```bash
python3 jianying_gyro_roughcut.py /path/to/草稿文件夹 --apply
export JIANYING_DRAFT_ROOTS="/Volumes/MyDrive/Drafts:/另一个/草稿目录"
```

写回后打开剪映即是粗剪好的时间线。还原：把草稿目录 `.gyro_backup/` 里的 `draft_content.json.<时间戳>.enc.bak` 覆盖回 `draft_content.json`（以及 `Timelines/` 下的同名镜像）即可。

---

## 参数调节

两个入口共用同一套判定参数，按需调整：

| 参数 | 默认 | 含义 |
|---|---|---|
| `--lead-in` | `0.6` | 开始运镜后再往里收的秒数（避开起手抖动） |
| `--tail-out` | `0.5` | 运镜结束前提前收的秒数 |
| `--max-len` | `6.0` | 单段最长保留秒数 |
| `--min-len` | `2.0` | 低于此长度的候选不单独保留 |
| `--thr-in` | `2.2` | 进入运镜的净角速度阈值（deg/s） |
| `--thr-out` | `1.5` | 退出运镜的净角速度阈值（deg/s） |

手抖多/运镜慢的素材可适当降低 `--thr-in`；想更紧凑可增大 `--lead-in`。

---

## 输出示例

见 [`examples/sample_report.csv`](examples/sample_report.csv)。每行包含序号、素材名、路径、陀螺仪入点/出点、保留时长、判定类别、判定依据、数据来源和源帧率。

---

## 目录结构

```
.
├── gyro_roughcut.py            # 主程序（DaVinci 直连 / 文件夹扫描 / FCP7 XML）
├── rtmd_gyro.py                # Sony rtmd 陀螺仪只读解析
├── roughcut_decision.py        # 一镜一主段决策器
├── jianying_gyro_roughcut.py   # 剪映时间线粗剪（脱敏 + 跨平台）
├── jianying_draft_crypto.py    # 剪映草稿离线加解密 + 回环自检
├── launchers/macOS/            # macOS 双击启动器
├── launchers/Windows/          # Windows 双击启动器
├── docs/                       # 详细使用说明、FAQ、打赏说明、Release 说明
└── examples/                   # 脱敏示例报告
```

---

## FAQ

**Q：需要装 DaVinci / 剪映插件吗？需要联网或调用 AI 吗？**
都不需要。DaVinci 版调用软件自带的官方 Python Scripting API；剪映版直接读写本地草稿文件。全程离线、确定性算法，无网络请求、无 AI 服务。

**Q：会改原素材吗？**
不会。素材全程以只读方式打开，只用 `os.pread` 读 MP4 索引和元数据包，不写入、不转码、不生成临时视频。

**Q：所有素材都能用吗？**
只有带机内陀螺仪记录的素材才生效。无 `rtmd` 或无运动数据的片段保持原长并在报告中标注，绝不误裁。

**Q：剪映写回后打不开 / 被还原了怎么办？**
先确认写回时剪映已完全退出，且所有草稿镜像都已同步（脚本会自动处理 12.1.0 的 5 处镜像）。出现任何异常，用 `.gyro_backup/` 内的备份一键回滚，并到 Issues 反馈你的剪映版本与系统。

**Q：和 auto-editor / LosslessCut 有什么区别？**
它们基于音频响度或画面变化切点；本工具基于相机物理姿态（角速度），所以切的是"运镜开始/结束"，不依赖现场声音和光线。

---

## 支持这个项目

本项目免费开源（MIT），不收费、不锁功能。如果它帮你省下了几个小时，可以随意请我喝杯咖啡：

- GitHub Sponsors：在仓库右上角点 **Sponsor**（若已开通）
- 爱发电 / Buy Me a Coffee / 微信赞赏：见 [`docs/SPONSOR.md`](docs/SPONSOR.md)

不打赏也完全可以放心用，欢迎 Star、提 Issue 或分享你的素材测试结果。

---

## License

[MIT](LICENSE)

免责声明：本工具仅用于处理你本人拥有或已获授权的视频素材与本地草稿。剪映草稿加密格式为非公开实现，作者不对剪辑软件版本更新导致的变化、或由此产生的草稿异常承担责任；写回前请务必确认备份已生成。

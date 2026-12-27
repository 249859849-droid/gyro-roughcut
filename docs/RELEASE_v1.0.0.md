# v1.0.0 Release Notes

首个公开版本。

## 新增

- **Sony `rtmd` 陀螺仪只读解析**（`rtmd_gyro.py`）：纯 `os.pread` 读取 MP4 索引与元数据包，不解码画面，支持任意时间区间读取。
- **一镜一主段决策器**（`roughcut_decision.py`）：0.5s 净角速度 + 0.2s 平滑 + 帧内抖动离散度 + 短停顿桥接，自动往内收边距。
- **DaVinci Resolve 直连**（`gyro_roughcut.py`）：通过官方 `DaVinciResolveScript` 实现 5 种模式（备份后原地裁、新建紧凑时间线、复制副本原位裁、只出报告、导出 FCP7 XML），以及不连软件的文件夹扫描模式。
- **剪映时间线粗剪**（`jianying_gyro_roughcut.py` + `jianying_draft_crypto.py`）：以时间线上绑定素材为唯一依据，离线解密草稿、读各素材陀螺仪、写回出入点并紧凑排列；自动备份原草稿与全部镜像，写回后回环校验。
- **双击启动器**：`launchers/macOS/`（6 个）、`launchers/Windows/`（2 个）。
- **逐条 CSV 报告**：给出入点、出点、保留时长、判定类别与数值依据。

## 实测数据

- 115 条 Sony A7S3 素材（59.94fps）：115/115 命中陀螺仪，2225.80s → 500.19s（22.5%），纯元数据读取 27–48 秒。
- 零渲染、零重编码、原素材只读，无临时视频文件。

## 环境

- Python ≥ 3.9，numpy ≥ 1.20；剪映直写版另需 pycryptodome。
- DaVinci Resolve 18–21（实测 21.2.2），开启本地外部脚本；无需插件。
- 剪映专业版 12.1.0（macOS，实测）；其他版本请先 `--dry-run`。

## 已知限制

- 仅解析 Sony `rtmd` 格式，暂不支持 GoPro GPMF / DJI djmd / Insta360 / Canon。
- Sony 4K/120fps 等不记录运动数据的模式会自动跳过并保持原长。
- 剪映草稿加密格式为非公开实现，不承诺跨版本兼容。

# 详细使用说明

## 0. 三句话原理

1. 索尼等机型在拍视频时会把 **2000Hz 三轴角速度 + 加速度计**写进 MP4 的 `rtmd` 元数据轨。
2. 本程序只用 `os.pread` 读这条轨，不解码视频画面，算出每条素材"主运镜块"的起止时间，再按经验往内收 `0.6s` / 提前 `0.5s`。
3. 把算出的入出点直接写进剪辑软件的时间线，原素材一个字节都不改。

---

## 1. 环境准备

```bash
python3 --version          # >= 3.9
python3 -m pip install -r requirements.txt
```

- **DaVinci Resolve 18–21**：偏好设置 → 常规 → 外部脚本使用 → 选「本地」，保持 Resolve 打开并载入项目。**不需要安装任何插件**。
- **剪映专业版 12.1.0（macOS）**：无需插件，直接读写本地草稿。先 `--dry-run` 确认能解密你的草稿，再 `--apply`。

---

## 2. DaVinci Resolve 使用流程

### 推荐：先预览报告，再自动备份并初剪

```bash
# 步骤 1：只读分析，桌面生成 CSV 报告，不动时间线
python3 gyro_roughcut.py --dry-run

# 步骤 2：自动备份当前时间线到媒体池（命名为 xxx_原始备份_时分秒(未剪)），再裁当前时间线
python3 gyro_roughcut.py --mode trim_backup
```

如果运行第二次被拦截（错误码 3），说明这条时间线已经剪过了。切回媒体池里的原始备份时间线再跑，避免越剪越短。

### 其他三种模式

| 命令 | 效果 |
|---|---|
| `--mode new_compact --yes` | 新建紧凑排列的初剪时间线，原时间线完全不动 |
| `--mode inplace_copy --yes` | 复制时间线后在副本上原位裁短，保留原时间线位置，适合有 BGM 对齐的项目 |
| `--xml-only` | 只导出 `~/Desktop/陀螺仪初剪_时分秒.xml`（FCP7 xmeml），可导入 Resolve / Premiere / FCP |

### 不打开达芬奇也能跑

```bash
python3 gyro_roughcut.py --folder /path/to/footage --dry-run
python3 gyro_roughcut.py --folder /path/to/footage --xml-only
```

### macOS 双击入口

`launchers/macOS/` 下 01–05 对应以上五种模式，双击即可，窗口会显示执行结果与错误码含义。

---

## 3. 剪映专业版使用流程

### 关键原则：以时间线绑定为准

素材可以放在文件夹 A、文件夹 B、不同硬盘，命名任意，导入顺序任意。你只需要把它们拖到剪映主时间线上，程序会读取每个片段 `material_id` 对应的绝对路径，各自读陀螺仪。

### 操作步骤

1. 把素材拖到剪映主时间线并保存草稿。
2. **完全退出剪映**（不退出会被其内存状态覆盖写回结果；双击 `06_剪映_按时间线粗剪(不增稳).command` 会自动询问并退出/重开）。
3. 预览报告：

```bash
python3 jianying_gyro_roughcut.py --list
python3 jianying_gyro_roughcut.py "草稿名" --dry-run
```

4. 确认结果后写回：

```bash
python3 jianying_gyro_roughcut.py "草稿名" --apply
```

5. 打开剪映，进入该草稿，时间线已按入出点裁好并紧凑排列。

### 草稿路径找不到？

程序会搜索系统默认草稿目录。如果草稿在外接盘或自定义位置：

```bash
export JIANYING_DRAFT_ROOTS="/Volumes/MyDrive/Drafts:/另一个/草稿目录"
python3 jianying_gyro_roughcut.py --list
```

也可以直接把草稿文件夹拖到 `06_剪映_按时间线粗剪(不增稳).command` 图标上，或命令行直接传路径。

### 备份与还原

写回前会在草稿目录下生成 `.gyro_backup/`，包含：
- `draft_content.json.<时间戳>.enc.bak`（原加密文件）
- `draft_content.<时间戳>.plain.json`（解密后的明文，方便检查）
- 时间线全部镜像的原件备份

要还原，把 `.enc.bak` 覆盖回 `draft_content.json` 及 `Timelines/*/draft_content.json` 等镜像即可。

---

## 4. 读懂 CSV 报告

| 列 | 说明 |
|---|---|
| 陀螺仪入点(秒) / 出点(秒) | 在原素材中的保留区间 |
| 保留时长(秒) | 出点 − 入点 |
| 判定类别 | `motion` 运镜块；`static` 定机位；其他见 `docs/FAQ.md` |
| 判定依据 | 运镜块区间、净角速度、抖动值等数值依据 |
| 数据来源 | `陀螺仪` = 命中；`无rtmd/文件不存在` = 保持原长 |

---

## 5. 调参建议

| 现象 | 调整 |
|---|---|
| 起手/收尾还带抖动 | 增大 `--lead-in 0.9`、`--tail-out 0.8` |
| 切得太碎、每段太短 | 减小 `--thr-in 1.8`、减小 `--min-len 1.5` |
| 慢速运镜没识别到 | 降低 `--thr-in 1.5 --thr-out 1.0` |
| 单段太长想更紧凑 | 减小 `--max-len 4.0` |
| reaction / 讲话类素材不想裁 | 保持默认或加大 `--min-len`，对定机位素材会按 `static_min_len`/`static_max_len` 处理 |

参数在 `roughcut_decision.py` 的 `DEFAULTS` 里集中定义，可按需改源码。

---

## 6. 与增稳工具配合

本工具不做增稳。如需真·IMU 增稳：

1. 先用本工具粗剪，得到入出点 CSV；
2. 用 [Gyroflow](https://gyroflow.xyz/) 对保留片段做稳定（它原生支持 Sony `rtmd`）；
3. 或用 Sony Catalyst Browse 官方插件在 Resolve 内稳定。

这样只渲染真正需要的素材，比全片先稳再剪省大量时间。

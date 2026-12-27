# Contributing / 贡献指南

[English](#contributing) | [中文](#中文贡献指南)

## Contributing

Issues, pull requests, and camera compatibility reports are very welcome — English and Chinese are both fine in issues and PRs!

### Before submitting a PR

- Keep the core pipeline **100% offline, zero-rendering, and read-only on original media files**.
- Do not introduce AI/cloud network calls or commercial proprietary SDK dependencies.
- If you add a new Python dependency, update `requirements.txt` accordingly and explain why.
- Keep the **Chinese and English behavior in sync** (`gyro_i18n.py` `T(...)` helper). Do not break the default Chinese CSV headers/output, and verify `--lang en` produces clean English messages.
- If modifying Jianying draft handling, preserve the **backup + all-mirror sync + round-trip verification** logic.
- Before pushing, sanity check syntax and dry-run behavior:
  ```bash
  python3 -m py_compile gyro_roughcut.py jianying_gyro_roughcut.py roughcut_decision.py gyro_i18n.py
  python3 gyro_roughcut.py --lang en --help
  ```

### Most valuable camera compatibility reports

- Camera model + resolution / frame rate (e.g. `4K59.94`, `1080p120`, `4K120` S&Q)
- Whether an `rtmd` track exists and whether it contains real angular-rate samples
- Gyro hit categories (`motion` / `static` / `shaky_review` / `no_gyro`) and how they compared with what you expected (attach a few anonymized CSV rows)

---

## 中文贡献指南

欢迎提 Issue、PR 与素材兼容性反馈（中英文都可以）。

### 提 PR 前

- 保持核心算法纯离线、零渲染、原素材只读。
- 不要引入 AI / 云端网络请求 / 商业 SDK 依赖。
- 新增外部依赖请同步更新 `requirements.txt`。
- 新增界面文字请用 `gyro_i18n.py` 的 `T("中文", "English")` 做双语，保证默认中文体验不破坏、`--lang en` 输出干净英文。
- 涉及剪映草稿格式时，请先确认不影响已有的备份、全镜像同步与回环自检逻辑。
- 提交前跑一下语法检查与 `--help`：
  ```bash
  python3 -m py_compile gyro_roughcut.py jianying_gyro_roughcut.py roughcut_decision.py gyro_i18n.py
  python3 gyro_roughcut.py --lang en --help
  ```

### 兼容性反馈最有价值的信息

- 相机型号 + 分辨率/帧率（例如 4K60 / 4K120 / 1080p120）
- 是否有 `rtmd` 轨以及是否含真实运动数据
- 判定结果与期望差异（附脱敏 CSV 行）

---

## Disclaimer / 免责

仅处理你本人拥有或已获授权的视频与草稿；提交 Issue 时请自行脱敏个人路径、项目名与草稿内容。
Only process footage and projects you own or are authorized to edit; please anonymize personal paths, project names, and draft contents when posting in Issues.

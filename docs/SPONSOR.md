# 支持这个项目

GyroRoughCut 以 MIT 协议完全免费开源，功能不设付费墙。如果你用它省下了几个小时，欢迎随缘打赏；不打赏也完全不影响使用。

## 推荐开通顺序（国内作者）

| 渠道 | 适合谁 | 开通要点 | 是否放进 `.github/FUNDING.yml` |
|---|---|---|---|
| **GitHub Sponsors** | 有外币收款能力（PayPal / 银行卡） | 账号 Settings → Billing → Set up GitHub Sponsors，需实名与收款资料；GitHub 对赞助不抽成 | 支持，字段 `github: [你的用户名]` |
| **爱发电** | 国内用户为主，人民币收款 | afdian.com 注册 → 创建创作者页 → 设月捐/单次打赏档位 → 复制主页链接 | 支持，字段 `custom: ["https://afdian.com/a/你的ID"]` |
| **Buy Me a Coffee** | 海外用户、想放一个咖啡按钮 | buymeacoffee.com 注册 → 设单杯金额 → 复制链接 | 支持，字段 `buy_me_a_coffee: 你的ID` |
| **微信/支付宝赞赏码** | 直接收红包 | 生成收款码图片放 `docs/images/`；**GitHub 公开展示个人收款码有隐私风险**，建议只放在爱发电/个人主页，或打码/用昵称 | 不建议直接放个人码 |

最优组合：**爱发电（主）+ Buy Me a Coffee（辅）**，都不支持时再考虑 GitHub Sponsors。这两个都不需要企业资质，个人身份证即可开通，国内访问也顺畅。

## 配置方法

1. 开通至少一个打赏页，拿到链接或 ID。
2. 编辑仓库根目录 `.github/FUNDING.yml`，把 `#` 注释和占位符换成真实值：

```yaml
github: [你的GitHub用户名]
custom: ["https://afdian.com/a/你的ID"]
buy_me_a_coffee: 你的ID
```

3. 提交后，仓库右侧会出现 **Sponsor** 按钮；README 中的打赏段落也会自动生效。
4. 把真实链接替换 `README.md` 和本文件里的占位说明。

## README 打赏文案（可直接替换）

```markdown
## 支持这个项目

本项目免费开源（MIT），不收费、不锁功能。如果它帮你省下了几个小时，
可以随缘请我喝杯咖啡：[爱发电](链接) · [Buy Me a Coffee](链接) · [GitHub Sponsors](链接)。

不打赏也完全可以放心用，Star、Issue 和素材测试结果同样是对项目最好的支持。
```

## 打赏页文案（可直接贴到爱发电 / Buy Me a Coffee）

> 关于 GyroRoughCut：一个用相机机内陀螺仪（Sony rtmd）自动找入出点的开源粗剪工具，直接写回 DaVinci Resolve / 剪映时间线，零渲染、零重编码、不依赖 AI，115 条素材 30–50 秒算完，原片只读。
>
> 项目完全免费、MIT 开源，所有功能无付费门槛。如果它帮你省下了手动找入出点的时间，欢迎随缘支持一下，用于后续维护、适配新版本剪辑软件与更多相机机型。不打赏也欢迎 Star、提 Issue 或分享使用反馈。

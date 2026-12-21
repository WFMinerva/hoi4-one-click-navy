# 一键建设海军 / One-Click Navy Builder

> 项目总入口（状态快照、待办、目录地图、阅读顺序）见 [AGENTS.md](AGENTS.md)；本文件负责：对外功能说明、安装方法与稳定性口径。

[![Steam Workshop](https://img.shields.io/badge/Steam-Workshop-1b2838?logo=steam&logoColor=white)](https://steamcommunity.com/sharedfiles/filedetails/?id=3765832437)

《一键建设海军》是面向《钢铁雄心 IV》单人沙盒玩法的玩家专用海军决议 MOD。它允许玩家立即获得预设舰队或舰艇，同时尽量不修改原版流程、AI、国策和无关国家。

当前稳定版本为 **v6.4.1**，适配 **Hearts of Iron IV 1.20.x**，需要 **Man the Guns**。

v6.4.1 修复中国、中共和满洲固定舰队的航母配机不足。建议新开局。更新前请备份旧档，已领取的舰队不会自动补机。为保留旧档识别，游戏内名称仍显示 v6.4，目录仍用 v63。实际版本见 descriptor.mod 的 version 字段。

v6.4 起，当执行国就是设计参考国本体时（英国点英驱、意大利点意巡、德国点德潜），交付舰船改用该国原版自有预设（按开始日期分档），不再使用 OCNB 通用设计；科技授予与其余国家路径不变。

## 功能内容

国家专属内容：

- 中华民国（CHI）：现代化北洋水师、北洋水师纪念舰队；
- 中华人民共和国（PRC）：人民海军、现代化主力舰队；
- 满洲国（MAN）：日式预设舰队。

全国家通用内容：

- 英国风格先进驱逐舰，每次 10 艘；
- 意大利风格先进轻巡洋舰，每次 10 艘；
- 德国 XXI 型先进潜艇，每次 10 艘。

通用决议仅供玩家使用，要求执行国控制至少一个海军基地。科技、舰船预设和生成舰船均归执行国；设计参考国不会因此获得科技、预设或舰船。

## 安装

仓库中的可加载源码位于 [`src/one_click_navy_builder_v63`](src/one_click_navy_builder_v63)，启动文件为 [`src/one_click_navy_builder_v63.mod`](src/one_click_navy_builder_v63.mod)。

手动安装时，将这两个项目复制到 HOI4 用户 MOD 目录：

```text
Documents/Paradox Interactive/Hearts of Iron IV/mod/
├─ one_click_navy_builder_v63/
└─ one_click_navy_builder_v63.mod
```

也可以直接使用 [Steam Workshop 版本](https://steamcommunity.com/sharedfiles/filedetails/?id=3765832437)。

## 稳定性口径

- v6.4.1 [实测与旧档边界](docs/BASELINE.md)，正式 ZIP SHA-256 为 `8b6c68ab89eca415ae5fc2bafbc0206a8d80fe8db6acb36928515db3671750f3`。

- v6.4 的强国本体自有预设交付已由用户实机确认（1936/1939 英国、意大利、德国本体及匈牙利、非本体回归）；最近测试启动的 `error.log` 为空（日志确认，仅覆盖该次启动）；
- v6.4 正式包 SHA-256：`501ee95a0c7bfe96b2b337a0fec22dcf004407c10e2d279b58d687c6334176a1`（2026-07-27 起由 `tools/build_release.py` 确定性打包并重记；此前手工打包的哈希 `280d5375…` 作废，两包内容同为 v6.4 基线 809 文件）；
- v6.3 正式包 SHA-256：`0c8a0dabf950912f8d6c91695f059dac6f4531a0cb00990c84cd8e8def4a96b6`；
- 三类通用舰艇的首批与后续批次已由用户实机确认可生成；
- 当前主要实机回归国家为匈牙利，尚未逐国验证所有玩家国家；
- 外国固定港口生成后可能被拆成多个预备舰队，这是已接受限制；
- 每类通用舰艇预置 256 批，不是数学意义上的无限；
- v6.3 稳定确认后没有另行提交一组最终空白日志，因此不宣称"v6.3 最终日志为空"。

详细证据与维护纪律见：

- [稳定基线记录](docs/BASELINE.md)
- [开发与自动验证](docs/DEVELOPMENT.md)
- [项目经验与问题解决手册](docs/PROJECT_EXPERIENCE.zh-CN.md)
- [v6.3 完整交接单（历史归档）](docs/archive/V6.3_HANDOVER.zh-CN.md)
- [发布前静态自检报告（历史归档）](docs/archive/V6.3_STATIC_VALIDATION.zh-CN.md)

## 开发

`main` 只保存稳定基线。新功能从独立分支开发，通过静态检查、日志检查和实机验收后再合并。生成器架构已建立并与基线逐字节等价；schema v3 将批次数、每批舰数和固定 OOB 执行国定义在各舰艇 family 内，为不同规模的新舰种保留扩展点。下一步计划开发日本先进战列舰；美国先进航母及舰载机绑定仍属于高风险后续功能。

## English

**One-Click Navy Builder** is a player-only naval decision mod for Hearts of Iron IV single-player sandbox play. It lets you instantly receive pre-designed fleets and ships through decisions, while leaving the vanilla flow, AI, national focuses and unrelated countries untouched. Current stable version: **v6.4.1**, for **HOI4 1.20.x**, requires **Man the Guns**.

Version 6.4.1 fixes underfilled carriers in CHI, PRC and MAN fixed fleets. Existing fleets are unchanged. Back up saves and start a new game for full complements. The in-game name retains v6.4 for save recognition.

- Country-specific fleets: CHI (modernized Beiyang Fleet, Beiyang memorial fleet), PRC (People's Navy, modernized capital fleet), MAN (Japanese-style preset fleet);
- Universal decisions (repeatable, 0 PP, AI-blocked): advanced British-style destroyers, Italian-style light cruisers and German Type XXI submarines, 10 ships per execution;
- Technologies, ship presets and delivered ships belong to the executing country; design-reference countries gain nothing. Since v6.4, when the executing country IS the reference power (UK/Italy/Germany), deliveries use that country's own vanilla presets instead.

Install via the [Steam Workshop](https://steamcommunity.com/sharedfiles/filedetails/?id=3765832437) or copy `src/one_click_navy_builder_v63` and `src/one_click_navy_builder_v63.mod` into your HOI4 `mod/` folder.

## 许可证

本作品采用 [CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/deed.zh-hans) 许可（署名-非商业性使用-禁止演绎），全文见 [LICENSE](LICENSE)。

作者：**HAPPYADONG**

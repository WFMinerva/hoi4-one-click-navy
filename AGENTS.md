# AGENTS.md — 项目总入口

任何 AI（或新接手的维护者）从本文件开始。本文件提供：项目定位、状态快照、待办清单、目录地图、通用规则和推荐阅读顺序。

## 项目定位

《一键建设海军 / One-Click Navy Builder》是《钢铁雄心 IV》（HOI4）的单人沙盒海军决议 MOD：玩家通过专用决议立即获得预设舰队或舰艇，不追求平衡成本，但尽量不修改原版流程、AI、国策和无关国家。仅供玩家使用，AI 不可执行。

## 当前状态快照

> 快照日期：**2026-12-21**。接手时请先核对 [README.md](README.md)、[docs/BASELINE.md](docs/BASELINE.md) 和 `git log`/`git status`，确认本节没有过期；如有出入，以基线记录和 git 实际状态为准。

- 稳定版本：**v6.4.1**（标签 `v6.4.1`），适配 HOI4 **1.20.\***，需要 DLC **Man the Guns**；
- `src/` 是冻结的 v6.4.1 发布基线，与生成器输出逐字节一致，受 `tests/baseline.sha256` + `tools/validate.py` + GitHub Actions 保护；
- 工坊物品 `3765832437`。v6.4.1 经代理实测，用户本次免本人试玩并明确批准稳定转正。仅限本次，后续仍按原规则验收。游戏内显示名保留 v6.4，核版看 version 和包摘要。
- v6.4.1 正式包 SHA-256：`8b6c68ab89eca415ae5fc2bafbc0206a8d80fe8db6acb36928515db3671750f3`（由 `tools/build_release.py` 确定性打包；zip 在仓库根目录，已被 .gitignore 排除，不入库）；
- 稳定分支：`main`（唯一稳定基线分支）；历史功能分支 `codex/v6.4-architecture`、`codex/v6.4-own-preset-ships` 已合并。

### 状态职责

- 本文件负责当前工作状态、待办和授权边界；`docs/BASELINE.md` 负责稳定版本、发布物和验收证据；`project.json` 负责机器可读版本、路径和包哈希。
- `docs/archive/`、旧交接单和故障记录只保存历史，不得覆盖上述现行入口。Git 实际状态与文档不一致时，先将差异标为“待验证”，不得自行改写稳定基准。
- 结论统一使用 `docs/TESTING.md` 的证据等级。HEAD、CI 通过和生成器等价都不能单独把一个版本变成稳定基准。

## 当前待办（按优先级）

1. **日本先进战列舰**：每次 4 艘，固定日本代表港口，科技和预设归执行国，日本本体不获得内容；先用 HUN 实测首批和第二批。建议先于航母开发（技术风险更低）。
2. **美国先进航母**（最高风险）：舰载机联队绑定是未解决的技术难点；必须先做单舰原型，验证"动态生成航母后舰载机实际上舰并满载"，不得以国家库存飞机冒充。见 [docs/PROJECT_EXPERIENCE.zh-CN.md](docs/PROJECT_EXPERIENCE.zh-CN.md) §4.11。
3. **其他国家逐国实机回归**：通用决议面向所有玩家国家，目前主要实机验收国只有匈牙利；出现特定国家问题时以当前基线为底稿做最小修复，不重构已通过的匈牙利路径。
4. **生成器接管 `src/`**（2026-07-28 更新）：768 个批次 OOB、通用决议文件和通用本地化文件均已能字节级重建；决议文件已由生成器实际产出（v6.4），OOB 与本地化文件尚未接管 `src/`。数据 schema v3 已把批次数、每批舰数和固定 OOB 执行国下沉到 family，现有输出不变。接管闸门见 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)。

## 目录地图

| 条目 | 是什么 | 能不能动 |
| --- | --- | --- |
| `.git/`、`.github/` | git 仓库与 CI（`validate.yml`，push/PR 时运行 `tools/validate.py`） | CI 配置谨慎改；禁止强推、重写历史、删 tag |
| `AGENTS.md` | 本文件，项目总入口 | 状态/待办/结构变化时同步更新 |
| `README.md` | 对外说明（功能、安装、稳定性口径） | 版本发布时更新，须反映当前稳定版 |
| `project.json` | 机器可读的项目元数据（版本、路径、包哈希） | 版本发布时随基线一起更新 |
| `LICENSE` | CC BY-NC-ND 4.0 许可证全文 | 不换许可证就不动 |
| `src/one_click_navy_builder_v63/` | 可被 HOI4 直接加载的 MOD 本体（808 个文件，含 768 个批次 OOB） | **冻结基线**：只能在功能分支上改，且须通过静态检查 + 用户实机验收 |
| `src/one_click_navy_builder_v63.mod` | 外部启动文件，与内部 `descriptor.mod` 元数据须保持一致 | 随版本发布更新 |
| `data/oob_families.json` | 通用舰艇家族的唯一数据源（schema v3），驱动三个生成器（OOB、决议、本地化）；`tools/oob_schema.py` 负责结构校验 | 新舰种时扩展；批次数、每批舰数和固定 OOB 执行国均为 family 级；注意英国家族的 `tech_indent_shallow` 是历史怪癖开关，新家族不得使用 |
| `tools/` | 生成器（`generate_*.py`）、等价比较（`compare_*.py`）、基线清单生成、静态校验（`validate.py`）、发布打包（`build_release.py`） | 可改；`_generated_*` 是临时输出目录，已被 gitignore，生成器不得写入 `src/` |
| `tests/baseline.sha256` | 冻结基线的逐文件 SHA-256 清单 | **只在用户实机验收并宣布新稳定版后**，才能用 `tools/generate_baseline_manifest.py` 重新生成 |
| `docs/` | 基线、开发、测试、架构、经验文档；`docs/archive/` 为历史文档 | 可更新；过时内容就地更新并标注日期，历史文档移入 archive |
| 根目录 `一键建设海军_..._v6.4.1_正式版.zip` | v6.4.1 正式发布包 | 不入库（.gitignore），发布时重新打包 |

## 通用规则

### 构建与测试

本 MOD 没有编译步骤，验证全部靠静态检查和实机测试：

```powershell
python tools/self_test.py           # 检查器金丝雀：干净 fixture 通过，注入故障必须被拦截
python tools/validate.py            # 基线比对、元数据一致、花括号、批次数量、本地化 BOM 等
python tools/generate_oob.py; python tools/compare_oob.py              # 生成器等价：768 个批次 OOB
python tools/generate_decisions.py; python tools/compare_decisions.py  # 生成器等价：通用决议文件
python tools/generate_localisation.py; python tools/compare_localisation.py  # 生成器等价：通用本地化
```

CI（GitHub Actions）在每次 push 和 PR 时运行以上全部检查。CI 通过只代表**静态确认**，不能替代 HOI4 实机测试；结论分级（静态/日志/实机/稳定基准/已接受限制/未覆盖）见 [docs/TESTING.md](docs/TESTING.md)。

### 提交前注意

- 先 `git diff` 和检查未跟踪文件；不提交日志、存档、缓存、个人路径、正式包 zip；
- 结论必须按证据分级标注，不得把"没看到问题"写成"彻底修复"；
- 提交信息沿用仓库现有风格（英文祈使短句，如 `Record v6.4 Steam Workshop update`）；文档和注释用中文；
- 新功能用独立分支 + Pull Request，不在 `main` 上直接开发玩法；合并前须通过静态检查、日志检查和用户实机验收。

### 不能乱动的文件

- `src/`：冻结的 v6.4.1 基线，任何玩法修改只能在功能分支上进行；
- `tests/baseline.sha256`：见目录地图；
- 本地化 YML：UTF-8 BOM、每个键只占一个物理行（游戏内换行用 `\n`）；
- 已稳定运行的 OOB 文件：不为"编码统一"或格式整齐做装饰性改写；
- 外部 `.mod` 与内部 `descriptor.mod` 的版本字段必须同步；`supported_version` 填游戏版本（`1.20.*`），不是 MOD 版本。

### 授权边界

未经用户明确授权：不创建 GitHub Release、不修改 Steam 工坊内容、不强制推送、不重写历史、不删除标签。git 提交等变更操作须先征得用户同意。

## 推荐阅读顺序

接手后按此顺序阅读，读完前 5 份即可开始工作：

1. 本文件（`AGENTS.md`）— 总入口；
2. [README.md](README.md) — 功能、安装与稳定性口径；
3. [docs/BASELINE.md](docs/BASELINE.md) — 当前基线是什么、证据是什么、冻结边界在哪；
4. [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) — 验证命令、生成器、发布与工坊上传流程；
5. [docs/PROJECT_EXPERIENCE.zh-CN.md](docs/PROJECT_EXPERIENCE.zh-CN.md) — 经验与踩坑手册（改动玩法文件前必读）；
6. [docs/TESTING.md](docs/TESTING.md) — 结论分级与验收清单；
7. [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — 生成器架构与接管闸门；
8. （仅需要历史背景时）[docs/archive/](docs/archive/) — v6.3 时期交接单与静态自检报告。

## 不可违反的规则（仓库既有工作规则，原文保留）

1. Read `docs/BASELINE.md` and `docs/PROJECT_EXPERIENCE.zh-CN.md` before changing gameplay files.
2. Treat `src/` as the frozen v6.4.1 release baseline (byte-identical to generator output); update `tests/baseline.sha256` only after user-declared in-game acceptance.
3. Do not grant technologies, ship presets, or ships to a design-reference country.
4. Do not reintroduce bare `create_ship` for the verified Hungarian repeat-delivery paths.
5. Keep localisation values on one physical line; use `\n` for in-game line breaks.
6. Preserve UTF-8 BOM in localisation YML files and avoid cosmetic rewrites of stable OOB files.
7. Distinguish static checks, log evidence, user in-game confirmation, stable baselines, accepted limitations, and untested scope.
8. Do not claim that the final v6.3 logs were empty; no final blank log set was submitted after the user's stability confirmation.
9. Do not mix source or conclusions from other HOI4 mod projects into this repository.
10. Do not create GitHub Releases, modify Steam Workshop content, force-push, rewrite history, or delete tags without explicit user authorization.

# 开发流程

> 本文档是《一键建设海军》项目文档之一。总入口见根目录 [AGENTS.md](../AGENTS.md)；本文档负责：验证命令、生成器用法、基线清单纪律、发布与工坊上传流程。

## 环境

静态验证只需要 Python 3.10 或更高版本，不依赖第三方包。

在仓库根目录运行：

```powershell
python tools/self_test.py
python tools/validate.py
```

`self_test.py` 是检查器金丝雀，只在临时目录创建合成 fixture：干净样例必须通过，旧 schema、重复标识、基线漂移、缺失 BOM、花括号错误和三个等价比较器的字节漂移必须被拦截。修改 `validate.py`、`oob_schema.py` 或任一 `compare_*.py` 后先运行它；它不修改 `src/` 或 `tests/baseline.sha256`。

验证内容包括：

- `src/` 与当前基线清单（现为 v6.4.1）逐文件 SHA-256 比对；
- `.mod` 与 `descriptor.mod` 元数据一致；
- PDX 脚本花括号平衡；
- 三类通用舰艇各 256 批、每批 10 艘；
- 三个匈牙利分支继续使用固定 OOB，没有回退到 `create_ship`；
- 本地化 UTF-8 BOM、物理行格式和语言内重复键。

GitHub Actions 在每次 push 和 Pull Request 时运行同一检查。

## 生成器等价性检查

`data/oob_families.json`（schema_version 3）是通用舰艇家族的唯一数据源，同时驱动三个生成器：

```powershell
python tools/generate_oob.py; python tools/compare_oob.py
python tools/generate_decisions.py; python tools/compare_decisions.py
python tools/generate_localisation.py; python tools/compare_localisation.py
```

- `generate_oob.py` 按各 family 的 `delivery.batches` 和 `delivery.ships_per_batch` 重建固定港口批次 OOB；当前三类合计 768 个，`compare_oob.py` 证明其与基线逐字节一致；
- `generate_decisions.py` 重建 `universal_navy_builder_decisions.txt`（含 768 条交付分支），`compare_decisions.py` 比对其与基线的 SHA-256；
- `generate_localisation.py` 重建通用家族的中英文本地化 YML（UTF-8 BOM、单物理行），`compare_localisation.py` 比对其与基线的 SHA-256（2026-07-27 新增）。本地化存完整文案不做模板插值——`_tt` 中港口名/省份两语言嵌法不同，见 JSON 中 `localisation.note`。

三个生成器只写入 `tools/` 下的临时目录，不触碰 `src/`。其中 `tech_indent_shallow` 是冻结基线的英国家族历史怪癖开关（科技链缩进和遗留迁移块），不是通用功能，新家族不应使用。

schema v3 将交付参数下沉到每个 family 的 `delivery` 对象：`strategy`、`fixed_oob_executor_tag`、`batches`、`ships_per_batch`、`fallback_owner_tag` 和 `own_country`。`tools/oob_schema.py` 是读取和校验入口；生成器不兼容 schema v2，也不会静默套用全局默认值。

注意：三个 `generate_*.py` 都不支持 `--help`，第一个位置参数就是输出目录——传 `--help` 会在仓库根目录误建一个名为 `--help` 的输出目录（2026-07 实际踩过，已清理）。

## 生成器接管 src/ 的标准流程

v6.4 本体预设改动首次实战验证过的接管流程，后续一切生成器改动照此执行：

1. 改动 `data/` 数据或生成器模板前，先用当前生成器产出旧版（应与基线逐字节一致）并留存副本；
2. 完成改动后产出新版，`diff` 旧↔新逐条人工审阅，确认改动只落在目标语义区域；
3. 审阅无误后才用新文件覆盖 `src/` 对应文件；
4. 此时 `validate.py` 会因基线哈希不符而失败（仅被改文件一项），属开发期预期；
5. 用户实机验收并宣布稳定后，按"基线清单"一节刷新 `tests/baseline.sha256`，`compare_*.py` 恢复通过。

## 基线清单

`tests/baseline.sha256` 冻结当前稳定正式源码（现为 v6.4.1）。普通开发不得更新它。

只有用户已经实机验收并明确宣布新的稳定版本后，才可以运行：

```powershell
python tools/generate_baseline_manifest.py
```

运行后必须审阅源码差异、重新验证、更新版本文档和正式包 SHA-256。生成清单本身不能把测试版本变成稳定版本。

## 架构阶段

生成器已经建立并与基线逐字节等价，v6.4 的非 HUN 交付分支重构已由生成器产出并发布；schema v3 已在不改变任何生成输出的前提下把交付规模和固定 OOB 执行国改为 family 级参数（2026-07-28 更新）。后续顺序仍适用：

1. 从稳定文件提取结构化国家、港口、舰型和批次数据；
2. 生成到临时目录；
3. 与 v6.3 基线做逐文件或语义差异比较；
4. 证明等价后，才讨论由生成器接管相应文件；
5. 新舰种使用独立功能分支和最小原型，不与架构迁移混在一个提交中。

## 发布与工坊上传

v6.4.1 使用 Windows CPython 3.12.13 打包。保留原目录及显示名，按 project.json、双描述符版本及 ZIP 摘要核版。旧 VDF 指向历史暂存，不能直接复用。

正式包与工坊上传流程（以 v6.4 为例）：

1. 用户实机验收并宣布稳定后，更新版本字段（`.mod`、`descriptor.mod`、`project.json`），运行 `python tools/generate_baseline_manifest.py` 刷新基线；
2. 运行 `python tools/build_release.py` 确定性打包（输出固定为 `一键建设海军_One-Click_Navy_Builder_vX.Y_正式版.zip`，ZIP 不入库），把打印的包 SHA-256 补记到 `project.json`、README 和 `docs/BASELINE.md`；`--staging <目录>` 可同步 steamcmd 暂存目录；
3. 打标签 `vX.Y.Z` 并推送；
4. 工坊上传使用 steamcmd（装在 `F:\steamcmd`，配置 `F:\steamcmd\hoi4_ocnb_workshop.vdf`）：

```powershell
# 暂存内容 = src/one_click_navy_builder_v63 原样复制到 F:\steamcmd\workshop_content\
# 登录与 Steam Guard 由用户本人完成：
F:\steamcmd\steamcmd.exe +login <Steam用户名> +workshop_build_item F:\steamcmd\hoi4_ocnb_workshop.vdf +quit
```

上传前确认暂存目录与 `src/` 逐文件一致，并更新 VDF 里的 `changenote`。

### steamcmd 实操要点（2026-07-27 补充）

来源标注：【通用】= steamcmd/VDF 机制本身；【本项目】= 本仓库 v6.4 上传实测；【他项目】= 在其他 HOI4 MOD 项目实测，本项目尚未覆盖。

- 【他项目】VDF 加 `"title"`、`"description"` 字段可随更新一并改工坊标题和简介（不加则保持现状）；**标签**仍需在网页或 Steam 客户端物品页手动编辑；
- 【他项目】简介正文不能含 ASCII 双引号（会破坏 VDF 字符串配对），中文引号无影响；简介支持 Steam BBCode（`[h1]`、`[b]`、`[list]`、`[*]`、`[url]` 等）；
- 【他项目】只改简介或 changenote 而 MOD 内容不变时，日志显示 `No content change detected` 属正常，简介仍会随本次更新提交；
- 【通用】任何一步报错（如 `Failed to read preview file`）意味着**整个更新未生效**，修复后必须完整重跑；
- 【通用】changenote 只能追加、不能改历史；写错了只能在下一条 changenote 里更正；
- 【通用】VDF 路径统一用正斜杠（`F:/steamcmd/...`）：反斜杠加字母的序列（如 `\t`）可能被解析成转义字符。本项目 v6.4 上传时 VDF 曾用反斜杠且成功，但 2026-07-27 已改为正斜杠消除隐患；
- 【本项目】成功标志：输出 `Committing update...Success`；也可查 `F:\steamcmd\logs\workshop_log.txt`；
- 【通用】物品 ID 归属上传账号，换账号上传同一 ID 会失败。

## 证据要求

所有结论必须标注为静态确认、日志确认、实机确认、稳定基准、已接受限制或未覆盖。CI 通过只代表静态确认，不能替代 HOI4 实机测试。

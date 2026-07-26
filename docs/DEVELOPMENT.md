# 开发流程

## 环境

静态验证只需要 Python 3.10 或更高版本，不依赖第三方包。

在仓库根目录运行：

```powershell
python tools/validate.py
```

验证内容包括：

- `src/` 与 v6.3 基线清单逐文件 SHA-256 比对；
- `.mod` 与 `descriptor.mod` 元数据一致；
- PDX 脚本花括号平衡；
- 三类通用舰艇各 256 批、每批 10 艘；
- 三个匈牙利分支继续使用固定 OOB，没有回退到 `create_ship`；
- 本地化 UTF-8 BOM、物理行格式和语言内重复键。

GitHub Actions 在每次 push 和 Pull Request 时运行同一检查。

## 生成器等价性检查

`data/oob_families.json`（schema_version 2）是三类通用舰艇家族的唯一数据源，同时驱动两个生成器：

```powershell
python tools/generate_oob.py; python tools/compare_oob.py
python tools/generate_decisions.py; python tools/compare_decisions.py
```

- `generate_oob.py` 重建 768 个匈牙利固定港口批次 OOB，`compare_oob.py` 证明其与基线逐字节一致；
- `generate_decisions.py` 重建 `universal_navy_builder_decisions.txt`（含 768 条交付分支），`compare_decisions.py` 比对其与基线的 SHA-256。

两个生成器只写入 `tools/` 下的临时目录，不触碰 `src/`。其中 `tech_indent_shallow` 是冻结基线的英国家族历史怪癖开关（科技链缩进和遗留迁移块），不是通用功能，新家族不应使用。

## 基线清单

`tests/baseline.sha256` 冻结当前稳定正式源码（现为 v6.4）。普通开发不得更新它。

只有用户已经实机验收并明确宣布新的稳定版本后，才可以运行：

```powershell
python tools/generate_baseline_manifest.py
```

运行后必须审阅源码差异、重新验证、更新版本文档和正式包 SHA-256。生成清单本身不能把测试版本变成稳定版本。

## 架构阶段

当前分支只建立验证护栏，不改动 `src/`。后续顺序：

1. 从稳定文件提取结构化国家、港口、舰型和批次数据；
2. 生成到临时目录；
3. 与 v6.3 基线做逐文件或语义差异比较；
4. 证明等价后，才讨论由生成器接管相应文件；
5. 新舰种使用独立功能分支和最小原型，不与架构迁移混在一个提交中。

## 发布与工坊上传

正式包与工坊上传流程（以 v6.4 为例）：

1. 用户实机验收并宣布稳定后，更新版本字段（`.mod`、`descriptor.mod`、`project.json`），运行 `python tools/generate_baseline_manifest.py` 刷新基线；
2. 用 `src/` 打包 `一键建设海军_One-Click_Navy_Builder_vX.Y_正式版.zip`（ZIP 不入库），把包 SHA-256 补记到 `project.json`、README 和 `docs/BASELINE.md`；
3. 打标签 `vX.Y.Z` 并推送；
4. 工坊上传使用 steamcmd（装在 `F:\steamcmd`，配置 `F:\steamcmd\hoi4_ocnb_workshop.vdf`）：

```powershell
# 暂存内容 = src/one_click_navy_builder_v63 原样复制到 F:\steamcmd\workshop_content\
# 登录与 Steam Guard 由用户本人完成：
F:\steamcmd\steamcmd.exe +login <Steam用户名> +workshop_build_item F:\steamcmd\hoi4_ocnb_workshop.vdf +quit
```

上传前确认暂存目录与 `src/` 逐文件一致，并更新 VDF 里的 `changenote`。

## 证据要求

所有结论必须标注为静态确认、日志确认、实机确认、稳定基准、已接受限制或未覆盖。CI 通过只代表静态确认，不能替代 HOI4 实机测试。

# EpiSkills

> 导航系统 + 决策规则集——面向流行病与卫生统计的可验证科研助手

EpiSkills 把流行病与卫生统计专家的**判断力**做成可执行的 Skill，把**判断依据**做成可更新的知识库。它不替研究者做最终决定，但在"该用什么方法、这个结果可不可信、这么写会不会被质疑"这三个最耗时的判断点上，提供可追溯、可验证的协助。

## 设计原则

- **导航而非百科**：不做术语堆砌，只做"这个问题该查哪张卡、该用什么方法"的导航。
- **动静结合**：Skill（动，能力）负责编排与计算；知识库（静，内容）负责规则与指针。
- **不贪多贪全**：200 张决策卡 + 6 个场景包 + 6 个计算脚本，先把命中率和验证做到位。
- **数字可验证**：所有统计量由 R 脚本产出，模型只做编排与解释，绝不自行编造 p 值/HR/OR/CI。
- **更新可治理**：知识变更走"提议 → 审核 → 版本 bump → 回归 → 发布"门禁。
- **未成系统不发布**：决策卡扩展至约 200 张、经方法学审核前全部保持 draft（门槛由 skillguard 强制）。

## 目录

| 目录 | 职责 | 状态 |
|---|---|---|
| `skills/` | 动态能力层：意图路由、方法卡查询、确定性计算 | 4 个 Skill |
| `knowledge-base/` | 静态内容层：200 决策卡、锚点层、6 场景包、版本矩阵 | 已建成 |
| `schemas/` | MethodCard + Scenario 标准定义 | 已冻结 v0.1 |
| `benchmarks/` | EpiBench 200 个金标准任务 | 已建成 |
| `scripts/` | 8 个 R 脚本 + 14 个治理工具（校验/逻辑审核/评测/门禁/预警/锚点核验/胶囊/更新） | 已建成 |
| `docs/` | 设计文档、3 份端到端回放、方法学论文初稿 | 已建成 |
| `examples/` | 示例数据与脚本真实输出 | 已建成 |
| `knowledge-base/pending/` | **更新预留位**：新文献候选队列（编号预留 MC-201~400） | 常开 |
| `CHANGELOG.md` | 版本历史，每次增量更新留痕 | 常开 |

## 更新预留位（后续知识库与技能持续更新的入口）

本项目按"常青知识库"设计，后续会持续吸收新文献与新技能。预留结构如下：

| 预留位 | 位置 | 用途 |
|---|---|---|
| 候选队列 | `knowledge-base/pending/`（含条目模板） | 新文献/新指南先登记核验，不直接改现役卡 |
| 编号段 | MC-201 ~ MC-400 | `kb_update.py propose` 自动递增取号 |
| 下批 spec | `scripts/card_specs/batch7_next_TEMPLATE.py` | 复制为 batch7_next.py 填写已核验候选 |
| 技能扩展 | `skills/_template/` | 新 Skill 从模板起手，经 SkillGuard 门禁入册 |
| 变更留痕 | `CHANGELOG.md` + `reports/kb_update_log.jsonl` | 每次更新可追溯、可回滚 |
| 场景包 | `knowledge-base/scenarios/`（schema 已冻结） | 新场景包按 schema 扩展 |

完整流转规则见 `knowledge-base/pending/README.md`。

## 快速开始

### 校验与治理工具

```bash
python scripts/kb_sync.py --root . --check              # 知识库校验
python scripts/epibench_run.py --root .                 # 金标准回归
python scripts/skillguard.py --root .                   # 安全 + 方法学门禁 + 发布门槛
python scripts/test_compute.py                          # 计算脚本契约测试（含负向测试）
python scripts/researchradar.py --root .                # 依赖版本 / 知识时效预警
python scripts/kb_update.py scan                         # 知识库增量更新：状态扫描（只读）
python scripts/kb_update.py review --limit 20           # 列出待方法学审核的 draft 卡
python scripts/kb_update.py bump --card MC-200 --reason "审核通过"  # 版本升级 draft→review
python scripts/kb_update.py regress                     # 全量门禁回归
python scripts/kb_update.py publish                     # 发布门槛检查（不自动改状态）
python scripts/repropack.py pack --dir examples --manifest examples/repro_manifest.json --seed 20261207
python scripts/repropack.py verify --manifest examples/repro_manifest.json
python scripts/repropack.py run --manifest examples/repro_manifest.json --dir .
```

当前状态：**KB 0 错误 0 警告 | 逻辑审核 0 ERROR | EpiBench 200/200 PASS | SkillGuard 0 CRITICAL | 计算契约 7/7 PASS | Radar HIGH=4（3 个 CRAN 归档包待用户终端补装） | ReproPack 三命令实测通过**。

> **发布策略**：决策卡已扩至 200 张，全部 `draft`。达到数量门槛不等于可发布——
> 本轮完成逻辑审核与 320 条锚点真值检索（逐条续跑后真值命中 38 条），
> 发现 **7 条页码不符、33 条医学期刊引用疑似编造**，
> 详见 `docs/引用核对待修清单_20261207.md` 与 `docs/方法学审核与内容检索核对_20261207.md`。
> 在这些引用逐条修正 + 200 卡人工方法学审核完成前，不得 published。
> SkillGuard 已固化：带 `published` 卡且存在页码不符或真值核验率 <80% 时 CRITICAL 阻断。

### 计算脚本（数字唯一来源）

| 脚本 | 用途 | 对应卡 |
|---|---|---|
| `tte_audit.R` | 不朽时间偏倚审计 | MC-003 |
| `ph_diagnose.R` | Cox PH 假设诊断 | MC-008 |
| `survey_describe.R` | 复杂抽样加权描述 | MC-005 |
| `missing_profile.R` | 缺失数据画像 | MC-006 |

```bash
Rscript scripts/ph_diagnose.R --demo       # 用 survival::lung 真实数据演示
Rscript scripts/missing_profile.R --input your_data.csv --output result.json
```

脚本注册表见 `scripts/registry.yaml`，调用契约见 `skills/epi-compute/SKILL.md`。

### 端到端回放

- `docs/回放记录_不朽时间偏倚.md` — 偏倚识别链路
- `docs/回放记录_场景包路由.md` — 场景包导航链路
- `docs/回放记录_计算层端到端.md` — 提问 → 路由 → R 脚本 → 数字 → 人工确认全链路

## 架构一句话

```
Skill（动）→ 按需加载 → 知识库（静）→ 变更触发 → Schema + Bench + Guard（门禁）
                    ↓
              R 脚本（数字唯一来源）
```

## 相关项目

- `2026-11_epibulletin`（EpiStack）：聚合计数监测链，本项目的参考实现
- `2026-11_spatial-causal`：空间干扰估计量对比，本项目的金标准来源
- `what-if-cn`（外部）：因果推断中文技能，本项目引用而非重复

## 方法学论文

`docs/论文初稿_EpiSkills.md` — 初稿 v0.1，所有量化指标来自 `reports/` 真实运行输出。未发表、未经同行评议。

## 许可与状态

个人研发项目，v0.6 系统成型中。所有决策卡仍为 `draft`，按既定策略扩展至约 200 张成系统后再发布。详细进度见 `kanban.html`。

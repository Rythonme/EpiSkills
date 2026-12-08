# EpiSkills：一个面向流行病与卫生统计的“导航—决策—可验证”科研助手体系

**初稿 v0.1 · 2026-12-07 · 未发表**

> 作者：个人研发项目（WorkBuddy 辅助开发）
> 状态：**方法学初稿，决策卡全部为 draft（未发布）**。本文报告的所有量化指标均来自项目内 `reports/` 的真实运行输出，可复现；未做的验证（如真实数据因果估计、专家盲评）明确列为局限。
> 复现方式：见项目 `README.md` 的四条校验命令与 `docs/回放记录_*.md`。

---

## 摘要

**背景**：通用科研智能体技能库（如 anthropics/skills、academic-research-skills，数万 stars）覆盖广但缺乏流行病与卫生统计的方法学深度与可验证性；专科 R 包（TrialEmulation、surveyPrev 等）解决单点计算，却不提供研究设计判断与报告治理。研究者最耗时的环节是"该用什么方法、结果可不可信、这样写会不会被质疑"三类判断，现有工具链对此覆盖不足。

**方法**：我们提出 EpiSkills——一个"导航系统 + 决策规则集"体系，由三层构成：(1) 动态能力层（Agent Skill），负责意图路由、卡片加载与 R 脚本调用；(2) 静态内容层（Git 版本化的知识库），包含决策卡（MethodCard）、资源锚点、场景包与版本矩阵；(3) 门禁层（Schema + EpiBench 回归 + SkillGuard 安全审计 + 计算契约测试 + ResearchRadar 变更预警 + ReproPack 可复现胶囊）。核心设计约束：源文件是事实源、统计数字只能由 R 脚本产出、知识更新走"提议—审核—版本递增—回归—发布"流程。

**结果**：当前实现包含 21 张决策卡、30 个资源锚点、6 个场景包、21 个金标准任务、4 个确定性 R 计算脚本及 6 个 Python 工具。验证结果：知识库校验 0 错误 0 警告；EpiBench 21/21 通过（卡片命中率 100%、引用合规 100%、禁止声明 0%、要点可发现性 98.4%）；SkillGuard 0 CRITICAL / 0 WARNING；计算契约测试 7/7（含负向测试）；ResearchRadar 检出 15 个依赖包中 10 个本地未安装（HIGH 预警 14 条）；ReproPack 的 pack/verify/run 三命令实测通过，篡改检测有效。

**结论**：将领域判断力编码为可版本化、可回归、可审计的决策卡，并把数字产出严格限定在确定性脚本，可在不牺牲专业性的前提下为科研提供真实可用的助手能力。当前局限：全部决策卡仍为 draft，未经方法学专家评审与真实数据端到端因果估计验证；计划扩展至约 200 张卡形成系统后再发布。

**关键词**：Agent Skills；流行病学；卫生统计；可复现研究；因果推断；知识库治理

---

## 1 引言

科研智能体在 2025—2026 年快速普及。以 anthropics/skills（约 20 万 stars）、academic-research-skills（约 6 万 stars）、scientific-agent-skills（约 6 万 stars，含 177 个技能）为代表的通用技能库，覆盖了文献检索、写作、审稿等通用流程；AI-Scientist 等自主科研智能体则尝试端到端假设生成与验证。然而两个问题限制了它们在流行病与卫生统计场景的可用性。

**第一，方法学深度不足。** 通用技能库的统计能力停留在"logistic 还是 Cox"的基础层；而卫生统计的专业性体现在目标试验模拟、g-methods、双重稳健估计、时变暴露、竞争风险、空间因果、复杂抽样、小区域估计等 higher-order 方法。已有中文项目（如 what-if-cn）将《Causal Inference: What If》蒸馏为技能，但覆盖仍限于因果推断单一分支。

**第二，可验证性不足。** 2025 年文献报道幻觉引用约 14.7 万条；对 166 个技能的安全扫描发现 674 条发现（其中 28 条严重）。当智能体自由生成 p 值、OR、HR 或引用时，科研结论的可靠性无法保证。AstaBench 显示端到端科研任务完美完成率仅约 3%。

我们据此提出 EpiSkills，其核心主张不是"收录更多学科知识"，而是把知识库重新定义为**导航系统 + 决策规则集**：只保留做判断时必须的那一小块规则，其余用权威源指针锚定；并把统计数字的产出严格限定在确定性 R 脚本内。

---

## 2 系统设计

### 2.1 三层架构

```
研究者提问
   ↓
【动层 · Agent Skill】epi-route → epi-methodcard-query / epi-compute
   ↓ 按需加载 + 版本锚定
【静层 · 知识库】MethodCard × 21 / 锚点 × 30 / 场景包 × 6 / registry.yaml
   ↓ 变更触发
【门禁层】Schema + EpiBench + SkillGuard + ResearchRadar + ReproPack + 看板
```

- **动层（Skill）**：低频变更，SemVer 锁定。`epi-route` 负责意图路由与场景命中；`epi-methodcard-query` 负责加载决策卡并检查版本兼容；`epi-compute` 负责调用 R 脚本。
- **静层（知识库）**：高频更新，Git 版本化。决策卡是唯一原创内容层；锚点只存指针与摘要，不复制原文；场景包只存有序卡片 ID 与判断问题，不复制卡片内容。
- **门禁层**：每条知识变更必须通过格式校验、回归评测、安全审计与环境预警。

### 2.2 MethodCard 标准

每张决策卡限 800 字，采用九字段结构：ID/版本/状态、何时用、何时不用、关键假设、诊断方法、常见误用、R 实现锚点、引用锚点、更新日期。字数上限由 `kb_sync.py` 强制——开发中该门禁实际拦截了多次超限卡片（如 MC-009 首轮 851 字、MC-008 首轮 1125 字），迫使作者压缩而非放宽标准。

### 2.3 数字来源约束

系统铁律：**所有 p 值、HR、OR、CI、均值、比例只能由 R 脚本产出**。当前 4 个计算脚本：

| 脚本 | 功能 | 判定逻辑 |
|---|---|---|
| `tte_audit.R` | 不朽时间偏倚审计 | 检出治疗延迟起始、随访起点不一致等 → FAIL 时禁止报告分组效应 |
| `ph_diagnose.R` | Cox PH 假设诊断 | cox.zph 全局 p<0.05 → FAIL；个别变量 p<0.05 → WARN |
| `survey_describe.R` | 复杂抽样加权描述 | 基础 R 实现，输出 Kish 有效样本量与设计效应；拒绝非正权重 |
| `missing_profile.R` | 缺失数据画像 | 缺失>50% → FAIL；5–50% → WARN；检出常量列与缺失模式 |

### 2.4 门禁体系

| 门禁 | 职责 | 当前结果 |
|---|---|---|
| `kb_sync.py` | Schema / 字数 / 锚点解析 / checksum | 0 错误 0 警告 |
| `epibench_run.py` | 金标准任务回归（命中、引用、禁止声明、要点） | 21/21 PASS |
| `skillguard.py` | Skill 安全 + 卡片方法学 + 场景包 + 一致性 + 脚本注册表 | 0 CRITICAL / 0 WARNING |
| `test_compute.py` | 计算脚本契约 + 负向测试（真问题能被抓到） | 7/7 PASS |
| `researchradar.py` | 依赖版本漂移 + 锚点时效 + 卡片复核到期 | 检出 10 个未安装依赖包 |
| `repropack.py` | 可复现胶囊 pack/verify/run | 三命令实测通过，篡改检出有效 |

**负向测试的方法学意义**：评测与门禁脚本若只报 PASS 毫无价值。我们对 EpiBench 注入"常见误用表格中的反面教材"验证豁免逻辑、注入真错误主张验证捕获能力（6/6）；对 SkillGuard 注入硬编码密钥、提示注入、幽灵卡引用、幽灵脚本、统计断言越界（5/5 + 2/2）；对计算脚本注入真 PH 违反数据、极端权重、非正权重、高缺失（7/7）。这确保门禁既能抓真问题也不误伤正确表述。

---

## 3 评测结果

### 3.1 资产规模（2026-12-07 快照）

| 资产 | 数量 |
|---|---|
| 决策卡（MethodCard） | 21 |
| 资源锚点 | 30 |
| 场景包 | 6 |
| EpiBench 金标准任务 | 21 |
| R 计算脚本 | 4 |
| Python 工具脚本 | 6 |
| Skill | 4（含模板） |

### 3.2 回归验证

- `kb_sync.py`：0 错误 0 警告。
- `epibench_run.py`：21/21 通过；卡片命中率 100%、引用合规率 100%、禁止声明率 0%、要点可发现性 98.4%。
- `skillguard.py`：0 CRITICAL、0 WARNING、21 条 INFO（均为 draft 状态提示）。
- `test_compute.py`：7/7 通过，含 4 类负向场景。

**一个诚实的保留**：要点可发现性使用中文 2-gram 近似，同义表述（如"删变量" vs "删除"）会被低估；平均关键词覆盖 82.5%。该指标仅作 advisory，不进门禁，语义正确性明确标注为 `needs_human`。

### 3.3 环境预警

ResearchRadar 对 21 张卡声明的 15 个 R 依赖包与本地环境比对，发现 **10 个未安装**（TrialEmulation、survey、mice、rms、survRM2、cmprsk、inlabru、geostan、netmeta、gemtc），另有 6 个包版本高于知识库记录（Preview）。这揭示了一个重要治理问题：知识库推荐的许多方法在当前环境并不具备可执行条件——预警机制因此是必需的，否则"知识学会了但环境没升级"会造成隐性错误。

### 3.4 可复现胶囊

ReproPack 以 `examples/` 目录为对象实测：pack 记录 5 个文件的 sha256、R 4.6.0、seed=20261207 与 CSV 数据画像；verify 报告 5/5 MATCH；手动篡改数据文件后 verify 正确报告 MODIFIED（退出码 1），恢复后复验完整；run 自动将可移植命令 `Rscript ...` 解析为本机 R 绝对路径并重跑成功，复验仍完整。

---

## 4 讨论

### 4.1 与现有工具的关系

EpiSkills 不重复造算法轮子：TrialEmulation 提供目标试验的计算核心，surveyPrev 提供 DHS 小区域估计，what-if-cn 提供《What If》中文技能——本项目引用、封装它们，只补充**协议层、审计层、导航层与治理层**。这与通用 academic skills（追求覆盖面）和专科 R 包（追求单点计算）形成差异。

### 4.2 设计权衡

**为什么不做向量 RAG**：生产级 RAG 实践表明向量库不提供规范来源、权限与时效。对科研方法而言，同一问题在不同时间读到不同文档是风险。因此采用文件级按需加载 + 版本锚定，源文件是事实源，索引是可重建的派生物。

**为什么先做导航而非百科**：专家的强大不在于记住所有术语，而在于知道该查哪里、用什么规则、边界在哪。四层过滤（术语索引 → 决策卡 → 场景包 → 权威锚定）中只有决策卡是原创且强制限量（≤800 字），其余都是索引和指针，天然不会膨胀。

**为什么脚本只做体检不做效应估计**：计算层刻意不输出 HR/OR/CI——效应估计属目标试验/g-methods 层，且必须由研究者在建模环节产出并确认。这是"助手不替研究者做最终决定"原则的具体落实。

### 4.3 局限

1. **未经专家评审**：全部 21 张决策卡仍为 draft，方法学正确性尚未经流行病学专家盲评。
2. **未做真实数据因果估计验证**：计算层只产出体检与描述统计，未证明端到端因果分析的正确性。
3. **要点覆盖为关键词近似**：中文 2-gram 低估同义表述，语义判定明确留给人工。
4. **环境依赖不完整**：10 个依赖包未安装，许多卡片方法当前不可执行（已由 ResearchRadar 预警）。
5. **引用未在线实检**：锚点中的 PMID/DOI 未全部在线核验真实性。

### 4.4 发布策略

决策卡**暂不发布**。计划扩展至约 200 张形成系统后，统一进入方法学审核与发布流程。发布门槛：`status=published` 且锚点全部 verified 且字数达标且 EpiBench 回归通过；治理流程为"提议 diff → 方法学审核 → 版本递增 → 回归 → 发布"，禁止自动合并。

---

## 5 结论

EpiSkills 尝试回答一个问题：能否把流行病与卫生统计的"判断力"做成可版本化、可回归、可审计的产品，而不沦为通用技能包的附庸或基础统计工具？当前实现给出了一个可行架构——决策卡承载规则、锚点承载指针、Skill 承载编排、脚本承载数字、门禁承载治理。六类门禁的负向测试证明这套体系不仅能报 PASS，更能抓真问题。

下一步：扩展决策卡至约 200 张形成系统、补齐本地 R 依赖、邀请方法学专家评审、开展真实数据端到端验证，之后再发布 1.0 版本。

---

## 数据可用性

本文所有指标来自项目 `reports/` 目录的真实运行输出（`epibench_latest.json`、`skillguard_latest.json`、`radar_latest.json`）与 `examples/` 的脚本输出。复现命令见 `README.md`。本文为初稿，未提交同行评议。

## 附录：复现命令

```bash
python scripts/kb_sync.py --root . --check
python scripts/epibench_run.py --root . --json reports/epibench_latest.json
python scripts/skillguard.py --root . --json reports/skillguard_latest.json
python scripts/test_compute.py
python scripts/researchradar.py --root . --json reports/radar_latest.json
python scripts/repropack.py pack --dir examples --manifest examples/repro_manifest.json --seed 20261207
python scripts/repropack.py verify --manifest examples/repro_manifest.json
```

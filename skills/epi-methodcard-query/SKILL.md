---
name: epi-methodcard-query
description: 决策卡查询与加载技能。当 epi-route 已识别场景、需要加载具体决策卡内容并按卡片模板输出判断时使用。负责版本兼容性检查与锚点校验。
agent_created: true
version: 0.1.0
---

# epi-methodcard-query · 决策卡查询

我是"静层"知识库的读取器。我从 `knowledge-base/methodcards/` 加载决策卡，校验版本与锚点，把判断规则交给 Skill 输出。

## 触发条件

- 由 `epi-route` 路由过来，携带命中的决策卡 ID
- 用户直接指定某张卡（如"给我 MC-008")

## 工作流

1. **加载卡片**：读取 `knowledge-base/methodcards/{card-id}.md`，解析 frontmatter
2. **版本检查**：读 `knowledge-base/registry.yaml`，对照 `compat_matrix` 给出 Compatible/Preview/Fallback/Block
3. **锚点校验**：卡片 `anchors` 中每个 identifier 必须能在 `knowledge-base/anchors/anchors.yaml` 查到，或为有效 PMID/DOI；查不到标记 unresolved
4. **门禁**：若 `status=deprecated` 或存在 unverified 锚点且用户要求强结论 → 停止并说明
5. **输出**：按决策卡九字段（何时用/不用/假设/诊断/误用/锚点）组织回答

## 铁律

1. 只输出卡片里有的内容；卡片没写的，说"当前版本未覆盖"，不补充记忆中的内容。
2. 状态为 draft 的卡片必须标注"草稿，未通过 EpiBench 回归"。
3. 命中失败时不猜测最接近的卡片，如实返回未覆盖。
4. 引用锚点时保留来源编号（如 B1/A20），便于回溯原清单。

## 当前状态

P0 骨架阶段，仅 MC-008 一张 draft 卡可供查询。查询链路已通，内容待 P1 补齐。

# 需求规范：LLM Wiki

## REQ-01 权威知识与目录
Requirements Wiki 是项目当前已确认业务需求的唯一事实来源，根目录 docs/requirements/ 统一维护，前后端共同读取，不复制。OpenAPI YAML 和 schema.sql 各自是技术契约；代码是实际实现。Task Spec 是单次变更设计，verification.md 是实际证据，Git 保存历史。
```text
docs/requirements/
  index.md
  overview.md
  glossary.md
  modules/<module>/
    index.md
    features/<feature>.md
    flows/<flow>.md
    rules/<rule>.md
  flows/<flow>.md
  rules/<rule>.md
  decisions/<decision>.md
```
固定目录规则，按需创建实际页面。Feature 必须归属 Module，一个 Feature 是可独立描述和验收的业务能力，不以 API/页面/技术方法为粒度。
单功能流程或规则直接写在 Feature。多个功能串联且由单模块负责的流程放模块 flows；多个模块共同完成端到端业务过程放根 flows。模块规则按业务所有权归属，即使被多个模块引用也不迁入全局。无单一所有者的全局规则放根 rules。独立规则以复用、独立生命周期或复杂度为依据，不为每条 if 建页面。
Module 名称与前后端业务模块尽量一致；允许显式映射，不强制一一对应。纯技术基础设施不需要业务 Module。

## REQ-02 文档及 ID
除根 index、overview、glossary 外，知识页面使用 Markdown + YAML Front Matter，必填 id、type、title、status，模块内页面另必填 module，与当前目录一致；全局页面省略 module。
```yaml
---
id: FEAT-ORDER-001
type: feature
title: 创建订单
module: order
status: active
---
```
| 类型 | ID 示例 |
|---|---|
| module | MOD-ORDER |
| feature | FEAT-ORDER-001 |
| flow | FLOW-ORDER-001 / FLOW-GLOBAL-001 |
| rule | RULE-ORDER-001 / RULE-GLOBAL-001 |
| decision | DEC-001 |

ID 全局唯一，不因标题、文件名、迁移而变，不得重新分配；ID 内模块编码表示初始分配，不随迁移更新。draft 不可作正式依据；active 表示需求已确认，不表示已实现；deprecated 只作历史追溯。Git 负责作者、日期、版本，不重复维护元数据。

## REQ-03 页面模板
以下必填章节用对应标题，条件必填章节按业务适用性添加，不适用直接省略。不得用空话填充。

### Module（modules/<module>/index.md）
必填：模块职责、业务边界（负责与不负责）、功能索引（ID、标题、摘要、相对路径）。
条件必填：参与角色、核心业务实体、业务流程索引、业务规则索引、关联模块。索引不重复业务正文。

### Feature（modules/<module>/features/<feature>.md）
必填：功能目标、触发条件、业务流程、异常及边界场景、验收标准。
条件必填：参与角色、前置条件、业务规则、交互要求、状态流转、数据权限、非功能要求、关联知识、关联设计。
描述业务行为及可观察结果，不重复接口完整结构、数据库物理字段定义、具体方法调用、测试脚本和历史记录。
验收项使用独立 AC-001 等稳定编号，以 Given/When/Then 或决策表定义业务承诺。例如：

```markdown
## 验收标准
### AC-001 已发货订单取消
Given：订单已发货。
When：用户申请取消。
Then：拒绝取消，状态保持不变。
```

### Flow（模块或全局 flows）
必填：流程目标、参与角色或模块、触发条件、流程定义（步骤、执行方、Feature 引用、结果）、分支及异常流程、结束条件、验收标准、关联知识。
条件必填：前置条件、状态流转。复杂流程及状态图使用 Mermaid。不复制各 Feature 的完整规则，不描述技术方法调用链。

### Rule（模块或全局 rules）
定义规则目标、适用范围、触发条件、规则定义、业务约束、结果及例外（如适用）；涉及状态或并发时说明对应约束。状态转换用转换表或 Mermaid，条件用决策表，计算用公式、输入和示例，权限用矩阵。规则必须可判定、可验证。

### Decision（decisions）
定义决策背景、待解决问题、备选方案、最终决策、决策依据、影响范围。仅记录重要业务决定（有争议规则、核心状态模型、跨模块边界等）；普通改动由 Git 记录。生效规则写回对应知识页面，技术决策不进入业务 Decision。

## REQ-04 引用、索引、粒度
知识引用统一使用标准 Markdown 相对路径 + ID，例如：
```markdown
[RULE-ORDER-001 订单状态规则](../rules/order-status.md)
```
验收项引用 FEAT-ORDER-001#AC-001；接口用 OpenAPI operationId；数据库表/字段用完整表名/table.column。引用不复制原定义。Task Spec 引用知识及 AC；历史 Spec 以其 Git 基线解释。反向引用按需提取，不手工维护 used_by。
全局 index 为项目及模块导航，模块 index 为本模块 Feature/Flow/Rule 的摘要索引。Agent 按全局索引、模块索引、目标页面、关联知识逐级加载；不得默认全量加载。必要时全文检索补充。
按业务语义拆分，不对 Wiki 套用代码 400 行限制。重复规则合并成权威页面，索引只放摘要。

## REQ-05 维护机制（上一轮提案，除 Monorepo 与已确认的原则外，待逐项确认）
建议执行 Wiki Retrieval → grilling → Wiki Update（如需）→ Contract Design（如需）→ to-spec → 独立提交基线 → tdd → Review/CI → Verification。
长期业务行为变化才更新 Wiki；纯重构、实现 Bug 修复、一次性脏数据处理不修改业务规则。缺少规则或新要求与现有知识冲突时先澄清；不得为适配当前错误代码擅自修改已确认需求。新增、变更、废弃知识必须检查索引、正向与反向引用、设计、代码及测试影响。
建议操作 CREATE、UPDATE、SPLIT、MERGE、MOVE、DEPRECATE：保留稳定 ID，迁移引用，合并时确定权威页，废弃项退出有效索引并清理当前业务依赖。
增量维护优先；全量语义审查默认仅提出建议，不直接修改业务知识。无需额外数据库或服务。
上述维护细节待确认，不应借此改变已确定的 grilling/to-spec/tdd 流程。

## REQ-06 校验目标（基础门禁实施中）
已确认原则：确定性结构检查由 CI 执行，语义检查由 Agent Review 执行。
目标硬门禁：目录、Front Matter 必填项、ID 唯一、类型/模块/状态、模块索引、有效知识被索引、Markdown 链接及 ID 一致、必填章节、AC 唯一、Spec 基线引用、OpenAPI operationId 和表/字段引用、active 不依赖 deprecated 作为现行规则。
建议 scripts/checks/wiki.py 负责门禁，scripts/wiki/ 提供 get、references、backlinks、impact 等只读查询；wiki-search、wiki-update、wiki-review Skill 作为后续执行机制，待确认与实现。
语义评审检查知识重复、冲突、归属、验收质量、摘要准确性及影响遗漏；业务冲突由人确认。条件必填是否适用不得靠关键词硬判断。

## REQ-07 基础查询工具

页面创建参考 [Wiki 页面模板](wiki-templates.md)。在根目录完成 make init 后，运行以下只读命令：

~~~sh
backend/.venv/bin/python -m scripts.wiki.cli search 订单
backend/.venv/bin/python -m scripts.wiki.cli get FEAT-ORDER-001
backend/.venv/bin/python -m scripts.wiki.cli references FEAT-ORDER-001
backend/.venv/bin/python -m scripts.wiki.cli backlinks RULE-ORDER-001
backend/.venv/bin/python -m scripts.wiki.cli impact RULE-ORDER-001
backend/.venv/bin/python -m scripts.checks.wiki
~~~

search 默认仅检索 active 页面，输出 ID、类型、模块、标题、状态和路径，不输出全部正文；通过 --status 显式切换状态。get 按精确 ID 返回一个页面正文。references/backlinks 从现有 Wiki 文本按需提取正反向知识引用，不维护副本。以上命令中的 ID 为格式示例，不是模板内的真实业务知识。

基础检查 WIKI001–WIKI009 校验目录、Front Matter、类型/模块/状态、ID、必填章节、AC、active 索引、相对知识链接及 AC 引用。历史引用语义、技术契约引用、跨版本 ID、代码模块显式映射及维护 Skill 的执行规则留待确认后扩展；未完成部分不得宣称已经具备强制门禁。Wiki 文档变更触发 wiki 和 chains 校验。

## REQ-08 Wiki 内部影响分析（已确认）

impact 从目标 ID 沿显式业务引用分别计算直接/间接依赖与直接/间接被依赖，输出知识摘要、最短距离、确定性路径 via；有环时去重且不返回自身。via 正向表示引用路径，反向表示从目标追溯依赖者的路径，不代表实际调用链。导航索引单独列出，不沿根目录或 Module 的功能/流程/规则索引传播影响。默认只包含 active 节点（显式目标可为 draft/deprecated），--status all 查看所有状态；排除的节点不作为中间路径。不存在的 ID 报错。无额外数据存储，关系实时提取。

知识变更、拆分、合并、废弃前执行影响分析，to-spec 与 Review 可按需复核。关联清单仅为候选范围，是否修改由 Agent 根据业务语义及负责人确认的需求决定。当前不返回 API、数据库、代码、测试的推测关联；这些维度在事项04/05/06 完成显式引用规范后扩展。不得将缺少显式引用解释为不存在影响。

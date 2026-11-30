# LLM Wiki 页面模板

以下模板仅用于创建真实项目知识。占位内容必须由已确认业务事实替换，不在脚手架内创建虚构业务模块。复杂流程/状态转换可使用 Mermaid，业务规则可使用决策表。

## Module

~~~markdown
---
id: MOD-ORDER
type: module
title: 订单
status: draft
module: order
---
# 订单

## 模块职责
描述本模块承担的业务能力。

## 业务边界
明确负责和不负责的事项。

## 功能索引
- [FEAT-ORDER-001 功能标题](features/feature-name.md) — 功能摘要
~~~

按实际需要添加参与角色、核心业务实体、业务流程索引、业务规则索引、关联模块。索引中的业务条目应为 active；没有有效功能时明确说明。

## Feature

~~~markdown
---
id: FEAT-ORDER-001
type: feature
title: 功能标题
status: draft
module: order
---
# 功能标题

## 功能目标
描述独立可验收的业务目标。

## 触发条件
描述业务触发。

## 业务流程
描述参与方和步骤。

## 异常及边界场景
描述拒绝、失败及边界行为。

## 验收标准
### AC-001 验收项标题
Given：已确认的前置业务状态。
When：发生指定业务操作。
Then：应观察到的结果。
~~~

按实际需要增加参与角色、前置条件、业务规则、交互要求、状态流转、数据权限、非功能要求、关联知识、关联设计。

## Flow

~~~markdown
---
id: FLOW-ORDER-001
type: flow
title: 流程标题
status: draft
module: order
---
# 流程标题

## 流程目标
业务流程目标。

## 参与角色或模块
参与方及职责。

## 触发条件
流程触发事件。

## 流程定义
描述步骤、执行方、Feature 引用与结果。

## 分支及异常流程
描述分支及失败情况。

## 结束条件
定义可观察的终止状态。

## 验收标准
### AC-001 流程验收
Given：前置状态。
When：流程被触发。
Then：预期结果。

## 关联知识
- [FEAT-ORDER-001 功能标题](../features/feature-name.md)
~~~

全局流程放在 flows/，首次分配 FLOW-GLOBAL-001，省略 module，已有 ID 不因迁移变化。按需增加前置条件及状态流转。

## Rule

~~~markdown
---
id: RULE-ORDER-001
type: rule
title: 规则标题
status: draft
module: order
---
# 规则标题

## 规则目标
规则要保证的业务结果。

## 适用范围
规则适用对象及边界。

## 触发条件
规则何时执行。

## 规则定义
明确判定条件与计算方式。

## 业务约束
必须满足的约束。

## 结果及例外
判定结果和适用的例外。
~~~

全局规则放在 rules/，首次分配 RULE-GLOBAL-001，省略 module。模块规则按实际业务所有权归属。

## Decision

~~~markdown
---
id: DEC-001
type: decision
title: 决策标题
status: draft
---
# 决策标题

## 决策背景
业务背景。

## 待解决问题
需要确定的业务选择。

## 备选方案
列出可行方案。

## 最终决策
负责人确认的业务决定。

## 决策依据
取舍原因。

## 影响范围
涉及的模块、功能及规则。
~~~

重要业务决策回写到对应的现行业务知识，不以决策记录替代当前规则。

# Wiki 内部影响分析

## Problem Statement
事项03基础 Wiki 查询已通过 121 项工程测试。用户确认增加 impact，优先确定 Wiki 内部直接与递归引用关系，不提前构建 API、数据库、测试及代码关系管理体系。

## 实现决策
- 复用 Wiki 页面解析、ID 索引及 references 关系，不持久化关系，不新增依赖或服务。边 A→B 表示 A 显式引用 B。
- impact 默认从指定 ID 分别沿正向、反向有向边做广度优先遍历；直接距离为1，间接距离大于1，去重、排除目标自身，循环安全。输出页面摘要、最短距离与一条确定的最短路径（同距离按 ID 排序）。不读取或输出其他页面正文。
- Module 的功能/流程/规则索引以及根导航只属于导航关系，不作为业务传播边；但单独列出直接引用目标的导航索引，辅助维护。Module 正文中的业务引用保留。Feature/Flow/Rule/Decision 正文显式 ID/AC 引用进入图；不将自然语言相似度或同属模块视作确定性依赖。
- 默认仅 active 页面参与图；对已存在的 draft/deprecated 目标允许显式查询该目标及其 active 邻接关系，--status all 同时纳入所有状态。过滤状态后不借助被排除的节点传递影响。报告中明确状态范围、候选关系非必须修改。
- 非法页面元数据与重复 ID 沿用 CLI 失败处理。对显式关系仅使用解析到的 ID；悬空引用由现有 WIKI008/WIKI009 发现，impact 不承诺校验全部 Wiki。
- 影响分析在知识变更前、拆分/合并/废弃前使用；技术实现规划和 Review 可再次调用；具体维护 SOP 与 Skill 仍待逐项确认。

## 验收标准
- AC-01 impact 输出 target、direct_references、indirect_references、direct_dependents、indirect_dependents、navigation_indexes；每个关系包含页面摘要、距离及路径，确定性结果。
- AC-02 验证直接/递归、环、菱形、多路径、孤立节点、历史状态过滤及索引不扩散；未知 ID 报错。不将关联误作实际改动范围。
- AC-03 现有查询及 Wiki 门禁不改变原行为，全量 make verify 通过，规范、实际测试结果与限制同步。

## Testing Decisions
独立提交 Spec 后添加命令级目标测试，先运行红灯，再实现；沿用隔离 Wiki 测试和正式工程回归。

## Out of Scope
技术契约、代码、测试影响关系分别随事项04/05/06 的显式引用约定扩展；无虚构关联或空字段冒充已支持的查询。历史 ID 生命周期、模块映射、维护机制和 Skills 仍待确认。

# 事项 03 LLM Wiki 需求管理：已确认规则基础实现

## Problem Statement
以 main `cd10df8` 为基线，落实 REQ-01 至 REQ-04 已确认的知识目录、类型、元数据、索引、验收项、引用和逐级检索。现有 REQ-05 的维护提案及 REQ-06 中未确认的执行细节不直接转成强制规则；需确认后完成剩余阶段。

## 实现决策
- docs/requirements 是唯一业务知识库；保留三个根入口，按需创建 Module/Feature/Flow/Rule/Decision，模板放 docs/standards 而不是虚构业务页面。
- 使用已有锁定 PyYAML 解析 Front Matter，拒绝缺失、重复元数据键、非法类型、状态和目录归属；ID 使用现有类型前缀，编号接受三位及以上数字，不要求迁移后的 ID 模块编码与当前归属相同。全局 ID 唯一；模块内页面必须有对应模块首页。
- 检查各类必填章节及非空正文、Feature/Flow 页独立 AC 编号及重复编号、有效页面的归属索引、知识 Markdown 相对链接和 ID 一致性、带 AC 的引用目标。索引只能将 active 页面作为当前知识；draft/deprecated 的历史引用语义交由 Review，暂不猜测正文中历史与现行依赖的区别。
- 建立共享只读知识解析与索引模块；提供 get、search、references、backlinks，输出 ID/标题/状态/路径及关系，get 才返回指定正文；默认检索 active，允许显式查询其他状态。无向量数据库、无运行服务、无全量知识注入、不自动改写知识。只解析有明确定义的 Markdown/ID 格式，不猜测任意自然语言中的技术契约引用。
- 使用现有 make check / 动态 Git Hooks，Wiki 变更触发 wiki 与 chains；新脚本用锁定的 backend Python，不新增依赖。正式测试使用隔离临时 Wiki 正反例，并验证真实 Git 暂存快照。
- 维护状态转换、跨版本 ID 防复用、模块到代码显式映射语法、技术契约与历史 Spec 引用格式、impact 扩展、Skills 执行时机在 REQ-05/06 细节确认后补齐。当前不改变 grilling/to-spec/tdd。

## 验收标准
- AC-01 根目录、页面目录、Front Matter、类型/状态/模块归属和全局 ID 唯一校验通过，非法知识被阻断。
- AC-02 必填章节、独立 AC、active 索引、相对路径和知识 ID/AC 引用校验覆盖正反例；空白脚手架无虚构业务知识仍通过。
- AC-03 get/search/references/backlinks 使用相同知识模型，查询准确、默认不全量输出正文。
- AC-04 接入 Git Hooks/CI，测试真实暂存内容，运行完整工程回归；说明后续维护机制仍待确认，不将事项03整体标为完成。

## Testing Decisions
先独立提交 Spec，添加可复现正反例，运行目标红灯，再实现检查器、模板和只读工具；保留已有正式测试和完整 make verify 验收。

## Out of Scope
未经确认的维护机制、自动修改业务知识、完整跨版本历史检查、代码映射和设计契约引用新格式；事项04–08。无生产业务数据、无外部数据库和服务。

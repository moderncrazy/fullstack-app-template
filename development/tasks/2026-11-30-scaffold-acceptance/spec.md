# 事项 01 验收缺陷修复

## Problem Statement
对已合并的 26e2879 进行验收整改，保留已经通过真实 PostgreSQL、镜像与 Trace 的技术方案。仅处理事项 01 的缺陷及已批准优化。

## 实现决策
- 日志：两端统一按敏感键（可扩展）递归脱敏，保留普通 query/JSON body 参数，限制捕获体积，不消费业务流；在独立写入队列/线程轮转、压缩和维护，保留七天。Compose 设置 stdout 轮转。
- 目录：前端技术能力与 system feature 按职责迁移；后端通过公开入口装配。生成类型仍来自唯一 YAML。
- 调用链：各适用入口展开自有调用和分支，跨 HTTP 记录边界；使用具名事件处理。
- HTTP：统一通用成功响应与严格请求模型、前端 API 兜底错误，公共 HTTP 传输与业务适配分离。
- Hook：暂存区快照、全局文档链接、Spec/Verification 基本结构、变更集合触发、缺依赖阻断、commit-msg 同样从暂存区加载。无 pre-push。
- DDL：拒绝无法静态获取完整最终字段的表定义及绕过 CREATE TABLE 的字段/表结构变动；不扫描 CRUD SQL。
- Faro 默认采集异常及性能、保留 tracing；升级兼容 Node24 的 Actions 版本，验证完整 CI。

## 验收标准
- AC-01 普通 query 和 JSON 参数原值保留，敏感值保留结构并替换，超限或异常 body 不泄漏、不影响业务读取；两端双写、定期维护、七天、ZIP、退出刷新。
- AC-02 目录、公开入口、调用链、统一请求响应符合规范，前端类型生成及独立构建通过。
- AC-03 Git 真提交覆盖仅 Spec、混合变更、反向暂存差异、删除引用及契约漂移；违规阻断，无 pre-push。
- AC-04 DDL 与 DAO 双向检查正反例通过，拒绝结构旁路。
- AC-05 真实 PG、浏览器、Trace、双镜像、Faro、日志及 GitHub Actions 全部复验。

## Testing Decisions
对上述公开行为补充必要回归测试，优先复用现有测试和 make verify。记录实际命令、运行结果、未验证范围；远端 CI 未通过不合并。

## Out of Scope
事项 02–08 的完整专项门禁、业务知识治理、认证、Migration、生产部署和 GitHub 分支保护。

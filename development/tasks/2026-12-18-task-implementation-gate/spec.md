# 任务实施入口与本地质量门禁

## 问题
任务入口混合只读和实施操作，外部流程重复维护仓库检查清单。

## 实现决策
根入口按工作模式分流，task-implementation 复用 Wiki Spec 和专项技能，补充 Verification 模板。make quality-gate 在准备依赖后使用现有 impact、quality 和 application 分组并保留 SQL 语法、密钥、测试检查与完整无资源测试。集成及依赖审计仍由现有 CI 按计划执行。

## Impact Analysis
MODIFY 工程入口、任务模板和 Makefile。VERIFY 文档检查、旧本地检查覆盖与失败传播。业务 Wiki 无业务模块，需求、用例、架构、资源、接口和数据库契约 UNAFFECTED。

## 验收标准
只读工作不要求完整环境。实施保留独立基线、专项评审及验证记录。新入口失败返回非零，原有 CI 和 verify 保持兼容。

## Testing Decisions
复用原生 hooks、文档校验、工程检查和新入口实跑，临时模拟失败路径。仅编排既有命令，不新增永久测试。

## 范围外
不绑定设计工具，不变更发布和运行环境，不修改存量项目。

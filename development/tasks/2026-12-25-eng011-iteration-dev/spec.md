# ENG011 迭代分支合入 dev

## 问题

现有检查拒绝迭代分支。按本次需求及 docs/standards/engineering.md 的 ENG011，仅允许同仓库 iteration/<标识> 合入 dev。标识沿用现有小写字母、数字、单连字符规则。

## 实现决策

### Impact Analysis

GitLab MR 和 GitHub PR 经 event_errors 调用 direction_errors。只扩展 dev 来源前缀，不改变目标、同仓校验、人工授权、CI 触发或阶段晋级。无业务、架构、数据及运行配置影响。回退时恢复原前缀集合。

## 范围外

不调整子任务集成方式或流水线。

## 测试决策

扩展现有方向矩阵，先确认红灯。

## 验收标准

复用 tests/engineering/test_policy.py 验证 iteration/blog-v1 合入 dev，拒绝跨仓库、跨阶段、嵌套名称及以迭代分支为目标的请求。运行原有策略回归。

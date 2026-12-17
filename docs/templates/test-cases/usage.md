# 业务用例使用说明

先执行 `make init`。按[规范](../../standards/test-cases.md)维护 [Schema](schema.json) 和[示例](example.jsonl)。示例的 Wiki 编号为假定数据，仅检查结构、步骤和变量。项目无业务需求时无需建立 docs/testing。

```sh
query=scripts/test_cases/query.py
py=backend/.venv/bin/python
$py "$query" list --module order --priority P0 --kind negative --category permission --limit 10 --offset 0
$py "$query" get TC-ORDER-001
$py "$query" search '库存不足' --full
$py "$query" references TC-ORDER-001
$py "$query" backlinks 'FEAT-ORDER-001#AC-001'
$py "$query" impact RULE-ORDER-001 --json
$py "$query" coverage --feature FEAT-ORDER-001 --uncovered
$py "$query" stats --module order
$py "$query" next-id --module order --count 3
make test-case-check
make test-case-coverage
```

所有命令只读，--json 输出紧凑 JSON。列表默认 50 条，--full 读取步骤。--category 可重复指定并取交集。按 --flow、--feature、--ac 或 --spec 指定查询范围。--spec 读取任务规格中的知识引用并扩展反向依赖。coverage 统计指定知识在整个用例库的关联覆盖，分母为零时 percent 为 null。next-id 只建议编号，跨模块传 global。

make test-case-check 检查当前结构和引用。make test-case-coverage 输出全库报告。交付阶段由 Quality 使用 Git 基线判定应阻断的缺口。复核时按报告中的 ID 检索实际步骤和预期。覆盖比例不能证明用例执行通过。

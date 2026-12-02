# 测试开发与验收使用说明

遵循 [测试规范](../../standards/testing.md)。开发前使用 [test-design](../../../skills/test-design/SKILL.md) 明确验证及永久测试准入，实施后 [test-review](../../../skills/test-review/SKILL.md) 审查遗漏及过度建设。零新增测试、临时验证和非 TDD 文档任务均允许。现有有效测试不因框架统一重写。

## 命令

先执行 make init 安装锁定依赖。完整工程验收另需 make browser 或 CI 浏览器准备。

| 命令 | 范围 |
|---|---|
| make test-check | Python/TS 测试静态规则和 Wiki AC 引用 |
| make test-backend | 默认 pytest，排除 real_resources |
| make test-frontend | 现有 Node Test Runner + Vitest |
| make test | 两端无真实资源测试 |
| make test-integration | 独立隔离 PostgreSQL、目标结构/Seed/Task SQL、数据库验证工具及真实资源 pytest |
| make coverage-backend | 默认 pytest，行/分支报告 |
| make coverage-frontend | Vitest V8 报告 |
| make coverage | 两端按需报告 |
| make check | 全量确定性门禁及工程检查器 |
| make verify | 完整验收，复用隔离数据库执行集成及原有工程验收 |

后端测试位于 backend/tests/unit 与 integration；集成测试不等于必须使用真实资源。需要隔离真实资源的测试声明 pytest.mark.real_resources，默认 pytest 排除，独立入口统一运行。使用现有隔离库 Fixture，测试数据和可变业务状态独立，禁止连接实际开发/生产库。前端现有 Node 测试保留在 frontend/tests 根目录，Vitest 仅发现 unit 和 components 中 .test.ts/.test.tsx，jsdom 环境，独立 setup 清理。Playwright 仅工程状态与 Trace 验收。

## AC 引用

在正式业务测试函数 docstring 或 TS 测试声明相邻 JSDoc 中每行声明一条 @ac 完整引用。以下是假设知识的格式示例，不是当前项目需求。
```python
def test_behavior():
    """@ac FEAT-ORDER-001#AC-001"""
    verify_behavior()
```
```typescript
/** @ac FEAT-ORDER-001#AC-001 */
test('behavior', () => { verifyBehavior() })
```
```sh
backend/.venv/bin/python scripts/wiki/query.py backlinks 'FEAT-ORDER-001#AC-001'
```
Wiki gate 同时检查现行引用；未声明不阻断，关联必要性及覆盖语义由 Review。普通字符串及非测试声明的示例不作为正式引用。不维护反向路径。

## 静态边界和覆盖率

TEST001–TEST007 按现有可识别 AST、框架导入及常见形式诊断。动态注册、复杂间接别名、实际断言语义、条件跳过的合理性等无法静态证明，由 Review 补充。规则不统计 assert 数量、测试数量或覆盖阈值。条件跳过需明确环境条件及原因、经 Review；不通过 skip/xfail/only 隐藏失败。

覆盖率仅按需分析：backend/coverage/index.html 与 frontend/coverage/index.html 为本地报告，产物忽略。后端不含真实资源测试；前端 V8 报告仅 Vitest 执行数据，不含原有 Node Test Runner、Playwright，也不是完整前端覆盖率。报告不决定新增测试，不设置阻断阈值，不进入常规 CI。

Hooks 对暂存快照按变更调度，Wiki/代码变更检查适用引用；不启动资源、浏览器、镜像或覆盖率。四阶段 PR/分支 CI 按工程规范 ENG-14/15 执行常规全量静态/业务门禁及确定性专项；Test → UAT 全量工程验收，make verify 始终完整。事项07新调度器验收前沿用现有完整 CI。目标入口 make impact、make ci、make test-engineering（SUITE 可选），具体实现以事项07 Verification 为准。Verification 记录实际结果、必要红绿证据、Review、永久测试增删理由及未验证范围。

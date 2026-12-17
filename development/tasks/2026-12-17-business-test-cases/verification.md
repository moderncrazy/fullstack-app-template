# 业务测试用例工程验收

## Results

- `make init`、原生 pre-commit 暂存快照、Gitleaks 与 commit-msg 通过。`make ci-static` 通过。`make impact` 使用 dev 基线，公共调度器和 Makefile 变化触发全量计划。
- `make test` 通过，后端 51 项通过、1 项真实资源测试未选中，前端 Node 45 项及 Vitest 1 项通过。
- `make test-case-check`、`make test-case-coverage` 通过。模板 Wiki 无业务 Feature、Flow 或 AC，正式库 0 条，覆盖率不适用。模板示例不纳入统计。
- `python3 scripts/checks/run.py checker-regression` 通过，含 Wiki 32 项、检查器 81 项、API 40 项及首批用例专项 8 项。补充 Flow 和暂存快照场景后，最终用例专项 11 项全部通过。影响调度 Hook 测试 7 项通过。
- 临时 Git 仓库验证同一新增 AC 缺口在 Push 预警、PR 阻断、补齐后通过。已验证 Wiki 单独变更预警、用例错误阻断、关联查询、间接依赖、删除后编号复用和不相关历史缺口隔离。
- `make check` 在工程回归阶段失败。现有 test_image_publication.py 创建 AF_UNIX socket 时环境拒绝，16 个子场景报告 PermissionError。未修改原测试或绕过门禁。

## Review

工程及测试自查覆盖文档链接、用例与开发测试边界、暂存快照及检查调度。保留独立临时仓库回归，验证确定性规则与阶段差异。实际业务语义和执行结果不能从引用覆盖率推断。

## Limitations

本地未完成镜像发布模拟、完整 make verify、真实资源及浏览器工程验收。远程 CI 以 PR 最新运行结果为准。未操作目标环境，未执行 JSONL 业务用例。

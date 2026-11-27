# 通用开发规范

## DEV-01 项目结构
Monorepo，按以下目标目录组织；仅按实际需要创建文件，不生成无意义空目录。
```text
AGENTS.md
README.md
.gitlab-ci.yml
docs/
  standards/
  requirements/
  design/api/openapi.yaml
  design/database/schema.sql
  deployment/
development/tasks/<日期>-<任务名>/
  spec.md
  verification.md
frontend/
  AGENTS.md
  src/
  tests/
  package.json
  package-lock.json
  Dockerfile
backend/
  AGENTS.md
  app/
  tests/
  pyproject.toml
  uv.lock
  Dockerfile
scripts/
  checks/
  wiki/
tests/e2e/
```
前后端独立依赖、锁文件、运行配置、镜像与部署。根目录统一知识、契约、任务记录、检查器及流水线入口。前后端专项工具配置仍在各自应用目录。无需额外 Monorepo 框架。

## DEV-02 模块设计
- 按业务能力、规则和数据所有权划分模块；不得以页面、API、表或技术组件直接作为拆分依据。
- 新业务模块先在 Wiki 定义职责、边界和归属；优先扩展现有模块。技术模块不要求业务 Wiki。
- Wiki 与前后端代码模块名称尽量一致，允许显式映射及无对应实现的情况。
- 独立生命周期、规则、数据所有权是拆分依据；文件超长先在原模块内按职责拆分。
- 各模块从第一天采用职责目录，具体文件按需创建。公开入口只导出契约，不承载实现。
- 禁止循环依赖、跨模块直接导入内部实现及通过 shared 绕过边界。

## DEV-03 公共代码准入
shared：无具体业务语义的纯工具、类型及通用 UI 能力；原则上不管理外部资源。infrastructure：无具体业务语义的数据库、网络、缓存、日志、追踪等技术适配。两者不得依赖 features。
业务规则被多个模块使用仍由拥有者公开提供，不得迁入 shared。提取前检查已有能力，禁止为假设复用提前抽象。
禁止 common.py、helper.py、utils.py 等职责混杂的集合式文件，按 datetime、pagination 等具体职责命名。

## DEV-04 规模及拆分
手写源码、测试及检查器按物理行统计，超过 250 行预警、超过 400 行阻断；生成文件按明确路径清单排除。
函数有效代码行数（不计空行、注释、docstring/JSDoc）超过 50 预警、超过 100 阻断；圈复杂度超过 10 预警、超过 15 阻断；控制流嵌套超过 3 层预警、超过 4 层阻断。
按业务用例、计算规则、资源访问、页面区域、交互职责或测试行为拆分；禁止 part1/part2 式机械切割。拆分后保持公开契约并同步调用链。具体 AST 计数口径需在检查器实现时固定并测试。

## DEV-05 开发与验证
Matt Pocock grilling → to-spec → tdd。先解决业务未决，确认规格、验收行为和完整计划链路并独立提交；再逐项从公开入口跑目标红灯、最小实现、跑绿。
Spec 至少记录问题、需求与 AC 引用（适用时）、变更范围、实现决策、计划链路、契约变化、测试决策及范围外事项。实现发现新的业务歧义时回到 grilling。
每项行为变化必须验证。优先复用或修正已有测试；只有长期业务承诺、公开契约或重要回归风险值得新增永久测试。一次性数据/环境复现可以临时验证。重构使用适用的既有测试及静态检查。
测试按公开行为和风险选择层级，禁止为通过测试弱化断言、删除有效覆盖或绕过门禁。正式测试由 CI 执行；评审核对断言、遗漏及重复价值。verification.md 记录实际命令、红绿结果及未验证范围。

## DEV-06 链路与业务契约
后端每个业务入口（HTTP、消息、定时任务、命令）必须在 docstring 写 @chain；前端每个用户交互及代理入口必须在 JSDoc 写 @flow。不因入口简单而豁免。
两者统一使用缩进（每级两个空格）语法：
```text
@chain
  step app.features.system.services.readiness.database_ready
    step app.features.system.repositories.postgres.ping_database
      boundary PostgreSQL SELECT 1
  branch database_available
    result HTTP 200
  branch database_unavailable
    result HTTP 503
```
step 为可唯一定位的全限定自有方法名；各成功、失败分支展开到最后一个自有方法；框架、驱动、标准库或外部系统到 boundary 为止。result 写可观察结果。前端跨 HTTP 用 METHOD /path，与 OpenAPI 和后端入口衔接。同进程调用不标成 HTTP boundary。
拥有业务规则的方法使用 @logic <业务语义>，按需记录 requires、ensures、rule、error；不得复制 Wiki 的全部业务定义。实际负责并发控制的方法使用 @concurrency，strategy、scope、on_conflict 必填。历史由 Git、业务决定由 Wiki/Spec、架构决定由技术设计承载。
先设计链路再实现，修改时同步代码中的标记。静态检查入口覆盖、语法、唯一引用及路由；评审核对真实调用、分支和业务语义。

## DEV-07 运行与交付
服务端 JSON Lines 双写 stdout 和各自 ./logs/app.log；应用按 20 MB 或跨 UTC 日轮转 ZIP，保留 7 天。每文件单一写入者管理轮转。每个 HTTP 请求完成时统一记录一次 method、url、params、status_code、duration_ms、request_id、trace_id、span_id；基础字段 timestamp(UTC)、level、service、environment、event、message。敏感字段保留键和结构，值替换为 [REDACTED]，URL 同样脱敏。内部异常堆栈只写服务端安全日志。
浏览器 Faro、服务端 OpenTelemetry 默认开启，W3C traceparent 串联浏览器、TanStack Start、FastAPI、PostgreSQL。采集故障不得导致业务请求失败。前后端各一个多阶段 Dockerfile，锁文件安装依赖，运行阶段仅包含运行产物，非 root 运行。
根目录统一 CI；应用路径变更触发相应检查，公共契约或跨端变更联动检查。前后端独立构建与发布，破坏性契约变更需明确兼容及部署顺序。GitLab CI 为已有目标；GitHub Actions 接入未确认。

## DEV-08 质量门禁
下列是目标门禁，新仓库尚未实现，不得宣称已通过。
| 规则 | 执行方式 | 处理 |
|---|---|---|
| 目录、业务模块 Wiki 映射 | 文件/元数据 | 阻断 |
| 跨模块、跨层导入、循环依赖、公共层依赖 | AST、依赖图 | 阻断 |
| 文件/函数行数、复杂度、嵌套 | 文件扫描、AST | 预警/阻断 |
| chain/flow、契约字段及方法、路由引用 | AST、OpenAPI | 阻断 |
| OpenAPI、Schema/DAO、Wiki 结构与引用 | 专项检查 | 阻断 |
| 正式测试、测试引用、明显空测试或恒真断言 | 测试运行及静态检查 | 阻断 |
| 调用链真实完整性、职责归属、业务规则、测试价值 | Agent Review / 人工评审 | 评审 |
| 未决业务与架构例外 | 负责人确认 | 未确认不得实施 |

检查器统一位于 scripts/checks/，本地和 CI 使用同一入口；覆盖绝对、相对、别名导入。动态调用等无法可靠静态解析的场景由评审核对。

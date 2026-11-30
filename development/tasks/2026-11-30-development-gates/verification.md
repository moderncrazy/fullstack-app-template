# 事项 02 开发规范及确定性检查器验证

## 验收基线

main `6e73797`；独立 [Spec](spec.md) 提交 `a03195c`，最终代码基线 `0994d93`。通过 GitHub Actions 执行工程验收，未修改已确认的代码规模阈值。

## 实际命令与结果

红灯阶段：[目标反例及依赖解析](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46368385342) 实际执行 Python 检查器反例，旧实现对间接 Protocol、业务类型、短路副作用及吞异常的检查未满足测试，确认红灯；uv 生成 mypy 及 PyYAML 类型存根的锁定依赖。随后 [首次完整规则扫描](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46368714429) 识别既有源码与检查器的复杂度超限。中间轮次修正类型签名、配置类型依赖方向、复杂度、入口标记、测试夹具及静态误判。临时依赖解析与诊断工作流均已删除。

最终代码基线实际执行 `make init`、Chromium 安装及 `make verify`：[CI](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46371687298)，[Job 日志](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46371687298/job/141689737986)，结论 success。

| 验收项 | 结果 |
| --- | --- |
| AC-01 规模检查 | Python/TS 手写源码、测试、检查器文件与函数规模检查通过；阈值和嵌套函数独立统计有回归测试。存在允许的预警，无超限阻断。 |
| AC-02 类型及语法 | mypy strict 检查 16 个应用文件无错误，TypeScript strict、AST 与编译器类型断言检查通过；Python 间接 Protocol、Any、异常等及 TS 三元、any、短路、断言等正反例通过。手写 Any 由 AST 拦截，避免 mypy 的 explicit-any 选项误报 Pydantic 生成签名。 |
| AC-03 架构依赖 | Python 与 TS 依赖图通过；跨模块内部导入、shared 反向依赖、循环、公开入口及相对导入反例验证通过。 |
| AC-04 链路标记 | 两端已识别入口、标记语法、方法及 HTTP 路由索引、已声明知识引用与并发契约字段检查通过。补充 TS 编译器解析跨文件事件入口及路由方法测试。现有脚手架链路标记同步更新。 |
| AC-05 工程回归 | 44 项检查器及 Hooks 测试、33 项后端测试、25 项前端测试、2 项 Playwright E2E 均通过，合计 104 项。真实 Git 提交反例验证类型错误、缺失 chain、非法依赖阻断，原有配置、契约及暂存快照测试继续通过。OpenAPI、生成类型、DDL/DAO、真实 PostgreSQL 停机恢复、两个生产镜像、日志双写及轮转、浏览器至 PostgreSQL trace 通过。Trace ID `6b0f7151a3418049f7ea783d15038961`。 |

## 未验证范围

- 静态分析只覆盖可解析的导入、别名、继承、入口、引用与语法；不能保证动态注册、反射、间接分派、真实调用链的全部步骤和分支，以及业务职责、业务规则、异常、SQL、事务和并发语义正确性；是否需要标注 @logic/@concurrency 及 requirement 由 Review 核对。命名语义、魔法值、抽象必要性不靠关键词猜测。
- mypy strict 作用域为 backend/app，两个无存根 OpenTelemetry instrumentation 模块仅配置 missing-imports；框架生成类型及外部库动态行为不是类型系统的完全保证。TS strict 与编译器符号检查作用于现有项目。
- 现有部分函数达到预警但未达到阻断阈值；未降低阈值。后端正式测试有 1 条非阻断 warning。
- 完整 Wiki 模块映射、结构及维护（03），API/数据库专项规范（04/05）、测试引用及质量门禁（06）、后续工程及集成（07/08）不在本次范围。未在用户本机、GitLab Runner 或生产环境执行，也未进行压测、分支保护和 Faro 数据持久化验收。GitHub API 提交本身不等于执行本机 Hooks，CI 的真实临时 Git 仓库测试是 Hooks 验证证据。
- Verification 独立提交后以最终 PR CI 与 main 合并后的 CI 为交付证据；此处只记录已经实际完成的代码基线验收。

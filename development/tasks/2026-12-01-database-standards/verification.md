# 事项 05：数据库设计规范 — Verification

## 实际命令与结果

- 任务：Q1–Q16 及最终修订；[Spec](spec.md)、[数据库规范](../../../docs/standards/database.md)、[使用说明](../../../docs/templates/database/usage.md)。
- main 基线：b2ba0ae99a1aae363e73b769b11190517cbea6f0；独立规范/Spec 提交 db7aca2；PR [#9](https://github.com/moderncrazy/fullstack-app-template/pull/9)。
- 实现验收提交：2798e8aae7acfca28937aae49e8d926ab8e73b5f；[CI #100](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46603150837)，job 142489145632，Verify scaffold / verify 成功。核对实际运行日志。
- CI 执行 make init（锁定依赖及配置初始化）、Playwright Chromium 安装、make verify（make check、make test、make build、隔离 Compose E2E）；成功。静态 DDL/DAO 检查通过原 schema 门禁执行；make db-check 与该入口相同。make db-design-check 为独立设计入口；本次日志不单独证明曾调用该命令。
- 隔离 PostgreSQL 执行目标 Schema 初始化及适用 Task 检查，验证 Seed、增量、回退的独立测试夹具；真实事务提交、异常回滚、连接复用测试通过。E2E 日志明确确认镜像、数据库断开与恢复、浏览器、前后端和 psycopg Trace、双日志及日志轮转验证通过。

| 测试组 | 通过 |
|---|---:|
| Wiki | 28/28 |
| 检查器及 Git Hooks | 70/70 |
| API 专项 | 40/40 |
| 后端 | 49/49 |
| 前端 | 37/37 |
| 真实 PostgreSQL | 10/10 |
| 浏览器 E2E | 2/2 |
| 合计 | 236/236 |

## TDD 及回归证据

| CI | 实际结果与处理 |
|---|---|
| [#88](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46592858180) | 新增集中 DAO 测试 6 项目标失败、1 项已有缺字段行为通过 |
| [#89](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46594177477) | 非预期 mypy 模块路径冲突；将原 database.py 合并至 database package |
| [#90](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46594551846) | DAO 新增 7 项均绿；3 项 Hooks 夹具缺 scripts/database 依赖，修复夹具而非降低断言 |
| [#91](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46595055699) | 完整 207/207 |
| [#92](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46595785380) | 连接池 5 项目标红灯；同批红灯导致一项 Hooks 测试的后端测试步骤失败；原后端 44 项通过 |
| [#93](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46596486621) | 完整 212/212，池生命周期与事务单测通过 |
| [#94](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46597310745) | Task 识别模块未实现导致目标导入失败；真实 PG 新增测试因提前停止未取得独立红灯 |
| [#95](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46597965231) | 完整 223/223，Task、Seed、增量和回退夹具验证通过 |
| [#96](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46599038051) | INSERT 和 CREATE SCHEMA 内嵌表绕过检查两项目标红灯，64/66 通过 |
| [#97](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46599939349) | 完整 233/233，真实事务、暂存快照类型门禁及 DDL 边界回归通过 |
| [#98](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46601780850) | search_path 与 DROP SCHEMA 两项目标红灯，68/70 通过 |
| [#99](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46602210678) | 静态 70/70，真实 PG 9/10；多行注释比较漏报目标红灯 |
| [#100](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46603150837) | 完整 236/236；保留 SQL 内容并仅移除外层成对随机 guard 后绿灯 |

## 验收标准复核

| ID | 实际证据与结论 |
|---|---|
| TECH-AC-001 | Q1–Q16 最终修订已固化；backend/development/AGENTS 与集中 DAO、流程同步；不额外建设 Repository SQL/职责/Trigger 行为专项门禁 |
| TECH-AC-002 | ServiceMetadataRow 移至 infrastructure/database/dao；集中映射、缺失/多余/重复字段与 DAO、Decimal、类型别名、Optional、主键隐式非空、非 public schema 等正反例；真实暂存类型错误阻断 |
| TECH-AC-003 | 目标 DDL 结构解析，禁止增删字段绕过、动态/嵌套建表、非 DDL、search_path、DROP SCHEMA；设计入口独立于 DAO；现有规范内允许的显式结构保持支持 |
| TECH-AC-004 | Psycopg Pool 锁定依赖，统一 YAML 配置，Lifespan 管理，显式事务；5 项后端池测试、真实 PG 提交/回滚/连接复用、readiness 断开恢复及追踪通过 |
| TECH-AC-005 | 实际目标 Schema 初始化；隔离 Seed 重复执行、重复数据与 DDL 拒绝夹具通过 |
| TECH-AC-006 | 当前 Task Git 基线识别及历史排除；隔离执行增量并比较目标、回退并比较基线，字段精度、索引、注释差异及不完整回退反例通过 |
| TECH-AC-007 | database-design / database-review、AGENTS、Make、开发/使用说明集成；Hooks 暂存静态门禁、完整 CI 隔离验收；无新增专项业务 SQL 或 Trigger 行为检查 |
| TECH-AC-008 | #100 完整验收通过，未降低既有测试断言或门禁 |
| TECH-AC-009 | 本记录独立提交后最终 PR CI、合并与 main CI 待核对，不提前宣称完成 |

## 变更范围及风险

本次未修改正式 schema.sql，无新增业务表、Seed 或本 Task 真实增量/回退脚本需求；使用隔离 fixture 验证变更交付能力。更新 DAO 目录、连接管理、配置模型及检查器，不改变 OpenAPI 契约。连接池默认 min=0、max=10、获取超时 2 秒、连接超时 2 秒，由统一配置体系调整；未引入自动迁移、隐式事务、业务重试或通用 CRUD。现有模板表不含 updated_at，不为演示新增业务表或单独 Trigger 行为门禁。

DB001–DB007 延续并扩展目标结构与 DAO 检查，DB008 为隔离初始化/Seed/Task 验证诊断。结构比较使用 PostgreSQL 原生 pg_dump --schema-only，保留 SQL 正文与空白；比较不等同于所有语义等价 DDL 的规范化。

非阻断预警：已有及新增检查器 SIZE003/SIZE004（复杂度/嵌套），Node punycode、url.parse、Starlette TestClient/httpx 弃用；未触发阻断，不扩大整改范围。

## 未验证范围

- 一次 Git 比较范围只支持一个数据库变更 Task；多 Task 联合变更会明确阻断，需要单独明确联合验收基线，不会任意回放历史脚本。默认本地比较 HEAD 和工作树，已提交任务需要显式 DB_BASE。此为当前实现边界，见使用说明。
- DDL/Python 类型映射不是任意 PostgreSQL 扩展、域类型或任意动态 Python 类型的证明；不支持类型明确报错。DAO 默认值、长度/精度不作 Python 强制比对，职责与 SQL 业务语义由 Review；未增加 Repository SQL 专项验证或业务覆盖率门禁。
- 隔离 Seed 首次与重复执行后的结构和行快照一致性，不证明任意已有生产数据的业务安全。增量与回退比较结构，不证明数据恢复、生产锁表时间、数据库角色/全局对象、所有扩展以及任意 SQL 等价性；需按具体任务验证。
- #94 因前置导入失败未获得所有真实数据库夹具单独红灯证据；后续 #95–#100 通过实际执行，不补造红灯记录。
- 真实生产环境、GitLab Runner、各 Harness 的执行效果未验证。
- 最终文档提交后的 PR CI、合并及 main CI 尚未完成，事项05仍处验收阶段。

# 事项 04：API 设计规范及契约检查

## Problem Statement

事项 01–03 已在 main 757f12e928e28cbbc9ef1f865412a1ed2f749f64 完成验收，135/135 测试通过。现有 OpenAPI 与运行时完整结构比较、类型生成、四字段封装、技术健康接口、Wiki 引用及链路门禁已存在；API 设计合法性、统一强类型组件、错误编号与历史、分页/序列化、生成类型约束的公共 HTTP Client、精确差异及运行时验证能力尚未完整。本任务落实 Q1–Q23（含 Q10/Q11 用户修订），不引入业务模块或业务规则。

## Requirement References

权威技术规范：[API 设计规范](../../../docs/standards/api.md) API-01–API-20；沿用 [开发规范](../../../docs/standards/development.md)、[需求规范](../../../docs/standards/requirements.md)、[配置规范](../../../docs/standards/configuration.md)。纯技术任务，不虚构 Wiki Feature 或业务 AC。

## Change Scope

| 编号 | 内容 |
|---|---|
| 04.01–02 | 规范固化、独立 Spec 基线 |
| 04.03–07 | Request/Response、统一错误定义与异常处理、页码/游标分页、bigint/Decimal/UTC 类型 |
| 04.08–10 | 前端强类型 HTTP Client、通用文件及流式传输、文档开关与配置 |
| 04.11–14 | OpenAPI 设计检查、精确差异/兼容预警、API001–API021、真实 HTTP 契约验证 |
| 04.15–16 | api-design、api-review、AGENTS、Makefile、Hooks/CI |
| 04.17–18 | 正反例及真实 Hooks、完整回归、Verification、PR 与 main CI |

## Impact Analysis

| 对象 | 结论 | 原因 |
|---|---|---|
| docs/standards/api.md | MODIFY | Q1–Q23 已确认规范 |
| docs/design/api/openapi.yaml | MODIFY | 权威契约同步公共技术响应与实际健康接口；不新增虚构业务接口 |
| backend/app/infrastructure/responses.py、main.py、system API/schema | MODIFY | 复用重构，迁移现有旧错误码、显式响应、异常处理及文档入口 |
| backend 配置 YAML、模型、环境示例、日志 | MODIFY/VERIFY | 文档开关遵循既有配置，错误安全日志及 Request ID 不退化 |
| frontend/src/infrastructure/http、system API/BFF、generated.ts | MODIFY | 强类型 Client、统一异常、技术探针及代理适配，生成类型由 YAML 产生 |
| frontend 配置、Trace、日志、页面 | VERIFY/MODIFY | 复用超时/Base URL 与传播，不泄露服务端配置，保留技术状态页面行为 |
| scripts/checks/contracts.py、run.py、generated.sh、scripts/api | MODIFY | 复用并拆分 API 检查，DB 检查行为保持；共享解析/差异/历史与门禁 |
| scripts/wiki/contracts.py、chains.py、TS 依赖/类型检查 | VERIFY/MODIFY | 复用 WIKI013、CHAIN004、调用规则，避免重复或漂移 |
| Wiki 业务内容、schema.sql、DAO、部署拓扑 | UNAFFECTED | 不增加实际业务/表/运行服务 |
| tests/checks、backend/tests、frontend/tests、E2E | MODIFY/VERIFY | 新增能力的红绿与原有门禁和真实回归 |
| AGENTS、Skills、Makefile、CI | MODIFY | 统一编排、生成/设计/完整验收入口与完整 Git 基线 |

## Implementation Decisions

1. 从当前 main 建立单独分支 feat/api-contract，单 PR。先独立提交已确认规范与本 Spec，再按组新增目标失败测试及实施，实际 OpenAPI 设计先于对应实现；不得从错误运行时反向覆盖 YAML。对已有健康接口，保留 GET /health、/ready、health/ready operationId 及 HTTP 200/503 等真实行为，技术模型共享允许明确例外；将旧 10001、50301、50201、50000 等技术错误迁移到 Q7 公共定义，更新所有合法调用方及测试，不能放宽断言掩盖行为退化。
2. 使用现有 Pydantic/FastAPI、TypeScript/Fetch/生成类型环境。优先复用现有基础设施，按职责拆分 requests/responses/pagination/data_types、errors definitions/exceptions/handlers。请求模型严格 JSON 传输类型、Query 可解析字符串；明确 bigint、Decimal、带时区 UTC 序列化与 null/缺失语义，确保实际 OpenAPI 的输入/输出类型如实表达。无业务参数/空成功及健康技术模型按规范处理。
3. 错误定义代码为编号事实来源，模块编号映射为技术配置；不新增第二份错误清单。明确 OpenAPI 中每个状态对应允许的错误码/type 的可解析声明（可使用规范化 vendor extension 并由实际 runtime schema 生成相同声明），验证与定义一致；前后端错误码源自契约/公共定义，BFF 不手写独立编号。六位编号历史复用检查使用完整 Git 可达历史及变更基线；实际形式在实现设计及使用说明中明确，语义复用由 Review 核对。全局异常保留安全日志、头、追踪；应用外响应区分。
4. 先明确现有文档配置模型及声明生成机制；使用统一 YAML 配置实现 Local/Test 默认开放、Prod 默认关闭与显式覆盖。完整契约检查在受控测试配置下启用 /openapi.json，并同时验证关闭公开入口时内部 OpenAPI 仍可生成。不得因此放宽 API001。
5. 公共 HTTP Client 通过生成 paths/operations 的 Path+Method、参数和响应推导约束；运行时四字段、状态、异常、超时、取消、网关非标准响应校验，支持专用上传/下载/流式调用并复用 Trace；不引入 Axios、自动业务重试或新的登录策略。BFF 保留代理响应及 Request ID，现有内部技术路由适配不伪造业务接口；独立 BFF 契约边界明确。
6. API 检查按职责组织 scripts/api 与 scripts/checks/api.py，保留 scripts/checks/contracts.py 的 DB 功能以及已有 API001 入口兼容。共享 YAML/引用解析，精确结构差异与路径；API002–020 按已确认规则和协议类别阻断，API021 基于 Git 基线预警典型破坏性结构变更，不自动决定升级。选择锁定且可运行的 OpenAPI 3.1/JSON Schema 验证依赖（若现有不足，显式更新锁文件、记录理由）；检查不得靠通用跳过配置绕过。对无法静态证明的语义、动态行为、约束真实执行记录边界，由实际 HTTP 测试及 Review 补足。
7. 提供 make api-check、make api-generate 以及独立设计阶段校验命令；api-generate 只生成 frontend/src/shared/api/generated.ts。复用 Git Hooks 暂存快照，传递真实 Git 历史和基线；契约/代码/前端调用/配置/检查器混合变更执行相关并集；CI 完整验证。保留原 make check/test/verify 及 DB/Wiki/链路门禁，GitHub Actions 与 GitLab 配置保持平台无关入口。
8. 合成 app/测试路由隔离验证普通 JSON、multipart、下载、202、SSE/Streaming、适用的 WS 路径及安全声明；不向正式应用增加业务接口/表。运行时契约验证针对测试显式执行的请求和响应，不自动调用写接口。
9. 新增 Harness 无关的 api-design（契约设计）和只读 api-review，并更新 AGENTS 与使用说明；具体业务权限、版本及幂等仍由用户/业务决定。

## Planned Call Chain

- HTTP 请求 → 路由/RequestQuery 或 RequestBody 校验 → Service/Domain → 成功泛型响应；异常 → 全局处理器 → ErrorResponse → Request ID/Trace/安全日志。
- 前端模块 API → 生成类型约束的 Client → Query/Body/Headers → Fetch 与超时/取消/Trace → 标准响应解析或明确异常/流式读取；BFF → 后端 Client → 保留响应语义与请求追踪。
- api-check → YAML 严格加载/3.1 验证 → 规范规则/模型及错误定义/历史 → runtime OpenAPI 完整比较及定位差异 → 前端契约/类型/层级 → 兼容预警；真实 HTTP 测试另外验证执行行为。
- Wiki/Spec 基线 → api-design → api-review → tdd → api-review → CI → Verification。

具体方法级调用链在实施时按既有 @chain/@flow 规范同步维护。

## Contract Changes

权威 OpenAPI 仅包含实际 HTTP 接口；当前健康接口路径、业务 data 与状态保持，公共错误码、错误 schema、必要显式元数据及适用 response header/声明按新规范迁移。生成类型从同一 YAML 更新。新增技术公共模型、CLI/诊断、错误码模块映射、文档配置及前端 Client 类型接口，具体实现形式按已确认约束记录。无数据库 schema 或业务 Wiki 变化；生产文档关闭不影响业务路由。

## Acceptance Criteria

| ID | 验收内容 |
|---|---|
| TECH-AC-001 | Q1–Q23 规范完整固化，含幂等及版本的用户修订，无未经确认业务强制规则 |
| TECH-AC-002 | 公共组件实际可运行，不存在占位实现 |
| TECH-AC-003 | API001–API020 阻断规则具备正反例验证 |
| TECH-AC-004 | API021 检测典型破坏性变更仅预警 |
| TECH-AC-005 | YAML 与 runtime OpenAPI 完整一致，差异精确定位 |
| TECH-AC-006 | 生成类型、HTTP Client、调用约束通过验证 |
| TECH-AC-007 | 实际 HTTP 请求/响应、错误、序列化符合契约 |
| TECH-AC-008 | 文件、202、SSE 等协议隔离场景验证 |
| TECH-AC-009 | 文档入口开关及配置验证（Local/Test/Prod、覆盖、内部 schema） |
| TECH-AC-010 | Skills、AGENTS、开发流程一致 |
| TECH-AC-011 | 真实 Hooks 能阻断违规 API 提交并验证暂存快照 |
| TECH-AC-012 | 事项 01–03 已有有效测试及门禁通过，无功能退化 |
| TECH-AC-013 | Verification、最终 PR CI、合并及 main CI 均完成 |

## Testing Decisions

按公共模型/异常、分页/序列化、前端 Client、设计检查/差异、运行时协议、配置/流程及 Hooks 分组，先提交目标反例并观察实际失败，再最小实现并观察绿灯。各阻断规则合法/非法契约及实现漂移测试、历史错误码复用及真实 Git 基线测试；兼容预警不阻断，协议分支适用性覆盖；实际 HTTP 断言 status、Content-Type、X-Request-ID、JSON schema、异常与边界，文件/流式验证不访问真实业务。前端编译反例覆盖不合法 Path/Method/参数、返回类型推导，运行测试覆盖超时取消、非标准网关、错误状态/code、Trace 与 BFF。保留既有 135 项测试有效语义，必要时因已确认技术契约变更更新准确预期并说明。完整 make verify 包含静态、单元、真实 PG/镜像、浏览器及 Trace/日志验收。Verification 必须使用文档门禁要求的独立标题“实际命令与结果”“未验证范围”，记录真实 CI/run/job、红绿证据、测试统计、告警及未验证边界；最终核对 main CI。

## Out of Scope

不设计统一幂等流程/表/锁/有效期/检查器，不擅自升 API 版本；不实现认证/RBAC/ABAC/租户体系、统一限流/熔断、CRUD、数据库分页/动态查询、文件管理/对象存储、任务状态机/Worker/队列、SSE 业务事件/WS 管理器、AsyncAPI、独立文档/Mock 平台、自动业务重试。业务接口覆盖率门禁留事项06，DB 专项留事项05，工程化/整体集成留事项07–08。不宣称静态工具能证明任意业务权限、动态调用或幂等正确性；真实 GitLab Runner、生产部署及所有 Harness 实际运行不计入未经验证的结果。

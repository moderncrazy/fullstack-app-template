# 接口设计规范

事项 04：Q1–Q23 已确认。本文规定项目通用技术约束，不预设具体业务架构。实施状态以对应 Task Spec、Verification 与实际 CI 为准；规范确认不代表检查器已实现。

## API-01 唯一设计契约与路径（Q1、Q16）

唯一 HTTP 接口设计契约为 `docs/design/api/openapi.yaml`，OpenAPI 3.1，单个 YAML，使用 tags、paths、components 组织；先确认设计再实现。禁止维护另一份接口 Markdown 定义、JSON 快照或反向生成 YAML 的脚本。FastAPI /openapi.json 是运行时实际契约，前端类型从权威 YAML 单向生成。WebSocket 双向消息的边界见 API-12。

业务路径固定为 /api/v1/{module}/{action} 或 /api/v1/{module}/{resource}/{action}；花括号仅为命名占位，不是 path parameter。module 对应业务模块，采用单数业务名称；resource 按需选择，action 明确业务操作。路径小写 kebab-case，无路径参数、尾部斜杠、文件扩展名及技术实现层名称。GET /health、GET /ready、GET /version 保留技术例外；/version 遵循工程规范 ENG-13。业务模块映射遵循需求规范；业务名称及粒度由 Review 判断，不建立业务动词白名单。

## API-02 HTTP Method 与请求（Q2、Q4）

| Method | 语义 | 业务参数 |
|---|---|---|
| GET | 查询、详情、统计、简单检索，不修改业务数据 | Query |
| POST | 创建、独立业务动作、复杂只读检索 | JSON Body |
| PUT | 更新对象（可按契约局部更新） | JSON Body |
| DELETE | 删除对象 | Query |

普通 HTTP API 不使用 PATCH；GET/DELETE 无 request body。复杂查询、独立状态流转动作等可使用 POST；批量删除优先 DELETE，参数过多时可用 POST JSON Body。HTTP Method 的语义由 Review 核实。认证、追踪等技术 Header 不属于业务 Query/Body；文件、SSE 等协议例外见 API-12。

每个有业务参数的接口使用独立 {Module}{Resource}{Action}Request，GET/DELETE 继承 RequestQuery，POST/PUT 继承 RequestBody。二者基于 Pydantic，拒绝未声明字段；Query 通过明确模型绑定，禁止无约束 dict、Any、kwargs 接收业务参数。无业务参数无需空模型。字段 snake_case，类型显式；必填无默认值，可选明确类型与默认；适用长度、范围、格式、说明使用明确约束。嵌套对象采用明确 Model，枚举使用 Enum/Literal；可复用语义一致的嵌套对象、枚举、分页/时间范围等基础模型，不因字段偶然相同共用整份请求模型。

请求模型负责必填、类型、格式、长度、范围及纯数据间约束，不访问 DB、外部服务或产生业务副作用。对象存在性、状态、业务权限、唯一性及并发由相应 Service/Domain/Repository/DB 判断。

## API-03 operationId（Q3）

operationId 全局唯一、显式声明、snake_case，与路径除版本外的模块、资源、操作对应，例如 order_confirm_receipt、order_item_list。FastAPI 必须显式指定 operation_id，不使用自动生成名称。Python 方法名遵循开发规范（动词优先），不必同 operationId；内部方法重命名不改变接口 ID。兼容字段新增保留 ID；业务语义根本变化分配新 ID，路径调整先影响分析并同步引用；废弃清理当前有效引用，Git 保留历史。多版本规则见 API-10。技术接口保留 health、ready、version。

Wiki 以 operationId:order_cancel 引用现行接口，复用 WIKI013；不复制契约的完整定义。

## API-04 响应模型（Q5）

所有普通 JSON API 必须包含 code、data、error、message 四字段，不因 null 省略；成功 code=0（整数）、error=null；失败 code 为非零整数、data=null、error 为 ErrorDetail。响应头统一 X-Request-ID。例：

```json
{"code":0,"data":{"order_id":"10001","status":"created"},"error":null,"message":"成功"}
```

```json
{"code":102001,"data":null,"error":{"type":"ORDER_NOT_FOUND","fields":null},"message":"订单不存在"}
```

提供 SuccessResponse[T]、ErrorResponse、ErrorDetail、FieldError；业务接口声明独立 {Module}{Resource}{Action}Response，成功 data 采用明确的 {Module}{Resource}{Action}Data（或有相同业务语义的公共数据类型），通过泛型复用封装。必须显式 response_model；无业务返回值可用公共空成功响应，data 为 null，无需虚构 Data Model。列表明确元素类型；分页使用 items/pagination；创建、更新、删除、批量按真实业务结果设计，不直接返回 DAO、数据库内部对象或无约束 dict/Any。API 层统一构造响应；Service/Domain 不构造 HTTP 响应。敏感字段、堆栈及未经筛选的内部对象不得暴露。

## API-05 HTTP 状态码（Q6）

同步普通 JSON 操作成功统一 200（包括创建、更新、删除）；异步受理 202。普通 JSON 不采用 201/204。下载/流式协议例外见 API-12。2xx 成功 code=0；4xx/5xx 失败 code 非零，禁止 HTTP 200 携带整体业务错误、HTTP 错误携带 code=0。整体成功的批量操作允许 data 表达逐项结果，整体原子性由业务决定。

| HTTP | 适用场景 |
|---|---|
| 400 | 非标准字段校验之外的无效请求 |
| 401 | 未认证、凭证无效或过期 |
| 403 | 无权限 |
| 404 | 接口或业务资源不存在 |
| 405 | Method 不支持 |
| 409 | 重复、状态/并发冲突 |
| 413 | 请求或上传过大 |
| 415 | 不支持媒体类型 |
| 422 | 参数校验失败 |
| 429 | 限流 |
| 500 | 未知内部错误 |
| 502 | 上游失败/无效响应 |
| 503 | 服务暂不可用 |
| 504 | 上游或网关超时 |

接口声明正常及实际适用的异常响应，不机械声明所有错误。全局异常由公共机制补充，特有业务异常明确声明。应用控制范围外网关错误可非标准，前端必须识别。全局异常处理器转换校验、业务、HTTP 与未知异常；内部堆栈只进入安全日志。

## API-06 错误码及异常（Q7）

六位整数 MMMEEE，模块编号 MMM，错误编号 001–999；0 成功，100 为系统公共错误，101 起按实际业务模块分配。模块编号通过统一映射配置管理，模块改名/迁移保留已分配编号，不在空模板预置虚构业务模块。错误码不编码 HTTP 状态。

| code | error.type | HTTP | 含义 |
|---:|---|---:|---|
| 100001 | VALIDATION_ERROR | 422 | 参数校验失败 |
| 100002 | BAD_REQUEST | 400 | 无效请求 |
| 100003 | UNAUTHORIZED | 401 | 未认证 |
| 100004 | FORBIDDEN | 403 | 无权限 |
| 100005 | NOT_FOUND | 404 | 资源不存在 |
| 100006 | METHOD_NOT_ALLOWED | 405 | 不支持的 Method |
| 100007 | CONFLICT | 409 | 请求冲突 |
| 100008 | RATE_LIMITED | 429 | 限流 |
| 100009 | INTERNAL_ERROR | 500 | 内部异常 |
| 100010 | SERVICE_UNAVAILABLE | 503 | 服务不可用 |
| 100011 | UPSTREAM_ERROR | 502 | 上游异常 |
| 100012 | UPSTREAM_TIMEOUT | 504 | 上游超时 |
| 100013 | PAYLOAD_TOO_LARGE | 413 | 请求过大 |
| 100014 | UNSUPPORTED_MEDIA_TYPE | 415 | 媒体类型不支持 |

公共定义在 infrastructure/errors，业务定义在所属模块 domain/errors.py，使用统一强类型 ErrorDefinition（code、type、http_status、message）。业务代码 raise BusinessError(已定义错误)，全局异常处理转换为统一响应；不在 Service/Domain 构造 HTTPException/JSONResponse 或硬编码业务错误码。未知异常公开通用消息。code 与 error.type 项目级唯一，不重用已废弃编号。提示文案变化保留编号/type；语义变化新分配，状态码变化需影响分析。Git 保留历史，不维护另一份 Markdown 或数据库错误清单；OpenAPI 明确各接口适用错误码、type、HTTP 状态并与代码定义校验。前端依据生成契约处理必要异常，默认 message 作为提示依据。技术实现：各错误响应使用 x-error-codes 声明 code/type，HTTP 状态由所属 responses key 决定；顶层 x-public-errors 声明公共 code/type/http_status，与公共代码定义双向校验，供前端生成公共错误常量。它是同一 OpenAPI 契约的一部分，不新建错误清单。旧模板中非六位的技术错误码在本事项迁移为已确认公共编号，不新建业务错误码。

## API-07 分页、排序、过滤（Q8）

普通列表默认页码分页，大规模/滚动按需游标，数据量明确可控的字典/枚举可不分页；不可控数据不提供无上限全量查询。页码 page（整数，默认 1，≥1）、page_size（整数，默认 20，1–100），特殊上限在契约明确理由，禁止 -1 全量。PaginationQuery、Pagination、PaginatedData[T] 为公共模型。data={items:[...],pagination:{page,page_size,total,total_pages}}。无匹配 items=[]、total=0、total_pages=0；超最后页 items=[]，不报错或跳页。

游标 cursor（不透明字符串或 null，默认 null）、page_size 同默认约束；data={items:[...],pagination:{next_cursor,has_more,page_size}}，next_cursor 字符串/null，不强制 total。提供 CursorPaginationQuery、CursorPaginatedData[T] 及所需元数据类型，不实现通用游标生成/解析及数据库查询。

排序 sort_by（允许字段由 Enum/Literal 声明）、sort_order（asc/desc），确定性默认排序，重复值使用唯一字段最终排序。禁止直接拼接客户端排序值进 SQL。多字段排序按需求显式设计。页码分页不承诺并发变化时无重漏。过滤在具体 Request Model 显式定义，多个过滤默认 AND；复杂 OR/嵌套使用 POST Search 和明确模型。不暴露通用动态 SQL 查询表达式或任意数据库字段。

## API-08 数据类型、序列化（Q9）

JSON Body 普通整数/布尔值使用对应 JSON 类型，不接受数字字符串冒充整数；Query 按声明从字符串解析，不将非法值静默转默认。普通数值 number 仅用于允许近似的数据。对象/数组明确类型，null 必须显式允许。

| 语义 | API 格式 |
|---|---|
| bigint 业务 ID | 十进制字符串（避免 JS 安全整数溢出），内部 int |
| UUID / 业务编号 | string |
| 普通数量、页码 | integer |
| 日期 | ISO 8601 date，YYYY-MM-DD，无时区转换 |
| 日期时间 | 输入带时区偏移或 Z；输出 UTC 毫秒 ISO 8601，如 2026-12-01T02:30:00.000Z |
| 纯时间 | ISO 8601 time |
| 时长 | 整数且字段注明单位，如 duration_ms |
| 时区 | IANA 名称 |
| 金额/汇率/精确比例 | Decimal 十进制字符串；不使用 float/JS Number 精确计算 |
| 枚举 | 稳定小写 snake_case 字符串 |

时间范围默认左闭右开；前端按用户或业务时区展示。不以 Unix Timestamp 为普通时间格式。金额精度、单位及舍入由业务确定，不强制两位小数；前端按需使用十进制计算库。缺失/null/空字符串/空数组/空对象/0/false 区分；PUT 局部更新缺失字段不改，允许 null 的字段显式 null 表示清空。必填响应字段不得因 null 省略，列表无值为 []。禁止内部枚举序号或展示文案作为业务枚举。

## API-09 幂等性边界（Q10 修订）

不提供统一幂等处理流程、公共组件、Idempotency-Key 强制规则、幂等表、Redis 锁、默认有效期或重试策略；不新增通用幂等检查器。只保留 HTTP Method 基本语义；具体幂等性、事务与并发行为由业务需求决定，必要时写入 Wiki 及 Spec、实施并验证。

## API-10 版本及兼容性（Q11 修订）

使用 URL Path Versioning /api/v1、/api/v2 等，不使用 Header/Query Versioning。新增接口/可选请求字段、放宽请求限制通常兼容；删除/重命名字段、修改类型/Method/Path、增加必填请求、收紧约束、改变错误码或字段语义属于破坏性变更；新增响应字段/枚举需评估实际调用方（枚举可能破坏穷举处理）。CI 识别典型结构破坏性变更并预警，不自动阻断或升级版本。

是否升级版本、保留/废弃旧接口由实际业务和用户决定，Agent 不擅自决定。多版本存在时仍共用一个 YAML，分别定义请求/响应，尽可能复用业务 Service/Domain。v1 原 operationId，v2 使用 _v2 后缀（依版本号类推），全局唯一；废弃接口 deprecated:true。Spec 记录兼容及部署顺序；不预置多版本管理框架或空目录。

## API-11 安全（Q12）

不预设 OAuth/JWT/Session、用户/角色/权限表、RBAC/ABAC、SSO、多租户及限流组件；由实际项目决定。接入认证后区分 Public、Authenticated、Authorized，OpenAPI security 明确认证要求；角色、权限和数据范围由 Wiki/Spec 定义。不能信任客户端提供的身份及权限；密码、Token、密钥不放 URL Query；不泄露敏感响应及内部异常；外部输入明确校验、参数化 SQL，日志脱敏遵循既有规范。CORS、限流等按实际风险与部署设计。CI 校验 security 声明结构及引用，不判断业务授权正确性。

## API-12 特殊协议（Q13–Q15）

文件上传 POST multipart/form-data，文件及业务字段 snake_case，成功/失败仍 JSON 四字段；大小、类型按接口限制，防文件名路径穿越，不直接使用客户端名作可信存储路径，按风险检查内容。文件下载 GET Query，200 返回声明 MIME Type 的文件流，Content-Type、Content-Disposition、X-Request-ID；异常在流开始前返回对应 ErrorResponse。大文件允许流式传输。OpenAPI 声明 multipart、文件参数、响应媒体类型；不预置文件服务、OSS/MinIO、文件表、分片、预签名或扫描组件。

异步任务提交成功 202 + JSON 四字段，表示已受理而非执行成功；状态查询 200，任务失败在 data 中表达（查询成功外层仍 code=0）。按需提供提交、状态/列表、取消、重试接口；任务模型、状态机、进度、持久化、超时、并发、保留、Worker/队列由业务/技术方案决定，不内置统一任务系统。

SSE GET Query 或 POST JSON Body，成功 200 text/event-stream，Cache-Control:no-cache、X-Request-ID；HTTP Streaming 明确媒体类型。流建立前按 HTTP 状态及 ErrorResponse，建立后按声明协议传递错误，不修改已发 HTTP 状态。断开、重连、心跳、结束、事件格式按业务决定；不统一事件模型。WebSocket 遵循版本及固定路径命名，连接认证/消息/生命周期按业务设计，不要求消息四字段封装。OpenAPI 是 HTTP 权威契约，不声称完整描述 WebSocket 消息；消息及事件内容、生命周期在具体 Task Spec 中明确，暂不引入 AsyncAPI、连接管理器或消息持久化。

## API-13 OpenAPI 文件细则及维护（Q16）

每个 HTTP 业务操作 tags 对应模块、summary、description、operationId、适用 parameters/requestBody、responses、security、deprecated；不重复完整 Wiki 业务规则。业务请求/响应对象在 components.schemas 定义，通过本地 $ref 引用；基础 Query 参数可内联。字段 type/description、required、默认值、format、enum、范围、长度、pattern 按适用性声明，复杂字段按需 examples。OpenAPI 3.1 格式及重复 YAML key、引用和定义合法性必须校验。

流程：Wiki 确认 → to-spec → 独立需求/Spec 基线 → api-design 确认 YAML → api-review → TDD 后端及前端 → 生成类型/一致性/运行测试 → Verification。禁止反向生成 YAML 覆盖错误实现；实际契约调整先影响分析，业务变化返回 grilling。

## API-14 前端及 BFF（Q17）

frontend/src/shared/api/generated.ts 从 YAML 单向生成，禁止手改或重复定义契约 Request/Response；可独立定义 UI 表单/展示/状态模型。业务 API 放所属 features/<module>/api，不集中放 shared；hooks/stores 管数据状态，组件/页面展示交互，不直接发起网络请求。

公共 HTTP Client 位于 infrastructure/http，基于原生 Fetch，统一 Base URL、Query/JSON 序列化、HTTP 状态、四字段解析、网络/超时/取消、Request ID、既有 Trace。请求 Path/Method/参数/响应由生成类型实际约束，不依赖调用方任意泛型或不安全断言。成功 2xx/code=0 返回 data；标准失败抛统一 API 异常（http_status、code、error、message、request_id），状态/code 不一致为契约异常，网络/超时/非标准网关响应分别处理。文件/流使用明确专用调用方式。无自动业务重试、全局弹窗、预设登录跳转及 Token 刷新。

BFF 后端调用用强类型 Client；纯代理保留状态、响应语义、Request ID 与 Trace，不重复定义后端契约；独立聚合接口明确自身契约。敏感配置不传浏览器，不重复核心业务规则。现有技术状态探针及其 BFF 入口保留实际行为。

## API-15 契约检查及命令（Q18）

L1 设计规范，L2 YAML 对 FastAPI 运行时 OpenAPI 完整结构比较（含描述、tags、参数、schema、headers、security 等，仅忽略对象键顺序与序列化格式），L3 前端生成及调用静态约束，L4 真实 HTTP 请求/响应验证。运行时差异输出 MISSING / UNEXPECTED / MISMATCH、准确路径/操作、设计及实际值；不得以忽略真实字段掩盖漂移。

提供 make api-check、make api-design-check、make api-generate（仅 YAML→前端类型及公共错误常量）、make check、make verify；设计阶段支持单独设计检查，不要求尚未实施的运行时已一致；完整门禁不能跳过 L2。API YAML、后端 API/schema、前端调用、检查器及相关配置变更按影响触发检查；Wiki 引用、CHAIN004、前端依赖及类型检查复用。Hooks 校验暂存快照，CI 全量。运行时契约测试使用隔离合成接口验证实际状态/JSON/schema/媒体类型/请求头/序列化/协议；不自动调用全部写接口，业务测试覆盖率在事项 06 确认。

## API-16 确定性门禁（Q19）

| 规则 | 检查范围 | 处理 |
|---|---|---|
| API001 | YAML 与运行时完整结构一致 | 阻断 |
| API002 | OpenAPI 3.1、YAML 重复 key、引用 | 阻断 |
| API003 | 路径命名、版本、模块归属 | 阻断 |
| API004 | HTTP Method、参数位置 | 阻断 |
| API005 | operationId 命名、唯一、显式声明 | 阻断 |
| API006 | 必填描述及 schema 定义 | 阻断 |
| API007 | Request Model 命名/继承 | 阻断 |
| API008 | 请求字段命名/类型/未知字段拒绝 | 阻断 |
| API009 | Response Model 命名/继承 | 阻断 |
| API010 | 四字段结构及类型 | 阻断 |
| API011 | 状态码及错误响应声明 | 阻断 |
| API012 | 错误码分配、唯一及历史复用 | 阻断 |
| API013 | 错误定义与契约一致性 | 阻断 |
| API014 | 分页参数及响应结构 | 阻断 |
| API015 | 排序参数/允许字段约束 | 阻断 |
| API016 | 数据类型、序列化、枚举 | 阻断 |
| API017 | security 声明合法性 | 阻断 |
| API018 | 文件、SSE、Streaming 契约 | 阻断 |
| API019 | 前端生成类型及调用契约 | 阻断 |
| API020 | 前端网络调用层级/封装 | 阻断 |
| API021 | Git 基线典型破坏性结构变更 | 预警 |

按协议适用规则：普通 JSON、multipart、下载、SSE、WebSocket 不机械套用相同封装；WebSocket 校验适用的路径/参数而非 HTTP operationId。不得提供通用 skip/ignore 绕过门禁。静态检查依据可判定的显式模型/标记/语法，真实行为通过测试，业务粒度、Method 语义、字段设计、敏感暴露、业务错误、权限、性能、幂等、版本和协议选择由 Agent Review 判断。每条确定性规则具备正反例；真实 Hooks 验证违规阻断。复用现有 WIKI013/CHAIN004/TS/依赖门禁及 DB 检查，不重复建设。

## API-17 公共基础组件（Q20）

实际交付 RequestQuery、RequestBody、SuccessResponse[T]、ErrorResponse、ErrorDetail、FieldError、ErrorDefinition、BusinessError、全局异常处理、PaginationQuery、Pagination、PaginatedData[T]、CursorPaginationQuery/CursorPaginatedData[T]、bigint ID/Decimal/UTC 类型。位于 backend/app/infrastructure/schemas 与 errors 按职责拆分，复用现有 responses/handlers，不重复建设。

前端 infrastructure/http 实现强类型 Client、Query Serializer、Response Parser、ApiError、超时/取消、Request ID/Trace、文件上传下载与通用流式读取；不实现 SSE 业务事件解析器及 WebSocket 管理器。仅通用技术能力，不预设 CRUD Controller/Service、数据库分页/动态过滤、通用 Repository、幂等、认证、重试、限流、文件管理或任务系统。组件必须可使用且有测试；不增加虚构业务模块/表、Redis/队列等运行依赖。

## API-18 文档入口（Q21）

复用 FastAPI /docs、/redoc、/openapi.json，Local/Test 默认开启，Prod 默认关闭；通过既有 YAML 与强类型配置机制控制，允许项目明确开启及按需访问控制。关闭公开入口不影响业务及内部生成运行时 OpenAPI 的能力。Swagger UI 按模块展示说明、模型、状态及错误、认证、文件/流契约；curl/实际客户端用于文件、SSE、WS 调试。可导入第三方工具，不强制采购、不作为权威来源。不建独立文档/Mock/调试平台或文档认证组件。

## API-19 Skills 及流程（Q22）

新增 skills/api-design/SKILL.md、skills/api-review/SKILL.md，Harness 无关，由 AGENTS.md 编排。api-design 读取规范/Wiki/Spec、检索 operationId、影响分析、业务歧义/版本决策返回 grilling、只修改 OpenAPI、执行设计检查、输出实施要求，交给 TDD。api-review 默认只读，设计完成/交付时增量审查，用户主动发起可全量审查；检查需求、模型、错误、安全、兼容、实现及测试，提出证据、影响、建议，不直接修改代码。无 API 变更时不强制全量审查，不另建查询 Skill。

## API-20 实施及验收（Q23）

以事项 04 独立 Spec 的 TECH-AC-001–013 为验收依据，单实施分支、单 PR；每组新增能力真实红绿验证，不弱化既有测试、权威契约或门禁。业务表/接口只用隔离合成测试，不进入正式模板；运行时原有健康、数据库、日志、Trace、配置、Wiki 与部署能力保持，按已确认规范迁移技术错误码。最终须完成 Verification、PR CI、合并及 main CI。幂等/版本框架、认证、CRUD、DB 专项规则、业务测试覆盖率、工程部署专项及其他已列范围外能力不提前实施。

具体工具命令、模型与协议使用约定见 [API 工具使用说明](../templates/api/usage.md)。

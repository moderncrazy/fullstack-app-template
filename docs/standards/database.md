# 数据库设计规范

## DB-01 唯一结构定义与归属（Q1）
`docs/design/database/schema.sql` 是唯一 PostgreSQL 目标结构定义，统一单文件；用 COMMENT ON 描述表、字段含义及单位。完整字段集中在 CREATE TABLE，禁止增删/重命名字段的 ALTER、表 DROP/RENAME、CTAS、隐式继承/LIKE、动态 DDL 绕过最终结构，允许不改变字段集合的约束声明。实际目标环境人工执行变更，禁止应用启动、Hooks、CI/CD 自动执行 DDL，不引入 Migration。
每表只有一个业务归属模块，默认 public schema，不强制模块 schema 或表名前缀；表拆分、冗余、范式按业务决定。数据归属与集中 DAO 位置独立；跨模块只读 JOIN 允许，跨模块写入调用数据拥有者公开业务方法。

## DB-02 命名与公共字段（Q2）
表和字段小写 snake_case，表名复数，主键 id，外键如 order_id。默认 bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY，特殊情况 uuid 或其他合理键；业务编号独立定义。公共字段不强制全部表具备：
| 字段 | 类型 | 规则 |
|---|---|---|
| id | bigint | 默认主键，特殊表按需 |
| created_at | timestamptz | 实体表默认包含，DEFAULT CURRENT_TIMESTAMP，创建后不改 |
| updated_at | timestamptz | 可修改实体表默认包含，INSERT 默认 CURRENT_TIMESTAMP，UPDATE 默认由统一 Trigger Function 自动更新 |
| created_by / updated_by / deleted_by | 关联用户主键类型 | 按需 |
| deleted_at | timestamptz | 按需，NULL 表示未删除 |
| version | bigint | 按需乐观锁，初始 0 |
Trigger Function 与绑定 Trigger 在 schema.sql 中定义，只绑定有 updated_at 的表；Repository 不重复维护更新时间。时间统一 UTC。关系表、不可变事件、日志等按实际需求选择公共字段，不强制审计、租户、软删除或乐观锁，不使用隐式公共 DAO 继承。

## DB-03 类型与空值（Q3–Q4）
| PostgreSQL | Python 物理字段映射 |
|---|---|
| smallint / integer / bigint | int |
| text / varchar | str |
| boolean | bool |
| numeric | Decimal |
| real / double precision | float |
| timestamptz / timestamp | datetime |
| date | date |
| time | time |
| interval | timedelta |
| uuid | UUID |
| bytea | bytes |
| jsonb | 明确 JSON 类型 |
| array | 对应元素类型的 list |
整数按范围选型；无业务限长用 text，有明确限制用 varchar(n)；金额 numeric(p,s)，精确小数 numeric，近似计算可 double precision；时间点 timestamptz、日期 date、时刻 time、周期 interval。JSONB 不规避正常关系建模，大文件按需选对象存储或 bytea，不强制新增服务。API bigint ID、Decimal 按 API 规范字符串传输，不在 DAO 使用传输类型。
必填 NOT NULL，可选/未知允许 NULL，不使用空串、0、-1、特殊日期替代 NULL。默认值须有真实语义，统一 DDL 定义，不由 DAO 重复维护；INSERT 省略默认字段或使用 DEFAULT，业务计算初值由 Service/Domain 负责。UPDATE 区分未提供与显式 NULL。Python 类型与可空性和 DDL 对应，主键等隐式非空亦检查。

## DB-04 枚举（Q5）
默认 text，仅代码维护合法枚举，后端 Enum/Literal 校验，API 契约与生成前端类型保持一致；默认不使用 CHECK 或原生 ENUM 限制枚举，除非用户明确要求。注释描述用途，不重复枚举值清单。状态字段 status 或语义明确的 xxx_status，字符串值小写 snake_case；二元值 boolean。高容量/高频或外部约定可采用 smallint/integer，须显式稳定映射，不依赖声明顺序。动态业务分类按需建表。初始状态由业务决定，状态流转由 Domain/Service 负责，必要时原子条件 UPDATE，不使用 Trigger 实现业务状态流转，不预置状态机或字典框架。

## DB-05 外键、唯一性、约束及索引（Q6–Q8）
物理外键默认推荐，逻辑外键用于跨系统、历史快照、独立生命周期、明确性能/分片等场景，说明关联及维护责任。字段类型与被引用主键/唯一字段一致，命名 fk_<表名>_<字段或语义>，可空按业务。跨模块、自关联允许；默认 NO ACTION 省略，不显式 RESTRICT；CASCADE/SET NULL 有明确依据，SET DEFAULT 不作为默认方案。不要默认级联删除。
业务唯一性须由 UNIQUE/唯一索引保证，支持组合、部分、表达式和按需 NULLS NOT DISTINCT，命名 uk_<表名>_<字段或语义>。CHECK 仅按需约束稳定单行完整性，命名 ck_<表名>_<字段或语义>；枚举例外遵循 DB-04，动态/跨表/复杂业务规则由代码及事务处理，不通过 Trigger/存储过程实现复杂业务校验。Service 可提前检查以友好提示，最终以数据库唯一性为准；Repository 识别具体约束错误，转为应用异常并保留异常链，不暴露原始数据库错误。
索引按真实 WHERE/JOIN/ORDER BY、数据量和写入成本设计，默认 B-tree，按需 GIN/GiST/BRIN/Hash、部分/表达式/INCLUDE 索引。普通 idx_<表名>_<字段或语义>，唯一 uk_，命名不超过 PostgreSQL 标识符 63 字节。联合索引按实际查询，不机械按区分度排序；不重复主键/唯一索引，不强制外键或公共字段索引，关键场景评估 EXPLAIN ANALYZE（写入语句注意副作用）。目标索引定义在 schema.sql，生产大表按需人工 CONCURRENTLY，不自动推荐、创建或定时维护索引。

## DB-06 删除与生命周期（Q9）
物理删除、软删除、业务作废、归档及清理按业务决定；业务作废不等于删除。不默认统一软删除。软删除用 deleted_at，可选 deleted_by，不重复 is_deleted；普通查询显式排除已删除记录，无全局过滤；唯一性和关联软删除按业务，不自动级联。恢复按需求提供，校验唯一性、关联及业务状态，不预置回收站。保留期限、清理及归档由业务定义；批量操作评估事务与锁。备份灾备属运维。

## DB-07 初始化（Q10）
schema.sql 仅目标 DDL，按需创建同目录 seed.sql（系统运行必要的基础 DML，不含 DDL），不混入测试、演示、真实敏感数据；业务初始化另按需管理，测试用 fixture。目标环境人工执行，本地/CI 隔离环境可自动初始化。seed 应安全重复执行、不产生重复、不擅自覆盖已有业务数据；不默认 TRUNCATE、DROP、无条件 DELETE、管理员/默认密码/角色/字典。不引入 seed 版本框架。隔离 PostgreSQL 验证目标结构、适用 seed 执行及重复执行。

## DB-08 数据库基础设施与事务（Q11）
Psycopg 3 + psycopg_pool，默认同步；不预置两套池。每应用进程一个池，由 FastAPI Lifespan 初始化/关闭，配置通过统一 YAML/环境声明；显式获取释放连接，不长期持有全局单连接，Repository 不创建池或连接。默认 READ COMMITTED，按业务需要其他隔离级别。不默认多数据源、读写分离或分片。
完整用例 Service 管理事务边界，正常提交、异常回滚。同一原子操作共享同一连接；跨模块公开 Service 显式传递连接，被调用方不得提交或回滚外层事务；Repository 不独立 commit/rollback，Domain 不依赖数据库；不通过 ContextVar/全局连接隐式传播，不预置 transactional 装饰器、Unit of Work 或自动事务重试。默认不在事务内耗时外部调用，跨系统失败、重试、补偿/对账按业务定义。
| 风险 | 优先考虑机制 |
|---|---|
| 重复数据 | 唯一约束 |
| 库存竞争 | 条件原子 UPDATE |
| 状态竞争 | 原状态条件 UPDATE |
| 并发编辑 | 乐观锁 |
| 多步计算 | 行级悲观锁 |
| 重复请求/消费 | 业务按需幂等 |
| 跨进程共享资源 | 按需分布式锁 |
| 跨系统一致性 | Outbox、补偿或对账 |
实际并发控制方法按 DEV-06 标记 @concurrency，按业务风险测试真实并发，不统一预置业务机制。

## DB-09 人工变更与回退（Q12）
先提交 Wiki/Spec 基线，先修改完整目标 schema.sql 并审查，再按变更前实际结构编写当前 development/tasks/<task>/database-change.sql，存在安全方案时编写 database-rollback.sql；记录 Git 基线、影响、风险、验证和发布顺序。任务 SQL 是交付物，不是历史迁移链。全新环境执行最新 schema.sql 和适用 seed；已有环境人工审核执行适用增量，不要求历史脚本依次执行。增量不强制幂等，不用 IF EXISTS/IF NOT EXISTS 掩盖漂移，按实际 DDL 选择事务。
新增/修改/删除字段、类型、约束、索引需评估历史数据、锁、转换、兼容性；高风险删除、不可逆转换、大范围数据修改须用户明确确认。安全回退才提供脚本；不可回退明确原因与备份/恢复方案，结构恢复不等于数据恢复。不默认零停机、多阶段部署或自动回退。
CI 在隔离数据库执行 Git 基线 schema + 当前增量，与独立初始化的目标 schema 比较实际结构（表、字段类型/精度/可空/默认、约束、索引、identity/sequence、函数/trigger、注释等），存在 rollback 时验证回到基线结构。涉及数据变化另按风险测试。仅验证当前任务变更，不重跑历史任务，不访问目标业务库。

## DB-10 DAO 与 Repository（Q13）
每表在 backend/app/infrastructure/database/dao/ 恰有一个完整 dataclass 表定义，使用字面量 __tablename__（public 可省略前缀），所有列显式同名类型注解，默认 <实体>Row。DAO 仅数据结构，不含 SQL、业务枚举、CRUD 或业务逻辑，不继承隐式字段，不重复 DDL 默认值，不直接作为 API 响应。集中定义可供各 Repository 引用，不改变数据写入所有权。
模块 repositories 实现参数化手写 SQL、显式连接及结果映射，不定义数据结构、不做业务编排或提交回滚。专用查询结果模型按模块独立文件（如 models.py），不声明 __tablename__，不纳入表结构映射。按实际查询返回完整 Row、投影、JOIN、聚合或标量；默认显式 SELECT 列、不用 SELECT *，强类型结果，Psycopg cursor row_factory 或显式映射。动态字段/排序使用白名单、安全 SQL 组合，业务参数绑定；禁止 ORM、Query Builder、不可信拼接。SQL 默认在 Repository 文件内，复杂情况按需独立文件。不预置 BaseRepository、通用 CRUD、分页或 UPSERT 业务框架。职责与 SQL 设计由 Review 审查。

## DB-11 检查边界（Q14）
保留既有 DB001–DB004 诊断语义，扩展确定性门禁：DDL 合法性及唯一完整定义；表、字段名和数量双向比对；DAO 唯一与指定目录、字面量表名及显式字段；字段类型兼容性和可空性（不比较默认值或 Python 无法表达的数据库精度）。明确支持类型及异常诊断，不静默跳过未知类型。真实隔离 PostgreSQL 验证 Schema、适用 Seed、当前任务增量与回退的执行和结构一致性。连接池/事务基础设施纳入常规测试。
不单独检查 Repository SQL、返回映射、SQL 业务正确性、Repository 内数据模型、DAO 职责、Trigger 行为、索引性能、业务枚举或表归属语义；职责及设计 Review，业务行为通过实际业务测试按需覆盖，业务测试覆盖要求留事项06。无单条 SQL 自动执行或 SQL 静态分析引擎。

## DB-12 Skills 与开发流程（Q15–Q16）
database-design：读取需求、规范、Spec、目标结构和 DAO，未决业务 grilling；修改目标 schema、适用 seed、增量/安全回退，补充 Spec 影响，运行设计检查；不直接修改 DAO/Repository 或业务实现。database-review 始终只读，分别设计/实现阶段审查，核对数据归属、类型、默认、约束、索引、风险、变更/回退、实现映射、SQL 安全、事务及验证证据；输出位置、依据、影响、建议与 Critical/High/Medium/Low，不自动整改或擅自执行目标环境 SQL。
Wiki/Spec 基线独立提交 → 适用 database-design/api-design（顺序按依赖）→ 对应设计 review → TDD → 实现 review → Hooks/CI → Verification → 合并及目标分支 CI。结构/seed 变更触发设计及 review；DAO/Repository/事务修改仅触发实现 review。make db-design-check 不要求 DAO 已实施，make db-check 完整契约，make check/test/verify 复用既有入口。Hooks 暂存快照按影响并集静态检查，不启动数据库、不执行增量；CI 完整验收。Verification 记录 Git 基线、变更对象、增量/回退文件及实际结果、DDL/DAO 检查、测试、风险和未验证范围；仅 Repository 改动不要求增量脚本。未实现检查不得宣称已完成。

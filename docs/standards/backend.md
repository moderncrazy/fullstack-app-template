# 后端开发规范

## BE-01 结构
Python / FastAPI / PostgreSQL，模块化单体。目录：
```text
backend/app/
  main.py
  core/
  features/<module>/
    __init__.py
    api/
    schemas/
    services/
    repositories/
    domain/
    clients/
  infrastructure/
    config/
    database/
      dao/
    cache/
    http/
    logging/
    telemetry/
    exceptions/
  shared/
```
main 与 core 负责应用装配、配置加载、生命周期；通用配置类型位于 infrastructure/config，避免基础设施反向依赖装配层。模块内按实际职责创建文件；api/create_order.py、services/create_order.py、repositories/order_writes.py、domain/order_status.py 等，不先平铺成超长文件。

## BE-02 分层职责与允许依赖
| 层 | 职责 | 允许依赖 |
|---|---|---|
| API | HTTP、参数、响应转换 | 本模块 schemas/service、公共协议能力 |
| Schemas | 请求/响应模型 | 本模块 domain 类型、shared |
| Service | 用例编排、事务、跨模块协作 | 本模块 domain/repository/client、其他模块公开业务入口、infrastructure/shared |
| Domain | 规则、状态转换、计算、领域异常 | 本模块 domain、shared |
| Repository | 参数化 SQL、结果映射 | 集中 DAO、本模块查询模型/domain 类型、infrastructure/shared |
| Client | 模块专属外部服务适配 | 本模块必要数据类型、infrastructure/shared |
| Infrastructure | 通用技术能力 | infrastructure/shared |
| Shared | 无业务语义的纯能力 | shared |
core 可装配各模块；模块公开入口只导出必要契约。禁止反向依赖。API 不直接操作 SQL 或执行业务计算；Service 不处理 HTTP 协议和 SQL 实现；Domain 不依赖网络、数据库和 Web 框架；按 API 规范仅允许引用纯 ErrorDefinition/BusinessError，Schema 可复用纯 infrastructure/schemas 请求/响应/序列化类型，不得依赖 HTTP 处理、数据库或 I/O 实现；Repository 不决定业务流程，不独立 commit/rollback。

## BE-03 跨模块调用与事务
同一 FastAPI 进程内必须使用直接 Python 方法调用，不通过 HTTP 请求自身服务，也不调用目标模块路由函数。跨独立部署服务才用网络契约。
```python
# order/services/create_order.py
from app.features.inventory import reserve_stock

# inventory/__init__.py
from .services.reserve_stock import reserve_stock
__all__ = ["reserve_stock"]
```
禁止从其他模块内部 repositories/domain 等直接导入。跨模块只读 JOIN 可用于查询、报表、统计；不得借此绕过权限、数据隔离或业务规则。禁止其他模块直接 INSERT/UPDATE/DELETE 所属模块的数据；写入调用所有者的公开业务方法。
同一原子业务操作由外层用例 Service 管理事务，必要时向被调用模块传递同一事务上下文；被调用方不得擅自提交或回滚。业务数据所有权及 SQL 行为由评审核对。

## BE-04 编码及调用链
使用具名函数和显式 if，禁止 lambda、三元表达式、多 for 或嵌套推导式/生成器。允许单层推导式及常规 and/or。文件与函数规模见 [通用规范](development.md)。
所有业务入口必须 @chain，所有业务规则及并发契约按通用规范标记。调用链包含跨模块公开方法及其内部自有方法，直到外部边界。公共异常在 HTTP 边界统一转换，内部错误详情不对外泄露。SQL 及 DAO 见 [数据库规范](database.md)，接口见 [接口规范](api.md)。

## BE-05 示例及验收
脚手架应提供 GET /health（不依赖数据库）及 GET /ready（只读 SELECT 1，数据库不可用时 503）；均返回统一 JSON 契约，具备完整 @chain 和追踪。两条健康接口由无真实资源 API 集成测试与真实 PostgreSQL 验收覆盖，门禁见 DEV-12。

## BE-06 Python 命名与类型
目录、文件、函数、变量 snake_case，类和类型 PascalCase，常量 UPPER_SNAKE_CASE，布尔值 is_/has_ 等表达判断，测试 test_<可观察行为>。业务函数显式标注参数、返回类型（无返回用 None）；可空类型显式，外部未知值进入业务前完成解析。禁止 Any 绕过类型校验。
模型：HTTP Request/Response 在 schemas；用例 Command/Result 在 services 按用例组织；领域实体/状态在 domain；完整 DAO Row 在 infrastructure/database/dao，模块查询结果在 repositories 独立模型文件；Repository 实现不定义数据结构（Review）。按需创建，简单查询不必引入全部模型。
## BE-07 抽象与继承
禁止继承 typing.Protocol 和 typing_extensions.Protocol，包括导入别名、模块限定名、泛型及静态可追踪赋值别名。禁止通过间接包装规避；普通类、具名函数、显式依赖与组合优先。业务类禁止多重继承，深层业务继承默认禁止。框架必需的单继承（如 Pydantic BaseModel）与统一异常基类允许；ABC 仅在真实契约需求经评审时使用，不得用于规避禁令。
禁止示例：
```python
from typing import Protocol

class OrderRepository(Protocol):
    ...
```
## BE-08 业务逻辑与异常（Q13、Q15）
请求格式由 Schema/API 校验，业务状态/计算/规则由 Domain 负责，Service 负责业务编排与事务，Repository 负责 SQL 原子操作，Client 负责协议适配。跨模块公开 Service 是业务入口，维护完整 @chain；规则方法 @logic 带对应 Wiki requirement。
区分请求校验、具名业务规则/冲突异常、数据访问异常、外部服务异常及未知系统异常。Domain/Service 不直接抛 HTTPException；HTTP 边界全局映射状态与业务 code。禁止裸 except、吞异常、错误返回成功或空对象；仅在恢复、转换、补偿、资源清理等明确目的时捕获，转换保留原始异常链（raise ... from exc）。同一异常不重复记录堆栈，未知异常统一处理，不对外暴露内部堆栈、SQL 参数、密钥或敏感值。明确允许降级的非关键能力在指定边界处理，不影响主业务。
事务失败不得提交不完整操作。具体事务与并发要求见 [数据库规范](database.md)。

## 后端测试

遵循 [测试规范](testing.md)。按业务行为选择 pytest 单元/API/集成测试，真实资源使用隔离实例及 real_resources 标记；普通 pytest 不执行真实资源测试。不机械为每个方法新增测试。

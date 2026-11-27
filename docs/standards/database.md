# 数据库设计规范

## DB-01 唯一结构定义
项目根目录 docs/design/database/schema.sql 为唯一 PostgreSQL 目标结构定义，统一单文件。物理结构用 SQL DDL 表达；表、字段的含义、单位和状态用 COMMENT ON 描述。最终表字段集中于 CREATE TABLE，不以迁移历史代替目标结构。数据库实际变更由人工执行，不引入 Migration 机制，应用启动不得执行 DDL。

## DB-02 命名与字段
表和字段小写 snake_case，表名复数；主键 id，外键如 order_id，索引/约束名体现归属。
默认主键 bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY；需要独立生成标识时可用 uuid；业务编号单独定义并按需唯一。
发生时间 timestamptz，纯业务日期 date，金额使用约定精度 numeric；必填 NOT NULL，默认值须有真实业务语义。普通外键沿用 PostgreSQL 默认动作，不显式 RESTRICT；级联、置空须有明确业务依据。唯一性由数据库约束保证，普通索引按实际查询设计。

## DB-03 DAO 一一映射
每张表在 backend/app/features/<module>/repositories/ 内恰有一个完整表定义，字面量 __tablename__ 对应表名，所有列使用同名类型注解。public 可省略前缀，其他 schema 用限定名。
```python
from dataclasses import dataclass

@dataclass
class OrderRow:
    __tablename__ = "orders"
    id: int
    status: str
```
CI 双向比较表名与字段名称及数量，阻断缺失、多余、重复映射。检查范围仅限表和字段定义，不比较 CRUD SQL、类型或可空性。查询结果类型可按实际列独立定义。

## DB-04 数据访问
业务读写统一使用参数化手写 SQL，禁止 ORM、Query Builder、拼接不可信输入。SQL 归属数据拥有模块的 repositories。跨模块写入走拥有者公开方法，允许只读 JOIN，详见 [后端规范](backend.md)。
事务、公共字段、初始化、数据生命周期等进一步细节待确认。当前仅规范，尚未迁入检查器。

# 数据库设计规范

## DB-01 唯一结构定义
项目根目录 docs/design/database/schema.sql 为唯一 PostgreSQL 目标结构定义，统一单文件。物理结构用 SQL DDL 表达；表、字段的含义、单位和状态用 COMMENT ON 描述。最终表字段集中于 CREATE TABLE，不以迁移历史代替目标结构。禁止增删/重命名表字段的 ALTER、表 DROP/RENAME、CTAS、隐式继承/LIKE 及动态 DDL 绕过显式字段定义。允许不改变字段集合的约束声明。数据库实际变更由人工执行，不引入 Migration 机制，应用启动不得执行 DDL。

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
公共字段、初始化、数据生命周期等进一步细节待确认。表和字段映射由 `make check` 检查。

## DB-05 事务与并发（Q16）
完整业务用例 Service 管理事务边界。同一原子操作的全部数据库写入必须共享事务；跨模块公开 Service 显式传递同一事务上下文。Repository 不独立 commit/rollback，Domain 不管理数据库事务；被调用模块不得擅自提交/回滚外层事务。异常不得导致不完整操作被提交。默认不在事务中执行耗时外部网络调用；跨系统一致性必须定义失败、重试、补偿或对账策略。
| 风险 | 优先考虑机制 |
|---|---|
| 重复数据 | 唯一约束 |
| 库存竞争 | 带数量条件的原子 UPDATE |
| 状态流转竞争 | 带原状态条件的 UPDATE |
| 并发编辑 | 乐观锁 |
| 最新数据多步计算 | 行级悲观锁 |
| 重复请求/消费 | 幂等 |
| 跨进程共享资源 | 按需分布式锁 |
| 跨系统一致性 | Outbox、补偿或对账 |
按业务风险选择最简单正确的策略，不默认使用分布式锁。实际负责控制的方法标注 @concurrency 的 strategy、scope、on_conflict；测试真实数据库关键并发及一致性行为。Schema/DAO 门禁仍仅比较表字段映射，不扩展为 CRUD SQL 检查。

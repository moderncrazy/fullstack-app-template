# Redis 设计文档使用说明

依据 [Redis 设计文档规范](../../standards/redis.md)，项目实际使用 Redis 时创建 `docs/design/middleware/redis.md`。按 Key Pattern 独立维护实际数据契约；架构用途与资源需求见项目架构设计。

## 编写流程

1. 核对实际需求、架构资源 ID、现有 Key 及相关设计。
2. 确定项目的命名规则及 Key 的完整定义，纳入 Task Spec。
3. Spec 基线后维护设计文档，执行设计评审，再实施受影响内容。
4. 交付前执行适用实现评审并记录 Verification。

## 文档示例

以下为虚构的文档格式示例，其中资源 ID、命名、数据类型、TTL、缓存策略均由实际项目决定。

````markdown
# Redis 设计

## Key 命名设计

采用 module:entity:identifier 格式，module 表示业务模块，entity 表示数据对象，identifier 为对象标识。其中 id 为对象唯一标识，date 为 YYYYMMDD 格式的业务日期。

## Key 设计

### user:profile:{id}

**基本定义**

| 属性 | 内容 |
|---|---|
| 资源 ID | RES-REDIS |
| 所属模块 | User |
| 用途 | 用户信息缓存 |
| 数据类型 | String |
| 序列化格式 | JSON |
| TTL | 30 分钟 |
| Key 样例 | user:profile:10001 |

**Value 结构**

Redis String 保存 JSON 文本。

| 字段 | 类型 | 必填 | 可空 | 说明 |
|---|---|---|---|---|
| user_id | Integer | 是 | 否 | 用户 ID |
| username | String | 是 | 否 | 用户名称 |
| avatar_url | String | 否 | 是 | 头像地址 |
| roles | Array[String] | 是 | 否 | 用户角色 |

**Value 样例**

```json
{
  "user_id": 10001,
  "username": "example",
  "avatar_url": null,
  "roles": ["operator"]
}
```

**数据生命周期**

| 属性 | 内容 |
|---|---|
| 数据来源 | PostgreSQL 用户数据 |
| 权威数据源 | PostgreSQL |
| 创建时机 | 缓存未命中且用户存在 |
| 读取时机 | 查询用户信息 |
| 更新时机 | User 模块在用户信息提交变更后使缓存失效 |
| 删除时机 | 用户删除或缓存失效 |
| 过期行为 | 自动删除，下一次读取重新加载 |
| 数据丢失处理 | 缓存缺失时查询权威数据源 |

### order:count:{date}

**基本定义**

| 属性 | 内容 |
|---|---|
| 资源 ID | RES-REDIS |
| 所属模块 | Order |
| 用途 | 每日订单计数 |
| 数据类型 | String |
| TTL | 首次创建后 7 天 |
| Key 样例 | order:count:20261210 |

**Value 结构**

非负整数，以十进制字符串存储。

**Value 样例**

```text
128
```

**数据生命周期**

| 属性 | 内容 |
|---|---|
| 数据来源 | PostgreSQL 订单数据 |
| 权威数据源 | PostgreSQL |
| 创建时机 | 当日统计首次读取 |
| 读取时机 | 查询当日订单数量 |
| 更新时机 | Order 模块在订单统计数据变化后重新统计 |
| 删除时机 | 统计缓存失效或 TTL 到期 |
| 过期行为 | 自动删除 |
| 数据丢失处理 | 重新查询订单数据计算 |
````

特殊技术设计按实际需要增加；技术交互过程使用 Mermaid sequenceDiagram。相同结构或生命周期可以在对应章节通过引用复用。

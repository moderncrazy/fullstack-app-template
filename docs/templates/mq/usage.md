# MQ 设计文档使用说明

依据 [MQ 设计文档规范](../../standards/mq.md)，项目实际使用 MQ 时在 docs/design/middleware/ 下创建以实际产品名称命名的设计文档。以独立消息契约为单位维护设计；资源需求与整体用途由架构设计维护。

## 编写流程

1. 核对实际产品、版本、资源 ID、相关需求及现有消息契约。
2. 确定资源命名、消息结构、生产消费关系及生命周期，分析受影响方并纳入 Task Spec。
3. Spec 基线后维护对应产品设计文档，完成设计评审，再实施受影响内容。
4. 交付前执行适用实现评审并记录 Verification。

## Kafka 示例

以下为虚构的文档格式示例。资源名称、消息结构、编码及处理策略由实际项目决定。

目标文档：docs/design/middleware/kafka.md。

````markdown
# Kafka 设计

## 资源命名设计

| 资源 | 命名规则 |
|---|---|
| Topic | module.event，module 为模块，event 为小写事件名称 |
| Consumer Group | service.module.consumer，service 为消费服务，module 为事件所属模块，consumer 为固定后缀 |

## 消息设计

### OrderCreated

**基本定义**

| 属性 | 内容 |
|---|---|
| 资源 ID | RES-KAFKA |
| 所属模块 | Order |
| 用途 | 通知订单创建成功 |
| Topic | order.created |
| Message Key | 订单 ID 的十进制字符串 |
| 序列化格式 | Key 与 Body 均为 UTF-8，Body 为 JSON |
| Header | 无应用自定义 Header |

**消息结构**

Message Key：非空 String，与 Body 的 order_id 一致。

Body：

| 字段 | 类型 | 必填 | 可空 | 说明 |
|---|---|---|---|---|
| event_id | String | 是 | 否 | 事件标识 |
| order_id | Integer | 是 | 否 | 订单 ID |
| user_id | Integer | 是 | 否 | 用户 ID |
| amount | String | 是 | 否 | 订单金额十进制字符串 |
| created_at | String | 是 | 否 | 订单创建时间，ISO 8601 |

**消息样例**

Message Key：

```text
10001
```

Body：

```json
{
  "event_id": "evt-10001",
  "order_id": 10001,
  "user_id": 20001,
  "amount": "199.00",
  "created_at": "2026-12-11T10:00:00+08:00"
}
```

**生产设计**

| 属性 | 内容 |
|---|---|
| 生产方 | Order Service |
| 发送时机 | 订单事务提交后，由待发送事件处理任务发送 |
| 数据来源 | 订单及同事务保存的待发送事件 |
| 目标资源及路由 | order.created，按 Message Key 分区 |
| 投递方式 | 异步发送，收到 Broker 确认后标记已发送 |
| 发送失败处理 | 保留待发送事件，每分钟重试，确认后停止 |

**消费设计**

Billing Service 与 Notification Service 使用独立 Consumer Group，分别处理同一事件。

| 属性 | Billing Service |
|---|---|
| Consumer Group | billing.order.consumer |
| 消费用途 | 创建账单 |
| 确认时机 | 账单事务提交后提交 Offset |
| 重复处理 | 按订单 ID 检查已有账单 |
| 消费失败处理 | 保留当前 Offset，暂停该分区 30 秒后重试 |

| 属性 | Notification Service |
|---|---|
| Consumer Group | notification.order.consumer |
| 消费用途 | 创建通知任务 |
| 确认时机 | 通知任务持久化成功后提交 Offset |
| 重复处理 | 按 event_id 检查已有任务 |
| 消费失败处理 | 保留当前 Offset，暂停该分区 30 秒后重试 |

**消息生命周期**

| 属性 | 内容 |
|---|---|
| 创建时机 | 订单创建事务提交 |
| 保留期限 | Topic 保留时间为 7 天 |
| 清理机制 | Kafka 按保留策略清理日志段，不因消费确认删除 |
| 消费失败处理 | 按各消费方设计执行 |
| 消息丢失处理 | 从已持久化事件恢复并使用原 event_id 重新发送 |
| 历史消息重放 | 保留期内按消费方需要重置 Offset，保留重复处理约束 |
````

## RabbitMQ 示例

目标文档：docs/design/middleware/rabbitmq.md。

````markdown
# RabbitMQ 设计

## 资源命名设计

| 资源 | 命名规则 |
|---|---|
| Exchange | module.events，module 为模块，events 为固定后缀 |
| Queue | service.module.event，service 为消费服务，module 为事件模块，event 为小写事件名称 |
| Routing Key | module.event |

## 消息设计

### InventoryReserved

**基本定义**

| 属性 | 内容 |
|---|---|
| 资源 ID | RES-RABBITMQ |
| 所属模块 | Inventory |
| 用途 | 通知库存预留成功 |
| Exchange | inventory.events，durable direct |
| Routing Key | inventory.reserved |
| Queue | order.inventory.reserved，durable |
| Binding | order.inventory.reserved 绑定 inventory.events，Binding Key 为 inventory.reserved |
| 序列化格式 | UTF-8 JSON |
| Header | 无应用自定义 Header |
| 消息属性 | content_type=application/json，delivery_mode=2 |

**消息结构**

Body：

| 字段 | 类型 | 必填 | 可空 | 说明 |
|---|---|---|---|---|
| reservation_id | String | 是 | 否 | 库存预留标识 |
| order_id | Integer | 是 | 否 | 订单 ID |
| items | Array[Object] | 是 | 否 | 预留明细 |

items 元素：

| 字段 | 类型 | 必填 | 可空 | 说明 |
|---|---|---|---|---|
| sku | String | 是 | 否 | 商品标识 |
| quantity | Integer | 是 | 否 | 预留数量 |

**消息样例**

消息属性：content_type=application/json，delivery_mode=2；Routing Key：inventory.reserved。

```json
{
  "reservation_id": "reserve-10001",
  "order_id": 10001,
  "items": [
    {"sku": "SKU-001", "quantity": 2}
  ]
}
```

**生产设计**

| 属性 | 内容 |
|---|---|
| 生产方 | Inventory Service |
| 发送时机 | 库存预留事务提交后，由待发送事件处理任务发送 |
| 数据来源 | 库存预留记录及同事务保存的待发送事件 |
| 目标资源及路由 | 发布至 inventory.events，Routing Key 为 inventory.reserved |
| 投递方式 | 持久化消息、Publisher Confirm、mandatory 发布 |
| 发送失败处理 | 未确认、否定确认或不可路由返回时保留待发送事件，告警并重试 |

**消费设计**

| 属性 | 内容 |
|---|---|
| 消费方 | Order Service |
| Queue | order.inventory.reserved |
| 消费用途 | 更新订单库存预留结果 |
| 处理及确认 | 订单事务提交后手动 ACK |
| 重复处理 | 按 reservation_id 判断已处理预留结果 |
| 消费失败处理 | 暂停消费，告警；未完成的消息 NACK 并重新入队，故障恢复后继续消费 |

**消息生命周期**

| 属性 | 内容 |
|---|---|
| 创建时机 | 库存预留成功 |
| 保留条件 | 未确认消息保留于队列，不设置消息 TTL |
| 清理机制 | 消费 ACK 后删除对应消息 |
| 消费失败处理 | 按消费设计执行 |
| 消息丢失处理 | 根据已持久化事件恢复并重新投递，保留 reservation_id |
| 历史消息重放 | 不提供 Broker 内已确认消息重放；业务恢复时从持久化事件重新投递 |
````

特殊技术设计按实际需要增加；技术交互采用 Mermaid sequenceDiagram。相同资源定义、消息结构及处理机制可在对应消息章节引用复用。

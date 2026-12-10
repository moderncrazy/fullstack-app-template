# 系统架构设计

## 系统边界

浏览器访问 Frontend；Frontend 提供 Web 界面、SSR 与 BFF，Backend 提供 API 与数据库访问。PostgreSQL 保存应用数据，Grafana Alloy 接收遥测数据。

## 业务架构

无预设业务能力。项目业务范围、角色及模块见 [Requirements Wiki](../../requirements/index.md)。

## 技术架构

前后端独立构建部署，后端采用模块化单体。

```mermaid
flowchart TB
    Browser[Browser / Faro SDK]
    subgraph FE[Frontend]
        React[React / TypeScript]
        BFF[TanStack Start / BFF]
        React --> BFF
    end
    subgraph BE[Backend]
        API[FastAPI]
        Infra[Infrastructure]
        API --> Infra
    end
    PG[(PostgreSQL)]
    Alloy[Grafana Alloy]
    Browser --> BFF
    BFF -->|HTTP| API
    Infra -->|Psycopg| PG
    BFF -.->|Faro / OTLP HTTP| Alloy
    API -.->|OTLP HTTP| Alloy
```

## 技术栈

| 技术分类 | 技术名称 | 版本约束 | 用途 |
|---|---|---|---|
| 前端语言 | TypeScript | — | 前端开发 |
| 前端运行时 | Node.js | 24 | 构建及运行 |
| 前端框架 | React | — | UI |
| 全栈框架 | TanStack Start | — | SSR、路由、BFF |
| 后端语言 | Python | 3.12 | 后端开发 |
| 后端框架 | FastAPI | — | API |
| 数据库 | PostgreSQL | 17 | 关系型存储 |
| 数据库驱动 | Psycopg | — | 数据访问 |
| 可观测性 | OpenTelemetry | — | 分布式追踪 |
| 可观测性 | Grafana Faro | — | 浏览器遥测 |
| 遥测采集 | Grafana Alloy | — | 遥测接收与转发 |
| 容器化 | Docker Compose | — | 本地运行 |

## 应用及服务设计

| 应用/服务名称 | 类型 | 核心职责 | 部署方式 | 依赖 | 代码路径 |
|---|---|---|---|---|---|
| Frontend | Web | 用户界面、SSR、BFF | 独立容器 | Backend、Alloy | `frontend/` |
| Backend | API | API、业务处理、数据访问 | 独立容器 | PostgreSQL、Alloy | `backend/` |

## 系统拓扑

Local 使用 Docker Compose；宿主机映射前端、后端、数据库端口，Alloy 仅在容器网络内监听。端口为默认设计值，环境运行参数以 [Compose](../../../compose.yaml) 与应用配置为准。

```mermaid
flowchart TB
    Browser[Browser]
    Debug[HTTP 调试客户端]
    DBClient[数据库客户端]
    subgraph Host[Docker Host]
        subgraph Net[Compose Network]
            FE[Frontend :3000]
            BE[Backend :8000]
            PG[(db :5432)]
            Alloy[alloy :12347 / :4318]
            FE -->|HTTP 8000| BE
            BE -->|TCP 5432| PG
            FE -.->|Faro HTTP 12347 / OTLP HTTP 4318| Alloy
            BE -.->|OTLP HTTP 4318| Alloy
        end
    end
    Browser -->|HTTP 3000| FE
    Debug -->|HTTP 8000| BE
    DBClient -->|TCP 5432| PG
```

## 基础设施及中间件资源清单

### 实例级资源

| 资源 ID | 资源类型 | 产品及版本 | 环境 | 规格要求 | 用途 |
|---|---|---|---|---|---|
| RES-PG | 数据库 | PostgreSQL 17 | Local | 按开发需要 | 数据存储 |
| RES-ALLOY | 遥测采集 | Grafana Alloy | Local | 按开发需要 | 遥测采集 |

### 逻辑级资源

| 所属资源 ID | 逻辑资源类型 | 资源名称 | 环境 | 使用方 | 权限要求 | 用途 |
|---|---|---|---|---|---|---|
| RES-PG | Database | template | Local | Backend | 应用数据读写 | 本地数据库 |
| RES-PG | Role | template | Local | Backend、数据库初始化 | 本地 Compose 初始化及数据库访问 | 本地数据库账户 |

名称为 Compose 的本地默认逻辑资源，实际值由运行配置决定。

## 核心技术流程

### BFF 请求链路

浏览器通过同源 BFF 访问 Backend；Backend 按请求需要访问数据库。

```mermaid
sequenceDiagram
    actor U as Browser
    participant F as Frontend / BFF
    participant B as Backend
    participant D as PostgreSQL
    U->>F: HTTP 请求
    F->>B: HTTP 请求及 Trace Context
    opt 需要数据访问
        B->>D: SQL
        D-->>B: 查询结果
    end
    B-->>F: HTTP 响应
    F-->>U: HTTP 响应
```

### Trace 采集链路

Faro、Node/Python OpenTelemetry 与 Psycopg instrumentation 关联请求链路，Alloy 接收遥测；采集故障不阻断业务。

```mermaid
sequenceDiagram
    actor U as Browser / Faro
    participant F as Frontend / Node OTel
    participant B as Backend / Python OTel
    participant D as PostgreSQL
    participant A as Alloy
    U->>F: HTTP 请求及 Trace Context
    F->>B: HTTP 请求及 Trace Context
    opt 数据访问
        B->>D: SQL（Psycopg instrumentation）
        D-->>B: 结果
    end
    B-->>F: 响应
    F-->>U: 响应
    par 浏览器遥测
        U->>F: Faro 同源采集请求
        F->>A: 转发 Faro 数据
    and 前端遥测
        F->>A: OTLP HTTP
    and 后端遥测
        B->>A: OTLP HTTP
    end
```

遥测接收配置见 [Alloy](../../deployment/alloy.alloy)，通用运行要求见 [工程化规范](../../standards/engineering.md)。

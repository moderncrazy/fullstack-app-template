# 前端开发规范

## FE-01 结构
TanStack Start / React / TypeScript，按业务能力组织。
```text
frontend/src/
  routes/
  features/<module>/
    index.ts
    index.server.ts
    api/
    pages/
    components/
    hooks/
    stores/
    domain/
    types/
    constants/
  infrastructure/
    http/
    telemetry/
    config/
  shared/
    api/
    components/
    hooks/
    types/
    utils/
  styles/
  router.tsx
  server.ts
```
按实际需要创建文件与子目录；禁止空目录式过度设计。

## FE-02 职责
| 目录 | 职责 | 禁止 |
|---|---|---|
| routes | 路由注册和页面接入 | 堆积业务逻辑 |
| pages | 页面组织、组件组装 | 集中所有实现 |
| components | UI 展示及局部交互 | 直接编写底层网络请求 |
| hooks | 交互、数据加载及状态编排 | 重复后端权威业务规则 |
| stores | 模块内共享状态 | 无限制存放局部页面状态 |
| api | 请求、响应适配 | 渲染 |
| domain | 前端特有业务展示及交互规则 | 网络调用 |
| types/constants | 模块类型、常量 | 重复声明生成的 API 类型 |
| index.ts/index.server.ts | 浏览器/服务端公开入口 | 混入对侧专属依赖 |
跨模块使用公开入口，不通过 HTTP 模拟同端模块间调用，不允许循环依赖。shared、infrastructure 不依赖 features。数据库连接、服务端密钥和内部服务地址不得进入浏览器构建产物。

## FE-03 实现
分支使用显式 if，禁止三元表达式；允许 map/filter/reduce、常规 &&/||。用户交互使用具名入口，按 [通用开发规范](development.md) 写完整 @flow，跨 HTTP 用 METHOD /path 引用契约。业务方法及并发控制使用 @logic/@concurrency。
前端业务 API 调用通过公共 HTTP 传输能力，业务代理及响应适配归所属模块；JSON API 异常使用统一四字段响应。前端请求及响应类型从项目唯一 docs/design/api/openapi.yaml 生成，禁止手工维护第二套接口定义；前端按 HTTP 状态及 code/error/message 处理结果。
页面按职责拆分组件和 Hook，不强制每个组件配套 Hook。文件及函数规模、测试准入沿用通用规范。

## FE-04 观测及验收
浏览器 Grafana Faro（异常、性能、会话和 tracing，关闭控制台采集）、服务端 OpenTelemetry 默认开启，接续 traceparent。服务端日志采用通用规范。首版状态页应展示加载、就绪、失败及可用的 X-Request-ID，演示完整前后端链路。
状态页、生成类型一致性、TypeScript strict、AST 规则、依赖图及入口标记检查已接入统一验收，具体边界见 DEV-12。

## FE-05 命名、类型与控制流
模块目录 kebab-case；普通文件、方法、变量 camelCase；组件及组件文件、类型 PascalCase；常量 UPPER_SNAKE_CASE；Hook use 前缀；测试按可观察行为命名。布尔变量 is/has 等语义前缀。TypeScript strict 必须开启，禁止 any 绕过校验、无依据类型断言；外部 unknown 先收窄校验。生成 API 类型为权威契约，模块 View Model 按实际展示需求定义，不强制重复封装。
业务事件处理使用具名函数；禁止三元和使用 &&/|| 隐藏业务副作用，允许声明式 React 条件渲染。允许 map/filter/reduce 及正常逻辑组合。复杂条件用具名函数表达。遵循通用抽象、类型与规模规则。

## UI 实施与核验

按 [UI 设计规范](ui-design.md) 获取本轮确认稿，对照现有前端组件和设计系统映射，复用可用的 Token、变体与交互语义。按实际目标视口核对布局、中文可读性、键盘焦点、触控区域、权限、空和异常状态。记录设计与实际构建的差异和可验证依据，未经确认不以实现反改设计。

## 前端测试

遵循 [测试规范](testing.md)。保留有效 Node 测试，使用 Vitest/React Testing Library 验证前端独有逻辑与关键交互；不建设业务 UI E2E、性能测试或强制覆盖率。现有 Playwright 仅用于公共工程验收。

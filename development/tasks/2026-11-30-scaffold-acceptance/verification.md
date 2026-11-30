# 事项 01 验收缺陷修复验证

## 验收基线

从 main `26e2879` 创建修复分支，先独立提交 [Spec](spec.md)（`edb3de2`），再提交整改及回归测试。代码验收基线为 `e2e7436`。

## 实际命令与结果

GitHub hosted runner 实际执行 `make init`、Chromium 安装与 `make verify`。从 [最后一次代码 CI](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46349527576) 的 [Job 日志](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46349527576/job/141619589030) 核对，全部通过：

| 检查 | 结果 |
|---|---|
| 文档、Python AST、OpenAPI、DAO、生成类型、TypeScript | 全部通过 |
| 检查器和 Git Hooks | 18 项通过，包括实际 Spec 提交、混合暂存区检查、删除引用、YAML/SQL 漂移、缺依赖阻断、commit-msg 暂存版本和 Verification 结构 |
| 后端正式测试 | 15 项通过，包括敏感字段、普通参数、Body 上限、严格请求、日期/容量轮转、旧日志年龄清理、DDL 结构旁路 |
| 前端正式测试 | 9 项通过，包括重复 query、嵌套脱敏、Body 透传及上限、Faro 请求日志排除、JSON API 异常及 SSR 区别 |
| 实际镜像与 PostgreSQL | 两个非 root 镜像构建及运行；数据库正常、停机、恢复通过 |
| Playwright | 数据库正常与停机各 1 项通过 |
| 端到端 Trace | 从浏览器到代理、FastAPI 和 psycopg 的父子 Span 通过，Trace ID `87d3bb951237e6e7deb9a411379d4a42` |
| 双写及轮转 | 真实容器日志双写、容量/日期轮转及清理验收通过 |

此前 [核心修复 CI](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46348883996) 同样通过（16/15/7 项测试与两次浏览器测试）。前两轮失败原因分别为 setup-uv 主版本标签不可解析和临时测试夹具误提交依赖符号链接，均已修复；后续使用已发布的 setup-uv v10.4.0 和 Node 24 兼容 Actions。

## 未验证范围

未在本地或 GitLab Runner 另行执行真实容器验收。本轮验证依据 GitHub Actions 实际运行，未把 API 提交当作本地 Hooks 执行证据；Hooks 由 CI 中真实临时 Git 仓库测试验证。
Faro 默认异常、性能、会话采集已配置；实际端到端 CI 验证 Trace，不单独断言异常和性能测量在采集端的持久化。日志写入和压缩移出事件循环，前端响应完成前仍等待异步写入队列，未进行生产吞吐与极端拥塞压测。事项 02–08 的完整门禁、生产部署和分支保护不在本次范围内。

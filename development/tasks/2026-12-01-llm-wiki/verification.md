# 事项 03：LLM Wiki 验证记录

## 实际命令与结果

验证对象：`580b185c27628ff25c786ee79e6d0d3210eb5d44`（PR #7 整合版本）。
GitHub Actions [Verify scaffold #46556245335](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46556245335)，job 142331935044，completed / success。实际执行 `make init`、Chromium 安装、`make verify`，均通过。

| 测试 | 结果 |
|---|---:|
| Wiki 专项（结构、引用、历史、查询及整合回归） | 28/28 |
| 检查器及真实 Git Hooks | 47/47 |
| 后端 pytest | 33/33 |
| 前端测试 | 25/25 |
| 浏览器 E2E | 2/2 |
| 合计 | 135/135 |

日志确认 docs、wiki、wiki-tests、Python 规则/依赖/类型、配置检查、checker-tests、OpenAPI、Schema、生成类型、TypeScript 规则/依赖、chains、frontend-types、前后端测试全部执行；mypy 检查 16 个源文件无错误。真实镜像构建、PostgreSQL 恢复、浏览器、前后端与 psycopg Trace、双写日志及轮转验收通过；trace ID：243d483d4bd8042afb29eda38afe0155。

## 红绿及整合证据

- 首批目标红灯：[46551158455](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46551158455)，原实现不存在，测试导入失败；后续以锁定依赖执行正式 Wiki 测试。
- `865ed08` [46552238078](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46552238078) 的 next-id 测试暴露 CI 比较基线与查询历史 HEAD 混用，修复后 `4630fda` [46552838459](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46552838459) 完整通过 125 项测试。
- 对比 [PR #6](https://github.com/moderncrazy/fullstack-app-template/pull/6) 的初版 Wiki 基础与影响分析，保留独有的确定性检查和回归场景，不并入重复 CLI、解析器及旧门禁编号。追加 10 项整合回归；`604ffa1` [46556150996](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46556150996) 真实出现 7 项失败（AC 归属、重复 ID 查询、索引分区、导航传播、所属模块、空/重复章节、自引用 AC）。`580b185` 修复后上述 10 项全部通过，既有测试保留。
- 以 PR #7 作为唯一最终实现；PR #6 不合并，其分支及历史保留供追溯。最终合并及 main CI 状态以 GitHub 实际记录为准；本记录仅声明已完成的实施版本 CI，不提前声明合并成功。

## 验收及未验证范围

已实现 Q1–Q37 对应规范、模板、七个查询入口、共享解析/索引、WIKI001–WIKI016、三个 Skills、AGENTS 与既有 Hooks/CI 集成。空白业务模板未填入虚构业务；测试使用隔离合成知识。非阻断预警包括代码规模/复杂度、Starlette/httpx 废弃提示（pytest 1 warning）、Node 依赖废弃提示，未关闭门禁。

静态 Markdown 支持明确约定的行内相对链接、ID/AC 与显式技术契约标记，不是通用 Markdown 语义解析器。Git 历史校验依赖可达历史及正确基线，无法判断保留同一 ID 时是否偷偷改变业务语义，无法覆盖不可达历史或跨仓库历史。影响候选依据静态 Python/TS 导入、显式调用链与引用关系，不能保证动态调用、隐式业务关系、SQL、配置及实际运行时关系完整；语义、业务一致性与所有条件章节的适用性仍需 Agent Review。未执行真实业务项目的全量语义治理、不同 Harness 的实际 Skill 运行、GitLab Runner 或生产环境验收。不扩展事项 04–08。

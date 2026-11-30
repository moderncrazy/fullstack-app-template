# 事项 01 配置声明与示例一致性验证

## 验收基线

从 main `79128fe` 建立修复分支；先独立提交 [Spec](spec.md)（`586030b`），随后实现 YAML 声明解析、生成示例及回归测试，最终代码基线为 `a778aa6`。

## 实际命令与结果

GitHub hosted runner 实际执行 `make init`、Chromium 安装和 `make verify`。[完整 CI](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46365093984) 及 [Job 日志](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46365093984/job/141668846705) 确认全部通过。

| 验收项 | 结果与证据 |
| --- | --- |
| AC-01 三类声明和优先级 | 后端 33 项、前端 20 项正式测试通过。默认值、非空必填字符串、空系统变量不回退、系统覆盖本地 .env、固定配置、类型和未知字段校验、生产示例凭据拒绝均覆盖。 |
| AC-02 递归解析与临时覆盖 | 两端测试覆盖已存在叶子路径覆盖、未知路径/本地变量拒绝、无关系统变量忽略、重复 YAML 键及 .env 赋值、引号解析、非法或重复声明。常规变量不再维护 ENV_FIELDS。 |
| AC-03 自动生成与门禁 | 检查器及 Git Hooks 25 项通过。两端以同一声明解析器生成 .env.example，make check 比较完整生成内容并验证默认配置和示例加载；真实 Git 提交测试验证新增无关示例变量被阻断。make init 不覆盖既有 .env。无默认声明所需 CI 测试值使用独立测试夹具，不能携带额外变量；当前模板不需要该夹具。 |
| AC-04 工程回归 | OpenAPI、生成类型、Schema/DAO、TypeScript、两个非 root 生产镜像、真实 PostgreSQL 正常/停机/恢复、两次 Playwright E2E、日志双写及轮转全部通过。端到端 Trace ID 为 `fe8238484f0ac545871d7d4526597b19`。 |

前两轮代码 CI 同样成功：[首次实现](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46364524558) 与 [解析一致性补强](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46364787911)。本次独立提交 Verification 后，以最终 PR 和 main 实际 CI 为交付依据。

## 未验证范围

未另行在用户本机、GitLab Runner 或生产环境执行。API 提交本身不是本地 Hooks 执行证据；CI 临时 Git 仓库提供实际 Hooks 证据。应用加载器直接读取的 .env 拒绝未知变量；Compose env_file 注入的值进入进程环境，无关进程变量仍按规则忽略。无默认占位符解析非空字符串；数值和布尔值应声明相应类型的默认值。数组作为整体叶子，不在数组元素中声明变量。根目录 .env.example 仍独立管理 Compose 编排，不由应用 YAML 生成。固定配置旧映射变量名不再作为应用入口，已有实际 .env 不会自动迁移或覆盖。生产挂载、压测、Faro 异常和性能数据持久化及事项 02–08 专项门禁不在本次实测范围。

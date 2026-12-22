# 项目开发入口

先确认任务、授权、当前分支和工作区，保护已有改动。按范围阅读目录下的 AGENTS.md 和[开发规范](docs/standards/development.md)。只读检索不要求初始化依赖。每次只加载当前步骤需要的材料。

独立交付按 [DEV-05](docs/standards/development.md) 建立阶段任务，使用[通用任务模板](docs/templates/wiki/README.md)。先核对已有任务及文件分工，复用同一任务的基线。只读咨询和评审无需另建任务。

## 选择入口

- 咨询、排障和只读评审：核对版本和实际证据，按需使用 [troubleshooting](skills/troubleshooting/SKILL.md) 或适用专项 review。只读审查不修改被审对象，缺少证据要明确说明。
- 需求与设计：从 [wiki-search](skills/wiki-search/SKILL.md) 查现行知识、稳定 ID 和验收条件。业务未决或冲突用 grilling 向负责人澄清，不猜测。获授权后用 [wiki-update](skills/wiki-update/SKILL.md) 增量维护、[wiki-review](skills/wiki-review/SKILL.md) 只读复核。全量审查仅专项触发。按影响使用架构、接口、数据等专项设计技能，不夹带实现。
- 界面设计与交接：按 [UI 设计规范](docs/standards/ui-design.md) 区分本轮确认稿和当前正式基线，核实设计引用与组件来源。
- 业务用例评审通过后，按 [iteration-planning](skills/iteration-planning/SKILL.md) 拆分实施任务，完成独立评审和开发启动确认。
- 工程实施与返工：从 [task-implementation](skills/task-implementation/SKILL.md) 开始，按项目要求完成独立 Spec 基线、专项设计与评审、实现和验证。已有基线先核实版本及范围。
- 交付和发布：按 [git-workflow](skills/git-workflow/SKILL.md) 核对提交与授权，使用 [release](skills/release/SKILL.md) 核对资源、制品、安全、验收和回退。任务合并、dev/test/uat/main 晋级及发布分别授权，不自动升版、打 Tag 或操作目标环境。未关闭 BLOCKER 不合并。

## 共同约束

- 遵守[架构](docs/standards/architecture.md)、[前端](docs/standards/frontend.md)、[后端](docs/standards/backend.md)及[配置](docs/standards/configuration.md)规范。同进程跨模块只调用公开业务方法，禁止自调用 HTTP。跨模块写入由数据所有者实施，允许只读 JOIN。禁止 Python Protocol 继承。
- 新增运行配置同步 YAML、模型和测试，执行 `make config-generate`，禁止业务直接读取环境变量。
- 不通过修改已确认需求、弱化断言或关闭门禁掩盖错误。明确未自动验证的范围。正式文档遵循 DEV-15，只保留当前有效内容，不记录历史变更、确认状态标签或讨论过程。

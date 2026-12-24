# Git 工作流与 Worktree 使用说明

遵循 [工程化规范](../standards/engineering.md) ENG-12/14/16/17。任务开发与实际发布授权分离；CI 通过不等于业务验收通过。

完整迭代按[风险与放行规则](../standards/iteration.md)从需求阶段沿用同一迭代分支。子项仅合入迭代分支。开发完成后汇总候选提交和验证结果，只有人工对实际候选明确确认并满足 MR 及 CI 门禁后才能合入 dev。以下从 dev 创建任务分支的示例适用于独立任务。

## 长期分支与晋级

| 目标分支 | 默认来源 | 合并条件 |
|---|---|---|
| dev | 迭代分支或基于 dev 的独立任务分支 | Spec、适用 Review、Verification、最新适用阶段 PR CI |
| test | dev | 提测范围、兼容性及授权、最新 PR CI |
| uat | test | 实际测试验收、授权、最新 PR CI |
| main | uat | UAT 验收、正式发布授权、最新 PR CI |

每次通过 PR/MR Merge Commit，合并后核对对应阶段 push CI；常规门禁及工程专项执行范围遵循 ENG-14/15，Test → UAT 完整验收。确定性调度器在公共调度规则变更、基线不可靠或 UAT 时保守执行完整门禁；已通过隔离 Worktree 的真实文档及业务单元测试减量回归。默认整体晋级，不跨阶段合并。特殊选择性发布由负责人确认后从目标分支创建 release/*、选择必要提交并通过 PR；紧急生产修复从 main 创建 hotfix/*，专项授权后 PR 合并并同步回 dev/test/uat。例外须留实际批准记录，不以分支名称或 PR 描述代替授权。分支晋级检查随工程门禁及 CI 实施，不因流程文档存在即视为已自动强制。

## 新建任务 Worktree

在仓库主工作目录核对用户工作状态、任务名、已有分支和 Worktree。不要切换用户正在开发的主工作区，不覆盖同名目录。示例：

```sh
git status --short
git worktree list
git fetch origin dev
git worktree add -b feat/order-create ../fullstack-app-worktrees/feat-order-create origin/dev
cd ../fullstack-app-worktrees/feat-order-create
make init
```

已有任务分支先检查是否已检出；未被其他 Worktree 使用时可通过 git worktree add <path> <branch> 关联，不重建或覆盖分支。make init 在当前目录准备独立依赖、缺失 .env，保留已有配置；core.hooksPath 使用各 Worktree 相对路径 .githooks。禁止复制真实部署凭据到新任务。

### 运行资源隔离

每个 Worktree 使用独立 .env、backend/.venv、frontend/node_modules、pgdata、frontend/logs、backend/logs、构建及测试产物；允许共享 Git 对象和包下载缓存。启动前分配独立 Compose Project Name 及实际未占用宿主机端口，不能仅依赖工作目录名称不重复。示例在当前 Worktree 根 .env 修改现有值（不要追加重复变量）：

```dotenv
COMPOSE_PROJECT_NAME=fullstack-order-create
FRONTEND_PORT=13000
BACKEND_PORT=18000
POSTGRES_PORT=15432
```

以上为本地示例，不保证端口空闲。另一个 Worktree 使用不同项目名和端口。若宿主机直接运行应用，分别调整各应用 APP_PORT、DATABASE_URL、BACKEND_URL 等实际地址；不能默认访问另一工作区的数据库。启动前检查有效 Compose 配置及现有容器/端口，禁止误操作同名项目。日常 pgdata/logs 按 ENG-10 使用各 Worktree 的绑定目录；旧卷迁移见运行和部署说明。CI 资源另行隔离，不复用日常数据。

## 实施与合并

按 [DEV-05](../standards/development.md) 先独立提交各任务已确认的 Spec 基线，再按范围提交 Wiki、正式设计、业务用例或实现及相应评审验证记录。协作时统一组织暂存与提交，逐项核对差异。下游工作区先确认可读到交接版本。使用 Conventional Commits；仅暂存当前任务相关文件。pre-commit 与 commit-msg 检查当前 Worktree 的暂存快照，不使用其他 Worktree 的暂存区。pre-commit 先执行 Gitleaks 暂存扫描，再在暂存快照中根据确定性路径规则选择门禁；工程声明与锁文件变更增加工程静态检查及离线锁检查。Gitleaks 8.30.1 需预先安装，缺失不放行。Hooks 不递归执行真实 Hooks Fixture，完整 CI 仍执行这些回归。任务 PR 目标 dev，未完成时为 Draft。不得绕过失败门禁。最终确认最新 head SHA、CI、Review 及合并授权，合并后核对 dev CI。继续晋级须另获对应授权，不默认自动发布。

## 安全清理

在任务 Worktree 停止其自身 Compose 项目（make down，保留持久化数据）；确认实际任务分支已合并 dev、工作区无未提交/未跟踪内容，并检查忽略目录中的 .env、数据、日志及构建产物是否需要保留。先归档有价值数据，删除工作区及其数据须明确授权；不要用 force 或 clean 绕过保护。

```sh
git fetch origin dev
git merge-base --is-ancestor feat/order-create origin/dev
git worktree list
git worktree remove ../fullstack-app-worktrees/feat-order-create
git branch -d feat/order-create
```

删除命令仅在确认当前路径、祖先关系和清理授权后执行；Git 拒绝删除时检查原因，不强制删除。远程任务分支清理同样要求已合并及授权。保留 dev/test/uat/main。

## 仓库保护设置

建议使用方仓库管理员为 dev/test/uat/main 配置分支保护或 Rulesets：必须 PR、最新必需 CI 通过、禁止直推/强推/删除，人工审批人数由项目治理确定，未关闭 Review BLOCKER 不得合并。保护规则应适用于实际开发身份，不配置常规绕过。GitHub 使用 Settings → Rules → Rulesets（或 Branches）；GitLab 使用 Protected branches 及 Merge request checks。先确认实际 CI 汇总检查名称再设为必需检查，避免保护指向不存在的 Job。由有管理权限的负责人配置并核对实际生效，仓库内 Markdown 不代替平台配置。平台保护由使用方按治理需要配置，不是项目本身的验收条件，不要求项目检查其状态或权限。

ENG011 在 CI 的实际 PR 事件中检查源、目标分支和同仓库晋级关系；本地检查不推断授权。特殊晋级在可信授权机制落地前失败关闭，不接受 PR 文本、标签或分支名作为批准证据。正常晋级方向通过也不代表用户已授权。ENG012 检查仓库内 CI 触发与必需门禁，平台分支保护由使用方独立管理，不纳入项目验收；GitHub 的 quality/application/security/integration 四个独立 Job 按确定性计划执行，verify 汇总实际 Job 结果与逐专项命令证据，任何失败、缺失、取消或跳过均不通过。保留 verify 作为必需检查名称。GitLab MR 和手动流水线执行静态质量、应用测试和安全门禁，通过后构建、扫描并执行 verify。受保护阶段分支的 push 流水线执行构建、镜像扫描和推送到 Harbor 的 loopforge-project，再由 verify 汇总。镜像标签使用当前提交 SHA。完整工程验收使用 GitHub Actions 或独立环境。特殊晋级的可信授权需由仓库管理员配置并验证独立受保护审批机制，在此之前继续失败关闭，不以可修改变量或 PR 文本绕过。

GitLab 应启用 merged results pipelines 并核对实际待合并树，普通 detached MR pipeline 不等价于目标分支合并后的验收；当前未连接实际 GitLab Runner，不宣称已完成该平台验收。GitHub 阶段 push 与手动运行使用独立并发组，PR 更新仅取消同 PR 旧运行。

减量回归使用一次性 detached Worktree，真实提交文档变更及合成的非真实资源业务单元测试，执行真实 Hooks 与 make ci；核对执行/跳过证据及耗时。该测试不修改任务分支或实际运行数据，不代表目标分支晋级或生产验收。

GitHub 影响分析直接读取实际事件中的目标基线与来源 SHA，并核对待合并提交的两个父节点；不一致时全量回归，实际 checkout 与事件 SHA 不一致时阻断。目标分支更新后须核对最新待合并树的 CI，建议仓库管理员配置必须与目标分支同步（strict required checks），旧运行不能代替新合并树验收。完整容器专项的最终门禁同时校验实际镜像来源证据及扫描报告摘要。

正式发布及回退参见 [发布与回退 SOP](release.md)，故障定位参见 [故障排查 SOP](troubleshooting.md)。

平台分支保护配置为部署/仓库管理建议，不纳入模板工程验收；不查询或强制校验实际保护状态。项目自身的 ENG011/012、PR 方向、CI 汇总、实际候选树及阶段授权要求不变。

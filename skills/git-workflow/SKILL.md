---
name: git-workflow
description: 任务启动、独立 Worktree、Spec 基线、PR/MR、阶段晋级及授权清理。
---

# Git Workflow

依据 [Git 工作流](../../docs/deployment/git-workflow.md) 和 [工程化规范](../../docs/standards/engineering.md)。

完整迭代优先执行[迭代规范](../../docs/standards/iteration.md)。子项从父项确认的迭代分支建立独立任务分支，仅集成到迭代分支。下列 dev 基线和单项 MR 步骤仅用于独立交付。

1. 任务启动时检查当前分支、工作区、远程分支及 Worktree；以 dev 为任务基线，使用独立的 type/kebab-case 分支及 Worktree。保留用户未提交内容，不覆盖同名路径；无法实际创建时明确限制。
2. 执行 `make init`，准备锁定依赖及原生 Hooks；实际运行前核对独立配置、Compose Project、端口、pgdata/logs。不能复用长期环境数据或真实凭据。
3. 按 [DEV-05](../../docs/standards/development.md) 确定本阶段唯一记录目录和维护方。先独立提交已确认范围的 Spec，再按适用顺序交付成果和 Verification。核实上游可读版本，协作者不并行操作同一暂存区。仅暂存本任务文件，使用 Conventional Commits，不绕过 Hooks。
4. 未完成的任务 PR/MR 指向 dev 并保持 Draft；核对实际源/目标、最新 head 与候选合并树、适用 CI、Review 与 Verification。获得合并授权后使用 Merge Commit，核对 dev push CI。
5. dev → test → uat → main 各自取得独立阶段授权；实际测试/UAT、发布批准与 CI 不可相互替代。特殊 release/hotfix 按规范和独立可信授权处理；机制未验证前失败关闭。
6. 仅在已合并且明确清理授权后清理任务 Worktree/分支，核对未提交、未跟踪及忽略目录中的有价值数据。保留四个长期分支。

不强推、不擅自删除、不操作真实环境、不因批准任务开发而推定发布授权。平台保护不可验证时记录具体限制。

# GitLab 合并后镜像发布验证

## 实际命令与结果

- 解析 GitLab YAML，确认三项检查继承 MR 或手动触发条件。构建与 verify 沿用阶段成功门禁，避免依赖在 push 流水线中省略的检查作业。
- 提交前运行 git diff --check 和模板原生 Git Hooks。发布分支前在 GitLab 对四个长期分支逐一进行 CI Lint dry run，要求只生成 build-images、verify。
- 真实 MR 验证完整检查。真实阶段分支验收分别核对流水线作业和 Harbor 镜像提交 SHA。

## Engineering Review / Test Review

- 仅改变重复检查的触发条件。构建、扫描、发布、镜像标签和权限逻辑保持原有实现。UAT MR 可继续使用现有全量检查规则。

## 未验证范围

- 实际环境测试和 UAT 验收按本次经确认的阶段晋级例外记录。

## 并行构建与缓存

- .114 运行镜像内的两个 Rootless BuildKit daemon，使用各自的 socket、状态和 OCI 缓存目录。轻量前后端夹具在第二轮都命中缓存。
- 增加回归用例确认只有已有缓存的组件导入缓存，任一构建失败均会阻止扫描与发布。
- GitLab 使用独立的前后端缓存键，并区分 MR、手动和阶段分支的流水线来源。真实 MR 的首次构建和同 SHA 重试用于核对 Runner 恢复缓存和 BuildKit 的命中日志。

- MR 冷构建遇到 Docker Hub 内容分发节点连接重置。Runner 对两个 DaoCloud 地址执行完整镜像拉取并核对摘要后，前后端 Dockerfile 直接使用 DaoCloud 的 Python、Node 和 uv 镜像地址，沿用原标签。

- 应用 Dockerfile 直接配置 Debian、npm 和 PyPI 镜像。前端仍运行 npm ci，后端只改容器内锁文件副本的下载 URL，保留版本和哈希并运行 uv sync --locked。

# 共用 BuildKit 接入验证

## 实际命令与结果

- `make init` 安装锁定依赖并启用原生 Hooks。Spec 与实现提交通过 Hooks。
- 使用现有镜像脚本的工程回归验证 Unix socket。改动前新增用例在前后端均观察到错误的 daemonless 路径；改动后全部 8 项通过。覆盖共用构建、缺少 socket 时的分服务缓存回退、共用构建失败、扫描失败、受保护分支扫描后推送，以及 MR 和默认手动 CI 不推送。
- `sh -n scripts/ci/build-and-push.sh`、`git diff --check`、`make test-check` 和 `make engineering-check` 通过，后者运行 45 项工程测试。以远端 dev 提交 209241c 为基线的 `make impact` 确认为可靠比较，并选中容器验收及常规门禁。

## 工程与测试审查

- 两端共享原构建入口和唯一一组 OCI 导出及源码 SHA 参数。共用模式复用 worker 缓存，回退继续使用既有 Job 缓存。连接或构建错误使 Job 失败。
- 构建后扫描、受保护分支的 Harbor 推送资格、Digest 附件和独立 CD 仍由既有流程处理。新增断言复用已有发布测试的外部命令替身与隔离目录。保留工程回归，临时 socket 由测试夹具清理。

## 未验证范围

- 首个 MR !20 的 quality Job 被 ENG011 拒绝，原因是源分支使用 worktree/ 前缀。后续改用仓库允许的 ci/shared-buildkit，不修改门禁。
- 合并前通过 MR 流水线核对实际 Runner 构建和扫描。合并后的 dev 流水线核对阶段分支推送与 Digest，实际结果以关联 GitLab 流水线记录为准。
- 本任务不触发实际 CD，不进行阶段晋级。

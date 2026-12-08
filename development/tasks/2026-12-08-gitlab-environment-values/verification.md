# GitLab Helm Values 验证

## 实际命令与结果

- 以 dev 的 9c8b506 为基准，检查 deploy 目录中的文件并删除两份仓库 Values。执行 sh -n 与 git diff --check 通过。
- 用 Harbor 的 common-service 1.0.0 和 dev 已发布镜像执行两端 Helm 服务端预演。渲染结果匹配服务端口、探针、运行 UID、镜像 Digest 及 ConfigMap 引用。后端继续引用已有数据库 Secret。缺少文件变量或空 Values 文件时，在任何 Helm 操作开始前退出。
- dev 的非敏感应用配置已按服务建立 Kubernetes ConfigMap。采用环境和服务作用域的 GitLab 文件变量提供完整 Values。

## 工程与测试审查

部署脚本依赖一份完整的 GitLab 文件变量，镜像 Digest 的设置和渲染校验继续沿用现有流程。验证使用现有 Chart 和临时脚本，未新增永久测试。

## 未验证范围

当前验证是服务端预演。实际重部署、数据库迁移和其他环境的部署不属于本任务。

# GitLab 统一维护环境 Helm Values

## 问题

目前部署 Values 同时依赖模板仓库和 GitLab 环境变量。部署配置需要统一按目标环境及服务维护。

## 实现决策

沿用 ENG-11、ENG-14 和公共 common-service Chart。每个部署 Job 从受保护的 LOOPFORGE_HELM_VALUES 文件变量读取完整配置，变量按 GitLab 环境和服务作用域匹配。流水线继续以发布镜像 Digest 为部署输入。应用运行配置与密钥分别从 Kubernetes ConfigMap 和 Secret 引用。删除应用模板中的 deploy 目录。

dev 的前后端 Values 保持已验证的端口、探针及运行用户，更新为引用 dev ConfigMap 和原有数据库 Secret。其他环境不启动 CD。

## 测试决策

检查文件变量缺失时在使用 Kubernetes 前终止。用实际公共 Chart 对 dev 的前后端完整 Values 渲染，核对镜像、端口、探针及集群配置引用。检查原生提交门禁、dev MR 流水线与项目部署，无新增永久测试。

## 范围外

其他环境的部署或凭据、公共 Chart 源码、数据库迁移、镜像构建定义和 Kubernetes Secret 内容。

## 验收标准

- 应用模板中没有 deploy 目录。部署从受保护的文件变量读取 Values。
- dev 的前后端使用各自的 Values 和 Kubernetes 配置引用，缺失文件变量时部署失败。

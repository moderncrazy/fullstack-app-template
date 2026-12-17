# GitLab 使用 Harbor 内网 Trivy 漏洞库

## 问题

DaoCloud 优先的配置已使 dev 通过，但部分 Runner 的后端镜像扫描仍反复卡在公网漏洞库下载。按用户确认，将默认源改为现有 Harbor gitlab-ci 项目，自动同步同一个 Trivy 上游制品。

## 实现决策

两处 GitLab Trivy DB 配置使用 newharbor.local.irain.top/gitlab-ci/trivy-db:2 为首选，官方 GHCR 备用。Harbor 镜像保留官方 OCI 清单和层格式，首份库校验后采用仅针对标签 2 的专用上游同步。保留现有扫描流程、漏洞门禁、报告和推送条件。遵循 ENG-02、ENG-04、ENG-14。

## 测试决策

校验上游与 Harbor Digest、匿名拉取及完整层哈希；核对配置差异并执行 GitLab CI Lint、原生 Hooks、dev MR、阶段流水线和 test 实际部署。

## 范围外

其他 Harbor 项目、扫描器升级、忽略规则和 test 之外的部署。

## 验收标准

- MR 与构建 Job 能从内网 Harbor 拉取指定 OCI 数据库。
- 原有扫描门禁均通过后，完成 dev 到 test 晋级及 test 部署验收。

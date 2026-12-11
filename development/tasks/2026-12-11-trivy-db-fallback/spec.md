# GitLab Trivy 漏洞库下载源

## 问题

晋级 MR !24 的依赖扫描三次超时，失败位置为 AWS ECR 漏洞库下载。DaoCloud GHCR 加速端点与官方 GHCR 返回的 Schema 2 OCI Digest 相同，完整漏洞库层通过 SHA-256 校验。

## 实现决策

GitLab 的依赖扫描和镜像扫描优先从 ghcr.m.daocloud.io/aquasecurity/trivy-db:2 下载，官方 ghcr.io/aquasecurity/trivy-db:2 作为备用。遵循 ENG-02、ENG-04、ENG-14。保留 Trivy 版本、实时漏洞库下载、报告、现有门禁及失败行为。

## 测试决策

核对两处配置和门禁差异，通过 GitLab CI Lint 与原生 Hooks。验证 dev MR 依赖扫描与两端扫描、dev push Harbor 发布，以及 dev 到 test 的 MR、test push 发布和按 Digest 部署。

## 范围外

GitHub Actions、漏洞忽略、应用或数据库结构重写，以及 test 以外的部署。

## 验收标准

- 依赖和镜像扫描使用相同的仓库优先级，扫描及报告命令沿用。
- GitLab 按现有门禁完成 MR 和发布，不以缺失扫描报告判定通过。

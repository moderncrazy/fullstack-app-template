# Trivy 漏洞库回退验证

## 实际命令与结果

- 晋级 MR !24 的流水线 #207 在 AWS ECR 漏洞库下载阶段连续三次超时，扫描未完成。
- 使用 crane 查询 DaoCloud GHCR 加速端点与官方 GHCR，Schema 2 OCI Digest 相同。完整读取镜像层并使用 shasum 核对 SHA-256。
- 比较修改前后的 GitLab YAML，只有 dependency 和 image scan 的 Trivy 漏洞库来源发生变化。

## 工程与测试审查

- 两处配置都以 DaoCloud 为首选、官方 GHCR 为备用。保留 Trivy 版本、现有扫描阶段、失败策略和报告。
- 变更适合配置差异、CI Lint 和实际 Runner 验收，无新增永久测试。

## 未验证范围

- 实际 Runner 的依赖扫描、镜像扫描与发布记录由本次 GitLab MR 和阶段流水线提供。切换首选源不人为制造外部故障验证备用源。

# Harbor Trivy 漏洞库验证

## 实际命令与结果

- 官方 GHCR 和 DaoCloud 的 Schema 2 OCI 清单返回相同 Digest。已将对应制品保留 Digest 写入 Harbor gitlab-ci/trivy-db:2。
- 使用独立匿名配置从 Harbor 获取清单及完整数据层，校验媒体类型、制品 Digest 和数据层 SHA-256。

## 工程与测试审查

- 修改两处 GitLab 下载源设置。保留实时扫描、原有扫描命令、报告、失败阻断和推送条件。此次配置变更无需新增永久测试。
- Harbor 仅处理 gitlab-ci 项目的 Trivy 漏洞库制品，官方 GHCR 保留为备用。

## 未验证范围

- GitLab 实际扫描与 test 服务验收在 MR 和阶段流水线中记录。同步规则及首轮执行由 Harbor 记录。

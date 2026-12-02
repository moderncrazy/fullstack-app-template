---
name: troubleshooting
description: 基于实际版本、配置、探针、日志及 Trace 定位故障，区分事实与假设并验证修复。
---

# Troubleshooting

依据 [运行与部署](../../docs/deployment/README.md)、[故障排查 SOP](../../docs/deployment/troubleshooting.md) 和 [工程化规范](../../docs/standards/engineering.md)。

1. 核对故障环境、服务、发生时间、影响范围、最近变更及实际镜像、/version；先做只读诊断。
2. 检查有效配置来源、进程/容器状态、/health 与 /ready、外部依赖、日志和 Trace。使用 Request ID/Trace ID 关联，保护凭据、业务数据及内部地址；不得直接粘贴未脱敏 env、日志或 Trace。
3. 将已观察事实、待验证假设、证据来源及根因分开；对照正常基线并选择最小可验证实验。没有直接证据时标记假设。
4. 按根因提出修复、风险、验证及回退方案。涉及重启、真实数据、配置、升级、部署或发布时先获得对应授权；不靠重启、清数据或全量升级掩盖根因。
5. 实施后复现原场景并核对恢复、回归与副作用；记录实际命令、结果、未验证项。代码修复遵循 git-workflow 和适用设计/测试/Review 流程。

输出事实、根因或未证实假设、影响范围、建议、实际验证和限制。不能访问环境时说明缺失的证据，不编造诊断结果。

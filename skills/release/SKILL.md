---
name: release
description: 按授权执行独立应用版本、制品、阶段发布和回退检查；无授权只输出计划。
---

# Release

涉及界面时遵循 [UI 设计规范](../../docs/standards/ui-design.md)。交接实际构建、设计一致性与业务验收证据，标明剩余偏差。发布操作不自动授权设计文件晋升。

依据 [发布与回退 SOP](../../docs/deployment/release.md)、[工程化规范](../../docs/standards/engineering.md)、[Git 工作流](../../docs/deployment/git-workflow.md)、当前 Spec 与 Verification。

1. 核对批准范围、目标阶段、目标环境、负责人、兼容性、前后端独立版本和部署顺序。版本及 Tag 由用户决定，不因合并自动升版。
2. 检查最新实际合并树 CI、适用 Review、真实测试/UAT、漏洞评估、平台保护及发布授权。任何必需证据缺失或未关闭 BLOCKER 时停止。
3. 根据实际构建输入、来源 SHA、Digest 和适用验收证据选择构建或可信制品复用；无可信证据时重新构建与验收。原构建来源不可重写，unknown 不作发布证据。扫描实际拟发布镜像。
4. 按 [架构资源清单](../../docs/design/architecture/architecture.md) 核对目标环境所需资源、权限、配置及交付证据；缺失必要资源时停止部署。先输出制品、配置、数据库兼容性、部署顺序、验证和回退计划；只有得到对应实际操作授权并核对目标后才执行发布。
5. 核对运行镜像 Digest、/version、/health、/ready、业务验收、日志和 Trace；实际问题进入 troubleshooting。保留当前及上一批准版本的独立发布记录。
6. 回退也必须核对授权、数据兼容性、已验证备份及目标制品。不能自动反向 DDL、删除数据、恢复不兼容镜像或回退全部服务。

没有真实 Registry、部署权限、可信批准记录或运行证据时明确阻塞，不宣称已发布。默认不创建正式 Tag、Release、不推送镜像、不执行部署。

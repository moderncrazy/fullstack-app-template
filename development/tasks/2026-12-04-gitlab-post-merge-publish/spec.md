# GitLab 阶段分支只运行镜像发布流水线

## 问题

MR 已执行检查、镜像构建与扫描，四个长期分支更新后仍重复执行 GitLab 的三项检查。

## 实现决策

MR 与手动流水线保留 checks、build、verify。dev、test、uat、main 的 push 流水线执行 build 和 verify。沿用本次提交 SHA、Trivy 门禁、Harbor 发布及现有凭据保护规则。

前端和后端由同一作业并行构建，各用独立的 BuildKit 状态和缓存。使用 GitLab CI 缓存保存两套 OCI 缓存。

## 测试决策

用 GitLab CI Lint 对四个阶段分支分别模拟 push，实际 MR 检查 checks 仍然执行。每阶段合并后确认作业清单、镜像发布和 verify。

## 范围外

不调整 GitHub 流水线，不改变镜像扫描和发布条件。

## 验收标准

- MR 先完成 quality、application、security，再构建扫描，最后 verify。
- 所有四个阶段分支合并后仅生成 build-images 和 verify。任何构建、扫描或推送失败均阻止 verify。
- 同一 MR 提交的下一次构建确认前后端都实际导入缓存并命中构建步骤。

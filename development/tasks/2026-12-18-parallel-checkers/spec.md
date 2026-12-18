# GitLab 检查器并行执行

## Problem Statement

GitLab MR 全量 quality 在流水线 #300 用时 459 秒，其中检查器回归占 393 秒。

## Requirement References

用户要求第一阶段只并行化，保留测试和触发条件，实测 GitLab CI。依据 ENG-14/15、TEST-17。Wiki 和业务用例库无对应业务 AC。

## Change Scope

GitLab checks 阶段、执行脚本、工程回归及工程规范。

## Impact Analysis

MODIFY GitLab 作业与执行证据。VERIFY 影响计划、失败阻断、测试分区和既有完整入口。UNAFFECTED 业务、架构、部署资源、业务用例和应用依赖。并发受共享 Runner 容量限制。

## Implementation Decisions

沿用原 pipeline-check 规则和 current_plan 的 checkers 决策。静态质量与架构检查留在 quality。工程回归、其余检查器和三组真实 Hook 使用独立作业，分别记录结果，保持失败阻断。按确定性顺序分配发现的用例，新增用例自动纳入。回退时恢复原串行入口。

## Planned Call Chain

GitLab checks → 影响计划 → 静态组或检查器分组 → 原检查命令与 unittest → build / verify 阶段门禁。

## Contract Changes

GitLab 按作业输出证据。本地与 GitHub 的完整组和证据保持兼容。无 API、数据库、Redis 或 MQ 变化。

## Acceptance Criteria

同一影响计划下每条既有检查器用例恰好运行一次，未命中时全部跳过。失败阻断后续阶段。记录 MR 检查阶段墙钟时间、各组结果及与串行基线的差异。

## Testing Decisions

保留分组完备性和互斥性回归，复用影响计划和执行证据测试。验证无命中及失败路径，运行本地质量门禁和真实 GitLab MR CI。

## Out of Scope

不删测试，不改触发、阶段规则、镜像构建或发布策略，不合并。

# GitLab 检查器并行验证

## 验证范围与版本

[任务范围](spec.md)。dev 基线 48f3693，Spec 30b36d2，实施 c5cbfbc。GitLab MR !45 面向 dev。

## 测试决策

保留所有原测试。新增工程测试从 GitLab matrix 读取分组，与 unittest 原始发现结果按用例 ID 和次数比对，防止分组遗漏或重叠。业务 Wiki 与 JSONL 用例均无适用项。

## 实际命令与结果

- make init 成功。Node 24.24.0、uv 0.12.2，后端 Python 3.12。原生提交检查和 git diff --check 通过。
- backend/.venv/bin/python -m unittest discover -s tests/engineering -p test_gitlab_checkers.py 初次因缺少新模块失败，实现后通过。原 tests/checks 共 81 条，其他回归 62 条，Hook 三组 7、6、6 条。
- CI=true IMPACT_STAGE=dev IMPACT_BASE=HEAD 下分别运行 python3 -m scripts.ci.gitlab_checkers 的五个分组，全部记录 skipped。通过 execute_group 运行退出码 17 的临时进程，group_succeeded 拒绝失败结果。
- IMPACT_STAGE=dev IMPACT_BASE=origin/dev SECURITY_BASE=origin/dev WIKI_BASE=origin/dev make quality-gate 首次因本机临时仓库清理时报目录非空失败。残留 Git info/refs 和 objects/info/packs。通过临时 XDG_CONFIG_HOME 令 maintenance.autoDetach 和 gc.autoDetach 为 false 后，单例和完整门禁重跑通过。未更改用户 Git 配置或测试断言。

## 审查与 CI

- engineering-review 与 test-review 对并行范围复核通过。沿用 pipeline-check 与 checkers 选取规则，所有分组阻断失败，原本地与 GitHub 组保持完整。未改应用、发布策略或 Runner 配置。
- [GitLab #307](http://10.10.11.66/templates/fullstack-app-template/-/pipelines/307) 八项 checks 通过。quality 58 秒、工程 118 秒、其余回归 53 秒、Hook 134/124/118 秒、应用 39 秒、安全 27 秒。六份质量证据的 head 与计划指纹一致。对比 #300 的 quality 日志，214 条可识别的具名 unittest 全部保留，新增一条分组测试。另有 11 条非具名用例两次均通过。
- 首个检查启动至末个检查完成为 347.811 秒，含期间排队。对照 #300 约 459 秒，缩短约 24%。第三组 Hook 排队约 232 秒。两次提交和 Runner 负载不同，结果仅供参考。

- #307 全部 11 个作业成功，首个检查开始到 verify 结束约 400 秒。应用依赖扫描无 High 或 Critical。镜像扫描 Critical 均为零，前端 High 53、Unknown 21，后端 High 59、Unknown 21。本次未改镜像或依赖，未豁免风险。镜像风险评估仍待完成，不能据此批准合并或发布。

## 未验证范围

未运行 GitHub Actions、真实数据库、完整 make ci 或 make verify。GitLab MR 执行现有检查及镜像验证。未合并、发布或操作目标环境。

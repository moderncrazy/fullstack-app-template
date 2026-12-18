# common-service 1.3.0 验证

## 实际命令与结果
- 原生 Git 钩子已启用。为避免创建环境文件，使用 make deps 安装锁定依赖。默认 Node 和 uv 不匹配，切换到 Node 24.24.0 和 uv 0.12.2 后重跑依赖安装和提交检查通过。
- python3 -m unittest discover -s tests/engineering -p test_deployment_variables.py 通过 3 项。make engineering-check 通过 52 项。IMPACT_BASE=origin/dev IMPACT_STAGE=dev make impact 和 git diff --check 通过。
- GitLab CI Lint 通过，默认版本为 1.3.0，两个部署任务仍透传显式版本。Helm 3.14.4 使用回拉的 1.3.0 包渲染项目创建流程生成的 dev/test 前后端四份 Values，验证各自的 ConfigMap、envFrom 和环境值，只有前端指向同环境后端 Service。
- Engineering Review 和 Test Review 对模板改动通过。部署入口、镜像选择和保护分支限制未变化。复用现有测试，版本常量及跨仓渲染使用临时验证，无业务用例变更。

## 未验证范围
未执行模板远端分支晋级、完整集成测试或生产部署。已有应用使用显式版本的部署结果不代表模板默认版本已在长期分支生效。

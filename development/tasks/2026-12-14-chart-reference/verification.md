# 公共 Chart 引用验证

## 实际命令与结果
- make init 完成，npm 提示本机 Node 22 与项目要求的 24 不符。提交检查使用校验通过的 Gitleaks 8.30.1。
- git remote get-url origin 与 git grep 核对仓库地址一致，git show origin/main:README.md 确认公共仓库说明包含 Values 和 PVC。
- git diff --check 和 make test-check 通过。Test Review PASS，部署文档只增加导航和版本提示，无需新增永久测试。

## 未验证范围
未验证 GitLab 网页权限、远端 CI、Chart 发布或实际部署。未运行前端构建。

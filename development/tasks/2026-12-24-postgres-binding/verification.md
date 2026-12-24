# 配置边界验证

## 实际命令与结果
- 在 532cd9d 对比 origin/dev 的 backend、frontend、compose.yaml 和 .template.json，git diff --exit-code 返回 0。模板保留原有通用数据库声明。
- git diff --check origin/dev HEAD 通过。原生提交检查通过，后端 51 项通过，1 项隔离资源测试未选中。
- 工程交接链接指向 docs/standards/iteration.md。具体项目负责选择实际连接并验证应用使用的数据库。

## 未验证范围
未在模板绑定项目凭据、执行真实数据库迁移或部署。完整门禁及远端流水线以合并请求中的实际结果为准。

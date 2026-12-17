# CD 版本与 PVC 验证

## 实际命令与结果
- helm template 使用 CD 默认版本 1.2.0 且省略 persistence，确认没有 PersistentVolumeClaim、volumes 或 volumeMounts。
- Node 24、uv 0.12.2 下 make init、make architecture-check、make test-check、make engineering-check（50 项）通过。部署入口 unittest 回归 3 项通过。
- GitLab CI Lint 通过。解析 .gitlab-ci.yml 验证 chart-version 默认值，变更前为空，变更后为 1.2.0，兼容旧版本显式输入。
- 使用 Helm 3.14.4 的 helm template 和 Harbor 回拉的 common-service 1.2.0 验证 dev、test 的前后端四组 Values。原配置均无 PVC。dev 为 JSON，直接追加 YAML 无效，按 JSON 合并。test 沿用 YAML。各候选配置均生成一个独立 PVC，核对卷名、10Gi、保留策略和 /data 挂载。仅内存验证。
- git diff --check、提交钩子、IMPACT_BASE=origin/dev IMPACT_STAGE=dev make impact 通过。
- Architecture Review Design / Implementation PASS（版本默认值未分配具体资源）。Engineering Review 和 Test Review 对默认版本变更 PASS，复用部署测试和临时渲染，不新增永久测试。

## 未验证范围
未修改远端 Values，未执行远端 CI、CD 或实际存储验证。启用前需确定服务范围和规格并登记资源。部署验收需检查配额、默认存储类、PVC 权限、绑定、应用写入及重建后数据保留。

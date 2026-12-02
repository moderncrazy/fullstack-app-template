# 发布与回退 SOP

本说明落实 [工程化规范](../standards/engineering.md) ENG-11/12/14/16，结合 [Git 工作流](git-workflow.md)、[运行与部署](README.md)、[安全扫描](security.md)。CI 是工程门禁，不是用户批准或实际环境部署凭证。默认不自动发布。

## 1. 发布准备与批准

| 阶段 | 必须具备的证据 |
|---|---|
| dev | 任务 Spec、适用 Review、Verification、最新 PR CI、任务合并授权 |
| test | 确认提测范围、兼容性、目标环境、dev → test 授权及最新 CI |
| uat | 实际测试验收、test → uat 授权、完整工程验收 |
| main | 实际 UAT 验收、正式发布范围及授权、uat → main 最新 CI |

每次合并后核对对应分支 push CI。阶段授权、环境操作授权、镜像仓库写入及正式版本/Tag 选择分别确认。特殊 release/hotfix 不绕过可信授权门禁。未关闭 BLOCKER 不得发布；Critical 阻断，High 及未知严重度逐项评估并记录，未解决风险由负责人明确决定，不能隐式豁免。

## 2. 版本、制品和可配置发布入口

前端 package.json、后端 pyproject.toml 为各自版本维护源；版本遵循 SemVer，不自动升版。API 契约版本独立。以批准的干净源码检出执行实际构建，记录完整源码 SHA、Git Tree、构建参数、基础镜像及锁文件、平台、实际镜像 ID/Registry Digest、CI 与扫描证据。

本模板默认只构建和验证。以下为获准后由发布执行者配置的 Docker CLI 入口示例，不是自动执行任务。先核对目标仓库、身份、版本与发布范围。示例以单个服务为单位，SERVICE 只能取 backend/frontend；VERSION 取该服务已确认的正式版本；REGISTRY_REPOSITORY 为已批准的完整镜像仓库地址（包含服务名称）。真实认证通过平台凭据机制，不写进命令、日志或 Git。

```sh
# 在批准的干净源码 Worktree 中，逐个服务执行。
set -eu
test -z "$(git status --porcelain)"
SOURCE_COMMIT=$(git rev-parse HEAD)
case "$SERVICE" in backend|frontend) ;; *) exit 1 ;; esac
: "${REGISTRY_REPOSITORY:?approved repository required}"
: "${VERSION:?approved version required}"
IMAGE_REF="$REGISTRY_REPOSITORY:$VERSION"
docker build --pull -f "$SERVICE/Dockerfile" \
  --build-arg "SOURCE_COMMIT=$SOURCE_COMMIT" -t "$IMAGE_REF" .
IMAGE_ID=$(docker image inspect --format '{{.Id}}' "$IMAGE_REF")
make image-scan IMAGES="$IMAGE_ID"
```

以上扫描不能代替实际集成验收。只有该实际镜像已有适用验证且风险已确认，才允许执行已授权的 `docker push "$IMAGE_REF"`。未经授权不推送，不覆盖既有正式 Tag。推送后从可信仓库取得实际不可变 RepoDigest（多架构时区分索引与目标平台 Digest），核对该 Digest 对应的镜像 ID 和平台，记录完整来源证据。实际部署按 Digest，不依赖 latest/可变 Tag。若 Registry/Digest 无法核对，停止，不使用本地 image ID 冒充 Registry Digest。

dev→test 按阶段策略构建；uat/main 优先复用可信的已验收产物。必须核对实际构建输入及镜像 Digest、源 SHA、平台、适用验收及来源证明；不得重写旧镜像的 build-info.json。证据缺失、不可验证、输入变化或产物失效时重新构建及适用验收。每个适用发布阶段重新扫描实际目标镜像，不复用旧漏洞报告作为当前通过证据。当前仓库 CI 仅有已验证本地镜像证据及缓存，未配置可信 Registry 和自动制品提升，继续保守重建。

## 3. 环境部署

先确认目标环境、独立运行配置、服务地址、端口、资源、日志及数据目录、密钥注入方式和操作互斥。核对前后端契约兼容性、数据库变更 SQL、停机窗口、备份恢复演练及回退可行性；存在不兼容变更时由负责人确定发布顺序。无实际数据库变更时不额外执行 DDL。

由有权限执行者按批准的部署方式将指定 Digest 部署至指定服务。Compose 场景通过独立部署配置引用已批准的镜像 Digest，核对解析结果，使用不构建方式重建目标容器；本地 make up 不是正式制品部署入口。不得复制真实 env 到代码或镜像，不默认修改所有服务，不清空数据及日志目录。

部署后核对实际运行镜像 Digest 和 /version（各端版本、原始构建 SHA）、/health、/ready、适用真实业务验收、日志及 Trace。逐步确认，无证据不宣称成功。错误或异常立即记录并判断是否停止/回退，不自动向下一阶段晋级。

## 4. 回退

先保留现场证据，核对上一批准制品 Digest、配置兼容性、数据库结构及数据兼容性、备份和恢复方案。若旧应用兼容当前数据结构，经授权按原部署机制恢复指定服务的上一批准镜像与兼容配置，重新执行健康、就绪、版本、业务及日志/Trace 验证。

数据库或协议不兼容时暂停，由数据负责人评估向前修复、受控迁移或经过恢复演练的回退方案；不自动执行反向 DDL，不使用清空目录或旧卷覆盖当前数据。回退完成必须重新验证并保留记录。

## 5. 发布记录

正式发布记录独立于普通七天 CI 附件：阶段、环境、批准人及批准来源、变更范围、实际源 SHA、各端版本、制品 Digest、构建与扫描证据、风险决策、配置及数据库变更、实际部署/回退命令和结果、验收人及未验证范围。记录不得含真实密钥或敏感请求内容。

实际 Registry、部署权限、生产环境配置和审批证据由项目负责人提供。本模板不内置自动发布、审批、数据库迁移或自动回退平台。

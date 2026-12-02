# 安全扫描

遵循 [工程规范](../standards/engineering.md) ENG-02/04/14。Gitleaks 8.30.1 扫描凭据，Trivy 0.76.2 扫描 uv.lock（含开发依赖）及实际应用镜像，npm audit 扫描 npm 锁文件及开发依赖。Python 选择 Trivy 的成熟 uv.lock 解析与严重度能力，避免另建漏洞等级转换引擎；uv audit 为备选，不作为独立重复门禁。版本固定，工具升级独立维护。Linux amd64 Runner 使用 scripts/setup/install-security-tools.sh，其他开发平台按对应官方发行包安装同版本工具。Hooks 仅执行已安装的 Gitleaks，不联网下载安装；Hooks 集成及真实暂存测试在 07.15 完成。

```sh
# CI/本地准备完成后
make security-check
make image-scan IMAGES='fullstack-backend:sha-example fullstack-frontend:sha-example'
# 当前暂存区专项
sh scripts/security/secrets.sh staged
```

镜像参数须替换成实际构建镜像 ID 或不可变 Tag，不用 latest 或无关镜像。CI 从真实验收 Compose 容器获取完整镜像 ID，规范化为 sha256: 前缀后扫描，只使用本地 Docker/Podman 镜像源，并核对报告 Metadata.ImageID；不另构建或回退至远程同名镜像。工具异常输出有限的脱敏诊断，不输出原始报告到日志。SECURITY_BASE 指定变更范围起点；PR 用目标基线，合并后用前一提交，初始分支无基线时扫描可达历史；本地默认 HEAD^。全历史巡检按需执行 Gitleaks git。凭据扫描全量脱敏，不上传原始匹配报告。

Critical 阻断，High 必须评估且记录，Medium 预警，Low 记录，未知严重度需要评估。工具异常、无有效报告或未识别实际锁文件不视为通过。报告 .security-reports/ 仅保存有效漏洞报告，不提交 Git 或打包镜像。CI 产物保留7天；上传前不得含实际凭据。暂不配置任何漏洞忽略项；若发现问题，优先修复，不能自行豁免。此阶段先接入实际 CI 验证，后续 07.15/16 统一暂存调度、依赖变更范围及 GitLab 配置，07.17 优化缓存。不自动升级依赖或发布镜像。

## 基础镜像安全修复记录

CI #133（46804816102）已完成实际镜像扫描：后端 Critical 0、High 54、Unknown 12；前端 Critical 1、High 39、Unknown 9。前端 Critical 为 Debian 12 bookworm 的 zlib1g 1:1.2.13.dfsg-1，CVE-2023-45853，Trivy 状态 will_not_fix。Debian 官方安全跟踪说明 bookworm 源包的 contrib/minizip 未构建，trixie 源包已修复（https://security-tracker.debian.org/tracker/CVE-2023-45853）。本次不豁免，前端构建及运行阶段均切换官方 node:24-trixie-slim，Node 24、非 root 用户、应用声明及锁文件保持不变；以新镜像实际扫描及完整回归为准。后端不因本次单个 Critical 变更。High/Unknown 必须按最终实际产物报告评估并记录于 Verification，不因 CI 无 Critical 即视为风险关闭。

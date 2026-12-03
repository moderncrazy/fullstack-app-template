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


### CI #134 风险初步评估（2026-12-02）

实际扫描报告：[security-reports](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46805721050/artifacts/15567449968)。Python/npm 锁文件无漏洞，两端镜像 Critical 均为 0；后端 54 High、12 Unknown，前端 52 High、11 Unknown。两个运行镜像均为 Debian 13.8。High/Unknown 均为 Debian 系统软件包，只有前端一项为 Node 全局 npm 自带包。系统项主要涉及 util-linux 系列（bsdutils、libblkid、libmount 等）、SQLite、OpenSSL、ncurses、libacl、systemd/udev、Perl、libseccomp、dpkg。报告条目含同一源包多个二进制包，不能将条目数量等同于独立 CVE 数。

明确给出修复版本的项：两端 libzstd1 CVE-2026-124851（1.5.7+dfsg-1 → 1.5.7+dfsg-1+deb13u1）；前端全局 npm 内部 tar CVE-2026-140252（7.5.22 → 8.0.0，路径 /usr/local/lib/node_modules/npm/node_modules/tar/package.json，并非应用锁文件依赖）。计划在 07.12 镜像专项验证针对 libzstd1 的安全更新、仅在运行镜像移除无消费者 npm CLI 及其内部依赖的可行性；不手改 npm 内部包或擅自进行主版本升级。其他 High/Unknown 记录无 FixedVersion（affected 或 fix_deferred），不能凭无修复版本断言不受影响。运行用户非 root、生产最小暴露是缓解因素，不是漏洞关闭依据。当前评估属于组件/修复状态分组，尚未完成逐漏洞实际适用性评估。最终交付前重新扫描及评估剩余项，若无法修复，明确风险并由负责人决定；无自动忽略或风险豁免。


### CI #167 Review（2026-12-02）

实际日志：[integration](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46858952242/job/143382802057)。后端 0 Critical、54 High、85 Medium、87 Low、12 Unknown；前端 0 Critical、68 High、78 Medium、80 Low、11 Unknown。以下按实际 CVE/组件聚合重复二进制包结果，不把重复项当成独立漏洞。

| 实际风险组 | 扫描 ID | 影响及处理 |
|---|---|---|
| libzstd1（两端） | CVE-2026-124851 | 系统压缩库，报告有修复版本 1.5.7+dfsg-1+deb13u1；仅运行镜像从 Debian 仓库定向升级，实际是否取得修复版本由重新扫描确认 |
| tar（前端） | CVE-2026-140234/140235/140236/140238/140239/140240/140241/140242/140244/140245/140246/140247/140248/140249/140250/140251/140252 | Node 包 7.5.22 有修复版本；前次报告定位全局 npm 内部依赖，生产入口及健康检查仅使用 node，构建阶段仍保留 npm；移除运行阶段全局 npm/npx，不手改 tar 或应用锁文件；实际剩余项以重新扫描为准 |
| util-linux 系列 | CVE-2026-76642/78408/78409/78410 | 基础系统/挂载/登录相关组件，扫描未列修复版本；运行非 root 且无特权、无 Docker Socket 是缓解因素，并非不受影响证明 |
| OpenSSL | CVE-2026-107494/124709/120666 | TLS/密码学库可能被 Python、Node 或系统组件间接使用；不认定不可达，当前无修复版本，跟踪发行版公告 |
| SQLite | CVE-2026-119373/119374/119379 | 系统 SQLite；模板业务使用 PostgreSQL，但运行时或依赖仍可能调用，不能据此排除影响 |
| ncurses | CVE-2025-69720 | 终端相关系统库，无修复版本；服务无交互终端依赖为缓解因素 |
| systemd/udev、ACL | CVE-2026-16742/54369 | 系统库及权限处理，非 root 和最小权限为缓解因素 |
| Perl、dpkg | CVE-2026-9538/40558/91094 | 系统解释器及包管理，运行路径通常不使用但未验证不可达 |
| libseccomp2 | TEMP-0000000-402D17/414660/43231F/AE2C66/ED49F3/F88C7E/FCA4C0 | 未知严重度及临时 ID；与系统调用安全边界有关，不能按无风险处理 |

无修复版本或未知项仍需负责人依据实际环境、最新 Debian/上游公告、可达性和运行权限决定是否接受残余风险；复核条件为基础镜像/漏洞库更新、每次正式发布及暴露面变化。这里是基于扫描元数据和已验证运行边界的分组评估，不是逐 CVE 利用可达性证明，不代表豁免或批准。无自动忽略项。本轮定向升级和精简运行镜像后必须重新构建、运行完整工程验收及扫描。若软件源尚未提供修复版本或存在其他消费者，记录实际结果，禁止伪造修复状态。

### CI #168 安全整改复核（2026-12-02）

[最终镜像扫描报告](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46860554557/artifacts/15592933573)；[实际构建及集成日志](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46860554557/job/143388397494)。两端实际升级 libzstd1 至 1.5.7+dfsg-1+deb13u1；前端运行镜像移除全局 npm/npx 后通过生产产物及运行验收。后端 High 54→53，前端 68→50；此前 libzstd1 与 tar 的 High 记录均不再出现。Critical 均为 0，Unknown 后端12、前端11；Python/npm 锁文件扫描无发现。剩余 High/Unknown 沿用 #167 分组评估及复核条件，未设置忽略规则，未获得负责人残余风险接受授权。最终拟发布制品仍需重新扫描与复核。具体风险和交付状态见当前 Task Verification。

### CI #173 残余风险处置（2026-12-02）

负责人明确接受本事项当前基础镜像剩余风险，作为模板项目交付的已知风险记录：[CI #173 实际扫描](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46876861276/job/143445215689)，实现与记录提交 3ff100e87b6fa2a0157e86cb5036021316f735c6，后端 Critical0/High53/Unknown12、前端 Critical0/High50/Unknown11。范围仅限本次已记录的基础系统包残余项（见 #167 评估及 #168 修复复核）；不表示漏洞已修复或证明不可达，不设置扫描忽略规则，不豁免 Critical，不自动批准后续新增漏洞、正式制品或生产发布。基础镜像/漏洞库更新、实际暴露面变化及每次正式发布时重新扫描、复核适用性及修复版本，优先修复并重新评估新增或变化风险。本事项残余风险批准条件已满足。

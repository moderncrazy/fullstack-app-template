# 运行与部署

## 本地容器

在仓库根目录执行 `make up`，应用与数据库独立启动，等待 `/ready` 成功后访问 http://localhost:3000。可用 `FRONTEND_PORT`、`BACKEND_PORT` 和 `POSTGRES_PORT` 调整主机端口，默认直接映射主机端口（不限制为回环），实际访问由防火墙/安全组控制。执行 `make down` 停止服务，数据库和日志保留在宿主机。Compose 的数据库账号只用于本地示例。

## 宿主机开发

执行 `make init` 后，可在两个终端分别运行：

```sh
cd backend && uv run python -m app.serve
```

```sh
cd frontend && npm run dev
```

后端开发服务默认监听 8000。通过 `DATABASE_URL` 连接已初始化的 PostgreSQL，使用 `BACKEND_URL` 指定前端代理的后端地址。前端默认监听 3000；Vite 会显示前端开发地址。

## 统一配置

make init 初始化缺失的三份 .env。根目录 .env 仅为 Compose 插值；前后端各有 config/application.yaml 与独立 .env。YAML 是全量配置入口，只有占位符声明为常规环境配置。系统环境变量优先于应用 .env，再回退 YAML 默认值。无默认值的变量只要在对应应用 .env 或系统环境变量中有效配置即可，无需重复设置；缺失、空值或非法配置将阻断启动。固定 YAML 策略的 CFG__ 覆盖仅用于临时调试，不作为常规部署方式。应用 .env.example 由 make config-generate 生成并经 make check 校验。详见 [配置管理规范](../standards/configuration.md)。

本地宿主机连接 PostgreSQL 可通过 Compose 映射的端口 POSTGRES_PORT（默认 5432）；Collector 需要独立配置可达端点。容器内部监听端口由 APP_PORT 决定，Compose 可分别配置 BACKEND_INTERNAL_PORT/FRONTEND_INTERNAL_PORT，外部端口由 BACKEND_PORT/FRONTEND_PORT 决定。Compose 通过 BACKEND_ENV_FILE、FRONTEND_ENV_FILE（默认各应用 .env）提供其余运行策略；根目录 .env 中的编排连接覆盖应用文件中的本机连接地址。Compose 默认派生服务地址及本地示例 DSN，可用 DATABASE_URL、BACKEND_URL、OTEL_EXPORTER_OTLP_TRACES_ENDPOINT、FARO_COLLECTOR_URL 显式覆盖。带特殊字符的数据库密码应提供已 URL 编码的 DSN。生产部署必须注入真实凭据，APP_ENV=production。

各阶段部署及 Worktree 使用独立配置、运行资源和日志目录；CI 使用隔离环境，禁止连接长期环境数据库。应用镜像不包含实际 .env，运行时注入环境差异，不为各环境复制完整 YAML。修改环境变量或 env_file 后重新创建受影响的容器（例如 make up），而非仅执行容器 restart。变更基础固定 YAML 后重新构建并验收。前端部署凭据及私有配置不得进入浏览器构建产物。详见 [Git 工作流](git-workflow.md) 及 [工程化规范](../standards/engineering.md)。

## 独立镜像

```sh
docker build -f frontend/Dockerfile -t fullstack-frontend .
docker build -f backend/Dockerfile -t fullstack-backend .
```

前端容器监听 3000，可挂载配置文件并设置 CONFIG_FILE；设置 `BACKEND_URL` 为仅供服务端访问的后端地址。后端容器监听 8000，通过 `DATABASE_URL` 注入实际凭据和连接参数。为每个实例配置有写权限的 `/app/logs` 目录，分别挂载并由单一进程写入。后端可用 `/health` 探测存活、用 `/ready` 探测数据库就绪。

部署时由运维对新库应用 [schema.sql](../design/database/schema.sql)。Compose 仅在首次初始化空数据目录时执行此文件。已有环境的 DDL 由运维评审并执行。

## 日志与追踪

应用输出 JSON Lines 到 stdout 和各自的 `logs/app.log`。达到 20 MB 或跨 UTC 日时压缩旧文件并清理七天前的 ZIP。GET/DELETE 记录 query，POST/PUT/PATCH 分别记录 query 与 JSON body（最多 64 KiB；超限、未消费或无效 JSON 仅记省略原因）。普通值保留；YAML 中 logging.sensitive_fields.partial/full 按 [工程化规范](../standards/engineering.md) ENG-05 递归脱敏，保留键和结构，安全凭据完整遮蔽，URL 同步脱敏。写请求 params 分 query/body，非 JSON 或超限等记录省略原因。日志 IO/压缩从事件循环移出，定期执行 UTC 日轮转和七天清理，归档年龄沿用原日志年龄。Compose 对两端 stdout 采用 local 日志驱动，20 MB、5 个归档。服务端错误响应仅返回公开字段。

追踪默认开启。浏览器默认采集异常、性能、会话及追踪（不采集控制台日志），通过同源 `/faro` 路径将数据送到 Faro 接收端，前端服务端从 `FARO_COLLECTOR_URL` 获取接收地址。两端服务从 `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` 获取 OTLP HTTP 地址。默认 Compose 将数据送入 [Alloy](alloy.alloy)。部署到实际环境时由运维设置采集端及保留策略。将两端的 `TELEMETRY_ENABLED` 设为 `false` 可关闭追踪。

## 验收

```sh
make init
make browser
make verify
```

Linux runner 如缺少 Chromium 系统依赖，可执行 `npm --prefix frontend exec -- playwright install --with-deps chromium`。验收使用独立 Compose 项目、临时绑定目录及随机回环端口，成功或失败均清理；不访问日常 pgdata/logs。Podman 可通过 `make verify COMPOSE='podman compose'` 选择兼容的 Compose 提供程序；需支持实际使用的构建缓存、绑定和健康检查特性，兼容性以真实验证为准。GitLab runner 配齐相同的 Node、Python、uv、Chromium 和容器工具后，可复用这些 Make 目标。

Trace 自动插桩的原始 HTTP URL/query、Header、SQL 文本及异常消息不作为后端导出字段；OTLP 导出前保留稳定路由、方法、状态、DB 类型/操作与安全异常类型，Trace/Span/Parent ID 及采样关系不变。浏览器 Faro 发送前剥离页面 URL 的 query/fragment。手工 Span 使用固定语义名称，禁止用户输入或凭据作为名称；最终隐私验证以真实接收端证据为准，不将日志脱敏等同于 Trace 脱敏。

## 应用生命周期

后端使用 FastAPI Lifespan 关闭维护任务、数据库连接池、Trace Provider 和日志；Uvicorn 请求排空预算20秒、连接池关闭预算4秒、Trace 等待最多5秒。前端由 Nitro runtime plugin 初始化日志维护，使用 close hook 停止定时器、等待 Trace 关闭（最多5秒）并刷新日志；不额外注册提前终止 Trace 的独立信号处理器。Nitro node-server 默认30秒停机预算，Compose 应用 stop_grace_period 为40秒。后端预算为正常关闭目标，异常 IO、线程退出及整体30秒上限须以真实运行验证为准。正常完成输出 shutdown_complete，超时另行记录；该事件不等同于所有 Trace 已成功送达。通过隔离容器的真实 SIGTERM 验证及重启确认资源释放。Compose 不以 PG 健康状态阻塞应用启动；数据库恢复后 readiness 自动恢复。

两端 GET /health 返回 healthy，GET /ready 返回 ready 或公共503。前端 health 不访问后端，ready 仅检查后端 /ready，失败统一503；正常机器探针不记录常规 HTTP INFO 日志，状态变化记录 probe_failed/probe_recovered。后端自动插桩排除探针 URL；状态页仍通过 /api/status 代理后端 /api/v1/system/status，保留真实 Trace 和请求日志。实际探针、静默及恢复验证以 CI 为准。

机器探针排除 HTTP 自动插桩的同时，在后端 /ready 的数据库检查边界抑制 Psycopg 自动插桩；正常状态接口不抑制。隔离 CI 通过实际 OTLP 接收端的全局 Span 数量对比，覆盖孤立 SQL 根 Span，并验证正常探针无请求 INFO、故障与恢复事件及后端停止时前端 health/ready 分离。该对比在无业务流量的隔离窗口执行，不适用于共享环境。

## 应用版本与构建来源

两端独立 GET /version，前端 package.json、后端 pyproject.toml 为唯一版本维护源，OpenAPI info.version 不自动随应用升版。镜像构建示例：在已确认干净的 Git Worktree 执行 SOURCE_COMMIT=$(git rev-parse HEAD) docker compose build backend frontend。构建参数写入只读 build-info.json 与 OCI revision 标签；运行时同名环境变量不参与版本查询。未提供构建 SHA 的本地构建返回 unknown，正式发布禁止 unknown。镜像实际 Digest、源 SHA 与批准版本随发布记录保留；不自动升版、创建 Tag 或推送 Registry。访问 /version 由实际环境网络控制。

## 本地数据目录与旧卷迁移

`make up` 创建缺失的 `./pgdata`、`./backend/logs`、`./frontend/logs`，拒绝符号链接；在启动应用前用一次性容器准备日志目录的 UID/GID（后端10001、前端1000），权限0750。应用运行进程始终非 root，不递归改写历史日志；既有日志文件权限不匹配时应由管理员审查并修正，宿主机直接开发与容器运行应各自使用合适的日志权限。PG 官方镜像负责数据目录初始化及权限。使用独立 Worktree 时设置独立 Compose 项目名及宿主机端口。停止及容器重建不清理绑定目录。可用 `make ps`、`make logs SERVICES=backend`、`make restart SERVICES=backend`；restart 不重新读取 env_file。

旧版使用 `<project>_pgdata` Named Volume。若发现旧卷且新目录没有 PG_VERSION，`make up` 拒绝启动数据库，避免空库被误认为迁移完成。先在旧版编排中停止写入、用 pg_dump/pg_dumpall 制作并验证备份；另行确认恢复计划、停机窗口及回退方案，再由管理员在隔离的 PostgreSQL 17 实例中验证恢复并将备份恢复到新的绑定目录（不要直接复制运行中的数据目录）。核对 schema、业务数据、权限、应用就绪和回退证据后切换；旧卷及备份保留至明确批准清理。若仅使用新项目且从无旧数据，无需迁移。禁止无授权执行 down -v 删除旧卷、自动复制实际数据库或删除历史日志。直接使用 compose up 时也须先完成相同的目录准备和旧卷核查。

## CI 构建缓存与镜像来源证据

GitHub CI 按 OS/架构、Dockerfile 与锁文件恢复 BuildKit 本地层缓存，前后端并行构建并加载至当前隔离 Compose 项目；Trace evidence 复用后端镜像，不单独构建。缓存只加速构建，不代表镜像已验收。浏览器二进制按 OS/架构及包含 Playwright 版本的锁文件缓存，必要系统依赖照常检查。安全工具缓存下载归档，安装前仍重新校验官方校验和；Trivy 仅缓存漏洞数据库，保留默认联网时效检查，不使用跳过更新选项。

通过真实集成及镜像扫描后，CI 生成 verified-image-evidence，记录实际本地镜像 ID、源 SHA、Git Tree、平台及运行编号，不发布镜像、不产生 Registry Digest 或可跨阶段使用的独立授权。缓存缺失时从源代码重新构建。正式跨阶段复用仍须可信制品仓库、来源/完整性证明、阶段审批和实际镜像重新扫描，缺少证据继续重建。

正式晋级、镜像发布和回退遵循 [发布与回退 SOP](release.md)，故障定位遵循 [故障排查 SOP](troubleshooting.md)。本地运行入口不等于正式部署授权。

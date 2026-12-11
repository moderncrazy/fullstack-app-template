# GitLab 前后端接入共用 BuildKit

## 问题

GitLab 的前端和后端构建各自启动 BuildKit daemon，无法复用 Runner 上持久运行的 worker。依据工程化规范 ENG-11、ENG-14 和 ENG-15，以及用户已确认的接入方式，两个 Job 优先使用共用 BuildKit。

## 实现决策

保留两个 Job 和共用的 scripts/ci/build-and-push.sh。通过 Unix socket 连接 Runner 上已挂载的 BuildKit。socket 缺失时走现有 daemonless、镜像代理配置和分服务本地缓存路径。存在 socket 但连接或构建失败时报告失败。共用模式依赖 worker 缓存，原 GitLab 缓存配置服务于兼容旧 Runner 的回退。构建上下文、提交 SHA、OCI 输出、扫描、Harbor 发布和独立手动 CD 沿用现有契约。

## 测试决策

从现有镜像脚本的公开入口扩展工程回归。使用临时 Unix socket 和 BuildKit 客户端替身，先验证基线无法选用共用客户端，再验证前后端选择、无 socket 回退、客户端失败阻断扫描和发布、扫描成功后推送。复用发布规则、分服务缓存和扫描失败回归。通过 GitLab MR 及合并后的 dev 流水线核对实际 Runner 路径、所选任务和 Digest。

## 范围外

业务 Wiki、API、数据库、Dockerfile、GitHub Actions、Runner 管理配置、阶段晋级、实际 CD 和共享 Registry 缓存。

## 验收标准

- 前后端在 socket 存在时连接共用 BuildKit，缺少 socket 时使用原 daemonless 构建。
- 已配置的共用客户端构建失败时，Job 失败，扫描和发布不执行。
- MR 对两个服务构建并扫描，受保护 dev push 对两个服务扫描后推送并输出 Digest。verify 汇总成功，普通 CI 不创建 CD 任务。

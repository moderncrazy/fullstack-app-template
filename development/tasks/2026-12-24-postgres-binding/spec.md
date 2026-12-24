# 版本化 PostgreSQL 连接
## Problem Statement
只注入版本化连接的环境会误用本地示例库。
## Requirement References
独立模板保留本地运行能力，兼容外部注入的版本化 PostgreSQL URL。
## Change Scope
后端系统变量兼容、测试、配置说明与工程交接链接。
## Impact Analysis
MODIFY 配置解析入口。VERIFY 本地和版本化连接。UNAFFECTED 数据库结构、业务模型。
## Implementation Decisions
仅在默认 DATABASE_URL 声明上兼容单个系统 POSTGRES_<主版本>[_扩展]_URL，显式 DATABASE_URL 优先。多候选拒绝猜测。
## Planned Call Chain
Settings.load → 系统变量归一 → 声明解析 → 模型校验。
## Contract Changes
不新增持久配置，不变更本地示例、配置文件和模型。
## Acceptance Criteria
唯一版本化系统连接覆盖本地默认，空值失败，多候选不泄露值，显式配置优先。
## Testing Decisions
配置单测与完整质量门禁。
## Out of Scope
资源创建、修改凭据、部署和迁移。

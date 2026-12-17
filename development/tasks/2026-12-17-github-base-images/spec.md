# GitHub Actions 官方基础镜像

## Problem Statement
集成验收通过 DaoCloud 拉取应用基础镜像时出现 401 和 TLS 握手超时。

## Requirement References
工程任务，无业务需求或 AC 变化。

## Change Scope
GitHub Actions 的 Buildx 集成构建和入口回归。

## Impact Analysis
MODIFY 前后端集成构建的镜像来源。VERIFY 默认 Compose 与 GitLab 保留现有 Dockerfile 和镜像源。

## Implementation Decisions
仅在 GitHub 专用构建入口替换 FROM 的注册表域名，复用原标签、构建阶段、缓存和源码元数据。生成文件放在工作树外。

## Planned Call Chain
GitHub Actions → verify-integration → build_runtime_images → build_with_cache → Buildx。

## Contract Changes
无应用接口、数据、运行环境契约变化。

## Acceptance Criteria
- TECH-AC-001 Node、Python 使用 Docker Hub，uv 使用 GHCR，保持版本和阶段。
- TECH-AC-002 本地和 GitLab 默认构建路径保持原样。

## Testing Decisions
通过隔离的构建入口测试比较完整 Dockerfile 和来源，执行脚本语法、原生提交检查及 PR 验收。

## Out of Scope
版本升级、默认镜像替换、包管理器换源及环境发布。

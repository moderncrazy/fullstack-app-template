# GitHub Actions 镜像来源验收

## Results

- sh -n tests/e2e/build.sh 通过。
- python3 -m unittest discover -s tests/engineering -p test_github_base_images.py 修改前检测到源仍为 DaoCloud，调整后两项通过。
- 构建入口回归逐字比对临时 Dockerfile，确认 GitHub Actions 使用 docker.io/library/python:3.12-slim、docker.io/library/node:24-trixie-slim 和 ghcr.io/astral-sh/uv:0.12.2。普通 Compose 构建保留原入口。
- 提交门禁通过。工程及测试评审确认版本、源码标签、分阶段构建、缓存和失败传播保留。项目 Dockerfile、GitLab 及包管理源未改动。

## Limitations

本地使用隔离的 Docker 命令替身检查构建参数，未运行 Docker 守护进程。真实镜像拉取和端到端验收以 PR 对应提交的 GitHub Actions 结果为准。

# Fullstack App Template

面向 AI Coding 的通用全栈项目模板，采用 Monorepo 和模块化单体架构。前端 TanStack Start / React / TypeScript，后端 FastAPI / Python / PostgreSQL；前后端独立构建和部署。不内置认证、权限或数据库迁移。

当前阶段：规范基线，尚未迁入可运行脚手架；初步 Python 静态检查已加入。

## 文档导航
- [需求与 LLM Wiki](docs/standards/requirements.md)
- [通用开发规范](docs/standards/development.md)
- [前端规范](docs/standards/frontend.md)
- [后端规范](docs/standards/backend.md)
- [接口设计规范](docs/standards/api.md)
- [数据库设计规范](docs/standards/database.md)

开发入口见 [AGENTS.md](AGENTS.md)。业务知识入口见 [Requirements Wiki](docs/requirements/index.md)。

## 初步静态检查
在仓库根目录执行：
```sh
python -m unittest discover -s tests/checks -v
python scripts/checks/python_rules.py
```
GitLab CI 使用相同命令。此 GitHub 仓库尚未配置 Actions/分支保护。其他门禁见通用开发规范 DEV-12。

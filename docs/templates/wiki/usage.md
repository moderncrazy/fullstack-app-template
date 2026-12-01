# Wiki 查询、维护与门禁使用说明

适用 [需求规范](../../standards/requirements.md) REQ-01–REQ-15。先执行 make init，使用锁定的后端 Python 与前端 TypeScript 工具链，不依赖系统 Python 恰好安装 PyYAML 或 pglast。

## 文档与引用约定

复制 [模板](README.md)，填写真实已确认知识。以下为格式示例，不是模板项目的真实业务。

```markdown
- [FEAT-ORDER-001 创建订单](features/create.md)：创建订单并返回结果。
- [RULE-ORDER-001 订单规则](../rules/order.md)
- [FEAT-ORDER-001#AC-001 创建成功](../features/create.md)
- 已存在接口：`operationId:create_order`
- 已存在表：`table:orders`
- 已存在字段：`field:orders.id`
```

Wiki 知识链接必须使用 ID 和实际相对路径；索引条目包含 ID、标题、摘要。文件迁移保留 ID，修正当前有效链接。Wiki 的 fenced code 示例不参与知识引用检查。全局 Rule/Flow 省略 module；本地模块 Rule/Flow 及 Feature 必须声明当前归属。已分配 ID 不复用，新增 ID 由 next-id 建议。已确认知识废弃时保留文件和 ID，退出有效索引。

前后端 feature 默认匹配同名 active Module，语言命名的下划线/连字符可对应。显式差异与技术模块由 docs/requirements/module-map.yaml 声明；技术模块必须给出非空理由，不要求虚构业务知识。例如：

```yaml
backend:
  system:
    technical: 进程健康检查与数据库就绪检查。
  purchase_order: MOD-ORDER
frontend:
  order-console: MOD-ORDER
```

映射只为实际存在的代码 feature 声明；无对应实现的业务 Module 不必创建空代码目录。模块与知识语义归属、技术模块例外的合理性由 Review 确认。

## 查询

```bash
backend/.venv/bin/python scripts/wiki/query.py list --module order --type feature --status active --json
backend/.venv/bin/python scripts/wiki/query.py get FEAT-ORDER-001 --json
backend/.venv/bin/python scripts/wiki/query.py search "订单取消" --json
backend/.venv/bin/python scripts/wiki/query.py references FEAT-ORDER-001 --json
backend/.venv/bin/python scripts/wiki/query.py backlinks RULE-ORDER-001 --json
backend/.venv/bin/python scripts/wiki/query.py backlinks 'FEAT-ORDER-001#AC-001' --json
backend/.venv/bin/python scripts/wiki/query.py impact RULE-ORDER-001 --json
backend/.venv/bin/python scripts/wiki/query.py next-id --type feature --module order --json
```

查询不修改知识文件，无持久化索引。--status active（默认）、draft、deprecated、all；历史 ID 分配建议读取当前 HEAD 可达 Git 历史及当前 Wiki，不读取 CI 比较基线。next-id 的全局 Rule/Flow 使用 --module global；Decision 无需 module。无相应知识时 get/references/backlinks/impact 返回非零；空项目 list 返回空数组。

references/backlinks 每条关系提供 source、target、kind、path、line；impact 提供 source 和 impacts，每个对象有 target、relation 与可追溯关系链（path）。候选关系来自显式知识链接、技术契约、代码 @logic、@chain/@flow、静态 Python/TS 导入、DAO 表声明与正式测试显式 @ac。知识级 backlinks 保留知识 ID 关系；完整 ID#AC 的 backlinks 精确返回声明该 AC 的测试文件及行号，不把普通字符串示例算作正式关联。索引导航关系只作为终点证据，不传播业务影响；模块索引必须在对应章节收录有效知识。候选路径包含每条边的 forward/reverse 方向，允许技术与业务关系混合追溯，但不将其视为实际影响证明。查询结果只是候选，不自动判断是否需要修改；Agent 继续核对隐式业务关系、动态调用、实际 SQL、权限、数据、配置与运行影响，并在 Spec 分类记录。

## 校验和基线

```bash
make wiki-check
make check
make verify
```

本地默认以 HEAD 比较当前文件；Hooks 对暂存快照执行，传入真实仓库路径、HEAD 与变更 Spec 列表。PR CI 使用目标分支基线，push CI 使用变更前 SHA；必须保留完整 Git 历史，浅克隆不能作为 ID 历史通过的证据。需要比较特定基线时显式指定 `WIKI_BASE=<commit>`。当前 Wiki 全量扫描，历史已完成且未修改的 Spec 不重新校验当前知识引用；修改旧 Spec 等同修改当前任务引用，应同步实际依据。历史 ID 检查依赖当前可达 Git 历史以及相应基线，不能判断同一 ID 在保留时是否被偷偷替换了业务含义；分支历史重写、跨仓库以及语义冲突由治理和 Review 补足。

命令输出规则 ID、文件和行号。确定性违规阻断，业务语义审查使用 wiki-review；不在 CI 调用 LLM。实际知识维护由 wiki-update 执行，禁止擅自修改已确认业务需求。

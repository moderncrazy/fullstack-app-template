# 业务测试用例生成与存档规范

## 归属与权威来源

[Requirements Wiki](../requirements/index.md) 的 active 知识定义业务预期。功能用例覆盖角色与数据权限、交互、规则、异常、边界、业务一致性和具有长期价值的缺陷回归。独立业务 API、并发、幂等、外部交互按明确需求设计。开发层单元、组件、集成及工程测试遵循[测试规范](testing.md)，各自引用 AC，不建立用例到代码的映射。纯样式、性能、工程设施及临时验证不归档。独立平台负责运行、环境、脚本和报告。

按 Wiki 相对路径把 docs/requirements 替换为 docs/testing，扩展名改为 .jsonl。每个有用例的 Feature 或 Flow 对应一个文件。

| 归属 | 路径 |
|---|---|
| 单功能及其规则、缺陷回归 | `modules/<module>/features/<feature>.jsonl` |
| 模块内流程 | `modules/<module>/flows/<flow>.jsonl` |
| 跨模块流程 | `flows/<flow>.jsonl` |

一例一处。Flow 验证协作、状态传递与跨功能结果。文件按需创建，无空文件、人工索引、版本目录或历史副本。UTF-8 每行一个完整 JSON 对象，无空行、注释、重复键或外层数组。按 ID 自然排序，保留未变行。示例仅存放在[模板目录](../templates/test-cases/usage.md)。

## 数据契约

字段与枚举以 [JSON Schema](../templates/test-cases/schema.json) 为准。省略无内容的可选字段，禁止额外字段。

| 字段 | 填写规则 |
|---|---|
| id | TC-模块编码-流水号。初始编码按 Wiki 模块转大写、下划线转连字符，跨模块用 GLOBAL。模块内所有文件共享从 001 起至少三位的递增号，允许间隔。先查 next-id，分支冲突只调整未交付的新编号。 |
| name | 标明页面或功能、条件、操作及可观察结果，脱离上下文也能理解。 |
| caseKind | happy 表示符合业务条件，含主动取消。negative 表示异常或不满足条件，预期系统正确处理。 |
| priority | 按影响和风险选择。P0 核心中断、重大资金或数据风险，P1 关键功能或规则，P2 常规功能或校验，P3 低风险辅助交互。 |
| categories | 至少一项。functional 基本功能、interaction 交互、validation 校验、boundary 边界、business_rule 规则、exception 异常处理、permission 权限、state_transition 状态、data_consistency 一致性、workflow 流程、concurrency 并发、idempotency 幂等、integration 外部交互。只标实际目标。 |
| features、flows | 至少一个 Feature。流程用例声明 Flow。必须包含文件对应知识，允许跨功能。 |
| acceptanceCriteria | 至少一条完整的知识 ID#AC-编号。所属知识同时写入 features 或 flows。只引用实际验证项，不保存文档路径或手工反向引用。 |
| preconditions | 按需逐条写角色、状态及必要数据，能独立准备，不依赖其他用例结果。 |
| variables | 用例内固定数据，英文小驼峰键，保留 JSON 标量类型。相同业务数据复用，不同含义独立命名。 |
| steps | 从 1 连续编号，含 order、action、execution、expected。每步一个原子动作和一个非空字符串预期。 |

测试输入统一变量化，在 preconditions、execution、expected 中用 `{{$.categoryName}}` 等引用。控件名及固定页面名直接写明。禁止真实凭据、生产隐私和可执行表达式。构造可复现的合成数据，预期值根据规则独立推导。

navigate 直接进入页面，click 点击，tap 移动端触控，input 输入单个控件，select 选择，submit 直接发起提交，view 查看，wait 等待可观察条件，upload 上传，download 下载，refresh 刷新，back 返回，api_call 单次请求，assert 独立检查。点击提交按钮只写 click。写明对象和必要数据，不写选择器、坐标或盲等时长。一步可有多个关联检查点，禁止复用模糊预期或重复断言。最终步骤应能判定场景目标，如取消后精确查询确认未保存。仅在具有验证入口时断言持久化或内部资源结果。

## 生成与维护

1. 需求确认后，按[需求规范](requirements.md)从模块和功能索引检索相关 Feature、AC、Flow、Rule、术语及正反向引用。查已有用例摘要再取全文。技术预期按需核对架构、OpenAPI、Schema、Redis、MQ。Spec 界定范围，代码及已有测试仅辅助分析。Wiki 与实现差异按需求设计并报告，业务缺失或冲突暂停相关场景并澄清，其他部分继续。不虚构控件、默认值或错误提示。
2. Spec 的 Impact Analysis 记录 MODIFY、VERIFY、UNAFFECTED、CLARIFY 及受影响对象。VERIFY 在这里复核设计一致性。Testing Decisions 管开发测试策略。提交 Wiki 和 Spec 基线后，完成适用设计及评审，再维护用例。未完成技术设计时可先生成明确的业务场景，开发前补齐并只读评审。
3. 逐项覆盖纳入范围的有效 Feature、Flow 和 AC，AC 关联覆盖率须为 100%。检查主路径、明确分支及异常、规则、关键边界、字段联动、权限隔离、合法及禁止状态转换、跨模块结果。并发、重复、第三方异常按需覆盖。按风险使用等价类、边界值、决策表、状态迁移、场景法、因果分析、错误推测、权限矩阵、一致性分析及正交或 Pairwise。不得用成对组合省略明确要求的组合。不设数量、比例、自动化或代码覆盖阈值。
4. 一例一个独立业务场景。按目标、初始状态、角色、输入等价类、操作路径及结果去重。不同结果、权限、关键边界分开，同场景的关联检查合并。已有完整覆盖则复用或补充引用，部分覆盖则补足，不引用其他用例步骤。Flow 可复用必要操作，避免重复整套单功能校验。
5. 功能、规则、权限、状态、交互、流程或 AC 变化须重新分析。技术契约按影响处理。缺陷先核对现有覆盖，重要缺口补例，预期错误按 Wiki 修正。纯重构、普通文案和工程变更默认无需新例。需求二次变化先同步 Wiki、Spec 和受影响设计，复核用例后继续开发。
6. CREATE 分配新号。UPDATE、MOVE 保留原号并同步路径。SPLIT 保留原场景编号，其余新分配。MERGE 只保留权威编号。DELETE 删除失效行，文件清空时移除文件。已分配 ID 不复用，不为测试通过弱化预期。Git 保存历史，不写状态、作者、日期及变更记录。
7. [检索](../../skills/test-case-search/SKILL.md) → [维护](../../skills/test-case-update/SKILL.md) → [只读评审](../../skills/test-case-review/SKILL.md)。复用已有用例也须复核。通过后在业务实现前独立提交适用 JSONL。Verification 记录增删改和复用范围、覆盖、静态检查、评审及遗留问题。无相关影响可省略。不得推断业务执行结果。

## 质量门禁

| 规则 | 检查 |
|---|---|
| CASE001–009 | 目录、逐行 JSON、必填、类型、额外字段、枚举、非空及去重 |
| CASE010–013 | ID 格式、全局唯一、历史复用及排序 |
| CASE014–020 | Feature、Flow、AC 格式与有效性、文件归属及 AC 所属知识 |
| CASE021–025 | 步骤非空、连续、动作、执行与预期 |
| CASE026–029 | 变量命名、引用语法、未定义及未使用 |
| CASE030–032 | 本次交付缺失 AC、Feature、Flow 覆盖 |

CASE013 和 CASE029 预警。结构错误阻断。暂存快照不查覆盖，Push 检查覆盖时仅预警。仅 Wiki 变化造成未改用例暂时失效时，暂存和 Push 预警。合入 dev、test、uat、main 的 PR/MR 在 Quality 阻断失效引用及本次交付覆盖缺口。实际触发事件遵循现有流水线。覆盖依据基线差异、变更 Spec 中的知识引用、增删改用例前后引用及 Wiki 反向依赖，排除导航索引。无关历史覆盖缺口通过专项治理。检查器不能证明业务充分性。

## 全量治理

正常任务按影响增量处理。按明确要求执行指定范围生成、全量初始化或全量审查。初始化按模块分批补齐，最后处理跨模块 Flow、全局去重和覆盖。中断后重新查询缺口继续。全量审查只读，独立报告范围、证据、影响与建议。问题级别 P0 为核心预期错误或严重冲突，P1 为关键缺口或不可执行，P2 为重复、粒度和数据问题，P3 为表达及维护问题。分级独立于用例优先级。整改经授权进入新任务。CI 不调用 LLM、不执行用例。

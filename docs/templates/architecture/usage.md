# 架构设计使用说明

依据 [架构设计规范](../../standards/architecture.md)，维护 [项目架构入口](../../design/architecture/architecture.md)。

## 设计与维护

1. 读取项目需求、当前架构、代码、配置及相关专项契约，识别架构影响。
2. 明确系统边界、业务能力、技术组成、应用职责、部署及资源需求；重大方案由负责人决定。
3. 在 Task Spec 记录影响、设计决策及验证；基线提交后维护正式架构，执行 Design Review，再实施受影响内容。
4. 交付前执行适用 Implementation Review，将实际证据写入 Verification。

## 文档组织

采用入口的标准章节。必须章节保留，按需章节仅在适用时建立；拆分文档放于架构目录并从入口引用。技术架构和拓扑使用 flowchart，实际业务能力用业务架构图表达，核心技术流程统一 sequenceDiagram。表头及无资源声明遵循架构规范。当前模板架构入口提供可运行项目的实际示例。

资源清单按实例及逻辑资源分别声明，规格和权限按环境表达；实际资源配置由运维负责。不要填写凭据、审批及动态状态。专项契约通过引用关联。

## 检查与评审

```sh
make architecture-check
```

结构检查不代替设计及实现评审。按任务影响调用 architecture-design、architecture-review；实际部署前核对资源交付与运行参数。

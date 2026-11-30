# 第二轮开发规范与静态门禁

## Problem Statement
确认函数、命名、类型、控制流、业务逻辑、抽象、异常及事务规范；禁止 Python Protocol 继承，并将确定性约束纳入 CI。

## Implementation Decisions
落实 Q9–Q16；同一规则只在权威规范定义。Python Protocol 禁止，包括 typing_extensions、导入别名和泛型基类；普通具名函数、组合及框架必要继承不受影响。
先落地不依赖应用的 Python AST 门禁与独立回归测试，GitLab CI 调用相同命令。其余需要应用、类型工具链或语义分析的门禁标明待实现。GitHub Actions 不在本轮擅自引入。

## Testing Decisions
检查器使用合成源码测试允许/禁止用法；特别覆盖 Protocol 导入及别名、泛型、普通类、既有表达式限制、裸 except、直接 eval/exec、业务多重继承。没有运行时代码变化。

## Out of Scope
迁移前后端应用、完整架构/契约/Wiki/类型门禁、GitHub Actions 和分支保护配置。

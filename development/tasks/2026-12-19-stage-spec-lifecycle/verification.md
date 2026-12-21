# 阶段任务验证

## 验证范围与版本
按同目录 [Spec](spec.md) 检查通用任务模板、DEV-05、专项协作和独立实施。基于 b9f8797 的文档与技能变更。

## 测试决策
复用现有文档、Wiki 和数据库基线检查。临时目录验证四个设计任务和两个实施任务，不向正式目录加入样例。

## 实际命令与结果
- scripts/checks/documents.py 与 make wiki-check 通过。模板复制生成的 12 份记录均通过格式检查，六份 Spec 可发现，缺失验证章节触发 DOC002。
- unittest discover -s tests/wiki 通过 32 项，test_database_task_changes.py 通过 3 项。
- make test-case-check 通过，模板业务用例为零。未据此推断业务覆盖。
- git diff --check 通过。

## 审查与 CI
核对专项写入权、设计与实施阶段交接和独立修复兼容性。提交钩子按仓库配置执行。远端 CI 以实际候选流水线为准。

## 未验证范围
未执行真实业务设计、数据库迁移或应用构建。格式检查不判断评审结论和业务内容的正确性。

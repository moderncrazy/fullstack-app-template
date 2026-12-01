# 事项 04：API 设计规范及契约检查 — Verification

## 实际命令与结果

- 实现验收基线：`836f7bfb646d485afc6d41a3686c9f921b294006`，PR [#8](https://github.com/moderncrazy/fullstack-app-template/pull/8)，目标 main 基线 `757f12e928e28cbbc9ef1f865412a1ed2f749f64`。
- GitHub Actions [46580258251](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46580258251)，job [142412719595](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46580258251/job/142412719595)，Verify scaffold / verify：success。已核对实际日志。
- `make init`、`npm --prefix frontend exec -- playwright install --with-deps chromium`、`make verify` 均成功。
- make verify 包含静态质量、API、Wiki、配置、数据库、生成物、类型与调用链检查、测试、构建及 Docker Compose E2E；日志确认镜像、数据库恢复、浏览器、前后端与 psycopg Trace、双日志及日志轮转验证成功。

| 测试组 | 通过 |
|---|---:|
| Wiki | 28/28 |
| 检查器及真实 Hooks | 49/49 |
| API 专项 | 40/40 |
| 后端 | 44/44 |
| 前端 | 37/37 |
| 浏览器 E2E | 2/2 |
| 合计 | 200/200 |

此前实施记录报告首批 TDD 因公共 Schema 尚未实现出现红灯，随后公共模型、前端及 OpenAPI 专项 21/21 通过；阶段性完整 CI 报告 156/156、194/194。上述阶段历史未在本次复核中逐一重新下载原始运行日志，不能代替独立的红灯运行证据。最终回归日志实际显示违规夹具及真实暂存提交被拒绝的断言通过。

## 规则覆盖复核

以下按规则编号核对现有测试与本次成功的 CI 日志；正例可由合法契约、实际健康接口及隔离业务夹具共同提供，不代表所有规则组合或所有动态输入均已穷尽。

| 规则 | 主要证据 |
|---|---|
| API001 | test_precise_differences；test_yaml_only_drift_rejects_commit；完整 YAML/runtime 比较 |
| API002 | test_valid_structure；test_yaml_duplicate_and_missing_reference |
| API003–API006 | test_path_method_operation_and_description_rules；test_explicit_route_metadata_and_owner；test_websocket_path_policy；test_path_item_references_cannot_hide_bad_operation |
| API007–API008 | test_business_request_model_inheritance；test_business_scalar_request_cannot_bypass_model；test_json_fields_must_be_typed_and_described；test_nested_request_object_must_have_explicit_fields；test_strict_body_and_query |
| API009 | test_json_response_cannot_opt_out_of_explicit_model；test_api_explicit_response_model_required_even_when_inferred_schema_matches，真实暂存快照反例 |
| API010–API011 | test_valid_envelope_and_schema；test_response_invalid_and_status；test_error_detail_requires_type_and_fields；test_no_success_response_rejected |
| API012–API013 | test_registry_and_declared_errors；test_removed_code_cannot_be_reused；test_retained_code_and_type_are_stable；test_business_error_cannot_define_ad_hoc_identity |
| API014–API015 | test_bad_query_sort_and_pagination；test_paginated_request_requires_matching_response；test_real_paginated_contract_uses_public_generic_models |
| API016 | test_invalid_id_and_enum；test_exact_serialization；test_wire_dates_uuid_enum_and_internal_response_id；test_explicit_bigint_id_is_not_an_ordinary_count；实际 bigint 响应 |
| API017 | test_security_declared_scheme；合法契约检查 |
| API018 | test_multipart_requires_file_and_json_success；test_download_and_general_stream_are_distinct；test_file_and_sse_require_matching_headers；test_upload_download_accepted_and_event_stream |
| API019 | generated.sh 实际比较 YAML 生成类型；test_generation_uses_only_the_authority_yaml；test_generation_rejects_duplicate_error_identity；test_operation_specific_error_constants_come_from_contract；前端编译类型断言及完整类型门禁 |
| API020 | 前端 typed HTTP client 正反例及技术 BFF 例外；test_api_frontend_bypass_blocks_staged_commit |
| API021 | test_compatibility_removal_and_required_addition；test_compatibility_optional_addition_is_not_breaking；test_nullable_reference_compatibility_is_not_hidden；实际非阻断预警 |

实际 HTTP 夹具验证 JSON/query、422、multipart、下载、202、SSE 以及运行时 schema 漂移、未声明状态及错误身份。前端验证响应封装、HTTP 错误、网关非 JSON、取消、流式媒体及 multipart；后端文档开关与配置验证随完整测试通过。测试用业务路径仅在隔离夹具中存在，正式契约仅保留实际技术接口。

## 告警与实施偏差

API021 三条实际非阻断预警：GET /health HTTP 500、GET /ready HTTP 500、GET /ready HTTP 503 的声明错误码发生变化。对应已确认公共错误定义迁移，不自动升级 API 版本，不将其作为阻断。另有 SIZE 复杂度/行数/嵌套及依赖弃用提示，均未触发阻断阈值；本次不扩大整改范围。

Spec 中 api-generate 仅生成 generated.ts 的描述与实际实现有细化差异：同时从同一权威 OpenAPI 生成 errors.generated.ts，避免前端手写独立错误身份；并未引入第二份权威契约。此处如实记录，不反向覆盖已提交的 Spec 基线。

## 未验证范围

- 本次核对最终运行日志及规则测试，未逐一重新核验所有阶段的原始 TDD 红灯日志；不宣称每组红灯均已独立复核。
- 静态规则及隔离测试不是任意动态业务、所有权限语义、全部兼容性变更或全部 API 输入组合的证明；真实业务接口测试覆盖门禁留事项06。
- 不实施统一幂等、强制版本升级、认证/权限体系、文件管理、任务状态机、真实 WS 业务管理器等已排除内容；WS 路径规则通过静态夹具验证，不宣称实际业务 WebSocket 服务验收。
- 未验证真实 GitLab Runner、生产部署及所有 Harness 实际运行。
- 本文件独立提交后的最终 PR CI、合并及 main CI 待核对；事项04尚未关闭，TECH-AC-013 尚未完成。

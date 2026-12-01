from dataclasses import dataclass


@dataclass(frozen=True)
class ErrorDefinition:
    code: int
    type: str
    http_status: int
    message: str


VALIDATION_ERROR = ErrorDefinition(100001, "VALIDATION_ERROR", 422, "请求参数校验失败")
BAD_REQUEST = ErrorDefinition(100002, "BAD_REQUEST", 400, "请求无效")
UNAUTHORIZED = ErrorDefinition(100003, "UNAUTHORIZED", 401, "未认证")
FORBIDDEN = ErrorDefinition(100004, "FORBIDDEN", 403, "无操作权限")
NOT_FOUND = ErrorDefinition(100005, "NOT_FOUND", 404, "资源不存在")
METHOD_NOT_ALLOWED = ErrorDefinition(100006, "METHOD_NOT_ALLOWED", 405, "请求方法不受支持")
CONFLICT = ErrorDefinition(100007, "CONFLICT", 409, "请求冲突")
RATE_LIMITED = ErrorDefinition(100008, "RATE_LIMITED", 429, "请求频率超限")
INTERNAL_ERROR = ErrorDefinition(100009, "INTERNAL_ERROR", 500, "服务内部错误")
SERVICE_UNAVAILABLE = ErrorDefinition(100010, "SERVICE_UNAVAILABLE", 503, "服务暂不可用")
UPSTREAM_ERROR = ErrorDefinition(100011, "UPSTREAM_ERROR", 502, "上游服务异常")
UPSTREAM_TIMEOUT = ErrorDefinition(100012, "UPSTREAM_TIMEOUT", 504, "上游服务超时")
PAYLOAD_TOO_LARGE = ErrorDefinition(100013, "PAYLOAD_TOO_LARGE", 413, "请求内容过大")
UNSUPPORTED_MEDIA_TYPE = ErrorDefinition(100014, "UNSUPPORTED_MEDIA_TYPE", 415, "不支持的媒体类型")

PUBLIC_ERRORS = (
    VALIDATION_ERROR, BAD_REQUEST, UNAUTHORIZED, FORBIDDEN, NOT_FOUND, METHOD_NOT_ALLOWED,
    CONFLICT, RATE_LIMITED, INTERNAL_ERROR, SERVICE_UNAVAILABLE, UPSTREAM_ERROR,
    UPSTREAM_TIMEOUT, PAYLOAD_TOO_LARGE, UNSUPPORTED_MEDIA_TYPE,
)
ERRORS_BY_STATUS = {definition.http_status: definition for definition in PUBLIC_ERRORS}

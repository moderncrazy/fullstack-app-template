CREATE TABLE service_metadata (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE service_metadata IS '脚手架技术元数据表，用于演示 DDL 和 DAO 对应关系';
COMMENT ON COLUMN service_metadata.id IS '数据库生成的内部标识';
COMMENT ON COLUMN service_metadata.created_at IS '记录创建时间（带时区）';

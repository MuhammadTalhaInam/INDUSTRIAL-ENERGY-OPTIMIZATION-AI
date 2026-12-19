BEGIN;

CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL, 
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

-- Running upgrade  -> a7ac54a6d764

CREATE TABLE events (
    event_id VARCHAR(36) NOT NULL, 
    fingerprint VARCHAR(128) NOT NULL, 
    status VARCHAR(30) DEFAULT 'NEW' NOT NULL, 
    severity VARCHAR(30), 
    source_mode VARCHAR(80), 
    is_live BOOLEAN DEFAULT 'false' NOT NULL, 
    is_simulated BOOLEAN DEFAULT 'true' NOT NULL, 
    event_data JSONB NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    PRIMARY KEY (event_id), 
    CONSTRAINT ck_events_valid_status CHECK (status IN ('NEW', 'ACKNOWLEDGED', 'RESOLVED')), 
    UNIQUE (fingerprint)
);

CREATE INDEX ix_events_source_mode ON events (source_mode);

CREATE INDEX ix_events_status_created ON events (status, created_at);

CREATE TABLE roles (
    role_id VARCHAR(36) NOT NULL, 
    role_name VARCHAR(40) NOT NULL, 
    description TEXT, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    PRIMARY KEY (role_id), 
    UNIQUE (role_name)
);

CREATE TABLE schema_migrations (
    revision VARCHAR(100) NOT NULL, 
    applied_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    description TEXT, 
    PRIMARY KEY (revision)
);

CREATE TABLE users (
    user_id VARCHAR(36) NOT NULL, 
    issuer VARCHAR(500) NOT NULL, 
    subject VARCHAR(500) NOT NULL, 
    email VARCHAR(320), 
    display_name VARCHAR(200), 
    is_active BOOLEAN DEFAULT 'true' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    PRIMARY KEY (user_id), 
    CONSTRAINT uq_users_issuer_subject UNIQUE (issuer, subject)
);

CREATE INDEX ix_users_email ON users (email);

CREATE TABLE event_history (
    history_id VARCHAR(36) NOT NULL, 
    event_id VARCHAR(36) NOT NULL, 
    action VARCHAR(40) NOT NULL, 
    actor_user_id VARCHAR(36), 
    actor_label VARCHAR(200), 
    note TEXT, 
    occurred_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    history_data JSONB NOT NULL, 
    PRIMARY KEY (history_id), 
    FOREIGN KEY(actor_user_id) REFERENCES users (user_id) ON DELETE SET NULL, 
    FOREIGN KEY(event_id) REFERENCES events (event_id) ON DELETE CASCADE
);

CREATE INDEX ix_event_history_event_time ON event_history (event_id, occurred_at);

CREATE TABLE system_audit_log (
    audit_id VARCHAR(36) NOT NULL, 
    actor_user_id VARCHAR(36), 
    actor_label VARCHAR(200), 
    action VARCHAR(100) NOT NULL, 
    resource_type VARCHAR(100), 
    resource_id VARCHAR(200), 
    details JSONB NOT NULL, 
    occurred_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    PRIMARY KEY (audit_id), 
    FOREIGN KEY(actor_user_id) REFERENCES users (user_id) ON DELETE SET NULL
);

CREATE INDEX ix_audit_actor_time ON system_audit_log (actor_user_id, occurred_at);

CREATE INDEX ix_audit_resource ON system_audit_log (resource_type, resource_id);

CREATE TABLE user_roles (
    user_id VARCHAR(36) NOT NULL, 
    role_id VARCHAR(36) NOT NULL, 
    assigned_by_user_id VARCHAR(36), 
    assigned_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    PRIMARY KEY (user_id, role_id), 
    FOREIGN KEY(assigned_by_user_id) REFERENCES users (user_id) ON DELETE SET NULL, 
    FOREIGN KEY(role_id) REFERENCES roles (role_id) ON DELETE RESTRICT, 
    FOREIGN KEY(user_id) REFERENCES users (user_id) ON DELETE CASCADE
);

INSERT INTO alembic_version (version_num) VALUES ('a7ac54a6d764') RETURNING alembic_version.version_num;

COMMIT;


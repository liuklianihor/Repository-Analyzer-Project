CREATE TABLE users (
    id            SERIAL PRIMARY KEY,
    email         VARCHAR(255) NOT NULL UNIQUE,
    name          VARCHAR(100) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role          VARCHAR(20)  NOT NULL DEFAULT 'MEMBER'
                  CHECK (role IN ('ADMIN', 'MANAGER', 'MEMBER')),
    is_active     BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at    TIMESTAMP    NOT NULL DEFAULT NOW()
);

CREATE TABLE access_tokens (
    id              SERIAL PRIMARY KEY,
    user_id         INT          NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_type      VARCHAR(10)  NOT NULL CHECK (token_type IN ('OAUTH', 'PAT')),
    encrypted_value TEXT         NOT NULL,
    scope           VARCHAR(100) NOT NULL,
    created_at      TIMESTAMP    NOT NULL DEFAULT NOW(),
    revoked_at      TIMESTAMP
);

CREATE TABLE repositories (
    id             SERIAL PRIMARY KEY,
    owner          VARCHAR(100) NOT NULL,
    name           VARCHAR(100) NOT NULL,
    is_private     BOOLEAN      NOT NULL DEFAULT FALSE,
    default_branch VARCHAR(100) NOT NULL DEFAULT 'main',
    last_synced_at TIMESTAMP,
    UNIQUE (owner, name)
);

CREATE TABLE user_repositories (
    user_id       INT NOT NULL REFERENCES users(id)         ON DELETE CASCADE,
    repository_id INT NOT NULL REFERENCES repositories(id)  ON DELETE CASCADE,
    token_id      INT REFERENCES access_tokens(id)          ON DELETE SET NULL,
    added_at      TIMESTAMP NOT NULL DEFAULT NOW(),
    PRIMARY KEY (user_id, repository_id)
);

CREATE TABLE contributors (
    id           SERIAL PRIMARY KEY,
    github_login VARCHAR(100) NOT NULL UNIQUE,
    display_name VARCHAR(100)
);

CREATE TABLE branches (
    id            SERIAL PRIMARY KEY,
    repository_id INT          NOT NULL REFERENCES repositories(id) ON DELETE CASCADE,
    name          VARCHAR(255) NOT NULL,
    UNIQUE (repository_id, name)
);

CREATE TABLE commits (
    id             SERIAL PRIMARY KEY,
    repository_id  INT       NOT NULL REFERENCES repositories(id) ON DELETE CASCADE,
    contributor_id INT       NOT NULL REFERENCES contributors(id),
    sha            CHAR(40)  NOT NULL,
    message        TEXT      NOT NULL,
    authored_at    TIMESTAMP NOT NULL,
    additions      INT       NOT NULL DEFAULT 0 CHECK (additions >= 0),
    deletions      INT       NOT NULL DEFAULT 0 CHECK (deletions >= 0),
    UNIQUE (repository_id, sha)
);
CREATE INDEX idx_commits_repo_date   ON commits (repository_id, authored_at);
CREATE INDEX idx_commits_contributor ON commits (contributor_id);

CREATE TABLE commit_branches (
    commit_id INT NOT NULL REFERENCES commits(id)  ON DELETE CASCADE,
    branch_id INT NOT NULL REFERENCES branches(id) ON DELETE CASCADE,
    PRIMARY KEY (commit_id, branch_id)
);

CREATE TABLE pull_requests (
    id             SERIAL PRIMARY KEY,
    repository_id  INT          NOT NULL REFERENCES repositories(id) ON DELETE CASCADE,
    author_id      INT          NOT NULL REFERENCES contributors(id),
    base_branch_id INT          REFERENCES branches(id) ON DELETE SET NULL,
    number         INT          NOT NULL,
    title          VARCHAR(255) NOT NULL,
    state          VARCHAR(10)  NOT NULL CHECK (state IN ('OPEN', 'CLOSED', 'MERGED')),
    created_at     TIMESTAMP    NOT NULL,
    merged_at      TIMESTAMP,
    closed_at      TIMESTAMP,
    UNIQUE (repository_id, number),
    CHECK (merged_at IS NULL OR merged_at >= created_at)
);
CREATE INDEX idx_pr_repo_created ON pull_requests (repository_id, created_at);

CREATE TABLE sync_jobs (
    id                  SERIAL PRIMARY KEY,
    repository_id       INT         NOT NULL REFERENCES repositories(id) ON DELETE CASCADE,
    status              VARCHAR(20) NOT NULL
                        CHECK (status IN ('RUNNING', 'WAITING_RATE_LIMIT', 'DONE', 'FAILED')),
    items_loaded        INT         NOT NULL DEFAULT 0,
    started_at          TIMESTAMP   NOT NULL DEFAULT NOW(),
    finished_at         TIMESTAMP,
    rate_limit_reset_at TIMESTAMP,
    error_message       TEXT
);

CREATE TABLE analysis_sessions (
    id             SERIAL PRIMARY KEY,
    user_id        INT  NOT NULL REFERENCES users(id)        ON DELETE CASCADE,
    repository_id  INT  NOT NULL REFERENCES repositories(id) ON DELETE CASCADE,
    branch_id      INT  REFERENCES branches(id)     ON DELETE SET NULL,
    contributor_id INT  REFERENCES contributors(id) ON DELETE SET NULL,
    period_from    DATE NOT NULL,
    period_to      DATE NOT NULL,
    created_at     TIMESTAMP NOT NULL DEFAULT NOW(),
    CHECK (period_from <= period_to)
);

CREATE TABLE reports (
    id         SERIAL PRIMARY KEY,
    session_id INT        NOT NULL REFERENCES analysis_sessions(id) ON DELETE CASCADE,
    format     VARCHAR(3) NOT NULL CHECK (format IN ('PDF', 'CSV')),
    created_at TIMESTAMP  NOT NULL DEFAULT NOW()
);

CREATE TABLE integration_settings (
    id                      SMALLINT PRIMARY KEY CHECK (id = 1),
    client_id               VARCHAR(100) NOT NULL,
    encrypted_client_secret TEXT         NOT NULL,
    updated_by              INT REFERENCES users(id) ON DELETE SET NULL,
    updated_at              TIMESTAMP    NOT NULL DEFAULT NOW()
);

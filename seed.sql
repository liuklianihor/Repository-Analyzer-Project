BEGIN;

INSERT INTO users (id, email, name, password_hash, role, is_active)
VALUES
(1, 'admin@example.com',   'Admin User',   'TEST_HASH_ADMIN',   'ADMIN',   TRUE),
(2, 'manager@example.com', 'Manager User', 'TEST_HASH_MANAGER', 'MANAGER', TRUE),
(3, 'member@example.com',  'Member User',  'TEST_HASH_MEMBER',  'MEMBER',  TRUE);

INSERT INTO access_tokens
(id, user_id, token_type, encrypted_value, scope, revoked_at)
VALUES
(1, 1, 'OAUTH', 'TEST_ENCRYPTED_OAUTH_TOKEN_1', 'repo,user', NULL),
(2, 2, 'PAT',   'TEST_ENCRYPTED_PAT_TOKEN_2',   'repo',      NULL),
(3, 3, 'PAT',   'TEST_ENCRYPTED_PAT_TOKEN_3',   'repo',      '2026-03-01 10:00:00');

INSERT INTO repositories
(id, owner, name, is_private, default_branch, last_synced_at)
VALUES
(1, 'octo-org', 'api-service', TRUE,  'main',   '2026-04-10 12:00:00'),
(2, 'octo-org', 'web-client',  FALSE, 'master', '2026-04-11 15:30:00');

INSERT INTO user_repositories
(user_id, repository_id, token_id)
VALUES
(1, 1, 1),
(1, 2, 1),
(2, 1, 2),
(3, 2, 3);

INSERT INTO contributors (id, github_login, display_name)
VALUES
(1, 'octocat',  'The Octocat'),
(2, 'hubot',    'Hubot'),
(3, 'monalisa', 'Mona Lisa');

INSERT INTO branches (id, repository_id, name)
VALUES
(1, 1, 'main'),
(2, 1, 'develop'),
(3, 2, 'master'),
(4, 2, 'feature/ui');

INSERT INTO commits
(id, repository_id, contributor_id, sha, message,
 authored_at, additions, deletions)
VALUES
(
    1, 1, 1,
    'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
    'Initial commit',
    '2026-01-10 10:00:00',
    120, 10
),
(
    2, 1, 2,
    'bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb',
    'Add authentication module',
    '2026-02-15 14:30:00',
    250, 45
),
(
    3, 2, 3,
    'cccccccccccccccccccccccccccccccccccccccc',
    'Create initial frontend',
    '2026-03-05 09:15:00',
    500, 20
),
(
    4, 2, 1,
    'dddddddddddddddddddddddddddddddddddddddd',
    'Update UI components',
    '2026-03-20 16:45:00',
    90, 30
);

INSERT INTO commit_branches (commit_id, branch_id)
VALUES
(1, 1),
(2, 2),
(3, 3),
(4, 4);

INSERT INTO pull_requests
(id, repository_id, author_id, base_branch_id,
 number, title, state, created_at, merged_at, closed_at)
VALUES
(
    1, 1, 1, 1,
    101, 'Add authentication',
    'MERGED',
    '2026-01-10 10:00:00',
    '2026-01-12 12:00:00',
    NULL
),
(
    2, 1, 2, 1,
    102, 'Improve API performance',
    'OPEN',
    '2026-02-20 11:00:00',
    NULL,
    NULL
),
(
    3, 2, 3, 3,
    7, 'Initial UI implementation',
    'CLOSED',
    '2026-03-10 09:00:00',
    NULL,
    '2026-03-15 18:00:00'
);

INSERT INTO sync_jobs
(id, repository_id, status, items_loaded,
 started_at, finished_at, rate_limit_reset_at, error_message)
VALUES
(
    1, 1, 'DONE', 150,
    '2026-04-10 10:00:00',
    '2026-04-10 10:05:00',
    NULL,
    NULL
),
(
    2, 2, 'WAITING_RATE_LIMIT', 50,
    '2026-04-11 10:00:00',
    NULL,
    '2026-12-01 10:00:00',
    NULL
),
(
    3, 1, 'FAILED', 20,
    '2026-04-12 10:00:00',
    '2026-04-12 10:02:00',
    NULL,
    'GitHub API connection error'
);

INSERT INTO analysis_sessions
(id, user_id, repository_id, branch_id, contributor_id,
 period_from, period_to)
VALUES
(
    1, 1, 1, 1, 1,
    '2026-01-01', '2026-04-01'
),
(
    2, 2, 1, NULL, 2,
    '2026-02-01', '2026-03-31'
),
(
    3, 3, 2, 3, NULL,
    '2026-03-01', '2026-04-30'
);

INSERT INTO reports (id, session_id, format)
VALUES
(1, 1, 'PDF'),
(2, 1, 'CSV'),
(3, 2, 'PDF'),
(4, 3, 'CSV');

INSERT INTO integration_settings
(id, client_id, encrypted_client_secret, updated_by)
VALUES
(1, 'TEST_GITHUB_CLIENT_ID',
    'TEST_ENCRYPTED_CLIENT_SECRET',
    1);

SELECT setval(pg_get_serial_sequence('users', 'id'),
              (SELECT MAX(id) FROM users), TRUE);

SELECT setval(pg_get_serial_sequence('access_tokens', 'id'),
              (SELECT MAX(id) FROM access_tokens), TRUE);

SELECT setval(pg_get_serial_sequence('repositories', 'id'),
              (SELECT MAX(id) FROM repositories), TRUE);

SELECT setval(pg_get_serial_sequence('contributors', 'id'),
              (SELECT MAX(id) FROM contributors), TRUE);

SELECT setval(pg_get_serial_sequence('branches', 'id'),
              (SELECT MAX(id) FROM branches), TRUE);

SELECT setval(pg_get_serial_sequence('commits', 'id'),
              (SELECT MAX(id) FROM commits), TRUE);

SELECT setval(pg_get_serial_sequence('pull_requests', 'id'),
              (SELECT MAX(id) FROM pull_requests), TRUE);

SELECT setval(pg_get_serial_sequence('sync_jobs', 'id'),
              (SELECT MAX(id) FROM sync_jobs), TRUE);

SELECT setval(pg_get_serial_sequence('analysis_sessions', 'id'),
              (SELECT MAX(id) FROM analysis_sessions), TRUE);

SELECT setval(pg_get_serial_sequence('reports', 'id'),
              (SELECT MAX(id) FROM reports), TRUE);

COMMIT;

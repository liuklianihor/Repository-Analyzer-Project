SELECT 'users' AS table_name, COUNT(*) AS records FROM users
UNION ALL
SELECT 'access_tokens', COUNT(*) FROM access_tokens
UNION ALL
SELECT 'repositories', COUNT(*) FROM repositories
UNION ALL
SELECT 'user_repositories', COUNT(*) FROM user_repositories
UNION ALL
SELECT 'contributors', COUNT(*) FROM contributors
UNION ALL
SELECT 'branches', COUNT(*) FROM branches
UNION ALL
SELECT 'commits', COUNT(*) FROM commits
UNION ALL
SELECT 'commit_branches', COUNT(*) FROM commit_branches
UNION ALL
SELECT 'pull_requests', COUNT(*) FROM pull_requests
UNION ALL
SELECT 'sync_jobs', COUNT(*) FROM sync_jobs
UNION ALL
SELECT 'analysis_sessions', COUNT(*) FROM analysis_sessions
UNION ALL
SELECT 'reports', COUNT(*) FROM reports
UNION ALL
SELECT 'integration_settings', COUNT(*) FROM integration_settings;

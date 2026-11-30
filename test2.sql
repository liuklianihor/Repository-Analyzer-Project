DO $test$

DECLARE
    r RECORD;
    v_state TEXT;
    v_message TEXT;

BEGIN

    FOR r IN

        SELECT *
        FROM (VALUES

            -- USERS: порушення CHECK для role
            (
                'users - CHECK role',
                $sql$
                INSERT INTO users
                (email, name, password_hash, role)
                VALUES
                ('bad-role@example.test',
                 'Test', 'HASH', 'SUPERUSER')
                $sql$
            ),

            -- ACCESS_TOKENS: недопустимий token_type
            (
                'access_tokens - CHECK token_type',
                $sql$
                INSERT INTO access_tokens
                (user_id, token_type, encrypted_value, scope)
                VALUES
                (1, 'JWT', 'TEST_TOKEN', 'repo')
                $sql$
            ),

            -- REPOSITORIES: порушення UNIQUE
            (
                'repositories - UNIQUE',
                $sql$
                INSERT INTO repositories
                (owner, name)
                VALUES
                ('octo-org', 'api-service')
                $sql$
            ),

            -- USER_REPOSITORIES: неіснуючий користувач
            (
                'user_repositories - FOREIGN KEY',
                $sql$
                INSERT INTO user_repositories
                (user_id, repository_id)
                VALUES
                (9999, 1)
                $sql$
            ),

            -- CONTRIBUTORS: дублювання github_login
            (
                'contributors - UNIQUE',
                $sql$
                INSERT INTO contributors
                (github_login, display_name)
                VALUES
                ('octocat', 'Duplicate User')
                $sql$
            ),

            -- BRANCHES: дублювання назви гілки в репозиторії
            (
                'branches - UNIQUE',
                $sql$
                INSERT INTO branches
                (repository_id, name)
                VALUES
                (1, 'main')
                $sql$
            ),

            -- COMMITS: additions не може бути від'ємним
            (
                'commits - CHECK additions',
                $sql$
                INSERT INTO commits
                (repository_id, contributor_id, sha, message,
                 authored_at, additions, deletions)
                VALUES
                (1, 1,
                 'ffffffffffffffffffffffffffffffffffffffff',
                 'Invalid commit',
                 '2026-04-01 10:00:00', -10, 0)
                $sql$
            ),

            -- COMMIT_BRANCHES: неіснуючий commit
            (
                'commit_branches - FOREIGN KEY',
                $sql$
                INSERT INTO commit_branches
                (commit_id, branch_id)
                VALUES
                (9999, 1)
                $sql$
            ),

            -- PULL_REQUESTS: недопустимий стан
            (
                'pull_requests - CHECK state',
                $sql$
                INSERT INTO pull_requests
                (repository_id, author_id, base_branch_id,
                 number, title, state, created_at)
                VALUES
                (1, 1, 1, 999,
                 'Invalid PR', 'PENDING', '2026-04-01')
                $sql$
            ),

            -- SYNC_JOBS: недопустимий статус
            (
                'sync_jobs - CHECK status',
                $sql$
                INSERT INTO sync_jobs
                (repository_id, status)
                VALUES
                (1, 'PAUSED')
                $sql$
            ),

            -- ANALYSIS_SESSIONS: неправильний період
            (
                'analysis_sessions - CHECK period',
                $sql$
                INSERT INTO analysis_sessions
                (user_id, repository_id, period_from, period_to)
                VALUES
                (1, 1, '2026-05-01', '2026-04-01')
                $sql$
            ),

            -- REPORTS: недопустимий формат
            (
                'reports - CHECK format',
                $sql$
                INSERT INTO reports
                (session_id, format)
                VALUES
                (1, 'DOC')
                $sql$
            ),

            -- INTEGRATION_SETTINGS: id може бути лише 1
            (
                'integration_settings - CHECK id',
                $sql$
                INSERT INTO integration_settings
                (id, client_id, encrypted_client_secret)
                VALUES
                (2, 'TEST_ID', 'TEST_SECRET')
                $sql$
            )

        ) AS tests(table_name, sql_text)

    LOOP

        BEGIN

            EXECUTE r.sql_text;

            RAISE EXCEPTION USING
                ERRCODE = 'P0001',
                MESSAGE = '__TEST_ACCEPTED__';

        EXCEPTION WHEN OTHERS THEN

            GET STACKED DIAGNOSTICS
                v_state = RETURNED_SQLSTATE,
                v_message = MESSAGE_TEXT;

            IF v_message = '__TEST_ACCEPTED__' THEN

                RAISE WARNING
                    '[FAIL] %: обмеження не спрацювало!',
                    r.table_name;

            ELSE

                RAISE NOTICE
                    '[PASS] %: некоректний запис відхилено. SQLSTATE: %, %',
                    r.table_name,
                    v_state,
                    v_message;

            END IF;

        END;

    END LOOP;

END;

$test$;

DO $test$

DECLARE
    r RECORD;
    v_state TEXT;
    v_message TEXT;

BEGIN

    FOR r IN

        SELECT *
        FROM (VALUES

            -- 1. USERS: текст замість SERIAL / INTEGER
            (
                'users',
                $sql$
                INSERT INTO users
                (id, email, name, password_hash, role, is_active)
                VALUES
                ('not-an-integer', 'bad1@example.test',
                 'Test', 'HASH', 'MEMBER', TRUE)
                $sql$
            ),

            -- 2. ACCESS_TOKENS: текст замість INT
            (
                'access_tokens',
                $sql$
                INSERT INTO access_tokens
                (user_id, token_type, encrypted_value, scope)
                VALUES
                ('not-an-integer', 'OAUTH', 'TEST_TOKEN', 'repo')
                $sql$
            ),

            -- 3. REPOSITORIES: неправильний BOOLEAN
            (
                'repositories',
                $sql$
                INSERT INTO repositories
                (owner, name, is_private)
                VALUES
                ('test-org', 'test-repo', 'not-a-boolean')
                $sql$
            ),

            -- 4. USER_REPOSITORIES: текст замість INT
            (
                'user_repositories',
                $sql$
                INSERT INTO user_repositories
                (user_id, repository_id, token_id)
                VALUES
                ('not-an-integer', 1, 1)
                $sql$
            ),

            -- 5. CONTRIBUTORS: неправильний ID
            (
                'contributors',
                $sql$
                INSERT INTO contributors
                (id, github_login, display_name)
                VALUES
                ('not-an-integer', 'test-login', 'Test User')
                $sql$
            ),

            -- 6. BRANCHES: текст замість INT
            (
                'branches',
                $sql$
                INSERT INTO branches
                (repository_id, name)
                VALUES
                ('not-an-integer', 'test-branch')
                $sql$
            ),

            -- 7. COMMITS: текст замість INT
            (
                'commits',
                $sql$
                INSERT INTO commits
                (repository_id, contributor_id, sha, message,
                 authored_at, additions, deletions)
                VALUES
                (1, 1,
                 'eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee',
                 'Test commit', '2026-04-01 10:00:00',
                 'many', 0)
                $sql$
            ),

            -- 8. COMMIT_BRANCHES: текст замість INT
            (
                'commit_branches',
                $sql$
                INSERT INTO commit_branches
                (commit_id, branch_id)
                VALUES
                ('not-an-integer', 1)
                $sql$
            ),

            -- 9. PULL_REQUESTS: текст замість INT
            (
                'pull_requests',
                $sql$
                INSERT INTO pull_requests
                (repository_id, author_id, base_branch_id,
                 number, title, state, created_at)
                VALUES
                (1, 1, 1, 'not-an-integer',
                 'Test PR', 'OPEN', '2026-04-01')
                $sql$
            ),

            -- 10. SYNC_JOBS: текст замість INT
            (
                'sync_jobs',
                $sql$
                INSERT INTO sync_jobs
                (repository_id, status, items_loaded)
                VALUES
                (1, 'RUNNING', 'many')
                $sql$
            ),

            -- 11. ANALYSIS_SESSIONS: неправильна DATE
            (
                'analysis_sessions',
                $sql$
                INSERT INTO analysis_sessions
                (user_id, repository_id, period_from, period_to)
                VALUES
                (1, 1, 'not-a-date', '2026-04-30')
                $sql$
            ),

            -- 12. REPORTS: текст замість INT
            (
                'reports',
                $sql$
                INSERT INTO reports
                (session_id, format)
                VALUES
                ('not-an-integer', 'PDF')
                $sql$
            ),

            -- 13. INTEGRATION_SETTINGS: неправильний SMALLINT
            (
                'integration_settings',
                $sql$
                INSERT INTO integration_settings
                (id, client_id, encrypted_client_secret)
                VALUES
                ('not-a-smallint', 'TEST_ID', 'TEST_SECRET')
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
                    '[FAIL] Таблиця %: неправильний тип даних був прийнятий!',
                    r.table_name;

            ELSE

                RAISE NOTICE
                    '[PASS] Таблиця %: помилку успішно виявлено. SQLSTATE: %, Повідомлення: %',
                    r.table_name,
                    v_state,
                    v_message;

            END IF;

        END;

    END LOOP;

END;

$test$;

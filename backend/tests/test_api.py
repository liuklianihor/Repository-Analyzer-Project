from tests.conftest import FakeGateway, register_and_login


def connect(client, headers, url="https://github.com/acme/demo", token=None):
    r = client.post("/repositories", json={"url": url, "token": token}, headers=headers)
    return r


def test_auth_flow_and_roles(client):
    assert client.get("/auth/me").status_code == 401
    admin = register_and_login(client, "admin@example.com")
    member = register_and_login(client, "m@example.com")
    assert client.get("/auth/me", headers=admin).json()["role"] == "ADMIN"
    assert client.get("/auth/me", headers=member).json()["role"] == "MEMBER"
    assert client.post("/auth/register", json={"email": "m@example.com", "name": "x", "password": "password123"}).status_code == 409
    assert client.post("/auth/login", json={"email": "m@example.com", "password": "wrongpass1"}).status_code == 401
    assert client.get("/users", headers=member).status_code == 403
    assert len(client.get("/users", headers=admin).json()) == 2


def test_connect_sync_and_stats(client, admin):
    r = connect(client, admin)
    assert r.status_code == 202, r.text
    repo_id = r.json()["repository"]["id"]

    status = client.get(f"/repositories/{repo_id}/sync-status", headers=admin).json()
    assert status["job"]["status"] == "DONE" and status["job"]["items_loaded"] == 6  # 4 коміти + 2 PR
    assert status["last_synced_at"] is not None

    s = client.get(f"/repositories/{repo_id}/stats/summary", headers=admin).json()
    assert s["totals"]["commits"] == 4 and s["totals"]["contributors"] == 2
    assert s["totals"]["additions"] == 100 * 2 + 50 * 2 and s["totals"]["deletions"] == 20 * 2 + 5 * 2
    # коміт bob є в обох гілках, але статистика запитувалась для нього лише раз
    assert FakeGateway.stats_calls == 4

    c = client.get(f"/repositories/{repo_id}/stats/contributors", headers=admin).json()
    assert c[0]["contributor"] == "alice" and c[0]["share"] == 75.0

    a = client.get(f"/repositories/{repo_id}/stats/activity?group_by=day", headers=admin).json()
    assert sum(p["commits"] for p in a) == 4
    assert client.get(f"/repositories/{repo_id}/stats/activity?group_by=year", headers=admin).status_code == 422

    h = client.get(f"/repositories/{repo_id}/stats/heatmap", headers=admin).json()
    assert len(h["matrix"]) == 7 and len(h["matrix"][0]) == 24 and h["total"] == 4

    pr = client.get(f"/repositories/{repo_id}/stats/pull-requests", headers=admin).json()
    assert pr["total"] == 2 and pr["merged"] == 1 and pr["avg_hours_to_merge"] == 10.0
    assert pr["stale_open"][0]["number"] == 2

    assert isinstance(client.get(f"/repositories/{repo_id}/stats/alerts", headers=admin).json(), list)


def test_filters(client, admin):
    repo_id = connect(client, admin).json()["repository"]["id"]
    opts = client.get(f"/repositories/{repo_id}/filters", headers=admin).json()
    assert set(opts["branches"]) == {"main", "feature"}
    assert opts["contributors"][0] == {"login": "alice", "commits": 3}

    by_user = client.get(f"/repositories/{repo_id}/stats/summary?contributor=bob", headers=admin).json()
    assert by_user["totals"]["commits"] == 1
    by_branch = client.get(f"/repositories/{repo_id}/stats/summary?branch=feature", headers=admin).json()
    assert by_branch["totals"]["commits"] == 2
    bad = client.get(f"/repositories/{repo_id}/stats/summary?from=2024-02-01&to=2024-01-01", headers=admin)
    assert bad.status_code == 422


def test_resync_is_incremental_and_idempotent(client, admin):
    repo_id = connect(client, admin).json()["repository"]["id"]
    before = FakeGateway.stats_calls
    r = client.post(f"/repositories/{repo_id}/sync", headers=admin)
    assert r.status_code == 202
    assert FakeGateway.stats_calls == before          # відомі коміти не перезапитуються
    s = client.get(f"/repositories/{repo_id}/stats/summary", headers=admin).json()
    assert s["totals"]["commits"] == 4                # дублікатів немає


def test_private_repo_requires_token_and_token_is_encrypted(client, admin):
    url = "https://github.com/acme/secret"
    assert connect(client, admin, url).status_code == 404
    r = connect(client, admin, url, token="good-token")
    assert r.status_code == 202 and r.json()["repository"]["is_private"] is True
    assert "token" not in r.text
    # у БД лежить шифртекст
    from app.infrastructure.db.models import AccessTokenModel
    with client.app.state.container.session_factory() as s:
        stored = s.query(AccessTokenModel).one().encrypted_value
    assert "good-token" not in stored


def test_access_isolation_between_users(client, admin, member):
    repo_id = connect(client, admin).json()["repository"]["id"]
    assert client.get(f"/repositories/{repo_id}/stats/summary", headers=member).status_code == 404
    assert client.get("/repositories", headers=member).json() == []
    # інший користувач підключає той самий репозиторій — кеш спільний, доступ власний
    other_id = connect(client, member).json()["repository"]["id"]
    assert other_id == repo_id
    assert client.get(f"/repositories/{repo_id}/stats/summary", headers=member).status_code == 200


def test_invalid_urls_and_missing_repo(client, admin):
    assert connect(client, admin, "not a url!!").status_code == 422
    assert connect(client, admin, "https://github.com/acme/nothing").status_code == 404


def test_export_compare_and_role_restrictions(client, admin, member):
    repo_id = connect(client, admin).json()["repository"]["id"]
    csv = client.get(f"/repositories/{repo_id}/export?format=csv", headers=admin)
    assert csv.status_code == 200 and "alice" in csv.content.decode("utf-8-sig")
    assert "attachment" in csv.headers["content-disposition"]
    pdf = client.get(f"/repositories/{repo_id}/export?format=pdf", headers=admin)
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")

    cmp_ = client.get(f"/repositories/{repo_id}/compare?mode=contributors&a=alice&b=bob", headers=admin).json()
    assert cmp_["a"]["totals"]["commits"] == 3 and cmp_["b"]["totals"]["commits"] == 1
    assert cmp_["delta"]["commits"] == -2
    assert client.get(f"/repositories/{repo_id}/compare?mode=contributors&a=alice", headers=admin).status_code == 422

    assert client.get(f"/repositories/{repo_id}/export?format=csv", headers=member).status_code == 403

    history = client.get("/analysis-history", headers=admin).json()
    assert any("CSV" in h["reports"] for h in history) and any("PDF" in h["reports"] for h in history)


def test_delete_repository_removes_cache_when_last_user_leaves(client, admin, member):
    repo_id = connect(client, admin).json()["repository"]["id"]
    connect(client, member)
    assert client.delete(f"/repositories/{repo_id}", headers=admin).status_code == 204
    assert client.get(f"/repositories/{repo_id}/stats/summary", headers=member).status_code == 200
    assert client.delete(f"/repositories/{repo_id}", headers=member).status_code == 204
    assert client.get(f"/repositories/{repo_id}/stats/summary", headers=member).status_code == 404


def test_admin_user_management(client, admin, member):
    users = client.get("/users", headers=admin).json()
    member_id = next(u["id"] for u in users if u["email"] == "member@example.com")
    admin_id = next(u["id"] for u in users if u["email"] == "admin@example.com")
    assert client.patch(f"/users/{member_id}/role", json={"role": "MANAGER"}, headers=admin).json()["role"] == "MANAGER"
    assert client.patch(f"/users/{admin_id}/role", json={"role": "MEMBER"}, headers=admin).status_code == 409
    # нова роль діє одразу, без повторного входу
    assert client.get("/auth/me", headers=member).json()["role"] == "MANAGER"
    assert client.patch(f"/users/{member_id}/status", json={"is_active": False}, headers=admin).status_code == 200
    assert client.get("/auth/me", headers=member).status_code == 401


def test_commit_list_pagination_and_filters(client, admin, member):
    repo_id = connect(client, admin).json()["repository"]["id"]
    page = client.get(f"/repositories/{repo_id}/commits?limit=2", headers=admin).json()
    assert page["total"] == 4 and len(page["items"]) == 2 and page["limit"] == 2
    dates = [c["authored_at"] for c in page["items"]]
    assert dates == sorted(dates, reverse=True)                       # новіші першими
    assert set(page["items"][0]) == {"sha", "contributor", "message", "authored_at", "additions", "deletions"}

    second = client.get(f"/repositories/{repo_id}/commits?limit=2&offset=2", headers=admin).json()
    assert len(second["items"]) == 2
    assert not {c["sha"] for c in page["items"]} & {c["sha"] for c in second["items"]}

    bob = client.get(f"/repositories/{repo_id}/commits?contributor=bob", headers=admin).json()
    assert bob["total"] == 1 and bob["items"][0]["additions"] == 50 and bob["items"][0]["deletions"] == 5
    assert client.get(f"/repositories/{repo_id}/commits?branch=feature", headers=admin).json()["total"] == 2
    assert client.get(f"/repositories/{repo_id}/commits?limit=0", headers=admin).status_code == 422
    assert client.get(f"/repositories/{repo_id}/commits", headers=member).status_code == 404

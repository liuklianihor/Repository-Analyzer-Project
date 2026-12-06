from datetime import datetime, timedelta

import re

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from app.config import Settings
from app.container import Container
from app.domain.entities import GHCommit, GHPullRequest, GHRepository, PRState, utcnow
from app.domain.exceptions import GitHubNotFoundError
from app.infrastructure.db.session import make_session_factory
from app.infrastructure.reports.renderer import ReportRenderer
from app.infrastructure.security.services import BcryptPasswordHasher, FernetTokenCipher, JwtService
from app.main import create_app


class FakeMailer:
    """Збирає листи в outbox замість відправки."""

    def __init__(self):
        self.outbox = []

    def send(self, mail):
        self.outbox.append(mail)

    def last_to(self, email):
        return next((m for m in reversed(self.outbox) if m.to == email), None)

    def token_for(self, email):
        mail = self.last_to(email)
        assert mail is not None, f"листа для {email} немає"
        return re.search(r"token=([\w\-%]+)", mail.body).group(1)


class FakeCaptcha:
    GOOD = "good-captcha"

    def __init__(self, enabled=False):
        self.enabled = enabled

    def verify(self, token, remote_ip=None):
        return token == self.GOOD


class FakeGateway:
    """Імітує GitHub: два автори, дві гілки, кілька PR."""

    calls: list = []
    stats_calls = 0

    def __init__(self, token):
        self.token = token

    def get_repository(self, owner, name):
        if (owner, name) == ("acme", "secret") and self.token != "good-token":
            raise GitHubNotFoundError("nope")
        if (owner, name) not in {("acme", "demo"), ("acme", "secret")}:
            raise GitHubNotFoundError("nope")
        return GHRepository(owner, name, name == "secret", "main", "repo")

    def list_branches(self, owner, name):
        return ["main", "feature"]

    def iter_commit_pages(self, owner, name, branch, since):
        base = utcnow() - timedelta(days=10)
        main = [
            GHCommit("a" * 39 + "1", "alice", "Alice", base.replace(hour=10, minute=0), "init"),
            GHCommit("a" * 39 + "2", "alice", "Alice", (base + timedelta(days=1)).replace(hour=10), "second"),
            GHCommit("b" * 39 + "1", "bob", "Bob", (base + timedelta(days=2)).replace(hour=22), "bob work"),
        ]
        feature = [main[2], GHCommit("c" * 39 + "1", "alice", "Alice", (base + timedelta(days=3)).replace(hour=9), "feat")]
        yield main if branch == "main" else feature

    def get_commit_stats(self, owner, name, sha):
        FakeGateway.stats_calls += 1
        return (100, 20) if sha.startswith("a") else (50, 5)

    def iter_pull_request_pages(self, owner, name, since):
        base = utcnow() - timedelta(days=10)
        yield [
            GHPullRequest(1, "Add feature", "alice", PRState.MERGED, "main", base, base + timedelta(hours=10), base + timedelta(hours=10)),
            GHPullRequest(2, "Stale one", "bob", PRState.OPEN, "main", base, None, None),
        ]

    def close(self):
        pass


@pytest.fixture
def client():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    settings = Settings(secret_key="test-secret-key-of-sufficient-length-32b", first_admin_email="admin@example.com", database_url="sqlite://",
                        email_cooldown_seconds=0)
    container = Container(
        settings=settings, engine=engine, session_factory=make_session_factory(engine),
        gateways=lambda token, cb: FakeGateway(token), cipher=FernetTokenCipher("", "test"),
        hasher=BcryptPasswordHasher(), tokens=JwtService("test-secret-key-of-sufficient-length-32b"), renderer=ReportRenderer(),
        mailer=FakeMailer(), captcha=FakeCaptcha(),
    )
    FakeGateway.stats_calls = 0
    with TestClient(create_app(container)) as c:
        yield c


def mailer(client) -> FakeMailer:
    return client.app.state.container.mailer


def register_and_login(client, email, name="User"):
    r = client.post("/auth/register", json={"email": email, "name": name, "password": "password123"})
    assert r.status_code == 201, r.text
    r = client.post("/auth/activate", json={"token": mailer(client).token_for(email)})  # активація з листа
    assert r.status_code == 200, r.text
    r = client.post("/auth/login", json={"email": email, "password": "password123"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def admin(client):
    return register_and_login(client, "admin@example.com", "Admin")


@pytest.fixture
def member(client):
    return register_and_login(client, "member@example.com", "Member")

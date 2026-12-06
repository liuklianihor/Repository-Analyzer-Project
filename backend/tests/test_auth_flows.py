"""Активація e-mail, відновлення пароля, захист від brute force, CAPTCHA, SMTP."""
import smtplib
from datetime import timedelta

import httpx
import pytest
from sqlalchemy import create_engine, text, update

from app.domain.entities import Mail, utcnow
from app.infrastructure.captcha.recaptcha import RecaptchaVerifier
from app.infrastructure.db.migrate import apply_light_migrations
from app.infrastructure.db.models import EmailTokenModel, LoginAttemptModel, UserModel
from app.infrastructure.mail.senders import SmtpMailer
from tests.conftest import FakeCaptcha, mailer

PW = "password123"


def register(client, email="user@example.com", **extra):
    return client.post("/auth/register", json={"email": email, "name": "User", "password": PW, **extra})


def login(client, email="user@example.com", password=PW):
    return client.post("/auth/login", json={"email": email, "password": password})


def db(client):
    return client.app.state.container.session_factory()


# ───────────────────────── активація ─────────────────────────
def test_register_sends_activation_mail_and_blocks_login_until_activated(client):
    r = register(client)
    assert r.status_code == 201 and r.json()["email_verified"] is False
    assert len(mailer(client).outbox) == 1
    mail = mailer(client).last_to("user@example.com")
    assert "/activate?token=" in mail.body and mail.body.startswith("Вітаємо, User!")
    assert "діє 1 д." in mail.body  # термін дії вказано в листі

    blocked = login(client)
    assert blocked.status_code == 403 and blocked.json()["error"]["code"] == "email_not_verified"

    assert client.post("/auth/activate", json={"token": mailer(client).token_for("user@example.com")}).status_code == 200
    ok = login(client)
    assert ok.status_code == 200 and ok.json()["user"]["email_verified"] is True


def test_token_is_stored_only_as_hash_and_is_single_use(client):
    register(client)
    raw = mailer(client).token_for("user@example.com")
    with db(client) as s:
        stored = s.query(EmailTokenModel).one()
        assert stored.token_hash != raw and raw not in stored.token_hash and len(stored.token_hash) == 64
    assert client.post("/auth/activate", json={"token": raw}).status_code == 200
    again = client.post("/auth/activate", json={"token": raw})
    assert again.status_code == 400 and again.json()["error"]["code"] == "invalid_token"
    assert client.post("/auth/activate", json={"token": "x" * 43}).status_code == 400


def test_expired_activation_token_is_rejected_and_resend_issues_a_fresh_one(client):
    register(client)
    old = mailer(client).token_for("user@example.com")
    with db(client) as s:
        s.execute(update(EmailTokenModel).values(expires_at=utcnow() - timedelta(minutes=1)))
        s.commit()
    assert client.post("/auth/activate", json={"token": old}).status_code == 400

    r = client.post("/auth/resend-activation", json={"email": "user@example.com"})
    assert r.status_code == 202
    new = mailer(client).token_for("user@example.com")
    assert new != old
    assert client.post("/auth/activate", json={"token": new}).status_code == 200


def test_resend_invalidates_previous_link_and_does_not_reveal_accounts(client):
    register(client)
    first = mailer(client).token_for("user@example.com")
    client.post("/auth/resend-activation", json={"email": "user@example.com"})
    assert client.post("/auth/activate", json={"token": first}).status_code == 400  # старе посилання вже не діє

    before = len(mailer(client).outbox)
    unknown = client.post("/auth/resend-activation", json={"email": "ghost@example.com"})
    known = client.post("/auth/resend-activation", json={"email": "user@example.com"})
    assert unknown.status_code == known.status_code == 202 and unknown.json() == known.json()
    assert len(mailer(client).outbox) == before + 1  # лист пішов лише існуючому


def test_resend_cooldown_limits_mail_flooding(client):
    client.app.state.container.settings.email_cooldown_seconds = 60
    register(client)
    for _ in range(3):
        assert client.post("/auth/resend-activation", json={"email": "user@example.com"}).status_code == 202
    assert len(mailer(client).outbox) == 1  # лише лист із реєстрації


def test_duplicate_registration_conflicts(client):
    assert register(client).status_code == 201
    assert register(client).status_code == 409


# ───────────────────────── brute force ─────────────────────────
def test_account_locks_after_max_failed_attempts_even_for_correct_password(client):
    register(client)
    client.post("/auth/activate", json={"token": mailer(client).token_for("user@example.com")})
    codes = [login(client, password="wrong-pass").status_code for _ in range(4)]
    assert codes == [401, 401, 401, 401]
    fifth = login(client, password="wrong-pass")  # п'ята невдача вичерпує ліміт
    assert fifth.status_code == 429
    err = fifth.json()["error"]
    assert err["code"] == "too_many_attempts" and 0 < err["retry_after"] <= 15 * 60
    assert fifth.headers["Retry-After"] == str(err["retry_after"]) and "хв" in err["message"]

    # навіть правильний пароль у період блокування не пропускається
    assert login(client).status_code == 429


def test_lock_expires_and_success_resets_counter(client):
    register(client)
    client.post("/auth/activate", json={"token": mailer(client).token_for("user@example.com")})
    for _ in range(5):
        login(client, password="wrong-pass")
    assert login(client).status_code == 429

    with db(client) as s:  # «перемотуємо» час: усі невдачі були 16 хвилин тому
        s.execute(update(LoginAttemptModel).values(attempted_at=utcnow() - timedelta(minutes=16)))
        s.commit()
    assert login(client).status_code == 200
    with db(client) as s:
        assert s.query(LoginAttemptModel).count() == 0  # успішний вхід очищає лічильник

    for _ in range(4):
        login(client, password="wrong-pass")
    assert login(client).status_code == 200  # 4 невдачі після очищення — ще не блокування


def test_lockout_is_per_email_and_applies_to_unknown_emails_too(client):
    register(client)
    client.post("/auth/activate", json={"token": mailer(client).token_for("user@example.com")})
    for _ in range(5):
        r = login(client, "ghost@example.com", "whatever1")
    assert r.status_code == 429  # неіснуючий e-mail поводиться так само — наявність акаунта не розкривається
    assert login(client).status_code == 200  # інший e-mail не заблоковано


# ───────────────────────── відновлення пароля ─────────────────────────
def activated(client, email="user@example.com"):
    register(client, email)
    client.post("/auth/activate", json={"token": mailer(client).token_for(email)})


def test_password_reset_full_flow(client):
    activated(client)
    r = client.post("/auth/forgot-password", json={"email": "user@example.com"})
    assert r.status_code == 202
    mail = mailer(client).last_to("user@example.com")
    assert mail.subject == "Відновлення пароля" and "/reset-password?token=" in mail.body and "діє 30 хв." in mail.body
    token = mailer(client).token_for("user@example.com")

    done = client.post("/auth/reset-password", json={"token": token, "password": "brand-new-pass"})
    assert done.status_code == 200
    assert login(client, password=PW).status_code == 401  # старий пароль більше не діє
    assert login(client, password="brand-new-pass").status_code == 200

    reuse = client.post("/auth/reset-password", json={"token": token, "password": "another-pass1"})
    assert reuse.status_code == 400 and reuse.json()["error"]["code"] == "invalid_token"  # одноразовий


def test_forgot_password_is_uniform_and_ignores_unknown_emails(client):
    activated(client)
    before = len(mailer(client).outbox)
    known = client.post("/auth/forgot-password", json={"email": "user@example.com"})
    unknown = client.post("/auth/forgot-password", json={"email": "ghost@example.com"})
    assert known.status_code == unknown.status_code == 202 and known.json() == unknown.json()
    assert len(mailer(client).outbox) == before + 1


def test_reset_token_expires_and_new_request_revokes_old_link(client):
    activated(client)
    client.post("/auth/forgot-password", json={"email": "user@example.com"})
    first = mailer(client).token_for("user@example.com")
    client.post("/auth/forgot-password", json={"email": "user@example.com"})
    second = mailer(client).token_for("user@example.com")
    assert first != second
    assert client.post("/auth/reset-password", json={"token": first, "password": "brand-new-pass"}).status_code == 400

    with db(client) as s:
        s.execute(update(EmailTokenModel).values(expires_at=utcnow() - timedelta(seconds=1)))
        s.commit()
    expired = client.post("/auth/reset-password", json={"token": second, "password": "brand-new-pass"})
    assert expired.status_code == 400 and expired.json()["error"]["code"] == "invalid_token"


def test_reset_rejects_weak_password_and_keeps_token_usable(client):
    activated(client)
    client.post("/auth/forgot-password", json={"email": "user@example.com"})
    token = mailer(client).token_for("user@example.com")
    assert client.post("/auth/reset-password", json={"token": token, "password": "short"}).status_code == 422
    assert client.post("/auth/reset-password", json={"token": token, "password": "long-enough-1"}).status_code == 200


def test_activation_token_cannot_be_used_to_reset_password(client):
    register(client)
    activation = mailer(client).token_for("user@example.com")
    r = client.post("/auth/reset-password", json={"token": activation, "password": "brand-new-pass"})
    assert r.status_code == 400  # токени різних призначень не взаємозамінні


def test_reset_clears_lockout_and_confirms_email(client):
    register(client)  # e-mail не підтверджено
    for _ in range(5):
        login(client, password="wrong-pass")
    assert login(client).status_code == 429
    client.post("/auth/forgot-password", json={"email": "user@example.com"})
    token = mailer(client).token_for("user@example.com")
    client.post("/auth/reset-password", json={"token": token, "password": "brand-new-pass"})
    ok = login(client, password="brand-new-pass")
    assert ok.status_code == 200 and ok.json()["user"]["email_verified"] is True


def test_disabled_account_gets_no_reset_mail(client, admin):
    activated(client)
    uid = next(u["id"] for u in client.get("/users", headers=admin).json() if u["email"] == "user@example.com")
    client.patch(f"/users/{uid}/status", json={"is_active": False}, headers=admin)
    before = len(mailer(client).outbox)
    assert client.post("/auth/forgot-password", json={"email": "user@example.com"}).status_code == 202
    assert len(mailer(client).outbox) == before


# ───────────────────────── CAPTCHA ─────────────────────────
@pytest.fixture
def captcha_client(client):
    c = client.app.state.container
    c.captcha = FakeCaptcha(enabled=True)
    c.settings.recaptcha_secret_key, c.settings.recaptcha_site_key = "secret", "site-key"
    return client


def test_captcha_config_endpoint(client, captcha_client):
    assert captcha_client.get("/auth/captcha-config").json() == {"enabled": True, "site_key": "site-key"}


def test_captcha_config_disabled_by_default(client):
    assert client.get("/auth/captcha-config").json() == {"enabled": False, "site_key": None}


def test_registration_requires_valid_captcha(captcha_client):
    missing = register(captcha_client)
    assert missing.status_code == 400 and missing.json()["error"]["code"] == "captcha_failed"
    assert register(captcha_client, captcha_token="bad").status_code == 400
    assert len(mailer(captcha_client).outbox) == 0  # бот не отримує змоги розсилати листи
    assert register(captcha_client, captcha_token=FakeCaptcha.GOOD).status_code == 201


def _recaptcha(handler):
    return RecaptchaVerifier("secret", "https://captcha.test/verify", client=httpx.Client(transport=httpx.MockTransport(handler)))


def test_recaptcha_verifier_talks_to_google_protocol():
    seen = {}

    def handler(request):
        seen["body"] = request.content.decode()
        return httpx.Response(200, json={"success": request.content.decode().count("response=good") == 1})

    v = _recaptcha(handler)
    assert v.verify("good", "1.2.3.4") is True
    assert "secret=secret" in seen["body"] and "remoteip=1.2.3.4" in seen["body"]
    assert v.verify("bad") is False
    assert v.verify(None) is False and v.verify("") is False


def test_recaptcha_fails_closed_on_network_error():
    def boom(request):
        raise httpx.ConnectError("no network")

    assert _recaptcha(boom).verify("good") is False


# ───────────────────────── SMTP ─────────────────────────
class FakeSmtp:
    instances = []

    def __init__(self, host, port, timeout=None):
        self.host, self.port, self.calls, self.sent = host, port, [], []
        FakeSmtp.instances.append(self)

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def starttls(self):
        self.calls.append("starttls")

    def login(self, user, password):
        self.calls.append(("login", user, password))

    def send_message(self, msg):
        self.sent.append(msg)


def test_smtp_mailer_uses_starttls_login_and_builds_message(monkeypatch):
    FakeSmtp.instances.clear()
    monkeypatch.setattr(smtplib, "SMTP", FakeSmtp)
    SmtpMailer("smtp.gmail.com", 587, "me@gmail.com", "app-pass").send(Mail("to@example.com", "Тема", "Текст листа"))
    s = FakeSmtp.instances[0]
    assert (s.host, s.port) == ("smtp.gmail.com", 587)
    assert s.calls == ["starttls", ("login", "me@gmail.com", "app-pass")]
    msg = s.sent[0]
    assert msg["To"] == "to@example.com" and "me@gmail.com" in msg["From"] and msg["Subject"] == "Тема"
    assert "Текст листа" in msg.get_content()


def test_smtp_mailer_uses_ssl_on_465_and_swallows_errors(monkeypatch):
    class Boom(FakeSmtp):
        def login(self, user, password):
            raise smtplib.SMTPAuthenticationError(535, b"bad credentials")

    used = []
    monkeypatch.setattr(smtplib, "SMTP_SSL", lambda *a, **k: used.append("ssl") or Boom(*a, **k))
    SmtpMailer("smtp.example.com", 465, "u", "p").send(Mail("to@example.com", "s", "b"))  # без винятку
    assert used == ["ssl"]


# ───────────────────────── міграція ─────────────────────────
def test_light_migration_adds_column_and_keeps_existing_users_verified():
    engine = create_engine("sqlite://")
    with engine.begin() as c:
        c.execute(text("CREATE TABLE users (id INTEGER PRIMARY KEY, email VARCHAR(255), name VARCHAR(100), "
                       "password_hash VARCHAR(255), role VARCHAR(20), is_active BOOLEAN, created_at TIMESTAMP)"))
        c.execute(text("INSERT INTO users (id, email, name, password_hash, role, is_active) VALUES (1,'a@b.c','A','h','ADMIN',1)"))
    apply_light_migrations(engine)
    apply_light_migrations(engine)  # повторний запуск безпечний
    with engine.connect() as c:
        assert c.execute(text("SELECT email_verified FROM users WHERE id=1")).scalar() in (1, True)

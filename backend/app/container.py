"""Composition root: єдине місце, де порти зв'язуються з конкретними адаптерами."""
from dataclasses import dataclass
from typing import Callable

from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.application import admin, auth, repositories, stats, sync
from app.application.auth import LoginPolicy
from app.application.mails import MailPolicy
from app.application.email_tokens import MailIssuer
from app.application.reports import ExportReport
from app.config import Settings
from app.domain.ports import GitHubGatewayFactory
from app.infrastructure.db.session import make_engine, make_session_factory
from app.infrastructure.captcha.recaptcha import NullCaptcha, RecaptchaVerifier
from app.infrastructure.db.stores import (
    SqlDataStore, SqlEmailTokenStore, SqlHistoryStore, SqlLoginAttemptStore, SqlRepositoryStore, SqlUnitOfWork,
    SqlUserStore,
)
from app.infrastructure.mail.senders import ConsoleMailer, SmtpMailer
from app.infrastructure.github.client import GitHubHttpClient
from app.infrastructure.reports.renderer import ReportRenderer
from app.infrastructure.security.services import BcryptPasswordHasher, FernetTokenCipher, JwtService


@dataclass
class Container:
    settings: Settings
    engine: Engine
    session_factory: sessionmaker
    gateways: GitHubGatewayFactory
    cipher: FernetTokenCipher
    hasher: BcryptPasswordHasher
    tokens: JwtService
    renderer: ReportRenderer
    mailer: object  # Mailer
    captcha: object  # CaptchaVerifier

    @classmethod
    def from_settings(cls, s: Settings) -> "Container":
        engine = make_engine(s.database_url)

        def gateways(token, on_rate_limit):
            return GitHubHttpClient(
                base_url=s.github_api_url, token=token or s.github_token or None,
                max_wait=s.github_max_rate_limit_wait, on_rate_limit=on_rate_limit,
            )

        return cls(
            settings=s, engine=engine, session_factory=make_session_factory(engine), gateways=gateways,
            cipher=FernetTokenCipher(s.encryption_key, s.secret_key), hasher=BcryptPasswordHasher(),
            tokens=JwtService(s.secret_key, s.jwt_expire_minutes), renderer=ReportRenderer(),
            mailer=(
                SmtpMailer(s.smtp_host, s.smtp_port, s.smtp_user, s.smtp_password, s.smtp_from)
                if s.smtp_host else ConsoleMailer()
            ),
            captcha=(
                RecaptchaVerifier(s.recaptcha_secret_key, s.recaptcha_verify_url)
                if s.recaptcha_secret_key else NullCaptcha()
            ),
        )


class UseCases:
    """Усі сценарії, зібрані навколо однієї сесії БД (одна сесія = один запит / одне фонове завдання)."""

    def __init__(self, c: Container, session: Session):
        users, repos = SqlUserStore(session), SqlRepositoryStore(session)
        data, history, uow = SqlDataStore(session), SqlHistoryStore(session), SqlUnitOfWork(session)
        days = c.settings.inactivity_days

        email_tokens, attempts = SqlEmailTokenStore(session), SqlLoginAttemptStore(session)
        issuer = MailIssuer(email_tokens, MailPolicy(
            c.settings.frontend_url, c.settings.activation_token_minutes,
            c.settings.password_reset_token_minutes, c.settings.email_cooldown_seconds,
        ))
        self.captcha = c.captcha
        self.register = auth.RegisterUser(users, c.hasher, c.captcha, issuer, uow, c.settings.first_admin_email)
        self.activate = auth.ActivateAccount(users, email_tokens, uow)
        self.resend_activation = auth.ResendActivation(users, issuer, uow)
        self.request_reset = auth.RequestPasswordReset(users, issuer, uow)
        self.reset_password = auth.ResetPassword(users, email_tokens, attempts, c.hasher, uow)
        self.login = auth.LoginUser(
            users, c.hasher, c.tokens, attempts, uow,
            LoginPolicy(c.settings.login_max_attempts, c.settings.login_lockout_minutes),
        )
        self.authenticate = auth.AuthenticateUser(users, c.tokens)

        self.connect_repository = repositories.ConnectRepository(repos, c.gateways, c.cipher, uow)
        self.list_repositories = repositories.ListRepositories(repos)
        self.delete_repository = repositories.DeleteRepository(repos, uow)
        self.start_sync = sync.StartSync(repos, c.cipher, uow)
        self.sync_status = sync.GetSyncStatus(repos)
        self.run_sync = sync.RunSync(repos, data, c.gateways, uow)

        self.summary = stats.GetSummary(repos, data, history, uow)
        self.contributor_stats = stats.GetContributorStats(repos, data)
        self.activity = stats.GetActivity(repos, data)
        self.heatmap = stats.GetHeatmap(repos, data)
        self.pr_stats = stats.GetPullRequestStats(repos, data)
        self.alerts = stats.GetAlerts(repos, data, days)
        self.commits = stats.ListCommits(repos, data)
        self.filter_options = stats.GetFilterOptions(repos, data)
        self.compare = stats.CompareStats(repos, data)
        self.export = ExportReport(repos, data, history, c.renderer, uow, days)

        self.list_users = admin.ListUsers(users)
        self.change_role = admin.ChangeUserRole(users, uow)
        self.change_status = admin.ChangeUserStatus(users, uow)
        self.history = admin.ListAnalysisHistory(history)
        self.get_integration = admin.GetIntegration(history)
        self.update_integration = admin.UpdateIntegration(history, c.cipher, uow)


def run_sync_job(container: Container, job_id: int, repo_id: int, token: str | None) -> None:
    """Точка входу фонового завдання синхронізації — власна сесія БД."""
    with container.session_factory() as session:
        UseCases(container, session).run_sync.execute(job_id, repo_id, token)

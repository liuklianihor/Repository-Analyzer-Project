from datetime import timedelta

from app.domain.entities import EmailToken, Mail, TokenPurpose, User, utcnow
from app.domain.exceptions import InvalidTokenError
from app.domain.ports import EmailTokenStore
from app.domain.tokens import hash_token, new_token

from .mails import MailPolicy, activation_mail, build_link, password_reset_mail


class MailIssuer:
    """Створює одноразовий токен потрібного призначення й формує лист з посиланням."""

    def __init__(self, tokens: EmailTokenStore, policy: MailPolicy):
        self.tokens, self.policy = tokens, policy

    def issue(self, user: User, purpose: TokenPurpose, respect_cooldown: bool = True) -> Mail | None:
        now = utcnow()
        if respect_cooldown:
            last = self.tokens.last_created_at(user.id, purpose)
            if last and now - last < timedelta(seconds=self.policy.cooldown_seconds):
                return None  # захист від розсилки спаму на чужу адресу
        self.tokens.delete_unused(user.id, purpose)  # попередні посилання перестають діяти
        raw, digest = new_token()
        if purpose == TokenPurpose.ACTIVATION:
            minutes = self.policy.activation_minutes
            self.tokens.add(user.id, purpose, digest, now + timedelta(minutes=minutes))
            link = build_link(self.policy.frontend_url, "activate", raw)
            return activation_mail(user.email, user.name, link, minutes)
        minutes = self.policy.reset_minutes
        self.tokens.add(user.id, purpose, digest, now + timedelta(minutes=minutes))
        link = build_link(self.policy.frontend_url, "reset-password", raw)
        return password_reset_mail(user.email, user.name, link, minutes)


def load_valid_token(tokens: EmailTokenStore, raw: str, purpose: TokenPurpose) -> EmailToken:
    token = tokens.find(hash_token(raw.strip()), purpose)
    if token is None or not token.is_valid(utcnow()):
        raise InvalidTokenError()
    return token

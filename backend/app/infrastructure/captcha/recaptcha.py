import logging

import httpx

log = logging.getLogger(__name__)


class RecaptchaVerifier:
    """Google reCAPTCHA v2: сервер перевіряє токен віджета запитом siteverify. Помилка мережі -> відмова (fail closed)."""

    enabled = True

    def __init__(self, secret: str, verify_url: str, timeout: float = 5.0, client: httpx.Client | None = None):
        self.secret, self.verify_url, self.timeout = secret, verify_url, timeout
        self._client = client

    def verify(self, token: str | None, remote_ip: str | None = None) -> bool:
        if not token:
            return False
        data = {"secret": self.secret, "response": token}
        if remote_ip:
            data["remoteip"] = remote_ip
        try:
            if self._client is not None:
                resp = self._client.post(self.verify_url, data=data)
            else:
                resp = httpx.post(self.verify_url, data=data, timeout=self.timeout)
            return bool(resp.json().get("success"))
        except Exception:  # noqa: BLE001
            log.exception("Не вдалося перевірити reCAPTCHA")
            return False


class NullCaptcha:
    """CAPTCHA вимкнено (RECAPTCHA_SECRET_KEY не задано)."""

    enabled = False

    def verify(self, token: str | None, remote_ip: str | None = None) -> bool:
        return True

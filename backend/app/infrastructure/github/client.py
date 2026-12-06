"""Адаптер GitHub REST API: пагінація, rate limit із очікуванням і повторами. Лише GET-запити."""
import logging
import time
from datetime import datetime, timedelta, timezone
from typing import Callable, Iterator

import httpx

from app.domain.entities import GHCommit, GHPullRequest, GHRepository, PRState, utcnow
from app.domain.exceptions import (
    GitHubAuthError, GitHubError, GitHubNotFoundError, RateLimitExceededError,
)

log = logging.getLogger(__name__)
PER_PAGE = 100
MAX_RETRIES = 5


def parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return dt.astimezone(timezone.utc).replace(tzinfo=None) if dt.tzinfo else dt


def _iso(dt: datetime) -> str:
    return dt.replace(microsecond=0).isoformat() + "Z"


class GitHubHttpClient:
    def __init__(
        self,
        base_url: str = "https://api.github.com",
        token: str | None = None,
        max_wait: int = 900,
        on_rate_limit: Callable[[datetime], None] | None = None,
        sleep: Callable[[float], None] = time.sleep,
        client: httpx.Client | None = None,
    ):
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "GitInsight",
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"
        self._http = client or httpx.Client(base_url=base_url, headers=headers, timeout=30)
        self.max_wait, self.on_rate_limit, self._sleep = max_wait, on_rate_limit, sleep

    def close(self) -> None:
        self._http.close()

    # ------------------------------------------------------------ низький рівень
    def _request(self, url: str, params: dict | None = None) -> httpx.Response:
        for attempt in range(MAX_RETRIES):
            try:
                resp = self._http.get(url, params=params)
            except httpx.HTTPError as e:
                if attempt == MAX_RETRIES - 1:
                    raise GitHubError("GitHub API недоступний. Спробуйте пізніше.") from e
                self._sleep(2**attempt)
                continue

            if resp.status_code < 400:
                return resp
            if resp.status_code == 404:
                raise GitHubNotFoundError("Ресурс не знайдено на GitHub")
            if resp.status_code == 401:
                raise GitHubAuthError("Недійсний токен GitHub")
            if resp.status_code in (403, 429) and self._is_rate_limited(resp):
                reset_at = self._reset_time(resp)
                wait = max((reset_at - utcnow()).total_seconds(), 0) + 1
                if wait > self.max_wait:
                    raise RateLimitExceededError(reset_at)
                log.warning("GitHub rate limit: чекаємо %.0f с", wait)
                if self.on_rate_limit:
                    self.on_rate_limit(reset_at)
                self._sleep(wait)
                continue
            if resp.status_code >= 500 and attempt < MAX_RETRIES - 1:
                self._sleep(2**attempt)
                continue
            if resp.status_code == 409:  # напр. порожній репозиторій
                return resp
            raise GitHubError(f"GitHub API повернув помилку {resp.status_code}")
        raise GitHubError("Не вдалося отримати відповідь від GitHub після кількох спроб")

    @staticmethod
    def _is_rate_limited(resp: httpx.Response) -> bool:
        return resp.headers.get("x-ratelimit-remaining") == "0" or "retry-after" in resp.headers

    @staticmethod
    def _reset_time(resp: httpx.Response) -> datetime:
        if "retry-after" in resp.headers:
            return utcnow() + timedelta(seconds=int(resp.headers["retry-after"]))
        reset = int(resp.headers.get("x-ratelimit-reset", "0"))
        return datetime.fromtimestamp(reset, tz=timezone.utc).replace(tzinfo=None)

    def _paginate(self, url: str, params: dict | None = None) -> Iterator[list[dict]]:
        params = {"per_page": PER_PAGE, **(params or {})}
        next_url: str | None = url
        while next_url:
            resp = self._request(next_url, params)
            if resp.status_code == 409:
                return
            yield resp.json()
            next_url = resp.links.get("next", {}).get("url")
            params = None  # next-посилання вже містить параметри

    # ------------------------------------------------------------ порт GitHubGateway
    def get_repository(self, owner: str, name: str) -> GHRepository:
        resp = self._request(f"/repos/{owner}/{name}")
        data = resp.json()
        return GHRepository(
            owner=data["owner"]["login"], name=data["name"], is_private=data["private"],
            default_branch=data.get("default_branch") or "main",
            scopes=resp.headers.get("x-oauth-scopes", ""),
        )

    def list_branches(self, owner: str, name: str) -> list[str]:
        return [b["name"] for page in self._paginate(f"/repos/{owner}/{name}/branches") for b in page]

    def iter_commit_pages(
        self, owner: str, name: str, branch: str, since: datetime | None
    ) -> Iterator[list[GHCommit]]:
        params = {"sha": branch}
        if since:
            params["since"] = _iso(since)
        for page in self._paginate(f"/repos/{owner}/{name}/commits", params):
            commits = []
            for item in page:
                git = item["commit"]
                author = item.get("author") or {}
                login = author.get("login") or git["author"].get("email") or "unknown"
                commits.append(
                    GHCommit(
                        sha=item["sha"], author_login=login, author_name=git["author"].get("name"),
                        authored_at=parse_dt(git["author"]["date"]), message=git.get("message", ""),
                    )
                )
            yield commits

    def get_commit_stats(self, owner: str, name: str, sha: str) -> tuple[int, int]:
        stats = self._request(f"/repos/{owner}/{name}/commits/{sha}").json().get("stats") or {}
        return stats.get("additions", 0), stats.get("deletions", 0)

    def iter_pull_request_pages(
        self, owner: str, name: str, since: datetime | None
    ) -> Iterator[list[GHPullRequest]]:
        params = {"state": "all", "sort": "updated", "direction": "desc"}
        for page in self._paginate(f"/repos/{owner}/{name}/pulls", params):
            prs, reached_old = [], False
            for item in page:
                if since and parse_dt(item["updated_at"]) < since:
                    reached_old = True
                    continue
                merged_at = parse_dt(item.get("merged_at"))
                state = PRState.MERGED if merged_at else PRState(item["state"].upper())
                prs.append(
                    GHPullRequest(
                        number=item["number"], title=item["title"],
                        author_login=(item.get("user") or {}).get("login") or "ghost", state=state,
                        base_ref=(item.get("base") or {}).get("ref"),
                        created_at=parse_dt(item["created_at"]), merged_at=merged_at,
                        closed_at=parse_dt(item.get("closed_at")),
                    )
                )
            if prs:
                yield prs
            if reached_old:  # сортування за updated desc — далі лише старіші
                return

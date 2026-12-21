"""Parse public GitHub repos for atoms via gh CLI."""

from __future__ import annotations

import asyncio
import base64
import json
import re
from collections import defaultdict
from datetime import datetime

from social_cove.ingest.session_parser import TextChunk


class GitHubCLIError(Exception):
    """Raised when the gh CLI is unavailable or returns an error."""


class GitHubParser:
    """Parse public GitHub repos for TextChunks via the gh CLI."""

    def __init__(self, username: str, repos: list[str] | None = None):
        self.username = username
        self.repos = repos  # if None, auto-detect top repos by recent activity

    async def _run_gh(self, *args: str) -> str:
        """Run a gh CLI command and return stdout.

        Raises GitHubCLIError if gh is not installed or the command fails.
        """
        try:
            proc = await asyncio.create_subprocess_exec(
                "gh", *args,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
        except FileNotFoundError:
            raise GitHubCLIError(
                "gh CLI not found. Install from https://cli.github.com/ "
                "and authenticate with `gh auth login`."
            )

        stdout, stderr = await proc.communicate()

        if proc.returncode != 0:
            err_msg = stderr.decode("utf-8", errors="replace").strip()
            raise GitHubCLIError(f"gh exited {proc.returncode}: {err_msg}")

        return stdout.decode("utf-8", errors="replace")

    async def discover_repos(self) -> list[dict]:
        """Fetch user's public repos sorted by pushed_at (most recent first).

        Returns up to 10 repos, each as:
        {name, description, pushed_at, language, stars}
        """
        jq_filter = (
            "sort_by(.pushed_at) | reverse | .[:10] | "
            '.[] | {name: .name, description: .description, '
            "pushed_at: .pushed_at, language: .language, stars: .stargazers_count}"
        )
        raw = await self._run_gh(
            "api", f"/users/{self.username}/repos",
            "--paginate",
            "--jq", jq_filter,
        )

        repos: list[dict] = []
        for line in raw.strip().splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                repos.append(json.loads(line))
            except json.JSONDecodeError:
                continue

        return repos[:10]

    async def extract_from_repo(self, repo: str) -> list[TextChunk]:
        """Extract text from a single repo.

        Sources:
        1. Commit messages (last 100, grouped by day)
        2. PR descriptions authored by the user
        3. README.md content (split by ## headers)
        4. Issue comments authored by the user
        """
        owner_repo = f"{self.username}/{repo}"
        chunks: list[TextChunk] = []

        commits = await self._extract_commits(owner_repo)
        chunks.extend(commits)

        prs = await self._extract_prs(owner_repo)
        chunks.extend(prs)

        readme = await self._extract_readme(owner_repo)
        chunks.extend(readme)

        comments = await self._extract_issue_comments(owner_repo)
        chunks.extend(comments)

        return chunks

    async def _extract_commits(self, owner_repo: str) -> list[TextChunk]:
        """Fetch last 100 commits, group by day, filter merges and bots."""
        try:
            raw = await self._run_gh(
                "api", f"/repos/{owner_repo}/commits",
                "--paginate",
                "--jq",
                ".[] | {sha: .sha, message: .commit.message, "
                "date: .commit.author.date, author: .commit.author.name, "
                "login: (.author.login // \"\")}",
            )
        except GitHubCLIError:
            return []

        # Parse individual commit objects
        commits: list[dict] = []
        for line in raw.strip().splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                commits.append(json.loads(line))
            except json.JSONDecodeError:
                continue

        # Limit to 100 commits
        commits = commits[:100]

        # Filter merge commits and bot authors
        _MERGE_RE = re.compile(r"^Merge (pull request|branch)", re.IGNORECASE)
        _BOT_RE = re.compile(r"\[bot\]|dependabot|renovate|github-actions", re.IGNORECASE)

        filtered: list[dict] = []
        for c in commits:
            msg = c.get("message", "")
            author = c.get("author", "")
            login = c.get("login", "")
            if _MERGE_RE.match(msg):
                continue
            if _BOT_RE.search(author) or _BOT_RE.search(login):
                continue
            filtered.append(c)

        # Group by day
        by_day: dict[str, list[str]] = defaultdict(list)
        for c in filtered:
            date_str = c.get("date", "")
            try:
                dt = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
                day_key = dt.strftime("%Y-%m-%d")
            except (ValueError, AttributeError):
                day_key = "unknown"
            # First line of commit message only
            first_line = c.get("message", "").split("\n")[0].strip()
            if first_line:
                by_day[day_key].append(first_line)

        chunks: list[TextChunk] = []
        repo_name = owner_repo.split("/")[-1]
        for day, messages in sorted(by_day.items()):
            combined = "\n".join(f"- {m}" for m in messages)
            text = f"Commits on {day} in {repo_name}:\n{combined}"
            chunks.append(TextChunk(
                text=text,
                role="developer",
                timestamp=day,
                source_id=f"github:{owner_repo}:commits:{day}",
            ))

        return chunks

    async def _extract_prs(self, owner_repo: str) -> list[TextChunk]:
        """Fetch PRs authored by the user with substantive descriptions."""
        try:
            raw = await self._run_gh(
                "api", f"/repos/{owner_repo}/pulls",
                "-f", "state=all",
                "-f", "per_page=50",
                "--jq",
                ".[] | {title: .title, body: .body, "
                "created_at: .created_at, login: .user.login, number: .number}",
            )
        except GitHubCLIError:
            return []

        chunks: list[TextChunk] = []
        username_lower = self.username.lower()

        for line in raw.strip().splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                pr = json.loads(line)
            except json.JSONDecodeError:
                continue

            # Only PRs by the user
            if (pr.get("login") or "").lower() != username_lower:
                continue

            body = (pr.get("body") or "").strip()
            title = pr.get("title", "").strip()
            if not body or len(body) < 30:
                continue

            text = f"PR #{pr.get('number', '?')}: {title}\n\n{body}"
            chunks.append(TextChunk(
                text=text,
                role="developer",
                timestamp=pr.get("created_at"),
                source_id=f"github:{owner_repo}:pr:{pr.get('number', 0)}",
            ))

        return chunks

    async def _extract_readme(self, owner_repo: str) -> list[TextChunk]:
        """Fetch and split README content by ## headers."""
        try:
            raw = await self._run_gh(
                "api", f"/repos/{owner_repo}/readme",
                "--jq", ".content",
            )
        except GitHubCLIError:
            return []

        content_b64 = raw.strip()
        if not content_b64:
            return []

        try:
            content = base64.b64decode(content_b64).decode("utf-8", errors="replace")
        except Exception:
            return []

        if len(content.strip()) < 20:
            return []

        # Split by ## headers into sections
        sections = re.split(r"(?m)^(##\s+.+)$", content)
        chunks: list[TextChunk] = []
        repo_name = owner_repo.split("/")[-1]

        current_heading = f"README intro for {repo_name}"
        current_body: list[str] = []

        for part in sections:
            part_stripped = part.strip()
            if re.match(r"^##\s+", part_stripped):
                # Flush previous section
                body_text = "\n".join(current_body).strip()
                if len(body_text) >= 20:
                    chunks.append(TextChunk(
                        text=f"{current_heading}\n\n{body_text}",
                        role="developer",
                        source_id=f"github:{owner_repo}:readme:{len(chunks)}",
                    ))
                current_heading = part_stripped
                current_body = []
            else:
                current_body.append(part)

        # Flush last section
        body_text = "\n".join(current_body).strip()
        if len(body_text) >= 20:
            chunks.append(TextChunk(
                text=f"{current_heading}\n\n{body_text}",
                role="developer",
                source_id=f"github:{owner_repo}:readme:{len(chunks)}",
            ))

        return chunks

    async def _extract_issue_comments(self, owner_repo: str) -> list[TextChunk]:
        """Fetch issue comments authored by the user."""
        try:
            raw = await self._run_gh(
                "api", f"/repos/{owner_repo}/issues/comments",
                "-f", "per_page=100",
                "--jq",
                ".[] | {body: .body, created_at: .created_at, "
                "login: .user.login, issue_url: .issue_url}",
            )
        except GitHubCLIError:
            return []

        chunks: list[TextChunk] = []
        username_lower = self.username.lower()

        for line in raw.strip().splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                comment = json.loads(line)
            except json.JSONDecodeError:
                continue

            if (comment.get("login") or "").lower() != username_lower:
                continue

            body = (comment.get("body") or "").strip()
            if len(body) < 20:
                continue

            # Extract issue number from URL
            issue_url = comment.get("issue_url", "")
            issue_num = issue_url.rstrip("/").split("/")[-1] if issue_url else "?"

            chunks.append(TextChunk(
                text=body,
                role="developer",
                timestamp=comment.get("created_at"),
                source_id=f"github:{owner_repo}:issue-comment:{issue_num}",
            ))

        return chunks

    async def parse_all(self) -> list[TextChunk]:
        """Discover repos if needed, then extract from each.

        If self.repos is None, auto-discovers top 3 repos by recent activity.
        """
        if self.repos is None:
            discovered = await self.discover_repos()
            repo_names = [r["name"] for r in discovered[:3]]
        else:
            repo_names = self.repos

        all_chunks: list[TextChunk] = []
        for repo_name in repo_names:
            repo_chunks = await self.extract_from_repo(repo_name)
            all_chunks.extend(repo_chunks)

        return all_chunks

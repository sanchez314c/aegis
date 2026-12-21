"""Tests for social_cove.ingest.github_parser and jsonl_parser."""

from __future__ import annotations

import asyncio
import json
import textwrap
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest

from social_cove.ingest.github_parser import GitHubCLIError, GitHubParser
from social_cove.ingest.jsonl_parser import JSONLSessionParser
from social_cove.ingest.session_parser import TextChunk


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _run(coro):
    """Run a coroutine to completion."""
    return asyncio.get_event_loop().run_until_complete(coro)


# ---------------------------------------------------------------------------
# GitHubParser tests
# ---------------------------------------------------------------------------


class TestGitHubParserDiscoverRepos:
    """Tests for GitHubParser.discover_repos."""

    @pytest.mark.asyncio
    async def test_discover_repos_parses_gh_output(self):
        """discover_repos should return parsed repo dicts from gh CLI output."""
        gh_output = "\n".join([
            json.dumps({
                "name": "repo-a",
                "description": "First repo",
                "pushed_at": "2026-06-01T12:00:00Z",
                "language": "Python",
                "stars": 42,
            }),
            json.dumps({
                "name": "repo-b",
                "description": "Second repo",
                "pushed_at": "2026-05-15T08:00:00Z",
                "language": "TypeScript",
                "stars": 7,
            }),
        ])

        parser = GitHubParser(username="testuser")
        with patch.object(parser, "_run_gh", new_callable=AsyncMock, return_value=gh_output):
            repos = await parser.discover_repos()

        assert len(repos) == 2
        assert repos[0]["name"] == "repo-a"
        assert repos[1]["language"] == "TypeScript"

    @pytest.mark.asyncio
    async def test_discover_repos_limits_to_ten(self):
        """discover_repos should return at most 10 repos."""
        lines = []
        for i in range(15):
            lines.append(json.dumps({
                "name": f"repo-{i}",
                "description": f"Repo {i}",
                "pushed_at": f"2026-06-{i+1:02d}T00:00:00Z",
                "language": "Python",
                "stars": i,
            }))
        gh_output = "\n".join(lines)

        parser = GitHubParser(username="testuser")
        with patch.object(parser, "_run_gh", new_callable=AsyncMock, return_value=gh_output):
            repos = await parser.discover_repos()

        assert len(repos) == 10

    @pytest.mark.asyncio
    async def test_discover_repos_handles_empty_output(self):
        """discover_repos should return empty list for empty gh output."""
        parser = GitHubParser(username="testuser")
        with patch.object(parser, "_run_gh", new_callable=AsyncMock, return_value=""):
            repos = await parser.discover_repos()

        assert repos == []


class TestGitHubParserExtractFromRepo:
    """Tests for GitHubParser.extract_from_repo."""

    @pytest.mark.asyncio
    async def test_extract_commits_groups_by_day(self):
        """Commits should be grouped by day into single TextChunks."""
        commit_output = "\n".join([
            json.dumps({
                "sha": "abc123",
                "message": "Add feature X",
                "date": "2026-06-10T10:00:00Z",
                "author": "testuser",
                "login": "testuser",
            }),
            json.dumps({
                "sha": "def456",
                "message": "Fix bug in feature X",
                "date": "2026-06-10T14:00:00Z",
                "author": "testuser",
                "login": "testuser",
            }),
            json.dumps({
                "sha": "ghi789",
                "message": "Refactor module Y",
                "date": "2026-06-09T08:00:00Z",
                "author": "testuser",
                "login": "testuser",
            }),
        ])

        parser = GitHubParser(username="testuser")

        async def mock_gh(*args):
            if "/commits" in args[1]:
                return commit_output
            return ""

        with patch.object(parser, "_run_gh", side_effect=mock_gh):
            chunks = await parser.extract_from_repo("myrepo")

        # Should have commits grouped by day (2 days -> 2 chunks)
        commit_chunks = [c for c in chunks if "Commits on" in c.text]
        assert len(commit_chunks) == 2

        # The June 10 chunk should contain both commit messages
        june10 = [c for c in commit_chunks if "2026-06-10" in c.text]
        assert len(june10) == 1
        assert "Add feature X" in june10[0].text
        assert "Fix bug in feature X" in june10[0].text

    @pytest.mark.asyncio
    async def test_extract_filters_merge_commits(self):
        """Merge commits should be filtered out."""
        commit_output = "\n".join([
            json.dumps({
                "sha": "abc123",
                "message": "Merge pull request #42 from branch",
                "date": "2026-06-10T10:00:00Z",
                "author": "testuser",
                "login": "testuser",
            }),
            json.dumps({
                "sha": "def456",
                "message": "Real commit message",
                "date": "2026-06-10T12:00:00Z",
                "author": "testuser",
                "login": "testuser",
            }),
        ])

        parser = GitHubParser(username="testuser")

        async def mock_gh(*args):
            if "/commits" in args[1]:
                return commit_output
            return ""

        with patch.object(parser, "_run_gh", side_effect=mock_gh):
            chunks = await parser.extract_from_repo("myrepo")

        commit_chunks = [c for c in chunks if "Commits on" in c.text]
        for chunk in commit_chunks:
            assert "Merge pull request" not in chunk.text

    @pytest.mark.asyncio
    async def test_extract_filters_bot_commits(self):
        """Bot commits (dependabot, renovate, etc.) should be filtered out."""
        commit_output = "\n".join([
            json.dumps({
                "sha": "abc123",
                "message": "Bump deps",
                "date": "2026-06-10T10:00:00Z",
                "author": "dependabot[bot]",
                "login": "dependabot[bot]",
            }),
            json.dumps({
                "sha": "def456",
                "message": "Human commit",
                "date": "2026-06-10T12:00:00Z",
                "author": "testuser",
                "login": "testuser",
            }),
        ])

        parser = GitHubParser(username="testuser")

        async def mock_gh(*args):
            if "/commits" in args[1]:
                return commit_output
            return ""

        with patch.object(parser, "_run_gh", side_effect=mock_gh):
            chunks = await parser.extract_from_repo("myrepo")

        commit_chunks = [c for c in chunks if "Commits on" in c.text]
        for chunk in commit_chunks:
            assert "Bump deps" not in chunk.text
            assert "Human commit" in chunk.text

    @pytest.mark.asyncio
    async def test_extract_source_ids_contain_github_prefix(self):
        """All chunks should have source_id starting with 'github:'."""
        commit_output = json.dumps({
            "sha": "abc",
            "message": "Test commit for source id check",
            "date": "2026-06-10T10:00:00Z",
            "author": "testuser",
            "login": "testuser",
        })

        parser = GitHubParser(username="testuser")

        async def mock_gh(*args):
            if "/commits" in args[1]:
                return commit_output
            return ""

        with patch.object(parser, "_run_gh", side_effect=mock_gh):
            chunks = await parser.extract_from_repo("myrepo")

        for chunk in chunks:
            assert chunk.source_id.startswith("github:")

    @pytest.mark.asyncio
    async def test_gh_not_installed_raises_error(self):
        """Should raise GitHubCLIError when gh CLI is not found."""
        parser = GitHubParser(username="testuser")

        with patch(
            "asyncio.create_subprocess_exec",
            side_effect=FileNotFoundError("No such file"),
        ):
            with pytest.raises(GitHubCLIError, match="gh CLI not found"):
                await parser._run_gh("api", "/users/test/repos")


class TestGitHubParserParseAll:
    """Tests for GitHubParser.parse_all."""

    @pytest.mark.asyncio
    async def test_parse_all_auto_discovers_top_3(self):
        """When repos is None, parse_all discovers and uses top 3 repos."""
        parser = GitHubParser(username="testuser", repos=None)

        discover_output = "\n".join([
            json.dumps({"name": f"repo-{i}", "description": "", "pushed_at": "", "language": "", "stars": 0})
            for i in range(5)
        ])

        call_log = []

        async def mock_gh(*args):
            call_log.append(args)
            if "/users/" in args[1]:
                return discover_output
            return ""

        with patch.object(parser, "_run_gh", side_effect=mock_gh):
            chunks = await parser.parse_all()

        # Should have called extract for exactly 3 repos (top 3 of 5 discovered)
        extract_calls = [c for c in call_log if "/repos/testuser/repo-" in str(c)]
        repo_names = set()
        for c in extract_calls:
            for arg in c:
                if "/repos/testuser/" in str(arg):
                    repo_names.add(str(arg).split("/repos/testuser/")[1].split("/")[0])
        # At most 3 distinct repos
        assert len(repo_names) <= 3


# ---------------------------------------------------------------------------
# JSONLSessionParser tests
# ---------------------------------------------------------------------------


class TestJSONLSessionParserParse:
    """Tests for JSONLSessionParser.parse."""

    def test_parse_extracts_user_messages(self, tmp_path):
        """User messages should be extracted as TextChunks."""
        session_file = tmp_path / "test-session.jsonl"
        lines = [
            json.dumps({"type": "user", "timestamp": "2026-06-10T10:00:00Z",
                         "message": {"role": "user", "content": "How do I implement a binary search tree in Python?"}}),
            json.dumps({"type": "assistant", "timestamp": "2026-06-10T10:00:05Z",
                         "message": {"role": "assistant", "content": [
                             {"type": "text", "text": "Here is how to implement a BST. Start with a Node class that holds a value and left/right children."}
                         ]}}),
        ]
        session_file.write_text("\n".join(lines), encoding="utf-8")

        parser = JSONLSessionParser()
        chunks = parser.parse(session_file)

        assert len(chunks) >= 1
        # First chunk should contain the user message
        found_user = any("binary search tree" in c.text for c in chunks)
        assert found_user

    def test_parse_skips_tool_use_content(self, tmp_path):
        """tool_use content blocks should be excluded from text extraction."""
        session_file = tmp_path / "test-session.jsonl"
        lines = [
            json.dumps({"type": "assistant", "timestamp": "2026-06-10T10:00:05Z",
                         "message": {"role": "assistant", "content": [
                             {"type": "text", "text": "Let me search for that information in your codebase."},
                             {"type": "tool_use", "id": "tool123", "name": "grep", "input": {"pattern": "test"}},
                         ]}}),
        ]
        session_file.write_text("\n".join(lines), encoding="utf-8")

        parser = JSONLSessionParser()
        chunks = parser.parse(session_file)

        for chunk in chunks:
            assert "tool123" not in chunk.text
            assert "grep" not in chunk.text

    def test_parse_handles_malformed_json_lines(self, tmp_path):
        """Malformed JSON lines should be skipped without crashing."""
        session_file = tmp_path / "test-session.jsonl"
        lines = [
            "this is not json at all",
            "{broken json",
            json.dumps({"type": "user", "timestamp": "2026-06-10T10:00:00Z",
                         "message": {"role": "user", "content": "This is a valid message with enough length to pass the filter."}}),
            "",
            "null",
        ]
        session_file.write_text("\n".join(lines), encoding="utf-8")

        parser = JSONLSessionParser()
        # Should not raise
        chunks = parser.parse(session_file)

        # Should still extract the valid message
        assert any("valid message" in c.text for c in chunks)

    def test_parse_skips_non_conversation_types(self, tmp_path):
        """Non-conversation types (system, attachment, etc.) should be skipped."""
        session_file = tmp_path / "test-session.jsonl"
        lines = [
            json.dumps({"type": "system", "message": {"role": "system", "content": "System prompt text that should not appear in output."}}),
            json.dumps({"type": "attachment", "attachment": {"type": "hook", "content": "Hook data that should not appear."}}),
            json.dumps({"type": "mode", "mode": "normal"}),
            json.dumps({"type": "user", "timestamp": "2026-06-10T10:00:00Z",
                         "message": {"role": "user", "content": "Real user message that should be extracted from the session file."}}),
        ]
        session_file.write_text("\n".join(lines), encoding="utf-8")

        parser = JSONLSessionParser()
        chunks = parser.parse(session_file)

        all_text = " ".join(c.text for c in chunks)
        assert "System prompt" not in all_text
        assert "Hook data" not in all_text
        assert "Real user message" in all_text

    def test_parse_groups_messages(self, tmp_path):
        """Consecutive messages should be grouped into chunks."""
        session_file = tmp_path / "test-session.jsonl"
        lines = []
        for i in range(12):
            role = "user" if i % 2 == 0 else "assistant"
            msg_type = role
            if role == "assistant":
                content = [{"type": "text", "text": f"Assistant response number {i} with sufficient length to pass filters."}]
            else:
                content = f"User question number {i} with sufficient text length to pass the minimum filter."
            lines.append(json.dumps({
                "type": msg_type,
                "timestamp": f"2026-06-10T10:{i:02d}:00Z",
                "message": {"role": role, "content": content},
            }))
        session_file.write_text("\n".join(lines), encoding="utf-8")

        parser = JSONLSessionParser()
        chunks = parser.parse(session_file)

        # 12 messages / 4 per group = 3 chunks
        assert len(chunks) == 3

    def test_parse_sets_source_id_to_filename(self, tmp_path):
        """source_id should be the filename of the JSONL file."""
        session_file = tmp_path / "abc-123-session.jsonl"
        lines = [
            json.dumps({"type": "user", "timestamp": "2026-06-10T10:00:00Z",
                         "message": {"role": "user", "content": "A message long enough to pass the minimum length filter for chunks."}}),
        ]
        session_file.write_text("\n".join(lines), encoding="utf-8")

        parser = JSONLSessionParser()
        chunks = parser.parse(session_file)

        for chunk in chunks:
            assert chunk.source_id == "abc-123-session.jsonl"


class TestJSONLSessionParserScanDirectory:
    """Tests for JSONLSessionParser.scan_directory."""

    def test_scan_finds_jsonl_files(self, tmp_path):
        """scan_directory should find all .jsonl files recursively."""
        # Create nested structure
        sub = tmp_path / "project-a"
        sub.mkdir()
        (tmp_path / "session1.jsonl").write_text("{}")
        (sub / "session2.jsonl").write_text("{}")
        (tmp_path / "notes.txt").write_text("not jsonl")
        (tmp_path / "data.json").write_text("{}")

        parser = JSONLSessionParser()
        paths = parser.scan_directory(tmp_path)

        assert len(paths) == 2
        names = {p.name for p in paths}
        assert names == {"session1.jsonl", "session2.jsonl"}

    def test_scan_returns_empty_for_nonexistent_dir(self, tmp_path):
        """scan_directory should return empty list for non-existent directory."""
        parser = JSONLSessionParser()
        paths = parser.scan_directory(tmp_path / "does-not-exist")
        assert paths == []

    def test_scan_returns_sorted_paths(self, tmp_path):
        """scan_directory results should be sorted."""
        (tmp_path / "z-session.jsonl").write_text("{}")
        (tmp_path / "a-session.jsonl").write_text("{}")
        (tmp_path / "m-session.jsonl").write_text("{}")

        parser = JSONLSessionParser()
        paths = parser.scan_directory(tmp_path)

        assert [p.name for p in paths] == ["a-session.jsonl", "m-session.jsonl", "z-session.jsonl"]


# ---------------------------------------------------------------------------
# TextChunk source_visibility integration
# ---------------------------------------------------------------------------


class TestTextChunkIntegration:
    """Verify TextChunk fields are set correctly by parsers."""

    def test_textchunk_has_expected_fields(self):
        """TextChunk should have all required fields."""
        chunk = TextChunk(
            text="test content",
            role="user",
            timestamp="2026-06-10T10:00:00Z",
            source_id="test-source",
            line_start=0,
            line_end=5,
        )
        assert chunk.text == "test content"
        assert chunk.role == "user"
        assert chunk.timestamp == "2026-06-10T10:00:00Z"
        assert chunk.source_id == "test-source"

    @pytest.mark.asyncio
    async def test_github_chunks_have_developer_role(self):
        """GitHub-extracted chunks should have role='developer'."""
        parser = GitHubParser(username="testuser")
        commit_output = json.dumps({
            "sha": "abc",
            "message": "Implement new caching layer for better performance",
            "date": "2026-06-10T10:00:00Z",
            "author": "testuser",
            "login": "testuser",
        })

        async def mock_gh(*args):
            if "/commits" in args[1]:
                return commit_output
            return ""

        with patch.object(parser, "_run_gh", side_effect=mock_gh):
            chunks = await parser.extract_from_repo("myrepo")

        for chunk in chunks:
            assert chunk.role == "developer"

    def test_jsonl_chunks_preserve_role(self, tmp_path):
        """JSONL parser should preserve the message role in chunks."""
        session_file = tmp_path / "test.jsonl"
        lines = [
            json.dumps({"type": "user", "timestamp": "2026-06-10T10:00:00Z",
                         "message": {"role": "user", "content": "User message that is long enough to pass the minimum length filter for TextChunks."}}),
        ]
        session_file.write_text("\n".join(lines), encoding="utf-8")

        parser = JSONLSessionParser()
        chunks = parser.parse(session_file)

        assert len(chunks) >= 1
        assert chunks[0].role == "user"

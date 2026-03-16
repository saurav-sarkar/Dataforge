"""
DFMiner — Git Service
Manages per-user Git workspaces for SQL query version control.
Uses git CLI subprocess (provider-agnostic, no gitpython dependency).
"""
import logging
import os
import re
import shutil
import subprocess
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

from fastapi import HTTPException
from sqlalchemy.orm import Session

from src.core.encryption import encrypt_value, decrypt_value
from src.models.git_config import DFMinerGitConfig
from src.schemas.git_config import (
    GitConfigCreate,
    GitConfigUpdate,
    GitConfigResponse,
    GitTestResponse,
    GitCommitRequest,
    GitCommitResponse,
    GitFileItem,
    GitFileListResponse,
    GitFileContentResponse,
    GitCommitHistoryItem,
    GitHistoryResponse,
    GitPullResponse,
)

logger = logging.getLogger(__name__)

GIT_WORKSPACES_ROOT = Path("/data/git-workspaces")
GIT_TIMEOUT = 30  # seconds

# Per-user locks to prevent concurrent git operations in the same workspace
_user_locks: dict[str, threading.Lock] = {}
_locks_lock = threading.Lock()


def _get_user_lock(user_id: str) -> threading.Lock:
    with _locks_lock:
        if user_id not in _user_locks:
            _user_locks[user_id] = threading.Lock()
        return _user_locks[user_id]


# ─── Provider Detection ─────────────────────────────────────────────────────

def _detect_provider(repo_url: str) -> str:
    url_lower = repo_url.lower()
    if "github.com" in url_lower or "github" in url_lower:
        return "github"
    if "gitlab" in url_lower:
        return "gitlab"
    if "bitbucket" in url_lower:
        return "bitbucket"
    return "github"  # default


def _build_auth_url(repo_url: str, pat: str, provider: str) -> str:
    """Build HTTPS URL with embedded PAT for git operations."""
    parsed = urlparse(repo_url)
    host = parsed.hostname or ""
    path = parsed.path

    if provider == "gitlab":
        return f"https://oauth2:{pat}@{host}{path}"
    elif provider == "bitbucket":
        return f"https://x-token-auth:{pat}@{host}{path}"
    else:
        # GitHub: https://{pat}@github.com/user/repo.git
        return f"https://{pat}@{host}{path}"


# ─── Git Subprocess ──────────────────────────────────────────────────────────

def _run_git(args: list[str], cwd: str | Path, timeout: int = GIT_TIMEOUT) -> subprocess.CompletedProcess:
    """Run a git command with safety defaults."""
    env = {
        **os.environ,
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_ASKPASS": "",
        "GIT_SSH_COMMAND": "",
    }
    try:
        result = subprocess.run(
            ["git"] + args,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=timeout,
            env=env,
        )
        return result
    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=504, detail="Git operation timed out")
    except FileNotFoundError:
        raise HTTPException(status_code=500, detail="Git is not installed in the container")


# ─── Service ─────────────────────────────────────────────────────────────────

class GitService:
    def __init__(self, db: Session):
        self.db = db

    def _workspace_path(self, user_id: str) -> Path:
        return GIT_WORKSPACES_ROOT / user_id

    def _get_config(self, user_id: str) -> DFMinerGitConfig:
        config = self.db.query(DFMinerGitConfig).filter(
            DFMinerGitConfig.user_id == user_id
        ).first()
        if not config:
            raise HTTPException(status_code=404, detail="Git configuration not found. Set up your repository first.")
        return config

    def _to_response(self, config: DFMinerGitConfig) -> GitConfigResponse:
        return GitConfigResponse(
            id=config.id,
            user_id=config.user_id,
            repo_url=config.repo_url,
            branch=config.branch,
            subfolder=config.subfolder or "",
            provider=config.provider,
            git_author_name=config.git_author_name,
            git_author_email=config.git_author_email,
            last_tested_at=config.last_tested_at,
            last_test_status=config.last_test_status,
            last_test_message=config.last_test_message,
            is_active=config.is_active,
            has_pat=bool(config.pat_encrypted),
            created_at=config.created_at,
            updated_at=config.updated_at,
        )

    # ─── CRUD ────────────────────────────────────────────────────────────────

    def create_config(self, data: GitConfigCreate, user_id: str) -> GitConfigResponse:
        existing = self.db.query(DFMinerGitConfig).filter(
            DFMinerGitConfig.user_id == user_id
        ).first()
        if existing:
            raise HTTPException(status_code=409, detail="Git config already exists. Use update instead.")

        provider = _detect_provider(data.repo_url)

        config = DFMinerGitConfig(
            user_id=user_id,
            repo_url=data.repo_url.strip(),
            branch=data.branch.strip() or "main",
            subfolder=(data.subfolder or "").strip(),
            provider=provider,
            pat_encrypted=encrypt_value(data.pat),
            git_author_name=data.git_author_name.strip(),
            git_author_email=data.git_author_email.strip(),
        )
        self.db.add(config)
        self.db.flush()
        return self._to_response(config)

    def get_config(self, user_id: str) -> GitConfigResponse:
        config = self._get_config(user_id)
        return self._to_response(config)

    def update_config(self, data: GitConfigUpdate, user_id: str) -> GitConfigResponse:
        config = self._get_config(user_id)
        update_data = data.model_dump(exclude_unset=True)

        if "pat" in update_data:
            pat = update_data.pop("pat")
            if pat:
                config.pat_encrypted = encrypt_value(pat)

        if "repo_url" in update_data:
            url = update_data["repo_url"].strip()
            config.repo_url = url
            config.provider = _detect_provider(url)
            del update_data["repo_url"]

        for key, value in update_data.items():
            if hasattr(config, key):
                setattr(config, key, value.strip() if isinstance(value, str) else value)

        self.db.flush()
        return self._to_response(config)

    def delete_config(self, user_id: str) -> None:
        config = self._get_config(user_id)
        self.db.delete(config)
        self.db.flush()

        # Clean up workspace directory
        workspace = self._workspace_path(user_id)
        if workspace.exists():
            shutil.rmtree(workspace, ignore_errors=True)
            logger.info("Removed git workspace for user %s", user_id)

    # ─── Test Connection ─────────────────────────────────────────────────────

    def test_connection(self, user_id: str) -> GitTestResponse:
        config = self._get_config(user_id)
        pat = decrypt_value(config.pat_encrypted)
        auth_url = _build_auth_url(config.repo_url, pat, config.provider)

        start = time.monotonic()
        result = _run_git(["ls-remote", auth_url], cwd="/tmp")
        duration_ms = int((time.monotonic() - start) * 1000)

        now = datetime.now(timezone.utc)
        if result.returncode == 0:
            config.last_tested_at = now
            config.last_test_status = "success"
            config.last_test_message = "Connection successful"
            self.db.flush()
            return GitTestResponse(success=True, message="Connection successful", duration_ms=duration_ms)
        else:
            error = result.stderr.strip() or "Unknown error"
            # Strip PAT from error messages
            error = re.sub(r'https://[^@]+@', 'https://***@', error)
            config.last_tested_at = now
            config.last_test_status = "failed"
            config.last_test_message = error[:500]
            self.db.flush()
            return GitTestResponse(success=False, message=error[:500], duration_ms=duration_ms)

    # ─── Clone / Ensure ──────────────────────────────────────────────────────

    def _ensure_cloned(self, user_id: str) -> Path:
        config = self._get_config(user_id)
        workspace = self._workspace_path(user_id)
        pat = decrypt_value(config.pat_encrypted)
        auth_url = _build_auth_url(config.repo_url, pat, config.provider)

        if not workspace.exists():
            workspace.mkdir(parents=True, exist_ok=True)
            result = _run_git(
                ["clone", "--branch", config.branch, "--single-branch", "--depth", "50", auth_url, "."],
                cwd=workspace,
                timeout=60,
            )
            if result.returncode != 0:
                error = re.sub(r'https://[^@]+@', 'https://***@', result.stderr.strip())
                shutil.rmtree(workspace, ignore_errors=True)
                raise HTTPException(status_code=400, detail=f"Clone failed: {error}")

            # Configure git user for this workspace
            _run_git(["config", "user.name", config.git_author_name], cwd=workspace)
            _run_git(["config", "user.email", config.git_author_email], cwd=workspace)
        else:
            # Verify .git exists
            if not (workspace / ".git").exists():
                shutil.rmtree(workspace, ignore_errors=True)
                return self._ensure_cloned(user_id)

        return workspace

    # ─── Commit & Push ───────────────────────────────────────────────────────

    def commit_and_push(self, data: GitCommitRequest, user_id: str) -> GitCommitResponse:
        config = self._get_config(user_id)
        lock = _get_user_lock(user_id)

        with lock:
            workspace = self._ensure_cloned(user_id)
            pat = decrypt_value(config.pat_encrypted)
            auth_url = _build_auth_url(config.repo_url, pat, config.provider)

            # Update remote URL (PAT may have changed)
            _run_git(["remote", "set-url", "origin", auth_url], cwd=workspace)

            # Pull rebase to catch up
            pull_result = _run_git(["pull", "--rebase", "origin", config.branch], cwd=workspace)
            if pull_result.returncode != 0:
                # If rebase fails, abort and reset
                _run_git(["rebase", "--abort"], cwd=workspace)
                logger.warning("Pull rebase failed for user %s: %s", user_id, pull_result.stderr)

            # Determine file path within repo
            subfolder = (config.subfolder or "").strip("/")
            filename = f"{data.filename}.sql"
            if subfolder:
                file_dir = workspace / subfolder
                file_dir.mkdir(parents=True, exist_ok=True)
                filepath = file_dir / filename
                relative_path = f"{subfolder}/{filename}"
            else:
                filepath = workspace / filename
                relative_path = filename

            # Write SQL file
            filepath.write_text(data.sql_text, encoding="utf-8")

            # Stage
            _run_git(["add", relative_path], cwd=workspace)

            # Check if there are changes to commit
            status = _run_git(["status", "--porcelain"], cwd=workspace)
            if not status.stdout.strip():
                return GitCommitResponse(
                    success=True,
                    commit_hash=None,
                    filename=filename,
                    message="No changes detected — file content is identical",
                    pushed=False,
                )

            # Commit
            commit_msg = data.commit_message or f"Update {filename} via DFMiner"
            commit_result = _run_git(["commit", "-m", commit_msg], cwd=workspace)
            if commit_result.returncode != 0:
                error = commit_result.stderr.strip()
                raise HTTPException(status_code=400, detail=f"Commit failed: {error}")

            # Get commit hash
            hash_result = _run_git(["rev-parse", "HEAD"], cwd=workspace)
            commit_hash = hash_result.stdout.strip()

            # Push
            push_result = _run_git(["push", "origin", config.branch], cwd=workspace)
            pushed = push_result.returncode == 0
            if not pushed:
                error = re.sub(r'https://[^@]+@', 'https://***@', push_result.stderr.strip())
                logger.warning("Push failed for user %s: %s", user_id, error)

            return GitCommitResponse(
                success=True,
                commit_hash=commit_hash,
                filename=filename,
                message=f"Committed {filename}" + (" and pushed" if pushed else " (push failed — will retry on next commit)"),
                pushed=pushed,
            )

    # ─── File Operations ─────────────────────────────────────────────────────

    def list_files(self, user_id: str) -> GitFileListResponse:
        config = self._get_config(user_id)
        lock = _get_user_lock(user_id)

        with lock:
            workspace = self._ensure_cloned(user_id)
            subfolder = (config.subfolder or "").strip("/")

            # Use git ls-tree to list files
            tree_path = subfolder if subfolder else "."
            result = _run_git(
                ["ls-tree", "-r", "--name-only", "HEAD", tree_path],
                cwd=workspace,
            )

            files: list[GitFileItem] = []
            if result.returncode == 0:
                for line in result.stdout.strip().splitlines():
                    if not line.endswith(".sql"):
                        continue
                    full_path = line.strip()
                    file_abs = workspace / full_path
                    size = file_abs.stat().st_size if file_abs.exists() else 0
                    filename = Path(full_path).name
                    files.append(GitFileItem(
                        filename=filename,
                        path=full_path,
                        size_bytes=size,
                    ))

            return GitFileListResponse(
                files=sorted(files, key=lambda f: f.filename.lower()),
                total=len(files),
                branch=config.branch,
                subfolder=subfolder or None,
            )

    def get_file_content(self, filepath: str, user_id: str) -> GitFileContentResponse:
        config = self._get_config(user_id)
        lock = _get_user_lock(user_id)

        with lock:
            workspace = self._ensure_cloned(user_id)

            # Validate path (prevent traversal)
            resolved = (workspace / filepath).resolve()
            if not str(resolved).startswith(str(workspace.resolve())):
                raise HTTPException(status_code=400, detail="Invalid file path")

            if not resolved.exists():
                raise HTTPException(status_code=404, detail=f"File not found: {filepath}")

            sql_text = resolved.read_text(encoding="utf-8")

            # Get last commit info for this file
            log_result = _run_git(
                ["log", "-1", "--format=%H|%s|%aI", "--", filepath],
                cwd=workspace,
            )
            commit_hash = None
            commit_message = None
            commit_date = None
            if log_result.returncode == 0 and log_result.stdout.strip():
                parts = log_result.stdout.strip().split("|", 2)
                if len(parts) >= 3:
                    commit_hash = parts[0]
                    commit_message = parts[1]
                    commit_date = parts[2]

            return GitFileContentResponse(
                filename=Path(filepath).name,
                path=filepath,
                sql_text=sql_text,
                last_commit_hash=commit_hash,
                last_commit_message=commit_message,
                last_commit_date=commit_date,
            )

    # ─── History ─────────────────────────────────────────────────────────────

    def get_history(self, user_id: str, filepath: str | None = None, limit: int = 20) -> GitHistoryResponse:
        lock = _get_user_lock(user_id)

        with lock:
            workspace = self._ensure_cloned(user_id)

            args = ["log", f"-{limit}", "--format=%H|%h|%s|%an|%ae|%aI"]
            if filepath:
                args.extend(["--", filepath])

            result = _run_git(args, cwd=workspace)
            commits: list[GitCommitHistoryItem] = []

            if result.returncode == 0 and result.stdout.strip():
                for line in result.stdout.strip().splitlines():
                    parts = line.split("|", 5)
                    if len(parts) >= 6:
                        commits.append(GitCommitHistoryItem(
                            commit_hash=parts[0],
                            short_hash=parts[1],
                            message=parts[2],
                            author_name=parts[3],
                            author_email=parts[4],
                            date=parts[5],
                        ))

            return GitHistoryResponse(commits=commits, total=len(commits))

    # ─── Pull ────────────────────────────────────────────────────────────────

    def pull(self, user_id: str) -> GitPullResponse:
        config = self._get_config(user_id)
        lock = _get_user_lock(user_id)

        with lock:
            workspace = self._ensure_cloned(user_id)
            pat = decrypt_value(config.pat_encrypted)
            auth_url = _build_auth_url(config.repo_url, pat, config.provider)

            # Update remote URL
            _run_git(["remote", "set-url", "origin", auth_url], cwd=workspace)

            # Count commits before pull
            before = _run_git(["rev-parse", "HEAD"], cwd=workspace)
            before_hash = before.stdout.strip() if before.returncode == 0 else ""

            result = _run_git(["pull", "--ff-only", "origin", config.branch], cwd=workspace)

            if result.returncode != 0:
                error = re.sub(r'https://[^@]+@', 'https://***@', result.stderr.strip())
                return GitPullResponse(
                    success=False,
                    message=f"Pull failed: {error}",
                )

            # Count new commits
            after = _run_git(["rev-parse", "HEAD"], cwd=workspace)
            after_hash = after.stdout.strip() if after.returncode == 0 else ""

            new_commits = 0
            files_changed = 0
            if before_hash and after_hash and before_hash != after_hash:
                count_result = _run_git(
                    ["rev-list", "--count", f"{before_hash}..{after_hash}"],
                    cwd=workspace,
                )
                if count_result.returncode == 0:
                    new_commits = int(count_result.stdout.strip() or "0")

                diff_result = _run_git(
                    ["diff", "--name-only", before_hash, after_hash],
                    cwd=workspace,
                )
                if diff_result.returncode == 0:
                    files_changed = len([l for l in diff_result.stdout.strip().splitlines() if l])

            message = "Already up to date" if new_commits == 0 else f"Pulled {new_commits} new commit(s)"
            return GitPullResponse(
                success=True,
                message=message,
                new_commits=new_commits,
                files_changed=files_changed,
            )

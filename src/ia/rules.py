"""Rule definitions for the internal-audit scanner."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import re


class Status(str, Enum):
    PASS = "PASS"
    WARN = "WARN"
    FAIL = "FAIL"


@dataclass(frozen=True)
class RulePattern:
    pattern: re.Pattern[str]
    label: str


TELEMETRY_PATTERNS = (
    RulePattern(re.compile(r"\bposthog\b", re.IGNORECASE), "posthog"),
    RulePattern(re.compile(r"\bmixpanel\b", re.IGNORECASE), "mixpanel"),
    RulePattern(re.compile(r"\bsegment\b", re.IGNORECASE), "segment"),
    RulePattern(re.compile(r"\bamplitude\b", re.IGNORECASE), "amplitude"),
    RulePattern(re.compile(r"\bgoogle-analytics\b", re.IGNORECASE), "google-analytics"),
    RulePattern(re.compile(r"\bga4\b", re.IGNORECASE), "ga4"),
    RulePattern(re.compile(r"\bfirebase(?:[\s._-]+analytics)?\b", re.IGNORECASE), "firebase analytics"),
)

NETWORK_PATTERNS = (
    RulePattern(re.compile(r"\brequests\b", re.IGNORECASE), "requests"),
    RulePattern(re.compile(r"\bhttpx\b", re.IGNORECASE), "httpx"),
    RulePattern(re.compile(r"\baiohttp\b", re.IGNORECASE), "aiohttp"),
    RulePattern(re.compile(r"\bfetch\s*\(", re.IGNORECASE), "fetch"),
    RulePattern(re.compile(r"\baxios\b", re.IGNORECASE), "axios"),
    RulePattern(re.compile(r"\burllib\b", re.IGNORECASE), "urllib"),
    RulePattern(re.compile(r"\bwebsockets?\b", re.IGNORECASE), "websockets"),
)

NETWORK_INTENT_PATTERNS = (
    re.compile(r"https?://", re.IGNORECASE),
    re.compile(r"wss?://", re.IGNORECASE),
    re.compile(r"\bbase_?url\b", re.IGNORECASE),
    re.compile(r"\bendpoint\b", re.IGNORECASE),
    re.compile(r"\bapi[_-]?key\b", re.IGNORECASE),
    re.compile(r"\bclient\.(get|post|put|patch|delete)\b", re.IGNORECASE),
)

SHELL_PATTERNS = (
    RulePattern(re.compile(r"\bsubprocess\b", re.IGNORECASE), "subprocess"),
    RulePattern(re.compile(r"\bos\.system\s*\(", re.IGNORECASE), "os.system"),
    RulePattern(re.compile(r"\bexec\s*\(", re.IGNORECASE), "exec"),
    RulePattern(re.compile(r"\bchild_process\b", re.IGNORECASE), "child_process"),
    RulePattern(re.compile(r"\bspawn\s*\(", re.IGNORECASE), "spawn"),
    RulePattern(re.compile(r"\bshell\s*=\s*True\b", re.IGNORECASE), "shell=True"),
)

DESTRUCTIVE_FS_PATTERNS = (
    RulePattern(re.compile(r"\bunlink\s*\(", re.IGNORECASE), "unlink"),
    RulePattern(re.compile(r"\brmdir\s*\(", re.IGNORECASE), "rmdir"),
    RulePattern(re.compile(r"\bshutil\.rmtree\s*\(", re.IGNORECASE), "shutil.rmtree"),
    RulePattern(re.compile(r"\bos\.remove\s*\(", re.IGNORECASE), "os.remove"),
    RulePattern(re.compile(r"\bfs\.rm\s*\(", re.IGNORECASE), "fs.rm"),
    RulePattern(re.compile(r"\bfs\.unlink\s*\(", re.IGNORECASE), "fs.unlink"),
)

IGNORED_DIR_NAMES = {
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "dist",
    "build",
    "__pycache__",
}

SCANNABLE_EXTENSIONS = {
    ".bat",
    ".cjs",
    ".cfg",
    ".conf",
    ".cs",
    ".env",
    ".go",
    ".ini",
    ".java",
    ".js",
    ".json",
    ".jsx",
    ".kt",
    ".kts",
    ".mjs",
    ".php",
    ".ps1",
    ".py",
    ".rb",
    ".rs",
    ".sh",
    ".toml",
    ".ts",
    ".tsx",
    ".txt",
    ".yaml",
    ".yml",
}

SCANNABLE_FILENAMES = {
    "dockerfile",
    "makefile",
    "package-lock.json",
    "package.json",
    "poetry.lock",
    "pyproject.toml",
    "requirements.txt",
}

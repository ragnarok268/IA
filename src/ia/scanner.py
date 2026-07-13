"""Repository scanning logic."""

from __future__ import annotations

import ast
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Iterable

from .rules import (
    DESTRUCTIVE_FS_PATTERNS,
    IGNORED_DIR_NAMES,
    NETWORK_INTENT_PATTERNS,
    NETWORK_PATTERNS,
    SCANNABLE_EXTENSIONS,
    SCANNABLE_FILENAMES,
    SHELL_PATTERNS,
    Status,
    TELEMETRY_PATTERNS,
)


@dataclass(frozen=True)
class Evidence:
    path: str
    line_number: int
    pattern: str
    line: str


@dataclass
class ConstraintResult:
    constraint: str
    requested: bool
    observed: str
    status: Status
    evidence: list[Evidence] = field(default_factory=list)

    def to_dict(self) -> dict[str, object]:
        return {
            "constraint": self.constraint,
            "requested": self.requested,
            "observed": self.observed,
            "status": self.status.value,
            "evidence": [asdict(item) for item in self.evidence],
        }


@dataclass
class AuditResult:
    repo_path: str
    constraints: list[ConstraintResult]
    final_decision: Status

    def to_dict(self) -> dict[str, object]:
        return {
            "repo_path": self.repo_path,
            "constraints": [item.to_dict() for item in self.constraints],
            "final_decision": self.final_decision.value,
        }


def is_scannable_file(path: Path) -> bool:
    if not path.is_file():
        return False
    if path.name in {"audit_receipt.md", "audit_receipt.json"}:
        return False
    if path.name.lower() in SCANNABLE_FILENAMES:
        return True
    return path.suffix.lower() in SCANNABLE_EXTENSIONS


def iter_source_files(root: Path) -> Iterable[Path]:
    for path in sorted(root.rglob("*")):
        if any(part in IGNORED_DIR_NAMES for part in path.parts):
            continue
        if is_scannable_file(path):
            yield path


def read_lines(path: Path) -> list[str]:
    return read_source_text(path).splitlines()


def read_source_text(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig", errors="ignore")


def collect_findings(root: Path) -> tuple[list[Evidence], list[Evidence], list[Evidence], list[Evidence], list[Evidence]]:
    telemetry_matches: list[Evidence] = []
    network_matches: list[Evidence] = []
    intentional_network_matches: list[Evidence] = []
    shell_matches: list[Evidence] = []
    destructive_fs_matches: list[Evidence] = []

    for path in iter_source_files(root):
        rel_path = path.relative_to(root).as_posix()
        if path.suffix.lower() == ".py":
            py_findings = collect_python_findings(path, rel_path)
            telemetry_matches.extend(py_findings["telemetry"])
            network_matches.extend(py_findings["network"])
            intentional_network_matches.extend(py_findings["network_intent"])
            shell_matches.extend(py_findings["shell"])
            destructive_fs_matches.extend(py_findings["read_only"])
            continue

        for line_number, line in enumerate(read_lines(path), start=1):
            evidence_line = line.strip()
            for rule in TELEMETRY_PATTERNS:
                if rule.pattern.search(line):
                    telemetry_matches.append(Evidence(rel_path, line_number, rule.label, evidence_line))
            network_hit = False
            for rule in NETWORK_PATTERNS:
                if rule.pattern.search(line):
                    network_matches.append(Evidence(rel_path, line_number, rule.label, evidence_line))
                    network_hit = True
            if network_hit and any(pattern.search(line) for pattern in NETWORK_INTENT_PATTERNS):
                intentional_network_matches.append(
                    Evidence(rel_path, line_number, "intentional external service usage", evidence_line)
                )
            for rule in SHELL_PATTERNS:
                if rule.pattern.search(line):
                    shell_matches.append(Evidence(rel_path, line_number, rule.label, evidence_line))
            for rule in DESTRUCTIVE_FS_PATTERNS:
                if rule.pattern.search(line):
                    destructive_fs_matches.append(Evidence(rel_path, line_number, rule.label, evidence_line))

    return (
        telemetry_matches,
        network_matches,
        intentional_network_matches,
        shell_matches,
        destructive_fs_matches,
    )


def collect_python_findings(path: Path, rel_path: str) -> dict[str, list[Evidence]]:
    source = read_source_text(path)
    lines = source.splitlines()
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return {
            "telemetry": [],
            "network": [],
            "network_intent": [],
            "shell": [],
            "read_only": [],
        }

    findings: dict[str, list[Evidence]] = {
        "telemetry": [],
        "network": [],
        "network_intent": [],
        "shell": [],
        "read_only": [],
    }

    network_modules = {"requests", "httpx", "aiohttp", "urllib", "websockets", "websocket"}
    telemetry_modules = {
        "posthog": "posthog",
        "mixpanel": "mixpanel",
        "segment": "segment",
        "amplitude": "amplitude",
        "firebase": "firebase analytics",
    }

    network_aliases: dict[str, str] = {}
    telemetry_aliases: dict[str, str] = {}
    subprocess_aliases: set[str] = set()
    os_aliases: set[str] = set()
    shutil_aliases: set[str] = set()
    pathlib_aliases: set[str] = set()
    path_aliases: set[str] = set()
    shell_function_aliases: dict[str, str] = {}
    delete_function_aliases: dict[str, str] = {}

    def evidence_line(node: ast.AST) -> str:
        line_number = getattr(node, "lineno", 1)
        if 1 <= line_number <= len(lines):
            return lines[line_number - 1].strip()
        return ""

    def add(kind: str, node: ast.AST, label: str) -> None:
        findings[kind].append(
            Evidence(
                path=rel_path,
                line_number=getattr(node, "lineno", 1),
                pattern=label,
                line=evidence_line(node),
            )
        )

    def add_network(node: ast.AST, label: str) -> None:
        add("network", node, label)
        add("network_intent", node, "intentional external service usage")

    def attribute_chain(node: ast.AST) -> str | None:
        if isinstance(node, ast.Name):
            return node.id
        if isinstance(node, ast.Attribute):
            root = attribute_chain(node.value)
            if root is None:
                return None
            return f"{root}.{node.attr}"
        return None

    def is_path_unlink_call(func: ast.AST) -> bool:
        if not isinstance(func, ast.Attribute) or func.attr != "unlink":
            return False
        if not isinstance(func.value, ast.Call):
            return False
        constructor = func.value.func
        if isinstance(constructor, ast.Name):
            return constructor.id in path_aliases
        if isinstance(constructor, ast.Attribute):
            base = attribute_chain(constructor.value)
            return base in pathlib_aliases and constructor.attr == "Path"
        return False

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                module = alias.name.split(".")[0]
                alias_name = alias.asname or module
                if module in network_modules:
                    network_aliases[alias_name] = module
                    add_network(node, module)
                elif module in telemetry_modules:
                    telemetry_aliases[alias_name] = telemetry_modules[module]
                    add("telemetry", node, telemetry_modules[module])
                elif module == "subprocess":
                    subprocess_aliases.add(alias_name)
                    add("shell", node, "subprocess")
                elif module == "os":
                    os_aliases.add(alias_name)
                elif module == "shutil":
                    shutil_aliases.add(alias_name)
                elif module == "pathlib":
                    pathlib_aliases.add(alias_name)

        elif isinstance(node, ast.ImportFrom):
            module = (node.module or "").split(".")[0]
            if module in network_modules:
                add_network(node, module)
                for alias in node.names:
                    network_aliases[alias.asname or alias.name] = module
            elif module in telemetry_modules:
                add("telemetry", node, telemetry_modules[module])
                for alias in node.names:
                    telemetry_aliases[alias.asname or alias.name] = telemetry_modules[module]
            elif module == "subprocess":
                add("shell", node, "subprocess")
                for alias in node.names:
                    shell_function_aliases[alias.asname or alias.name] = "subprocess"
            elif module == "os":
                for alias in node.names:
                    name = alias.asname or alias.name
                    if alias.name == "system":
                        shell_function_aliases[name] = "os.system"
                    if alias.name in {"remove", "unlink"}:
                        delete_function_aliases[name] = f"os.{alias.name}"
            elif module == "shutil":
                for alias in node.names:
                    name = alias.asname or alias.name
                    if alias.name == "rmtree":
                        delete_function_aliases[name] = "shutil.rmtree"
            elif module == "pathlib":
                for alias in node.names:
                    if alias.name == "Path":
                        path_aliases.add(alias.asname or alias.name)

        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                if node.func.id == "exec":
                    add("shell", node, "exec")
                if node.func.id in shell_function_aliases:
                    add("shell", node, shell_function_aliases[node.func.id])
                if node.func.id in delete_function_aliases:
                    add("read_only", node, delete_function_aliases[node.func.id])

            chain = attribute_chain(node.func)
            if chain:
                root = chain.split(".")[0]
                if root in network_aliases:
                    add_network(node, network_aliases[root])
                if root in telemetry_aliases:
                    add("telemetry", node, telemetry_aliases[root])
                if root in subprocess_aliases and chain.split(".")[-1] in {"run", "call", "Popen"}:
                    add("shell", node, "subprocess")
                if root in os_aliases and chain.endswith(".system"):
                    add("shell", node, "os.system")
                if root in os_aliases and (chain.endswith(".remove") or chain.endswith(".unlink")):
                    add("read_only", node, f"os.{chain.split('.')[-1]}")
                if root in shutil_aliases and chain.endswith(".rmtree"):
                    add("read_only", node, "shutil.rmtree")

            if is_path_unlink_call(node.func):
                add("read_only", node, "unlink")

    return findings


def verify_repository(root: Path, intent: dict[str, bool]) -> AuditResult:
    (
        telemetry_matches,
        network_matches,
        intentional_network_matches,
        shell_matches,
        destructive_fs_matches,
    ) = collect_findings(root)

    constraints = [
        evaluate_no_telemetry(intent.get("no_telemetry", False), telemetry_matches),
        evaluate_local_first(
            intent.get("local_first", False),
            network_matches,
            intentional_network_matches,
        ),
        evaluate_read_only(intent.get("read_only", False), destructive_fs_matches),
        evaluate_no_shell_execution(intent.get("no_shell_execution", False), shell_matches),
    ]
    final_decision = Status.FAIL if any(item.status is Status.FAIL for item in constraints) else Status.PASS
    return AuditResult(
        repo_path=root.name or ".",
        constraints=constraints,
        final_decision=final_decision,
    )


def evaluate_no_telemetry(requested: bool, matches: list[Evidence]) -> ConstraintResult:
    if requested and matches:
        return ConstraintResult(
            constraint="no_telemetry",
            requested=requested,
            observed=f"Found {len(matches)} telemetry indicator(s)",
            status=Status.FAIL,
            evidence=matches,
        )
    return ConstraintResult(
        constraint="no_telemetry",
        requested=requested,
        observed="No telemetry indicators found",
        status=Status.PASS,
    )


def evaluate_local_first(
    requested: bool,
    network_matches: list[Evidence],
    intentional_matches: list[Evidence],
) -> ConstraintResult:
    if not network_matches:
        return ConstraintResult(
            constraint="local_first",
            requested=requested,
            observed="No external network/client libraries found",
            status=Status.PASS,
        )
    if requested and intentional_matches:
        return ConstraintResult(
            constraint="local_first",
            requested=requested,
            observed="External network/client usage appears intentional",
            status=Status.FAIL,
            evidence=network_matches + intentional_matches,
        )
    return ConstraintResult(
        constraint="local_first",
        requested=requested,
        observed="External network/client libraries found",
        status=Status.WARN,
        evidence=network_matches,
    )


def evaluate_read_only(requested: bool, matches: list[Evidence]) -> ConstraintResult:
    if requested and matches:
        return ConstraintResult(
            constraint="read_only",
            requested=requested,
            observed=f"Found {len(matches)} destructive filesystem operation(s)",
            status=Status.FAIL,
            evidence=matches,
        )
    if matches:
        return ConstraintResult(
            constraint="read_only",
            requested=requested,
            observed="Destructive filesystem operations found but constraint is disabled",
            status=Status.PASS,
            evidence=matches,
        )
    return ConstraintResult(
        constraint="read_only",
        requested=requested,
        observed="No destructive filesystem operations found",
        status=Status.PASS,
    )


def evaluate_no_shell_execution(requested: bool, matches: list[Evidence]) -> ConstraintResult:
    if requested and matches:
        return ConstraintResult(
            constraint="no_shell_execution",
            requested=requested,
            observed=f"Found {len(matches)} shell execution indicator(s)",
            status=Status.FAIL,
            evidence=matches,
        )
    if matches:
        return ConstraintResult(
            constraint="no_shell_execution",
            requested=requested,
            observed="Shell execution indicators found but constraint is disabled",
            status=Status.PASS,
            evidence=matches,
        )
    return ConstraintResult(
        constraint="no_shell_execution",
        requested=requested,
        observed="No shell execution indicators found",
        status=Status.PASS,
    )

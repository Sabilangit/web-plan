"""Local security controls for Web Plan Studio."""

from __future__ import annotations

import hashlib
import hmac
import ipaddress
import os
import re
import secrets
import stat
import sys
from pathlib import Path, PurePosixPath
from typing import Iterable, Optional, Sequence
from urllib.parse import urlparse

from fastapi import HTTPException

_SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from web_plan_integrity import _is_reparse_point  # noqa: E402
from web_plan_validator import SECRET_INDICATOR_PATTERNS, SECRET_PATTERNS  # noqa: E402


LOOPBACK_HOSTNAMES = {"127.0.0.1", "localhost", "::1", "[::1]"}
SAFE_PROJECT_SLUG_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")
SAFE_HANDOFF_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")
WINDOWS_RESERVED_NAMES = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *{f"COM{i}" for i in range(1, 10)},
    *{f"LPT{i}" for i in range(1, 10)},
}


class StudioSecurityError(Exception):
    """Raised when a security policy check rejects an input or operation."""


def generate_token(nbytes: int = 32) -> str:
    return secrets.token_urlsafe(nbytes)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def verify_token(candidate: Optional[str], expected: Optional[str]) -> bool:
    if not candidate or not expected:
        return False
    return hmac.compare_digest(candidate.encode("utf-8"), expected.encode("utf-8"))


def verify_token_hash(candidate: Optional[str], expected_hash: Optional[str]) -> bool:
    if not candidate or not expected_hash:
        return False
    return hmac.compare_digest(hash_token(candidate), expected_hash)


def is_loopback_host(host: str) -> bool:
    clean = host.strip().lower()
    if clean in LOOPBACK_HOSTNAMES:
        return True
    try:
        return ipaddress.ip_address(clean.strip("[]")).is_loopback
    except ValueError:
        return False


def validate_bind_host(
    host: str, allow_lan: bool = False, i_understand_lan_risk: bool = False
) -> str:
    if is_loopback_host(host):
        return host
    if allow_lan and i_understand_lan_risk:
        return host
    raise StudioSecurityError(
        "Server hanya diizinkan bind ke localhost (127.0.0.1) secara default. "
        "Gunakan --allow-lan dan --i-understand-lan-risk secara bersamaan jika benar-benar diperlukan."
    )


def parse_host_header(host_header: Optional[str]) -> Optional[str]:
    if not host_header:
        return None
    raw = host_header.strip()
    if raw.startswith("["):
        end = raw.find("]")
        if end == -1:
            return None
        return raw[: end + 1].lower()
    if ":" in raw:
        hostname, port_str = raw.rsplit(":", 1)
        if not port_str.isdigit():
            return None
        return hostname.lower()
    return raw.lower()


def is_allowed_host_header(
    host_header: Optional[str], bound_host: str = "127.0.0.1", allow_lan: bool = False
) -> bool:
    hostname = parse_host_header(host_header)
    if not hostname:
        return False
    if hostname in LOOPBACK_HOSTNAMES:
        return True
    if allow_lan and hostname == bound_host.lower():
        return True
    return False


def is_allowed_origin(
    origin: Optional[str],
    server_port: int,
    allow_lan: bool = False,
    dev_origins: Sequence[str] = (),
) -> bool:
    if not origin:
        return True
    if origin == "null":
        return False
    try:
        parsed = urlparse(origin)
    except ValueError:
        return False
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return False
    hostname = parsed.hostname.lower()
    if origin in dev_origins:
        return True
    if not allow_lan and hostname not in ("127.0.0.1", "localhost", "::1"):
        return False
    if parsed.port is not None and server_port > 0:
        allowed_ports = {server_port, 5173}
        if parsed.port not in allowed_ports:
            return False
    return True


def validate_project_slug(slug: str) -> str:
    if not isinstance(slug, str) or not SAFE_PROJECT_SLUG_RE.fullmatch(slug):
        raise StudioSecurityError(
            "Nama folder proyek hanya boleh memakai huruf, angka, '-' atau '_', dan diawali huruf/angka."
        )
    if slug.upper() in WINDOWS_RESERVED_NAMES:
        raise StudioSecurityError("Nama folder proyek memakai nama sistem terlarang.")
    return slug


def validate_handoff_folder_name(name: str) -> str:
    if not isinstance(name, str) or not SAFE_HANDOFF_NAME_RE.fullmatch(name):
        raise StudioSecurityError(
            "Nama folder handoff hanya boleh memakai huruf, angka, '.', '-' atau '_'."
        )
    if name in (".", "..") or name.split(".")[0].upper() in WINDOWS_RESERVED_NAMES:
        raise StudioSecurityError("Nama folder handoff tidak diizinkan.")
    return name


def check_no_reparse_ancestors(root: Path, target: Path) -> None:
    """Verify root and every existing segment up to target is a real non-reparse entry."""
    root_abs = Path(os.path.abspath(root))
    target_abs = Path(os.path.abspath(target))
    try:
        rel = target_abs.relative_to(root_abs)
    except ValueError as error:
        raise StudioSecurityError("Path berada di luar workspace yang diizinkan.") from error

    try:
        root_info = root_abs.lstat()
    except OSError as error:
        raise StudioSecurityError("Workspace root tidak dapat diverifikasi.") from error
    if not stat.S_ISDIR(root_info.st_mode) or _is_reparse_point(root_abs, root_info):
        raise StudioSecurityError("Workspace root bukan direktori fisik yang aman.")

    current = root_abs
    for part in rel.parts:
        current = current / part
        try:
            info = current.lstat()
        except FileNotFoundError:
            break
        except OSError as error:
            raise StudioSecurityError("Path tidak dapat diperiksa secara aman.") from error
        if _is_reparse_point(current, info):
            raise StudioSecurityError("Symlink atau reparse point tidak diizinkan dalam workspace.")


def safe_resolve_within(base_dir: Path, relative_path: str) -> Path:
    """Resolve a user-supplied relative path safely inside base_dir without traversal or symlinks."""
    if not isinstance(relative_path, str) or not relative_path.strip():
        raise StudioSecurityError("Path relatif tidak boleh kosong.")
    if "\x00" in relative_path or "\\" in relative_path:
        raise StudioSecurityError("Path mengandung karakter terlarang.")
    if relative_path.startswith("/") or re.match(r"^[A-Za-z]:", relative_path):
        raise StudioSecurityError("Path absolut tidak diizinkan.")

    posix = PurePosixPath(relative_path)
    parts = posix.parts
    if not parts or any(part in ("", ".", "..") for part in parts):
        raise StudioSecurityError("Path traversal tidak diizinkan.")
    for part in parts:
        stem = part.split(".")[0].upper()
        if stem in WINDOWS_RESERVED_NAMES:
            raise StudioSecurityError("Path mengandung nama device terlarang.")

    base_abs = Path(os.path.abspath(base_dir))
    candidate = base_abs.joinpath(*parts)
    try:
        candidate.relative_to(base_abs)
    except ValueError as error:
        raise StudioSecurityError("Path keluar dari batas workspace.") from error

    check_no_reparse_ancestors(base_abs, candidate)
    resolved_base = base_abs.resolve(strict=True)
    if candidate.exists():
        resolved_target = candidate.resolve(strict=True)
    else:
        parent = candidate.parent
        while not parent.exists() and parent != base_abs:
            parent = parent.parent
        resolved_parent = parent.resolve(strict=True)
        try:
            resolved_parent.relative_to(resolved_base)
        except ValueError as error:
            raise StudioSecurityError("Parent path keluar dari workspace yang diizinkan.") from error
        resolved_target = resolved_base.joinpath(*parts)

    try:
        resolved_target.relative_to(resolved_base)
    except ValueError as error:
        raise StudioSecurityError("Resolved path keluar dari workspace yang diizinkan.") from error
    return resolved_target


def detect_high_confidence_secrets(content: str) -> list[str]:
    """Return rule names for any high-confidence secret found in text."""
    from web_plan_validator import PLACEHOLDER_SECRET_RE

    hits: list[str] = []
    for rule_name, pattern in SECRET_PATTERNS:
        for match in pattern.finditer(content):
            if rule_name == "credential-assignment":
                candidate = next((group for group in match.groups() if group), "")
                if PLACEHOLDER_SECRET_RE.search(candidate):
                    continue
            if rule_name not in hits:
                hits.append(rule_name)
    return hits


def redact_secrets(text: str, extra_secrets: Iterable[Optional[str]] = ()) -> str:
    """Redact configured secret patterns and active runtime tokens from logs/messages."""
    if not text:
        return text
    sanitized = text
    for secret_val in extra_secrets:
        if secret_val and len(secret_val) >= 8:
            sanitized = sanitized.replace(secret_val, "[redacted-token]")
    for rule_name, pattern in SECRET_PATTERNS:
        def _replacer(match: re.Match[str], rn: str = rule_name) -> str:
            if rn == "credential-assignment":
                secret = next((group for group in match.groups() if group), "")
                if secret:
                    return match.group(0).replace(secret, "[redacted]")
            return "[redacted]"

        sanitized = pattern.sub(_replacer, sanitized)
    for _, pattern in SECRET_INDICATOR_PATTERNS:
        sanitized = pattern.sub("[redacted]", sanitized)
    return sanitized


def validate_subprocess_argv(
    executable: str,
    args: Sequence[str],
    allowed_executables: Sequence[str],
) -> list[str]:
    """Ensure subprocess arguments are validated, shell-free, and free of control characters."""
    if not executable:
        raise StudioSecurityError("Executable agent kosong.")
    exe_path = Path(executable)
    exe_name = exe_path.name.lower()
    allowed_lower = {item.lower() for item in allowed_executables}
    if exe_name not in allowed_lower and str(exe_path).lower() not in allowed_lower:
        raise StudioSecurityError(f"Executable '{exe_name}' tidak ada dalam daftar agent yang diizinkan.")
    if not exe_path.is_file():
        raise StudioSecurityError("Executable agent tidak ditemukan di disk.")
    cleaned = [str(exe_path)]
    for arg in args:
        if not isinstance(arg, str):
            raise StudioSecurityError("Argumen subprocess harus berupa string.")
        if "\x00" in arg or "\r" in arg or "\n" in arg:
            raise StudioSecurityError("Argumen subprocess mengandung karakter kontrol tidak aman.")
        cleaned.append(arg)
    return cleaned


def safe_error_detail(message: str, status_code: int = 400, extra_secrets: Iterable[Optional[str]] = ()) -> HTTPException:
    return HTTPException(status_code=status_code, detail=redact_secrets(message, extra_secrets))

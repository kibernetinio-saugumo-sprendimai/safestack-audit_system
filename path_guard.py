from pathlib import Path

APP_ROOT = Path(__file__).resolve().parent

PROTECTED_ZONES = (
    "governance/",
    "tools/",
    ".github/",
    "strict_mode.py",
    "app.py",
    "quarantine_engine.py",
    "canonical_serializer.py",
    "path_guard.py",
    "server.py",
    "secure_io.py",
    "key_registry.py",
    "audit_tool.py",
    "SAFESTACK_CANON_DEPLOYMENT.json",
    "SHA256SUMS",
)


def is_protected(file_path: str) -> bool:
    """Checks if the target file path is in a protected zone."""
    candidate = Path(file_path)
    if not candidate.is_absolute():
        candidate = APP_ROOT / candidate
    abs_target = candidate.resolve()

    try:
        relative_target = abs_target.relative_to(APP_ROOT)
    except ValueError:
        # Outside project root is also forbidden for agents
        return True

    path_str = relative_target.as_posix().casefold()

    for zone in PROTECTED_ZONES:
        norm_zone = zone.casefold()
        if norm_zone.endswith("/"):
            if path_str.startswith(norm_zone) or path_str == norm_zone.rstrip("/"):
                return True
        elif path_str == norm_zone:
            return True

    return False


def validate_write_attempt(target_file: str):
    """Hard enforcement for write attempts."""
    if is_protected(target_file):
        raise PermissionError(f"IMMUTABILITY VIOLATION: Attempted to write to protected zone: {target_file}")
    return True

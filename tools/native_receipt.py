"""Key and store local receipts for successful native snapshot tests."""

import hashlib
import json
import os
from pathlib import Path
import platform
import re
import stat
from tempfile import NamedTemporaryFile


SALT = b"gutted-native-receipt-v1"
ENVIRONMENT = ("BLOOD_JOBS", "GUT_LIBRARY", "GUT_CACHE", "CC", "CFLAGS", "PATH")
FINGERPRINT = re.compile(r"[0-9a-f]{64}")
COMMIT = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?")
INCLUDED_TOOLS = {"check_snapshot.py", "native_receipt.py"}
RECEIPT_LIMIT = 512


def _excluded(parts: tuple[str, ...]) -> bool:
    if parts in (("README.md",), ("docs", "features.md")):
        return True
    if len(parts) == 2 and parts[0] == "tools":
        return parts[1].endswith(".py") and parts[1] not in INCLUDED_TOOLS
    if len(parts) == 3:
        return (parts[0] == "docs" and parts[2] in {"README.md", "features.tsv"}
                or parts[:2] == ("tools", "work_items") and parts[2].endswith(".json"))
    return False


def _is_link(info: os.stat_result) -> bool:
    return (stat.S_ISLNK(info.st_mode)
            or bool(getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT))


def _snapshot_files(snapshot: Path):
    pending = [snapshot]
    while pending:
        path = pending.pop()
        info = path.lstat()
        regular = stat.S_ISREG(info.st_mode)
        if _is_link(info) or (regular and info.st_nlink > 1):
            raise ValueError(f"Snapshot contains a link at {path}")
        if stat.S_ISDIR(info.st_mode):
            pending.extend(path.iterdir())
            continue
        if path == snapshot or not regular:
            raise ValueError(f"Unexpected snapshot file type at {path}")
        relative = path.relative_to(snapshot)
        if not _excluded(relative.parts):
            yield relative.as_posix(), path, bool(info.st_mode & 0o111)


def _digest(path: Path) -> bytes:
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").digest()


def key(snapshot: Path, compiler: Path) -> str:
    compiler = compiler.resolve(strict=True)
    info = compiler.lstat()
    if _is_link(info) or not stat.S_ISREG(info.st_mode):
        raise ValueError(f"Compiler is not a regular file at {compiler}")

    fingerprint = hashlib.sha256()

    def add(data: bytes) -> None:
        fingerprint.update(len(data).to_bytes(8, "big"))
        fingerprint.update(data)

    add(SALT)
    add(platform.platform().encode("utf-8"))
    add(platform.machine().encode("utf-8"))
    add(os.fsencode(compiler))
    add(_digest(compiler))
    # Backend and test controls vary between Blood releases.
    controls = {name for name in os.environ if name.startswith("BLOOD_")}
    for name in sorted(controls.union(ENVIRONMENT)):
        value = os.environ.get(name)
        add(name.encode("ascii"))
        add(b"\0" if value is None else b"\1" + os.fsencode(value))
    for name, path, executable in sorted(_snapshot_files(snapshot)):
        add(os.fsencode(name))
        add(bytes([executable]))
        add(_digest(path))
    return fingerprint.hexdigest()


def _unique_pairs(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Duplicate receipt fields")
    return fields


def _matches(pattern: re.Pattern, value) -> bool:
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def lookup(path: Path, fingerprint: str) -> str | None:
    if not _matches(FINGERPRINT, fingerprint):
        return None
    try:
        info = path.lstat()
        if _is_link(info) or not stat.S_ISREG(info.st_mode) or info.st_size > RECEIPT_LIMIT:
            return None
        with path.open("rb") as source:
            raw = source.read(RECEIPT_LIMIT + 1)
        if len(raw) > RECEIPT_LIMIT:
            return None
        fields = json.loads(raw, object_pairs_hook=_unique_pairs)
    except (OSError, ValueError):
        return None
    if (isinstance(fields, dict) and fields.keys() == {"fingerprint", "commit"}
            and fields["fingerprint"] == fingerprint and _matches(COMMIT, fields["commit"])):
        return fields["commit"]
    return None


def record(path: Path, fingerprint: str, commit: str) -> None:
    if not _matches(FINGERPRINT, fingerprint) or not _matches(COMMIT, commit):
        raise ValueError("Invalid native receipt fingerprint or commit")
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        info = path.lstat()
    except FileNotFoundError:
        pass
    else:
        if _is_link(info) or not stat.S_ISREG(info.st_mode):
            raise ValueError(f"Receipt is not a regular file at {path}")

    temporary = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", delete=False,
                                dir=path.parent, prefix=".native-receipt-") as output:
            temporary = Path(output.name)
            json.dump({"commit": commit, "fingerprint": fingerprint}, output, sort_keys=True)
            output.write("\n")
            output.flush()
            os.fsync(output.fileno())
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)

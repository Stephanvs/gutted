"""Compare Gutted's ELF symbol versions with a locally linked shared library."""

import argparse
import json
import os
from pathlib import Path
from shutil import which
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]
check = TestCase()


def build_libraries(folder):
    (folder / "provider.c").write_text("int required(void) { return 73; }\n", encoding="utf-8")
    (folder / "provider.map").write_text("PROVIDER_3 { global: required; };\n", encoding="utf-8")
    (folder / "exports.c").write_text('''
extern int required(void);
int legacy(void) { return 13; }
int current(void) { return 29; }
int plain(void) { return required(); }
__asm__(".symver legacy,lookup@VERS_1,remove");
__asm__(".symver current,lookup@@VERS_2,remove");
''', encoding="utf-8")
    (folder / "exports.map").write_text("VERS_1 { };\nVERS_2 { } VERS_1;\n", encoding="utf-8")

    env = {**os.environ, "ZIG_GLOBAL_CACHE_DIR": str(folder / "zig-global"), "ZIG_LOCAL_CACHE_DIR": str(folder / "zig-local")}
    candidates = [("zig", "cc", "-target", "x86_64-linux-none")]
    if which("ld.lld"):
        candidates.append(("clang", "-target", "x86_64-linux-gnu", "-fuse-ld=lld"))
    if sys.platform.startswith("linux"):
        candidates.insert(0, ("gcc", "-m64"))
    failures = []
    for candidate in candidates:
        compiler = which(candidate[0])
        if compiler is None:
            continue
        base = [compiler, *candidate[1:], "-shared", "-fPIC", "-nostdlib", "-O2", "-Wl,--hash-style=sysv,--strip-all"]
        exports = folder / "libexports.so"
        try:
            subprocess.run(
                [*base, "provider.c", "-Wl,--version-script=provider.map,-soname,libprovider.so", "-o", "libprovider.so"],
                cwd=folder, env=env, capture_output=True, check=True, timeout=60,
            )
            subprocess.run(
                [*base, "exports.c", "-Wl,--version-script=exports.map", "-L.", "-l:libprovider.so", "-o", exports.name],
                cwd=folder, env=env, capture_output=True, check=True, timeout=60,
            )
        except subprocess.CalledProcessError as error:
            failures.append(error.stderr.decode(errors="replace").strip())
        except OSError as error:
            failures.append(str(error))
        else:
            return exports
    if not failures:
        print("Skipped ELF compiler comparison. Install GCC on Linux, Zig, or Clang with LLD.")
        return None
    raise RuntimeError("Could not link the versioned ELF fixture.\n" + "\n".join(failures))


def reference_exports(path):
    data = path.read_bytes()
    check.assertEqual(data[:6], b"\x7fELF\x02\x01")
    section_start = struct.unpack_from("<Q", data, 40)[0]
    section_size, count = struct.unpack_from("<HH", data, 58)
    sections = [struct.unpack_from("<IIQQQQIIQQ", data, section_start + i * section_size) for i in range(count)]

    def contents(section):
        offset, size = section[4:6]
        return data[offset:offset + size]

    def section_of(kind):
        return next(section for section in sections if section[1] == kind)

    symbols = section_of(11)  # SHT_DYNSYM
    strings = contents(sections[symbols[6]])
    version_indices = contents(section_of(0x6FFF_FFFF))  # SHT_GNU_versym
    version_definitions = contents(section_of(0x6FFF_FFFD))  # SHT_GNU_verdef

    def name_at(offset):
        return strings[offset:strings.index(0, offset)].decode("ascii")

    versions = {}
    at = 0
    while at < len(version_definitions):
        _, _, index, _, _, aux, step = struct.unpack_from("<HHHHIII", version_definitions, at)
        name, _ = struct.unpack_from("<II", version_definitions, at + aux)
        versions[index] = name_at(name)
        if step == 0:
            break
        at += step

    exports = {}
    for i, (name, _, _, section, address, _) in enumerate(struct.iter_unpack("<IBBHQQ", contents(symbols))):
        if section == 0:
            continue
        plain = name_at(name)
        if plain not in ("lookup", "plain"):
            continue
        raw = struct.unpack_from("<H", version_indices, i * 2)[0]
        index = raw & 0x7FFF
        marker = "@" if raw & 0x8000 else "@@"
        spelling = plain if index <= 1 else plain + marker + versions[index]
        exports[spelling] = hex(address)
    return exports


def verify(executable, folder):
    path = build_libraries(folder)
    if path is None:
        return
    reference = reference_exports(path)
    check.assertEqual(set(reference), {"lookup@VERS_1", "lookup@@VERS_2", "plain"})
    check.assertEqual(len(set(reference.values())), len(reference))
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def gut(*args):
        run = subprocess.run([executable, *args], cwd=folder, env=env, capture_output=True, timeout=60)
        check.assertEqual(run.returncode, 0, (args, run.stderr))
        return run.stdout.decode("utf-8-sig")

    def rows(*args):
        table = json.loads(gut("--json", *args))["Table"]["table"]
        check.assertIsNone(table["more"])
        return [dict(zip(table["columns"], (cell["text"] for cell in row["cells"]), strict=True)) for row in table["rows"]]

    gut("open", path.name)
    found = rows("symbols", "--property", "export")
    expected = [(address, name, "alias" if "@" in name else "primary") for name, address in reference.items()]
    expected += [(address, "lookup", "primary") for name, address in reference.items() if "@" in name]
    check.assertCountEqual([(r["address"], r["name"], r["binding"]) for r in found
                            if r["name"].split("@", 1)[0] in {"lookup", "plain"}], expected)
    for name, address in reference.items():
        shown = rows("show", name)
        check.assertEqual([r["value"] for r in shown if r["fact"] == "address"], [address])
    imported = rows("show", "required")
    check.assertEqual([r["value"] for r in imported if r["fact"] == "imported from"], ["libprovider.so PROVIDER_3"])
    print("Verified ELF export aliases, version-qualified lookup, and the linked import requirement.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-elf-versions-") as temp:
        verify(executable, Path(temp).resolve())

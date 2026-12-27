"""Verify constructor types and assertion comments from an MSVC-built PDB."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase


ROOT = Path(__file__).resolve().parents[1]
SOURCE = """\
struct Widget {
    int value;
    __declspec(noinline) explicit Widget(int initial);
    __declspec(noinline) int read() const;
};

Widget::Widget(int initial) : value(initial) {
    if (initial < 0) {
        __annotation(L"Debug", L"AssertFail", L"initial >= 0", L"Widget constructor");
        __debugbreak();
    }
}

int Widget::read() const { return value; }
extern "C" int fixture_entry() { Widget widget(3); return widget.read(); }
"""
check = TestCase()


def msvc():
    if os.name != "nt":
        return None
    compiler = shutil.which("cl.exe")
    if compiler:
        compiler = Path(compiler).resolve()
        linker = compiler.with_name("link.exe")
        if linker.is_file():
            return compiler, linker

    program_files = os.environ.get("ProgramFiles(x86)")
    if not program_files:
        return None
    vswhere = Path(program_files) / "Microsoft Visual Studio/Installer/vswhere.exe"
    if not vswhere.is_file():
        return None
    installation = subprocess.check_output([
        vswhere, "-latest", "-products", "*", "-requires", "Microsoft.VisualStudio.Component.VC.Tools.x86.x64",
        "-utf8", "-property", "installationPath",
    ], timeout=15).decode("utf-8-sig").strip()
    if not installation:
        return None
    compilers = Path(installation).glob("VC/Tools/MSVC/*/bin/Host*/x64/cl.exe")
    for compiler in sorted(compilers, reverse=True):
        linker = compiler.with_name("link.exe")
        if linker.is_file():
            return compiler, linker
    return None


def verify(folder, executable, compiler, linker):
    (folder / "fixture.cpp").write_text(SOURCE, encoding="ascii")
    subprocess.run([
        compiler, "/nologo", "/c", "/Z7", "/Od", "/GS-", "/GR-", "/Fofixture.obj", "fixture.cpp",
    ], cwd=folder, check=True, timeout=60)
    subprocess.run([
        linker, "/nologo", "/NODEFAULTLIB", "/DEBUG:FULL", "/ENTRY:fixture_entry", "/SUBSYSTEM:CONSOLE",
        "/INCREMENTAL:NO", "/OUT:fixture.exe", "/PDB:fixture.pdb", "fixture.obj",
    ], cwd=folder, check=True, timeout=60)
    (folder / "fixture.pdb").rename(folder / "local.pdb")

    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}

    def gut(*args):
        result = subprocess.run([executable, *args], cwd=folder, env=env, capture_output=True, timeout=60)
        check.assertEqual(result.returncode, 0, (args, result.stderr))
        return result.stdout.decode("utf-8-sig")

    def rows(columns, *args):
        table = json.loads(gut("--json", *args))["Table"]["table"]
        check.assertEqual(table["columns"], columns)
        check.assertIsNone(table["more"])
        return [[cell["text"] for cell in row["cells"]] for row in table["rows"]]

    def show(place):
        return rows(["fact", "value", "says"], "show", place)

    def comments():
        return rows(["address", "kind", "text"], "list", "comments")

    gut("open", "fixture.exe")
    check.assertEqual(comments(), [])
    gut("import", "symbols", "local.pdb")

    constructor = show("Widget::Widget")
    for facts, pattern in (
        (constructor, r"^Widget \*(?:__thiscall )?Widget::Widget\(Widget \*this, int32_t initial\)$"),
        (show("Widget::read"), r"^int32_t (?:__thiscall )?Widget::read\(const Widget \*this\)$"),
    ):
        prototypes = [value for fact, value, author in facts if fact == "prototype" and author == "debug"]
        check.assertEqual(len(prototypes), 1, facts)
        check.assertRegex(prototypes[0], pattern)

    annotations = comments()
    check.assertEqual(len(annotations), 1, annotations)
    address, position, text = annotations[0]
    check.assertEqual((position, text), ("beside", "initial >= 0\nWidget constructor"))
    check.assertIn(["comment", text, "debug"], show(address))
    check.assertRegex(gut("disassemble", address, "--count", "1").lower(), r"\b(?:int3|brk)\b")
    print("Verified the PDB constructor result, ordinary member result, and assertion comment.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    args = parser.parse_args()
    tools = msvc()
    if tools is None:
        print("Skipped PDB acceptance. MSVC cl.exe and link.exe are required to emit the assertion annotation.")
    else:
        with TemporaryDirectory(prefix="gutted-pdb-metadata-") as temp:
            verify(Path(temp).resolve(), args.gut.resolve(strict=True), *tools)

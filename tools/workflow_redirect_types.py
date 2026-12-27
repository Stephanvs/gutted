"""Verify CLI type redirection, emitted C references and the x86-64 ABI."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase


ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "samples/bin/linux-x86_64/control_flow-O0"
SOURCE = "struct RedirectOld"
RENAMED = "struct RedirectRenamed"
TARGET = "struct RedirectTarget"
HOLDER = "struct RedirectHolder"
FIRST_ENUM = "enum RedirectFirst"
SECOND_ENUM = "enum RedirectSecond"
LEFT_UNION = "union RedirectLeft"
RIGHT_UNION = "union RedirectRight"
DATA = "0x1000a64"
NOTE = "Check retained references"
DECLARATIONS = """\
struct RedirectOld { unsigned value; };
struct RedirectTarget { unsigned value; };
struct RedirectLarge { unsigned long value; };
struct RedirectUnaligned { unsigned char values[4]; };
struct RedirectCycle { struct RedirectOld member; };
typedef struct RedirectOld RedirectAlias;
typedef struct RedirectOld *(*RedirectCallback)(const struct RedirectOld *head);
struct RedirectHolder {
    struct RedirectOld direct;
    const struct RedirectOld *pointer;
    struct RedirectOld values[2];
    RedirectAlias aliased;
};
enum RedirectFirst : unsigned int { RedirectFrom = 1 };
enum RedirectSecond : unsigned int { RedirectTo = 2 };
struct RedirectSwitch { enum RedirectFirst selected; enum RedirectSecond fallback; };
union RedirectLeft { unsigned first; };
union RedirectRight { unsigned second; };
union RedirectConflict { float first; };
struct RedirectBox { union RedirectLeft bits; unsigned char marker; };
"""
check = TestCase()


def verify(folder, executable, compiler):
    env = {**os.environ, "GUT_LIBRARY": str(ROOT / "library"), "GUT_CACHE": str(folder / "cache")}
    project = folder / f"{SAMPLE.name}.gut"

    def gut(*args, refusal=None):
        run = subprocess.run([executable, "--json", *args], cwd=folder, env=env,
                             capture_output=True, timeout=60)
        check.assertEqual(run.returncode, int(refusal is not None), (args, run.stderr))
        if refusal:
            check.assertFalse(run.stdout, args)
            error = json.loads(run.stderr)
            check.assertEqual(error["reason"], refusal, (args, error))
            return error
        return json.loads(run.stdout)

    def rows(*args):
        table = gut(*args)["Table"]["table"]
        check.assertIsNone(table["more"], args)
        return [tuple(cell["text"] for cell in row["cells"]) for row in table["rows"]]

    def files():
        return {path.relative_to(project): path.read_bytes() for path in project.rglob("*") if path.is_file()}

    def refuse(*args):
        before = files()
        error = gut(*args, refusal="BadInput")
        check.assertEqual(files(), before, args)
        return error["message"]

    def bookmark(name, text=NOTE):
        gut("type-bookmark", "--name", name, "--text", text)

    def bookmarks():
        entries = rows("type-bookmark")
        check.assertTrue(all(status == "available" for _, _, status in entries), entries)
        descriptions = {name: description for name, description, _ in entries}
        check.assertEqual(len(descriptions), len(entries))
        return descriptions

    def uses(name):
        entries = rows("type-uses", name)
        sites = {row[:4] for row in entries}
        check.assertEqual(len(sites), len(entries), name)
        return sites

    def c_abi(names, absent, *conditions):
        output = gut("type-source", *names)["Page"]["text"]["text"]
        check.assertNotIn(absent, output)
        (folder / "redirect.h").write_text(output, encoding="utf-8")
        checks = ["#include <stddef.h>", '#include "redirect.h"']
        checks.extend(f"_Static_assert({condition}, {json.dumps(condition)});" for condition in conditions)
        run = subprocess.run(
            [compiler, "--target=x86_64-unknown-linux-gnu", "-ffreestanding", "-std=c2x",
             "-Wall", "-Werror", "-fsyntax-only", "-x", "c", "-"],
            cwd=folder, input=("\n".join(checks) + "\n").encode("utf-8"), capture_output=True, timeout=60,
        )
        check.assertEqual(run.returncode, 0, (output, run.stderr.decode("utf-8", errors="replace")))

    def record_abi(name, absent):
        c_abi(
            (HOLDER, "RedirectCallback"), absent,
            f"sizeof({name}) == 4", f"sizeof({HOLDER}) == 32",
            f"offsetof({HOLDER}, pointer) == 8", f"offsetof({HOLDER}, values) == 16",
            f"offsetof({HOLDER}, aliased) == 24",
            f"__builtin_types_compatible_p(__typeof__((({HOLDER} *)0)->direct), {name})",
            f"__builtin_types_compatible_p(__typeof__((({HOLDER} *)0)->pointer), const {name} *)",
            f"__builtin_types_compatible_p(__typeof__((({HOLDER} *)0)->values), {name}[2])",
            f"__builtin_types_compatible_p(RedirectAlias, {name})",
            f"__builtin_types_compatible_p(RedirectCallback, {name} *(*)(const {name} *))",
        )

    gut("open", SAMPLE)
    gut("paste-types", DECLARATIONS)
    gut("retype", DATA, SOURCE)
    gut("retype", "gcd", f"{SOURCE} *gcd(const {SOURCE} *head)")
    bookmark(SOURCE)
    original_uses = uses(SOURCE)
    check.assertEqual(original_uses, {
        ("data", DATA, "value", ""),
        ("prototype", "0x1001f40", "result pointer", ""),
        ("prototype", "0x1001f40", "parameter 1 head pointer const", ""),
        ("typedef", "RedirectAlias", "typedef", ""),
        ("typedef", "RedirectCallback", "typedef pointer result pointer", ""),
        ("typedef", "RedirectCallback", "typedef pointer parameter 1 head pointer const", ""),
        ("field", "struct RedirectCycle", "field member", ""),
        ("field", HOLDER, "field direct", ""),
        ("field", HOLDER, "field pointer pointer const", ""),
        ("field", HOLDER, "field values array[2]", ""),
        ("field", HOLDER, "field aliased", "RedirectAlias"),
    })

    def record_state(name, absent):
        check.assertEqual(uses(name), original_uses)
        check.assertEqual(bookmarks(), {name: NOTE})
        gut("show", "type", absent, refusal="NotFound")

    refuse("rename-type", SOURCE, "RedirectTarget")
    refuse("rename-type", SOURCE, RENAMED)
    gut("rename-type", SOURCE, "RedirectRenamed")
    env["GUT_CACHE"] = str(folder / "renamed-cache")
    record_state(RENAMED, SOURCE)
    record_abi(RENAMED, SOURCE)
    gut("undo")
    record_state(SOURCE, RENAMED)
    gut("redo")

    for destination in (RENAMED, "struct RedirectLarge", "struct RedirectUnaligned",
                        "struct RedirectCycle", RIGHT_UNION):
        refuse("replace-type", RENAMED, destination)
    bookmark(TARGET, "Keep the reviewed destination")
    check.assertIn("bookmark", refuse("replace-type", RENAMED, TARGET))
    gut("undo")
    gut("replace-type", RENAMED, TARGET)
    env["GUT_CACHE"] = str(folder / "replaced-cache")
    record_state(TARGET, RENAMED)
    record_abi(TARGET, RENAMED)
    gut("undo")
    record_state(RENAMED, SOURCE)
    check.assertEqual(uses(TARGET), set())
    gut("redo")
    record_state(TARGET, RENAMED)

    bookmark(FIRST_ENUM)
    gut("combine-types", FIRST_ENUM, SECOND_ENUM)
    env["GUT_CACHE"] = str(folder / "combined-enum-cache")
    gut("show", "type", FIRST_ENUM, refusal="NotFound")
    check.assertEqual({row[:2] for row in rows("enum-members", SECOND_ENUM)},
                      {("RedirectFrom", "1"), ("RedirectTo", "2")})
    check.assertEqual(uses(SECOND_ENUM), {
        ("field", "struct RedirectSwitch", "field selected", ""),
        ("field", "struct RedirectSwitch", "field fallback", ""),
    })
    check.assertEqual(bookmarks(), {TARGET: NOTE, SECOND_ENUM: NOTE})
    c_abi(
        ("struct RedirectSwitch",), FIRST_ENUM,
        "sizeof(struct RedirectSwitch) == 8", "offsetof(struct RedirectSwitch, fallback) == 4",
        "RedirectFrom == 1 && RedirectTo == 2",
        "__builtin_types_compatible_p(__typeof__(((struct RedirectSwitch *)0)->selected), enum RedirectSecond)",
    )
    gut("undo")
    check.assertEqual(uses(FIRST_ENUM), {("field", "struct RedirectSwitch", "field selected", "")})
    check.assertEqual([row[:2] for row in rows("enum-members", SECOND_ENUM)], [("RedirectTo", "2")])
    check.assertEqual(bookmarks(), {TARGET: NOTE, FIRST_ENUM: NOTE})

    check.assertIn("field 'first'", refuse("combine-types", LEFT_UNION, "union RedirectConflict"))
    bookmark(LEFT_UNION)
    bookmark(RIGHT_UNION)
    gut("combine-types", LEFT_UNION, RIGHT_UNION)
    env["GUT_CACHE"] = str(folder / "combined-union-cache")
    gut("show", "type", LEFT_UNION, refusal="NotFound")
    check.assertEqual(uses(RIGHT_UNION), {("field", "struct RedirectBox", "field bits", "")})
    check.assertEqual(bookmarks(), {TARGET: NOTE, FIRST_ENUM: NOTE, RIGHT_UNION: NOTE})
    c_abi(
        ("struct RedirectBox",), LEFT_UNION,
        "sizeof(union RedirectRight) == 4", "sizeof(struct RedirectBox) == 8",
        "offsetof(struct RedirectBox, marker) == 4",
        "offsetof(union RedirectRight, first) == 0", "offsetof(union RedirectRight, second) == 0",
        "__builtin_types_compatible_p(__typeof__(((struct RedirectBox *)0)->bits), union RedirectRight)",
    )
    gut("undo")
    check.assertEqual(uses(LEFT_UNION), {("field", "struct RedirectBox", "field bits", "")})
    check.assertEqual(uses(RIGHT_UNION), set())
    check.assertEqual(bookmarks(), {TARGET: NOTE, FIRST_ENUM: NOTE, LEFT_UNION: NOTE, RIGHT_UNION: NOTE})

    renamed_alias = "RedirectRenamedAlias"
    gut("rename-type", "RedirectAlias", renamed_alias)
    gut("show", "type", "RedirectAlias", refusal="NotFound")
    check.assertEqual(uses(renamed_alias), {("field", HOLDER, "field aliased", "")})
    gut("undo")
    check.assertEqual(uses("RedirectAlias"), {("field", HOLDER, "field aliased", "")})
    print("Verified type redirects, preserved uses, Clang ABI, bookmark moves, refusals and undo.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    compiler = shutil.which("clang")
    if not compiler:
        raise SystemExit("Clang is required for the type redirection ABI workflow.")
    with TemporaryDirectory(prefix="gutted-redirect-types-") as temp:
        verify(Path(temp).resolve(), executable, Path(compiler).absolute())

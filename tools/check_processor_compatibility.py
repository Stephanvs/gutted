"""Check a built processor_compatibility executable against the installed library."""

import argparse
import csv
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase
import xml.etree.ElementTree as ET


LIBRARY = Path(__file__).resolve().parents[1] / "library"
SAMPLE = "SM83:LE:16:default"
check = TestCase()


def installed_bindings():
    definitions = {}
    for path in (LIBRARY / "Processors").rglob("*.ldefs"):
        relative = path.relative_to(LIBRARY).as_posix()
        for language in ET.parse(path).getroot().findall("language"):
            language_id = language.attrib["id"]
            compilers = [compiler.attrib["id"] for compiler in language.findall("compiler")]
            check.assertNotIn(language_id, definitions)
            check.assertTrue(compilers, language_id)
            check.assertEqual(len(compilers), len(set(compilers)), language_id)
            definitions[language_id] = relative, len(compilers)

    with (LIBRARY / "languages.tsv").open(encoding="utf-8", newline="") as manifest:
        header, *index = csv.reader(manifest, delimiter="\t")
    check.assertEqual(header, ["language", "file"])
    check.assertEqual(index, [[language, file] for language, (file, _) in sorted(definitions.items())])
    return definitions


def expected_output(bindings):
    total = sum(bindings.values())
    return [
        *(f"{language}: loaded, {count} compiler bindings checked" for language, count in sorted(bindings.items())),
        f"{len(bindings)} of {len(bindings)} languages passed, {total} of {total} compiler bindings passed",
    ]


def sample_library(root, manifest):
    languages = ET.parse(LIBRARY / manifest).getroot().findall("language")
    check.assertEqual([language.attrib["id"] for language in languages], [SAMPLE])
    language = languages[0]
    compilers = language.findall("compiler")
    check.assertEqual(len(compilers), 1)
    family = Path(manifest).parent
    compiled = family / language.attrib["slafile"]
    compiler = family / compilers[0].attrib["spec"]
    (root / family).mkdir(parents=True)
    for file in [Path(manifest), compiled, compiler, family / language.attrib["processorspec"]]:
        shutil.copyfile(LIBRARY / file, root / file)
    (root / "languages.tsv").write_text(f"language\tfile\n{SAMPLE}\t{manifest}\n", encoding="utf-8")
    return compiled, compiler


def verify(executable, folder):
    definitions = installed_bindings()
    bindings = {language: count for language, (_, count) in definitions.items()}

    def run(library):
        return subprocess.run(
            [executable], cwd=folder, env={**os.environ, "GUT_LIBRARY": str(library)},
            capture_output=True, encoding="utf-8-sig", timeout=120,
        )

    def passes(library, expected):
        result = run(library)
        check.assertEqual(result.returncode, 0, result.stderr)
        check.assertEqual(result.stderr, "")
        check.assertEqual(result.stdout.splitlines(), expected_output(expected))

    passes(LIBRARY, bindings)
    healthy = folder / "sample"
    compiled, compiler = sample_library(healthy, definitions[SAMPLE][0])
    passes(healthy, {SAMPLE: 1})

    for case, file, contents, reason in [
        ("missing-compiler", compiler, None, "cannot read compiler specification"),
        ("damaged-compiler", compiler, b"\xff", "cannot read the calling convention"),
        # Keep the header valid so the full load reports the damaged payload with its language.
        ("damaged-definition", compiled, (healthy / compiled).read_bytes()[:4] + b"\0", "BadCompression"),
    ]:
        library = folder / case
        shutil.copytree(healthy, library)
        if contents is None:
            (library / file).unlink()
        else:
            (library / file).write_bytes(contents)
        result = run(library)
        check.assertNotEqual(result.returncode, 0, case)
        check.assertEqual(result.stdout.splitlines(), ["0 of 1 languages passed, 0 of 1 compiler bindings passed"])
        check.assertTrue(any(SAMPLE in line and file.as_posix() in line and reason in line
                             for line in result.stderr.splitlines()), result.stderr)

    print(f"Verified {len(bindings)} languages and {sum(bindings.values())} compiler bindings, plus three dependency failures.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path, help="path to the built processor_compatibility executable")
    executable = parser.parse_args().executable.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-processor-compatibility-") as temp:
        verify(executable, Path(temp).resolve())

"""Check that gut lists the installed processor variants from an empty directory."""

import argparse
import csv
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
LIBRARY = ROOT / "library"
COLUMNS = ["language", "processor", "endian", "bits", "variant", "definition"]
check = TestCase()


def installed_rows():
    definitions = {}
    for path in (LIBRARY / "Processors").rglob("*.ldefs"):
        for language in ET.parse(path).getroot().findall("language"):
            fields = language.attrib
            language_id = fields["id"]
            definition = path.parent / fields["slafile"]
            check.assertNotIn(language_id, definitions)
            check.assertTrue(definition.is_file(), definition)
            definitions[language_id] = (
                path.relative_to(LIBRARY).as_posix(),
                [language_id, fields["processor"], fields["endian"], fields["size"], fields["variant"],
                 definition.relative_to(LIBRARY).as_posix()],
            )

    with (LIBRARY / "languages.tsv").open(encoding="utf-8", newline="") as manifest:
        header, *catalog = csv.reader(manifest, delimiter="\t")
    check.assertEqual(header, ["language", "file"])
    check.assertTrue(catalog)
    check.assertEqual(catalog, [[language_id, path] for language_id, (path, _) in sorted(definitions.items())])
    return [definitions[language_id][1] for language_id, _ in catalog]


def verify(executable, folder):
    expected = installed_rows()
    work = folder / "work"
    work.mkdir()
    env = {**os.environ, "GUT_CACHE": str(folder / "cache")}

    def gut(*args, library=LIBRARY, status=0):
        run = subprocess.run(
            [executable, *args], cwd=work, env={**env, "GUT_LIBRARY": str(library)},
            capture_output=True, encoding="utf-8-sig", timeout=60,
        )
        check.assertEqual(run.returncode, status, (args, run.stderr))
        return run

    plain = gut("processors")
    check.assertEqual(plain.stderr, "")
    check.assertEqual(len(plain.stdout.splitlines()), len(expected))
    for line, row in zip(plain.stdout.splitlines(), expected, strict=True):
        check.assertRegex(line, "^" + " {2,}".join(re.escape(cell) for cell in row) + "$")

    machine = gut("--json", "processors")
    check.assertEqual(machine.stderr, "")
    table = json.loads(machine.stdout)["Table"]["table"]
    check.assertEqual(table["columns"], COLUMNS)
    check.assertIsNone(table["more"])
    actual = [[cell["text"] for cell in row["cells"]] for row in table["rows"]]
    check.assertEqual(actual, expected)
    check.assertEqual(list(work.iterdir()), [])

    def refuse(library, name):
        failed = gut("--json", "processors", library=library, status=1)
        check.assertEqual(failed.stdout, "")
        refusal = json.loads(failed.stderr)
        check.assertEqual(refusal["reason"], "FileTrouble")
        check.assertIn(name, refusal["message"])

    broken = folder / "broken-library"
    broken.mkdir()
    refuse(broken, "languages.tsv")
    (broken / "languages.tsv").write_text("language\tfile\ninvalid row\n", encoding="utf-8")
    refuse(broken, "languages.tsv")

    print(f"Verified all {len(expected)} processor variants in plain text and JSON, and catalog refusals.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gut", type=Path, help="path to the built gut executable")
    executable = parser.parse_args().gut.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-processors-") as temp:
        verify(executable, Path(temp).resolve())

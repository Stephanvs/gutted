"""Check opt-in deprecated oracle profiles with isolated, local SM83 fixtures."""

import argparse
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase
import xml.etree.ElementTree as ET


FAMILY = Path("SM83/data/languages")
SOURCE = Path(__file__).resolve().parents[1] / "library" / "Processors" / FAMILY
ACTIVE = "SM83:LE:16:default"
LEGACY = "SM83:LE:16:formerly"
NOP = "00\t1\tnop\t\n"
check = TestCase()


def random_name(language):
    return language.replace(":", "_").replace("/", "_") + ".tsv"


def copy_definitions(folder):
    folder.mkdir(parents=True)
    for name in ("sm83.ldefs", "sm83.sla", "sm83.pspec", "sm83.cspec"):
        shutil.copyfile(SOURCE / name, folder / name)


def profile(language, deprecated=None, *, definition=None):
    node, = ET.parse(SOURCE / "sm83.ldefs").getroot().findall("language")
    node.set("id", language)
    node.set("variant", language.rsplit(":", 1)[-1])
    if deprecated is not None:
        node.set("deprecated", deprecated)
    if definition is not None:
        node.set("slafile", definition)
    return node


def write_profiles(path, *profiles):
    root = ET.Element("language_definitions")
    root.extend(profiles)
    ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)


def verify(executable, folder):
    active = folder / "installed"
    legacy = folder / "legacy definitions"
    copy_definitions(active / FAMILY)
    old = legacy / FAMILY / "old"
    copy_definitions(old)
    definitions = old / "sm83.ldefs"
    shadow = profile(ACTIVE, "true", definition="shadow-must-not-load.sla")
    write_profiles(definitions, profile(LEGACY, "true"), shadow)

    oracle = folder / "oracle"
    random = oracle / "random"
    random.mkdir(parents=True)
    installed_rows = random / random_name(ACTIVE)
    installed_rows.write_text(NOP, encoding="utf-8")
    unknown = random / random_name(LEGACY)
    unknown.write_text(NOP, encoding="utf-8")

    def run(status, *, opt_in=True):
        args = ["--legacy-definitions", legacy] if opt_in else []
        result = subprocess.run([executable, *args, active, oracle], cwd=folder,
                                capture_output=True, encoding="utf-8-sig", timeout=60)
        report = result.stdout + result.stderr
        check.assertEqual(result.returncode, status, report)
        return report

    default = run(1, opt_in=False)
    check.assertIn(f"{ACTIVE} 1 of 1", default.splitlines())
    check.assertIn(f"{unknown.name} belongs to no language", default)
    check.assertNotIn("legacy random:", default)

    found = run(0)
    for line in (f"{ACTIVE} 1 of 1", "random: 1 of 1 rows match, 0 are corrected, 0 languages were not compared",
                 f"legacy {LEGACY} 1 of 1", "legacy random: 1 of 1 rows match, 1 languages compared, 0 files were not compared"):
        check.assertIn(line, found.splitlines())
    check.assertNotIn(f"legacy {ACTIVE}", found)
    check.assertNotIn("shadow-must-not-load.sla", found)

    write_profiles(definitions, profile(LEGACY, "true"), profile(ACTIVE, "true"))
    installed_rows.write_text(NOP.replace("nop", "wrong mnemonic"), encoding="utf-8")
    active_mismatch = run(1)
    check.assertIn(f"{ACTIVE} 0 of 1, wrong length 0, text 1, p-code 0", active_mismatch.splitlines())
    check.assertIn(f"legacy {LEGACY} 1 of 1", active_mismatch.splitlines())
    check.assertNotIn(f"legacy {ACTIVE}", active_mismatch)
    installed_rows.write_text(NOP, encoding="utf-8")

    unmatched = f"{unknown.name} has no installed or deprecated definition"
    for marker in (None, "false", "TRUE"):
        write_profiles(definitions, profile(LEGACY, marker), shadow)
        check.assertIn(unmatched, run(1))

    write_profiles(definitions, shadow)
    current_definitions = legacy / FAMILY / "current.ldefs"
    write_profiles(current_definitions, profile(LEGACY, "true"))
    check.assertIn(unmatched, run(1))

    write_profiles(definitions, profile(LEGACY, "true"), shadow)
    duplicate = old / "duplicate.ldefs"
    write_profiles(duplicate, profile(LEGACY, "true"))
    check.assertIn(f"{unknown.name} matches multiple deprecated definitions", run(1))
    duplicate.unlink()

    definitions.write_text('<language_definitions><language deprecated="true', encoding="utf-8")
    damaged = run(1)
    check.assertIn("invalid legacy definitions", damaged)
    check.assertIn(definitions.name, damaged)

    write_profiles(definitions, profile(LEGACY, "true"), shadow)
    unknown.write_text(NOP.replace("nop", "wrong mnemonic"), encoding="utf-8")
    mismatch = run(1)
    check.assertIn(f"legacy {LEGACY} 0 of 1, wrong length 0, text 1, p-code 0", mismatch)
    check.assertIn("legacy random: 0 of 1 rows match, 1 languages compared, 0 files were not compared", mismatch)
    print("Verified explicit deprecated profiles, active precedence, separate scores, and legacy refusals.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("oracle", type=Path, help="path to the built oracle executable")
    executable = parser.parse_args().oracle.resolve(strict=True)
    with TemporaryDirectory(prefix="gutted-oracle-legacy-") as temp:
        verify(executable, Path(temp).resolve())

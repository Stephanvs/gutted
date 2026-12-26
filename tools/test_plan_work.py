"""Exercise the work planner CLI with temporary feature tables and manifests."""

import csv
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


PLANNER = Path(__file__).with_name("plan_work.py").resolve()
HEADER = ["id", "feature", "summary", "ghidra", "ida", "layer", "status"]
CRITERION = "The CLI reports the result for a sample input."


class PlanWorkTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.manifests = self.root / "tools/work_items"
        self.manifests.mkdir(parents=True)
        self.features = {
            "analysis.a": "planned",
            "analysis.b": "partial",
            "analysis.c": "planned",
            "analysis.d": "done",
            "analysis.e": "planned",
            "analysis.f": "planned",
            "analysis.g": "done",
            "analysis.h": "done",
        }
        self.write_features("analysis", self.features)

    def write_features(self, domain, features):
        path = self.root / f"docs/{domain}/features.tsv"
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8", newline="") as output:
            writer = csv.writer(output, delimiter="\t")
            writer.writerow(HEADER)
            for feature, status in features.items():
                writer.writerow([feature, feature, "Feature summary", "-", "-", "core", status])

    def write_work(self, work, feature="analysis.a", **overrides):
        manifest = {
            "title": f"Implement {work}",
            "requires": [],
            "files": [f"core/{work}.blood"],
            "features": {feature: CRITERION},
            "workflows": [],
            **overrides,
        }
        (self.manifests / f"{work}.json").write_text(json.dumps(manifest), encoding="utf-8")

    def invoke(self, *args):
        return subprocess.run(
            [sys.executable, "-B", str(PLANNER), "--root", str(self.root), *args],
            cwd=self.root, capture_output=True, encoding="utf-8", timeout=10,
        )

    def plan(self, *args):
        result = self.invoke("--json", *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def assert_rejected(self, reason, *args):
        result = self.invoke(*args)
        output = result.stdout + result.stderr
        self.assertNotEqual(result.returncode, 0, output)
        self.assertNotIn("Traceback", output)
        self.assertIn(reason.casefold(), output.casefold())

    def test_feature_status_controls_completion_and_dependencies(self):
        self.write_work("dependent", "analysis.c", requires=["mixed"])
        self.write_work("complete", "analysis.d")
        self.write_work("mixed", requires=["complete"], workflows=["dump"], features={
            "analysis.a": CRITERION, "analysis.g": "The sample still loads.",
        })

        result = self.invoke("--check")
        self.assertEqual(result.returncode, 0, result.stderr)
        plan = self.plan()
        self.assertEqual(set(plan), {"features", "work", "selected", "untriaged"})
        self.assertEqual(plan["selected"], ["mixed"])
        self.assertEqual(plan["untriaged"], ["analysis.b", "analysis.e", "analysis.f"])
        self.assertEqual(plan["work"]["complete"]["state"], "done")
        self.assertEqual(plan["work"]["dependent"]["state"], "blocked")
        mixed = plan["work"]["mixed"]
        self.assertEqual(set(mixed), {"state", "requires", "files", "workflows", "title", "features"})
        self.assertEqual(mixed["state"], "ready")
        self.assertEqual(mixed["requires"], ["complete"])
        self.assertEqual(mixed["files"], ["core/mixed.blood"])
        self.assertEqual(mixed["workflows"], ["dump"])
        self.assertEqual(mixed["title"], "Implement mixed")
        self.assertEqual(mixed["features"], {
            "analysis.a": CRITERION, "analysis.g": "The sample still loads.",
        })
        self.assertEqual(plan["features"]["analysis.a"], {
            "status": "planned", "work": "mixed", "criterion": CRITERION,
        })
        self.assertEqual(plan["features"]["analysis.b"], {
            "status": "partial", "work": None, "criterion": None,
        })

        self.assertEqual(self.plan("--busy", "mixed")["work"]["dependent"]["state"], "blocked")
        self.write_features("analysis", self.features | {"analysis.a": "done"})
        next_plan = self.plan()
        self.assertEqual(next_plan["work"]["mixed"]["state"], "done")
        self.assertEqual(next_plan["selected"], ["dependent"])
        self.assertEqual(self.plan("--busy", "mixed")["selected"], ["dependent"])

    def test_wave_skips_path_collisions_and_respects_job_limit(self):
        self.write_work("echo", "analysis.e", files=["core/other.blood"])
        self.write_work("delta", "analysis.f", files=["core/units-old/alpha.blood"])
        self.write_work("charlie", "analysis.c", files=["core/units/nested/bravo.blood"])
        self.write_work("bravo", "analysis.b", files=["CORE/UNITS/ALPHA.BLOOD"])
        self.write_work("alpha", files=["core/units/"])

        plan = self.plan()
        self.assertEqual(plan["selected"], ["alpha", "delta", "echo"])
        self.assertEqual(self.plan("--jobs", "2")["selected"], ["alpha", "delta"])
        self.assertEqual(self.plan("--jobs", "1")["selected"], ["alpha"])
        self.assertEqual(self.plan("--jobs", "64"), plan)
        self.assertEqual(self.plan(), plan)
        for count in ("0", "65"):
            with self.subTest(count=count):
                self.assert_rejected("jobs", "--jobs", count)

        self.write_features("loading", {"loading.a": "planned"})
        self.write_work("foxtrot", "loading.a")
        self.write_work("alpha", files=["core/units/alpha.blood"])
        self.assertEqual(self.plan()["selected"], ["alpha", "charlie", "delta", "echo"])
        self.assertEqual(self.plan("--jobs", "5")["selected"],
                         ["alpha", "charlie", "delta", "echo", "foxtrot"])

    def test_busy_items_reserve_paths_and_cannot_overlap(self):
        self.write_work("alpha", files=["core/units/"])
        self.write_work("bravo", "analysis.b", files=["CORE/UNITS/child.blood"])
        self.write_work("charlie", "analysis.c")
        self.write_work("echo", "analysis.e")
        self.write_work("foxtrot", "analysis.f")

        busy = ("--busy", "bravo", "--busy", "charlie")
        plan = self.plan(*busy)
        self.assertEqual(plan["work"]["bravo"]["state"], "busy")
        self.assertEqual(plan["work"]["charlie"]["state"], "busy")
        self.assertEqual(plan["selected"], ["echo", "foxtrot"])
        self.assertEqual(self.plan(*busy, "--jobs", "3")["selected"], ["echo"])
        self.assertEqual(self.plan(*busy, "--jobs", "1")["selected"], [])
        self.assert_rejected("busy", "--busy", "alpha", "--busy", "bravo")
        self.assert_rejected("missing", "--busy", "missing")

    def test_rejects_duplicate_feature_ids_and_claims(self):
        self.write_work("alpha")
        self.write_work("bravo")
        self.assert_rejected("analysis.a", "--check")
        (self.manifests / "bravo.json").unlink()

        path = self.root / "docs/analysis/features.tsv"
        rows = path.read_text(encoding="utf-8").splitlines()
        path.write_text("\n".join([*rows, rows[1], ""]), encoding="utf-8")
        self.assert_rejected("analysis.a", "--check")

    def test_rejects_bad_manifests(self):
        for overrides, reason in [
            ({"features": {}}, "features"),
            ({"features": {"analysis.a": "  "}}, "analysis.a"),
            ({"features": {"analysis.missing": CRITERION}}, "analysis.missing"),
            ({"files": []}, "files"),
            ({"files": "core/alpha.blood"}, "files"),
            ({"requires": ["missing"]}, "missing"),
            ({"unexpected": True}, "unexpected"),
            ({"workflows": ["invalid-workflow"]}, "workflows"),
        ]:
            with self.subTest(overrides=overrides):
                self.write_work("alpha", **overrides)
                self.assert_rejected(reason, "--check")

    def test_rejects_bad_manifest_ids_and_missing_fields(self):
        self.write_work("Invalid Name")
        self.assert_rejected("Invalid Name", "--check")
        (self.manifests / "Invalid Name.json").unlink()
        (self.manifests / "alpha.json").write_text("{}", encoding="utf-8")
        self.assert_rejected("alpha", "--check")

    def test_rejects_duplicate_json_keys_and_invalid_json(self):
        self.write_work("alpha")
        path = self.manifests / "alpha.json"
        original = path.read_text(encoding="utf-8")
        for data, reason in [
            (original.replace('"title":', '"title": "Duplicate", "title":'), "title"),
            (original.replace('"analysis.a":', '"analysis.a": "Duplicate", "analysis.a":'), "analysis.a"),
            ("{", "alpha"),
        ]:
            with self.subTest(reason=reason):
                path.write_text(data, encoding="utf-8")
                self.assert_rejected(reason, "--check")

    def test_rejects_dependency_cycles(self):
        self.write_work("alpha", requires=["bravo"])
        self.write_work("bravo", "analysis.b", requires=["charlie"])
        self.write_work("charlie", "analysis.c", requires=["alpha"])
        self.assert_rejected("cycle", "--check")

    def test_rejects_unsafe_paths_on_any_platform(self):
        paths = [
            "../file.blood", "core/../file.blood", "core/./file.blood", "/core/file.blood",
            "C:/core/file.blood", "C:file.blood", "//host/share/file.blood",
            r"core\..\file.blood", "core/file.blood:stream", "core//file.blood",
            "core/NUL.txt", "core/trailing-dot./file.blood", "core/trailing-space ",
        ]
        for path in paths:
            with self.subTest(path=path):
                self.write_work("alpha", files=[path])
                self.assert_rejected("alpha", "--check")

    def test_rejects_invalid_feature_status_and_short_rows(self):
        self.write_features("analysis", {"analysis.a": "finished"})
        self.assert_rejected("finished", "--check")
        path = self.root / "docs/analysis/features.tsv"
        rows = path.read_text(encoding="utf-8").splitlines()
        path.write_text(f"{rows[0]}\nanalysis.a\n", encoding="utf-8")
        self.assert_rejected("features.tsv", "--check")


if __name__ == "__main__":
    unittest.main()

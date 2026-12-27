"""Exercise the work planner CLI with temporary feature tables and manifests."""

import csv
import json
import os
from pathlib import Path
from runpy import run_path
import shutil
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
        self.git_env = None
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
            cwd=self.root, env=self.git_env, capture_output=True, encoding="utf-8", timeout=10,
        )

    def write_file(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def git(self, *args):
        result = subprocess.run(
            ["git", *args], cwd=self.root, env=self.git_env, capture_output=True,
            encoding="utf-8", timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def commit_fixture(self):
        if not shutil.which("git"):
            self.skipTest("Git is required for worktree fixture tests")
        self.git_env = {name: value for name, value in os.environ.items()
                        if not name.upper().startswith("GIT_")}
        self.git_env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
        self.git("init", "--quiet")
        self.git("add", ".")
        self.git("-c", "user.name=Planner Fixture", "-c", "user.email=planner@example.invalid",
                 "commit", "--quiet", "-m", "test: add planner fixture")

    def plan(self, *args):
        result = self.invoke("--json", *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def briefs(self, *args):
        result = self.invoke("--briefs", *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return [json.loads(line) for line in result.stdout.splitlines()]

    def assert_rejected(self, reason, *args):
        result = self.invoke(*args)
        output = result.stdout + result.stderr
        self.assertNotEqual(result.returncode, 0, output)
        self.assertNotIn("Traceback", output)
        self.assertIn(reason.casefold(), output.casefold())

    def test_briefs_emit_only_selected_items_in_priority_order(self):
        self.write_work("alpha", "analysis.a", workflows=["types"])
        self.write_work("beta", features={"analysis.b": "Check a live edit.", "analysis.c": "Start from a blank record.",
                                          "analysis.d": "Keep the existing case."})
        self.write_work("blocked", "analysis.e", requires=["beta"])
        self.write_work("busy", "analysis.f")
        briefs = self.briefs("--order", "coverage", "--busy", "busy")
        self.assertEqual([brief["id"] for brief in briefs], ["beta", "alpha"])
        self.assertEqual(briefs[0]["features"]["analysis.b"], {"status": "partial", "criterion": "Check a live edit."})
        self.assertEqual(briefs[0]["features"]["analysis.d"]["status"], "done")
        self.assertEqual(briefs[0]["unlocks"], ["blocked"])
        self.assertEqual(briefs[0]["files"], ["core/beta.blood"])
        self.assertEqual(briefs[1]["workflows"], ["types"])
        empty = self.invoke("--jobs", "1", "--busy", "busy", "--briefs")
        self.assertEqual((empty.returncode, empty.stdout), (0, ""), empty.stderr)
        self.assertNotEqual(self.invoke("--json", "--briefs").returncode, 0)

    def test_split_tests_partitions_files_and_preserves_legacy_briefs(self):
        files = [
            "core/units/main.blood", "tools/test_units.py", "core/units/main_tests.blood",
            "tools/graph_export.py", "tools/workflow_units.py", "TOOLS/REPORT_UNITS.PY",
            "tools/graph_units_probe.py", "tools/nested/test_example.py", "samples/workflow_fixture.py",
        ]
        self.write_work("done", "analysis.d")
        self.write_work("mixed", files=files, requires=["done"], workflows=["dump", "report:units", "graph:units"],
                        features=dict.fromkeys(["analysis.a", "analysis.b"], CRITERION))

        legacy, = self.briefs("--jobs", "1")
        self.assertEqual(legacy["files"], files)
        self.assertEqual(legacy["id"], "mixed")
        self.assertNotIn("role", legacy)
        self.assertEqual(self.plan("--jobs", "1")["selected"], ["mixed"])

        implementation = [files[index] for index in (0, 3, 7, 8)]
        verification = [files[index] for index in (1, 2, 4, 5, 6)]
        self.assertEqual(self.briefs("--split-tests", "--jobs", "2"), [
            legacy | {"files": implementation, "role": "implementation"},
            legacy | {"files": verification, "role": "verification"},
        ])
        for options in [(), ("--json",), ("--check",)]:
            with self.subTest(options=options):
                self.assert_rejected("--briefs", "--split-tests", *options)

    def test_split_tests_keeps_directory_overlap_and_test_only_claims_combined(self):
        self.write_work("directory", files=["core/feature.blood", "tools/workflow_feature.py", "docs/guide/"])
        self.write_work("overlap", "analysis.b", files=["core/package", "CORE/PACKAGE/feature_tests.blood"])
        self.write_work("tests", "analysis.c", files=["tools/test_other.py", "core/other_tests.blood"])
        self.write_work("plain", "analysis.e")

        self.assertEqual(self.briefs("--split-tests", "--jobs", "4"), [
            brief | {"role": "combined"} for brief in self.briefs("--jobs", "4")
        ])

    def test_split_tests_reserves_slots_for_both_roles_and_fills_from_later_work(self):
        self.write_work("alpha", files=["core/alpha.blood", "core/alpha_tests.blood"])
        self.write_work("beta", "analysis.b")
        self.write_work("charlie", "analysis.c", files=["core/charlie.blood", "tools/workflow_charlie.py"])
        self.write_work("delta", "analysis.e")

        def allocations(jobs, *args):
            return [(brief["id"], brief["role"]) for brief in self.briefs("--split-tests", "--jobs", jobs, *args)]

        alpha = [("alpha", "implementation"), ("alpha", "verification")]
        beta = [("beta", "combined")]
        self.assertEqual(allocations("1"), beta)
        self.assertEqual(allocations("2"), alpha)
        self.assertEqual(allocations("3"), alpha + beta)
        self.assertEqual(allocations("4"), alpha + beta + [("delta", "combined")])
        self.assertEqual(allocations("2", "--busy", "charlie"), [])
        self.assertEqual(allocations("3", "--busy", "charlie"), beta)
        self.assert_rejected("busy", "--briefs", "--split-tests", "--jobs", "1", "--busy", "charlie")
        self.assertEqual(self.briefs("--jobs", "1", "--busy", "charlie"), [])

    def test_split_tests_applies_coverage_and_conflicts_to_the_whole_item(self):
        features = self.features | {"analysis.i": "planned", "analysis.j": "planned"}
        verification = "tools/workflow_beta.py"
        edited = "core/charlie_tests.blood"
        self.write_work("alpha", files=[verification.upper()])
        self.write_work("beta", files=["core/beta.blood", verification],
                        features=dict.fromkeys(["analysis.b", "analysis.c"], CRITERION))
        self.write_work("charlie", files=["core/charlie.blood", edited],
                        features=dict.fromkeys(["analysis.e", "analysis.f", "analysis.i"], CRITERION))
        self.write_work("delta", "analysis.j")

        planner = run_path(str(PLANNER))
        items = planner["read_work_items"](self.root, features)
        options = dict(split_tests=True, order="coverage", jobs=3, local_edits=[edited])
        plan = planner["plan_work"](features, items, **options)
        self.assertEqual(plan["selected"], ["beta", "delta"])
        self.assertEqual(plan["skipped"], {"charlie": {"reason": "local-edits", "paths": [edited]}})
        busy_plan = planner["plan_work"](features, items, busy=["beta"], **options)
        self.assertEqual(busy_plan["selected"], ["delta"])

    def test_feature_status_controls_completion_and_dependencies(self):
        self.write_work("dependent", "analysis.c", requires=["mixed"])
        self.write_work("complete", "analysis.d")
        workflows = ["dump", "report:calls-pages", "graph:viewport"]
        self.write_work("mixed", requires=["complete"], workflows=workflows, features={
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
        self.assertEqual(mixed["workflows"], workflows)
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

    def test_coverage_order_counts_only_unfinished_features_and_immediate_unlocks(self):
        extra = {f"analysis.{suffix}": "planned" for suffix in "ijklmnop"}
        self.write_features("analysis", self.features | extra | {"analysis.l": "partial"})
        self.write_work("omega", requires=["alpha", "complete"],
                        features=dict.fromkeys(["analysis.b", "analysis.h"], CRITERION))
        self.write_work("later", "analysis.e", requires=["alpha"])
        self.write_work("join", "analysis.i", requires=["alpha", "charlie"])
        self.write_work("transitive", "analysis.n", requires=["omega"])
        self.write_work("complete", "analysis.d")
        self.write_work("zeta", features=dict.fromkeys(["analysis.j", "analysis.k", "analysis.l"], CRITERION))
        self.write_work("charlie", features=dict.fromkeys(["analysis.c", "analysis.f", "analysis.m"], CRITERION))
        self.write_work("beta", features=dict.fromkeys(["analysis.o", "analysis.p"], CRITERION))
        self.write_work("alpha", features=dict.fromkeys(["analysis.a", "analysis.g"], CRITERION))

        default = self.plan()
        self.assertEqual(default, self.plan("--order", "name"))
        self.assertEqual(default["selected"], ["alpha", "beta", "charlie", "zeta"])
        plan = self.plan("--order", "coverage")
        self.assertEqual(plan["selected"], ["charlie", "zeta", "alpha", "beta"])
        self.assertEqual(set(plan), set(default))
        self.assertEqual(self.plan("--order", "coverage", "--jobs", "2")["selected"], ["charlie", "zeta"])

        for name, (unfinished, unlocks, score) in {
            "alpha": (1, ["later", "omega"], 3),
            "beta": (2, [], 2),
            "charlie": (3, [], 3),
            "zeta": (3, [], 3),
            "omega": (1, ["transitive"], 2),
            "complete": (0, [], 0),
        }.items():
            with self.subTest(work=name):
                self.assertEqual(plan["work"][name], default["work"][name] | {
                    "unfinished": unfinished, "unlocks": unlocks, "score": score,
                })

        busy = self.plan("--order", "coverage", "--busy", "omega")
        self.assertEqual(busy["selected"], ["charlie", "zeta", "beta"])
        self.assertEqual(busy["work"]["alpha"]["unlocks"], ["later"])
        self.assertEqual(busy["work"]["alpha"]["score"], 2)

    def test_coverage_order_still_respects_edit_and_path_reservations(self):
        features = self.features | {f"analysis.{suffix}": "planned" for suffix in "ijklm"}
        self.write_work("alpha", files=["core/shared/"])
        self.write_work("bravo", files=["CORE/SHARED/child.blood"],
                        features=dict.fromkeys(["analysis.b", "analysis.c"], CRITERION))
        self.write_work("charlie", files=["core/edited/"],
                        features=dict.fromkeys(["analysis.f", "analysis.i", "analysis.j"], CRITERION))
        self.write_work("delta", files=["host/reserved.blood"],
                        features=dict.fromkeys(["analysis.e", "analysis.k"], CRITERION))
        self.write_work("echo", "analysis.l")
        self.write_work("foxtrot", "analysis.m")
        self.write_work("reserved", "analysis.d", files=["host/"])

        planner = run_path(str(PLANNER))
        work_items = planner["read_work_items"](self.root, features)
        edited = "core/edited/local.blood"
        plan = planner["plan_work"](features, work_items, order="coverage", jobs=3,
                                    busy=["reserved"], local_edits=[edited])
        self.assertEqual(plan["selected"], ["bravo", "echo"])
        self.assertEqual(plan["skipped"], {"charlie": {"reason": "local-edits", "paths": [edited]}})
        self.assertEqual(plan["work"]["reserved"]["state"], "busy")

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

    def test_avoid_edits_handles_git_status_paths_and_ignores(self):
        staged = "core/units/staged.blood"
        unstaged = "core/units/unstaged.blood"
        untracked = "core/units/nested/new name.blood"
        ignored = "core/ignored.blood"
        self.write_work("alpha", files=[staged])
        self.write_work("bravo", "analysis.b", files=[unstaged.upper()])
        self.write_work("charlie", "analysis.c", files=[untracked])
        self.write_work("foxtrot", "analysis.e", files=["core/units/"])
        self.write_work("echo", "analysis.f", files=[ignored, "core/units-old/clean.blood"])
        self.write_file(".gitignore", f"/{ignored}\n")
        self.write_file(staged, "original\n")
        self.write_file(unstaged, "original\n")
        self.commit_fixture()
        self.assertEqual(self.plan("--avoid-edits")["skipped"], {})

        self.write_file(staged, "staged change\n")
        self.git("add", "--", staged)
        self.write_file(unstaged, "unstaged change\n")
        self.write_file(untracked, "untracked change\n")
        self.write_file(ignored, "ignored change\n")
        status = self.git("status", "--porcelain", "--untracked-files=all")

        default = self.plan("--jobs", "1")
        self.assertEqual(default["selected"], ["alpha"])
        self.assertNotIn("skipped", default)
        plan = self.plan("--avoid-edits", "--jobs", "1")
        self.assertEqual(plan["selected"], ["echo"])
        self.assertEqual({name: row["state"] for name, row in plan["work"].items()},
                         {name: "ready" for name in plan["work"]})
        self.assertEqual(plan["skipped"], {
            "alpha": {"reason": "local-edits", "paths": [staged]},
            "bravo": {"reason": "local-edits", "paths": [unstaged]},
            "charlie": {"reason": "local-edits", "paths": [untracked]},
            "foxtrot": {"reason": "local-edits", "paths": sorted([staged, unstaged, untracked])},
        })
        checked = self.invoke("--check", "--avoid-edits")
        self.assertEqual(checked.returncode, 0, checked.stderr)
        self.assertEqual(self.git("status", "--porcelain", "--untracked-files=all"), status)

    def test_avoid_edits_preserves_busy_reservations_and_job_limit(self):
        edited = "core/units/edited.blood"
        self.write_work("alpha", files=["core/units/"])
        self.write_work("bravo", "analysis.b", files=["core/units/reserved.blood"])
        self.write_work("charlie", "analysis.c", files=[edited])
        self.write_work("delta", "analysis.e")
        self.commit_fixture()
        self.write_file(edited, "untracked change\n")

        busy = ("--avoid-edits", "--busy", "alpha")
        plan = self.plan(*busy, "--jobs", "2")
        self.assertEqual(plan["work"]["alpha"]["state"], "busy")
        self.assertEqual(plan["selected"], ["delta"])
        self.assertEqual(plan["skipped"], {
            "charlie": {"reason": "local-edits", "paths": [edited]},
        })
        self.assertEqual(self.plan(*busy, "--jobs", "1")["selected"], [])
        self.assert_rejected("busy", *busy, "--busy", "bravo")

    def test_avoid_edits_protects_both_paths_of_a_staged_rename(self):
        source = "core/source name.blood"
        destination = "core/destination name.blood"
        self.write_work("alpha", files=[source])
        self.write_work("bravo", "analysis.b", files=[destination])
        self.write_work("charlie", "analysis.c")
        self.write_file(source, "original\n")
        self.commit_fixture()
        self.git("mv", "--", source, destination)

        plan = self.plan("--avoid-edits")
        self.assertEqual(plan["selected"], ["charlie"])
        self.assertEqual(plan["skipped"], {
            "alpha": {"reason": "local-edits", "paths": [source]},
            "bravo": {"reason": "local-edits", "paths": [destination]},
        })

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
            ({"workflows": ["report:"]}, "workflows"),
            ({"workflows": ["report:../calls"]}, "workflows"),
            ({"workflows": ["graph:"]}, "workflows"),
            ({"workflows": ["graph:../viewport"]}, "workflows"),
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

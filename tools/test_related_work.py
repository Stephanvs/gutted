"""Exercise related feature discovery with temporary inventory and work manifests."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


RELATED_WORK = Path(__file__).with_name("related_work.py").resolve()
BROAD = "ghidra:document:ChangeHistory"
FOCUSED = "ida:action:selecttype"


class RelatedWorkTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def write_area(self, area, rows):
        features = ["id\tfeature\tsummary\tghidra\tida\tlayer\tstatus"]
        sources = ["feature\tsource"]
        for name, status, *citations in rows:
            feature = f"{area}.{name}"
            features.append(f"{feature}\t{name}\tSummary for {feature}.\t-\tEvidence\tcore\t{status}")
            sources.extend(f"{feature}\t{source}" for source in citations)
        self.write(f"docs/{area}/features.tsv", "\n".join(features) + "\n")
        self.write(f"docs/{area}/sources.tsv", "\n".join(sources) + "\n")

    def write_work(self, work_id, *features):
        self.write(f"tools/work_items/{work_id}.json", json.dumps({
            "title": work_id,
            "requires": [],
            "files": [f"core/{work_id}.blood"],
            "features": {feature: "The sample validates the behavior." for feature in features},
            "workflows": [],
        }))

    def invoke(self, *args):
        return subprocess.run(
            [sys.executable, "-B", str(RELATED_WORK), "--root", str(self.root), *args],
            cwd=self.root, capture_output=True, encoding="utf-8", timeout=10,
        )

    def query(self, *args):
        result = self.invoke("--json", *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_prefers_focused_cross_area_sources_and_breaks_ties_by_id(self):
        analysis = [("seed", "planned", BROAD, FOCUSED), ("broad", "planned", BROAD)]
        types = [
            ("beta", "planned", FOCUSED),
            ("alpha", "partial", FOCUSED, FOCUSED, FOCUSED),
            ("done", "done", BROAD),
            ("claimed", "partial", BROAD),
            ("different-provider", "planned", "ghidra:action:selecttype"),
        ]
        self.write_area("analysis", analysis)
        self.write_area("types", types)
        self.write_work("claimed", "types.claimed")

        expected = {
            "seed": "analysis.seed",
            "seed_features": ["analysis.seed"],
            "related": [
                {"id": "types.alpha", "status": "partial", "summary": "Summary for types.alpha.",
                 "shared_sources": [FOCUSED]},
                {"id": "types.beta", "status": "planned", "summary": "Summary for types.beta.",
                 "shared_sources": [FOCUSED]},
                {"id": "analysis.broad", "status": "planned", "summary": "Summary for analysis.broad.",
                 "shared_sources": [BROAD]},
            ],
        }
        self.assertEqual(self.query("analysis.seed"), expected)
        self.write_area("analysis", reversed(analysis))
        self.write_area("types", reversed(types))
        self.assertEqual(self.query("analysis.seed"), expected)
        self.assertEqual(self.query("analysis.seed", "--limit", "1")["related"], expected["related"][:1])

    def test_work_seed_combines_sources_from_every_claim(self):
        exact = "ghidra:help:Base/DataPlugin_Data.htm"
        self.write_area("analysis", [("first", "partial", exact), ("second", "done", exact, FOCUSED)])
        self.write_area("types", [("combined", "planned", FOCUSED, exact), ("second-only", "partial", FOCUSED)])
        self.write_work("review-types", "analysis.second", "analysis.first")

        report = self.query("review-types")
        self.assertEqual(report["seed_features"], ["analysis.first", "analysis.second"])
        self.assertEqual([match["id"] for match in report["related"]], ["types.combined", "types.second-only"])
        self.assertEqual(report["related"][0]["shared_sources"], [exact, FOCUSED])

        result = self.invoke("review-types", "--limit", "1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("types.combined  [planned]  Summary for types.combined.", result.stdout)
        self.assertIn(exact, result.stdout)
        self.assertIn(FOCUSED, result.stdout)

    def test_default_and_maximum_limit(self):
        rows = [("seed", "done", BROAD)]
        rows.extend((f"candidate-{index:03}", "planned", BROAD) for index in range(101))
        self.write_area("analysis", rows)

        self.assertEqual(len(self.query("analysis.seed")["related"]), 10)
        self.assertEqual(len(self.query("analysis.seed", "--limit", "100")["related"]), 100)
        for limit in ("0", "101"):
            with self.subTest(limit=limit):
                result = self.invoke("analysis.seed", "--limit", limit)
                self.assertEqual(result.returncode, 2)
                self.assertIn("--limit must be between 1 and 100", result.stderr)

    def test_no_matches_and_unknown_seed(self):
        self.write_area("analysis", [("seed", "done"), ("other", "planned", FOCUSED)])

        self.assertEqual(self.query("analysis.seed")["related"], [])
        result = self.invoke("analysis.missing")
        self.assertEqual(result.returncode, 2)
        self.assertIn("unknown feature or work id 'analysis.missing'", result.stderr)


if __name__ == "__main__":
    unittest.main()

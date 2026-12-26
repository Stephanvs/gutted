"""Verify delivery measurements against a temporary Git repository."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest

import delivery


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        repository = TemporaryDirectory(prefix="delivery-test-")
        self.addCleanup(repository.cleanup)
        self.root = Path(repository.name)
        self.git("init", "--quiet")
        (self.root / ".gitignore").write_text("/build/\n", encoding="utf-8")
        self.write_features("sample", {
            "sample.finished": "partial",
            "sample.lost": "done",
            "sample.progress": "planned",
            "sample.backlog": "partial",
            "sample.removed": "done",
            "sample.same": "partial",
        })
        self.write_features("old", {"old.gone": "planned"})
        self.base = self.commit("chore: add initial inventory")
        self.write_features("sample", {
            "sample.finished": "done",
            "sample.lost": "partial",
            "sample.progress": "partial",
            "sample.backlog": "planned",
            "sample.added": "done",
            "sample.same": "partial",
        })
        (self.root / "docs" / "old" / "features.tsv").unlink()
        self.write_features("new", {"new.entry": "partial"})
        self.rev = self.commit("chore: update feature statuses")

    def git(self, *args):
        result = subprocess.run(
            ["git", "-c", "user.name=Delivery Test", "-c", "user.email=delivery-test@example.invalid", *args],
            cwd=self.root, capture_output=True, text=True, check=True,
        )
        return result.stdout.strip()

    def write_features(self, area, statuses):
        path = self.root / "docs" / area / "features.tsv"
        path.parent.mkdir(parents=True, exist_ok=True)
        rows = [f"{feature}\tName\tSummary\tGhidra\t-\tcore\t{status}\n" for feature, status in statuses.items()]
        path.write_text("id\tfeature\tsummary\tghidra\tida\tlayer\tstatus\n" + "".join(rows), encoding="utf-8")

    def commit(self, message):
        self.git("add", "--", ".gitignore", "docs")
        self.git("commit", "--quiet", "--no-gpg-sign", "-m", message)
        return self.git("rev-parse", "HEAD")

    def run_command(self, *args):
        output = StringIO()
        with redirect_stdout(output):
            delivery.main(args, root=self.root)
        return output.getvalue()

    def record_args(self, name, start="2026-12-26T14:00:00+01:00", end="2026-12-26T15:00:00+01:00"):
        return ("record", name, "--start", start, "--end", end, "--base", self.base, "--rev", "HEAD")

    def test_compare_committed_inventories(self):
        self.write_features("sample", {"sample.finished": "planned"})
        result = json.loads(self.run_command("diff", "--base", "HEAD^", "--rev", "HEAD", "--json"))
        self.assertEqual(result["base"], self.base)
        self.assertEqual(result["rev"], self.rev)
        self.assertEqual(result["features"], {
            "newly_done": ["sample.finished"],
            "regressed": ["sample.backlog", "sample.lost"],
            "newly_partial": ["sample.progress"],
            "added": {"new.entry": "partial", "sample.added": "done"},
            "removed": {"old.gone": "planned", "sample.removed": "done"},
        })

    def test_record_and_report_union_of_windows(self):
        self.assertEqual(self.run_command(
            *self.record_args("first"), "--accepted", "Browse symbols", "--rework", "2",
            "--wait-seconds", "900", "--agent-seconds", "6000", "--cost-cents", "125",
        ).strip(), "build/delivery/batch-first.json")
        self.run_command(
            *self.record_args("second", "2026-12-26T13:30:00Z", "2026-12-26T15:00:00Z"),
            "--accepted", "Browse symbols", "--accepted", "Inspect fields", "--wait-seconds", "0",
        )
        self.run_command(*self.record_args("third", "2026-12-26T16:00:00Z", "2026-12-26T17:00:00Z"))
        result = json.loads(self.run_command("report", "--json"))
        self.assertEqual([batch["name"] for batch in result["batches"]], ["third", "second", "first"])
        self.assertEqual(result["batches"][-1]["start"], "2026-12-26T13:00:00+00:00")
        self.assertEqual(result["batches"][-1]["rev"], self.rev)
        self.assertEqual(result["elapsed_seconds"], 10800)
        self.assertEqual(result["accepted"], ["Browse symbols", "Inspect fields"])
        self.assertEqual(result["accepted_per_elapsed_hour"], 2 / 3)
        self.assertEqual(result["rework"], {"total": 2, "batches_reported": 1})
        self.assertEqual(result["wait_seconds"], {"total": 900, "batches_reported": 2})
        self.assertEqual(result["agent_seconds"], {"total": 6000, "batches_reported": 1})
        self.assertEqual(result["cost_cents"], {"total": 125, "batches_reported": 1})
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_text_report_uses_singular_for_one_batch_and_workflow(self):
        self.run_command(*self.record_args("sample"), "--accepted", "Browse symbols", "--rework", "1")
        summary, rework, row = self.run_command("report").splitlines()
        self.assertEqual(summary, "1 batch, 1.00 elapsed hour, 1 distinct accepted workflow, "
                                  "1.00 accepted per elapsed hour")
        self.assertEqual(rework, "Rework events 1 (1/1 reported)")
        self.assertIn("1 workflow accepted", row)

    def test_no_records_and_latest_ten(self):
        self.assertIsNone(json.loads(self.run_command("report", "--json"))["accepted_per_elapsed_hour"])
        path = self.root / self.run_command(*self.record_args("sample")).strip()
        template = json.loads(path.read_text(encoding="utf-8"))
        path.unlink()
        for day in reversed(range(1, 13)):
            batch = {
                **template,
                "name": f"day-{day}",
                "start": f"2026-12-{day:02d}T00:00:00+00:00",
                "end": f"2026-12-{day:02d}T01:00:00+00:00",
                "accepted": [f"Workflow {day}"],
            }
            path.with_name(f"batch-{batch['name']}.json").write_text(json.dumps(batch), encoding="utf-8")
        result = json.loads(self.run_command("report", "--json"))
        self.assertEqual([batch["name"] for batch in result["batches"]], [f"day-{day}" for day in range(12, 2, -1)])
        self.assertEqual(result["accepted_per_elapsed_hour"], 1)

    def test_invalid_inputs_and_immutable_names(self):
        path = self.root / self.run_command(*self.record_args("sample"), "--accepted", "First").strip()
        original = path.read_bytes()
        for args, message in (
            (self.record_args("sample"), "already exists"),
            (self.record_args("../escape"), "batch name"),
            (self.record_args("no-offset", "2026-12-26T14:00:00"), "timestamp with an offset"),
            (self.record_args("same", end="2026-12-26T13:00:00Z"), "later than --start"),
            ((*self.record_args("negative"), "--rework", "-1"), "nonnegative integer"),
            ((*self.record_args("wait"), "--wait-seconds", "3601"), "cannot exceed"),
            ((*self.record_args("duplicates"), "--accepted", "A", "--accepted", "A "), "unique"),
            ((*self.record_args("empty"), "--accepted", " "), "nonempty"),
            ((*self.record_args("invalid-ref"), "--rev", "missing"), "fatal:"),
        ):
            error = StringIO()
            with self.subTest(args=args), redirect_stderr(error), self.assertRaises(SystemExit) as failure:
                self.run_command(*args)
            self.assertEqual(failure.exception.code, 2)
            self.assertIn(message, error.getvalue())
        self.assertEqual(path.read_bytes(), original)
        self.assertEqual(list(path.parent.iterdir()), [path])


if __name__ == "__main__":
    unittest.main()

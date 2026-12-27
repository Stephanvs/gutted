"""Verify delivery measurements against a temporary Git repository."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import delivery


def command_text(root, *args):
    output = StringIO()
    with redirect_stdout(output):
        delivery.main(args, root=root)
    return output.getvalue()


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
        return command_text(self.root, *args)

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
        summary, *metrics, row = self.run_command("report").splitlines()
        self.assertEqual(summary, "1 batch, 1.00 elapsed hour, 1 distinct accepted workflow, "
                                  "1.00 accepted per elapsed hour")
        self.assertIn("Rework events 1 (1/1 reported)", metrics)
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


class ThroughputTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory(prefix="delivery-report-test-")
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.states = {}
        git = patch.object(delivery, "git", side_effect=self.read_git)
        self.addCleanup(git.stop)
        git.start()
        ancestry = patch.object(delivery, "is_ancestor", side_effect=lambda root, before, after: before <= after)
        self.addCleanup(ancestry.stop)
        ancestry.start()

    def state(self, **features):
        commit = f"{len(self.states) + 1:040x}"
        self.states[commit] = {f"sample.{name.replace('_', '-')}": value for name, value in features.items()}
        return commit

    def read_git(self, root, command, *args):
        self.assertEqual(root, self.root)
        if command == "rev-parse":
            commit = args[-1].removesuffix("^{commit}")
            self.assertIn(commit, self.states)
            return f"{commit}\n"
        if command == "ls-tree":
            return "docs/sample/features.tsv\0"
        if command == "cat-file":
            commit, path = args[-1].split(":", 1)
            self.assertEqual(path, "docs/sample/features.tsv")
            if commit not in self.states:
                raise ValueError(f"missing commit {commit}")
            rows = (f"{name}\t{status}\n" for name, status in self.states[commit].items())
            return "id\tstatus\n" + "".join(rows)
        self.fail(f"Unexpected Git operation {command!r}")

    def record(self, name, first, last, start, end, *options):
        command_text(self.root, "record", name, "--base", first, "--rev", last,
                     "--start", start, "--end", end, *options)

    def report(self):
        return json.loads(command_text(self.root, "report", "--json"))

    def test_empty_report_has_no_feature_rate(self):
        result = self.report()
        self.assertEqual(result["batches"], [])
        self.assertEqual(result["completed_features"], [])
        self.assertEqual(result["lost_features"], [])
        self.assertEqual(result["net_completed_count"], 0)
        self.assertIsNone(result["net_completed_per_elapsed_hour"])
        self.assertEqual(result["regressed_features"], [])
        self.assertEqual(result["regressed_feature_count"], 0)
        self.assertEqual(command_text(self.root, "report"), "No recorded delivery batches.\n")

    def test_missing_inventory_history_preserves_reported_workflow_and_regression_counts(self):
        base = self.state(was_done="done")
        later = self.state(was_done="partial")
        self.record("older", base, later, "2026-12-26T13:00:00Z", "2026-12-26T14:00:00Z",
                    "--accepted", "Browse symbols")
        del self.states[base]

        result = self.report()
        self.assertIsNone(result["completed_features"])
        self.assertIsNone(result["lost_features"])
        self.assertIsNone(result["net_completed_count"])
        self.assertIsNone(result["net_completed_per_elapsed_hour"])
        self.assertEqual(result["accepted_per_elapsed_hour"], 1)
        self.assertEqual(result["regressed_features"], ["sample.was-done"])
        self.assertEqual(result["regressed_feature_count"], 1)
        self.assertIn("Inventory feature throughput unavailable, 1 unique regression recorded",
                      command_text(self.root, "report"))

    def test_overlapping_batches_count_repeated_completions_and_hours_once(self):
        base = self.state(one="partial", two="planned", removed="done", stable="done")
        first = self.state(one="done", two="planned", added="done", stable="done")
        later = self.state(one="done", two="done", added="done", stable="done")
        self.record("first", base, first, "2026-12-26T14:00:00+01:00", "2026-12-26T15:00:00+01:00",
                    "--accepted", "Browse symbols", "--rework", "2")
        self.record("overlap", base, later, "2026-12-26T13:30:00Z", "2026-12-26T15:00:00Z",
                    "--accepted", "Browse symbols", "--accepted", "Inspect fields")
        self.record("older-tip", base, first, "2026-12-26T16:00:00Z", "2026-12-26T17:00:00Z")

        result = self.report()
        self.assertEqual([batch["features"]["newly_done"] for batch in result["batches"]],
                         [["sample.one"], ["sample.one", "sample.two"], ["sample.one"]])
        self.assertEqual(result["elapsed_seconds"], 10800)
        self.assertEqual(result["completed_features"], ["sample.one", "sample.two"])
        self.assertEqual(result["completed_feature_count"], 2)
        self.assertEqual(result["lost_features"], [])
        self.assertEqual(result["lost_feature_count"], 0)
        self.assertEqual(result["net_completed_count"], 2)
        self.assertEqual(result["net_completed_per_elapsed_hour"], 2 / 3)
        self.assertEqual(result["regressed_features"], [])
        self.assertEqual(result["accepted"], ["Browse symbols", "Inspect fields"])
        self.assertEqual(result["accepted_per_elapsed_hour"], 2 / 3)
        self.assertEqual(result["rework"], {"total": 2, "batches_reported": 1})
        lines = command_text(self.root, "report").splitlines()
        self.assertEqual(lines[:3], [
            "3 batches, 3.00 elapsed hours, 2 distinct accepted workflows, 0.67 accepted per elapsed hour",
            "Inventory features 2 completed, 0 lost, 2 net, 0.67 net completions per elapsed hour, "
            "0 unique regressions recorded",
            "Rework events 2 (1/3 reported)",
        ])

    def test_regression_and_recovery_use_distinct_net_transitions(self):
        base = self.state(lost="done", also_lost="done", restored="done", lasting="partial", temporary="partial",
                          lowering="partial", removed="done")
        middle = self.state(lost="partial", also_lost="partial", restored="partial", lasting="done", temporary="done",
                            lowering="planned", added="done")
        end = self.state(lost="partial", also_lost="planned", restored="done", lasting="done", temporary="partial",
                         lowering="planned", added="done")
        self.record("regression", base, middle, "2026-12-26T13:00:00Z", "2026-12-26T14:00:00Z")
        self.record("recovery", middle, end, "2026-12-26T13:30:00Z", "2026-12-26T15:00:00Z")

        result = self.report()
        self.assertEqual(result["completed_features"], ["sample.lasting"])
        self.assertEqual(result["completed_feature_count"], 1)
        self.assertEqual(result["lost_features"], ["sample.also-lost", "sample.lost"])
        self.assertEqual(result["lost_feature_count"], 2)
        self.assertEqual(result["net_completed_count"], -1)
        self.assertEqual(result["net_completed_per_elapsed_hour"], -0.5)
        self.assertEqual(result["regressed_features"], [
            "sample.also-lost", "sample.lost", "sample.lowering", "sample.restored", "sample.temporary",
        ])
        self.assertEqual(result["regressed_feature_count"], 5)
        self.assertIn("Inventory features 1 completed, 2 lost, -1 net, -0.50 net completions per elapsed hour, "
                      "5 unique regressions recorded", command_text(self.root, "report"))

    def test_feature_rate_uses_only_the_latest_ten_windows(self):
        base = self.state(old="partial", retained="partial")
        cutoff = self.state(old="done", retained="partial")
        latest = self.state(old="done", retained="done")
        for day in reversed(range(1, 13)):
            first, last = (base, cutoff) if day <= 2 else (cutoff, latest)
            self.record(f"day-{day}", first, last,
                        f"2026-12-{day:02d}T00:00:00Z", f"2026-12-{day:02d}T01:00:00Z")

        result = self.report()
        self.assertEqual([batch["name"] for batch in result["batches"]], [f"day-{day}" for day in range(12, 2, -1)])
        self.assertEqual(result["elapsed_seconds"], 36000)
        self.assertEqual(result["completed_features"], ["sample.retained"])
        self.assertEqual(result["net_completed_count"], 1)
        self.assertEqual(result["net_completed_per_elapsed_hour"], 0.1)


if __name__ == "__main__":
    unittest.main()

"""Exercise the local Gutted CLI client with fixture subprocess responses."""

from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest
from unittest.mock import patch

import _gut_cli


DONE = {"Done": {"message": "Résumé enregistré."}}
IDENTIFIED = [
    {"Page": {"text": {"text": "--préfixe: ELF", "spans": []}}},
    {"Page": {"text": {"text": "archive de test: ZIP", "spans": []}}},
]


def json_line(value):
    return json.dumps(value, ensure_ascii=False) + "\n"


class GutCliTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory(prefix="gut-cli-test-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.executable = self.root / "tool folder" / "gut.exe"
        self.client = _gut_cli.CliClient(self.executable, cwd=self.root, timeout=2.75)
        runner = patch.object(_gut_cli.subprocess, "run")
        self.addCleanup(runner.stop)
        self.run = runner.start()
        self.respond(json_line(DONE))

    def respond(self, stdout="", stderr="", status=0):
        def finish(argv, **kwargs):
            if kwargs.get("text") or kwargs.get("encoding") or kwargs.get("universal_newlines"):
                return subprocess.CompletedProcess(argv, status, stdout, stderr)
            data = stdout.encode("utf-8") if isinstance(stdout, str) else stdout
            return subprocess.CompletedProcess(argv, status, data, stderr.encode("utf-8"))

        self.run.side_effect = finish

    def invocation(self):
        args, kwargs = self.run.call_args
        self.assertEqual(len(args), 1)
        argv, = args
        self.assertIsInstance(argv, (list, tuple))
        self.assertFalse(kwargs.get("shell", False))
        return list(argv), kwargs

    def test_literal_positionals_use_a_shell_free_vector_and_configured_cwd(self):
        project = Path("-démo & annotations.gut")
        client = _gut_cli.CliClient(self.executable, project=project, cwd=self.root, suggest=True, timeout=2.75)
        name, comment = "--entrée", 'Éditer "ce texte" & conserver les signes $()'
        reply = client._invoke("comment", (("place", "str", name), ("text", "str", comment)),
                               (("append", "bool", True), ("position", "Option<CommentPosition>", None)))
        self.assertEqual(reply, DONE)
        self.run.assert_called_once()
        argv, kwargs = self.invocation()
        command = argv.index("comment")
        self.assertEqual(Path(argv[0]), self.executable)
        self.assertCountEqual(argv[1:command], ["--json", "--project", str(project), "--suggest"])
        self.assertEqual(argv[argv.index("--project") + 1], str(project))
        self.assertEqual(argv[command + 1:], ["--append", "--", name, comment])
        self.assertEqual(Path(kwargs["cwd"]), self.root)
        self.assertEqual(kwargs["timeout"], 2.75)

    def test_concurrent_clients_keep_environment_overrides_and_working_directories_separate(self):
        first_cwd = self.root / "first project"
        second_cwd = self.root / "second project"
        cache = Path("relative cache")
        library = Path("relative library.gut")
        first = _gut_cli.CliClient(self.executable, cwd=first_cwd, cache=cache, library=library)
        second = _gut_cli.CliClient(self.executable, cwd=second_cwd, cache="")
        barrier = Barrier(2, timeout=5)
        finish = self.run.side_effect

        def finish_together(argv, **kwargs):
            barrier.wait()
            return finish(argv, **kwargs)

        self.run.side_effect = finish_together
        ambient = {"GUT_CACHE": "ambient cache", "GUT_LIBRARY": "ambient library", "GUT_CLI_TEST": "inherited"}
        with patch.dict(os.environ, ambient):
            parent_environment = os.environ.copy()
            with ThreadPoolExecutor(max_workers=2) as executor:
                first_reply = executor.submit(first._invoke, "overview")
                second_reply = executor.submit(second._invoke, "overview")
                self.assertEqual(first_reply.result(), DONE)
                self.assertEqual(second_reply.result(), DONE)
            self.assertEqual(dict(os.environ), parent_environment)

        self.assertEqual(self.run.call_count, 2)
        environments = {Path(call.kwargs["cwd"]): call.kwargs["env"] for call in self.run.call_args_list}
        self.assertEqual(environments[first_cwd], {
            **parent_environment, "GUT_CACHE": str(cache), "GUT_LIBRARY": str(library),
        })
        self.assertEqual(environments[second_cwd], {**parent_environment, "GUT_CACHE": ""})
        self.assertIsNot(environments[first_cwd], environments[second_cwd])

    def test_omitted_paths_inherit_the_environment_at_each_invocation(self):
        for value in ("first", "second"):
            with patch.dict(os.environ, {"GUT_CACHE": value, "GUT_LIBRARY": value, "GUT_CLI_TEST": value}):
                self.client._invoke("overview")
                _, kwargs = self.invocation()
                self.assertEqual(kwargs["env"], os.environ.copy())

    def test_invalid_cache_and_library_types_are_refused_at_construction(self):
        for option in ("cache", "library"):
            for value in (b"bytes path", 42):
                with self.subTest(option=option, value=value), self.assertRaisesRegex(TypeError, option):
                    _gut_cli.CliClient(self.executable, **{option: value})
        self.run.assert_not_called()

    def test_repeated_options_keep_order_and_literals_and_omit_disabled_options(self):
        result = self.client._invoke("find-types", options=(
            ("name", "Option<str>", "--structure imbriquée"),
            ("kind", "Vec<TypeKind>", ("struct", "alias", "struct")),
            ("size", "Vec<str>", []),
            ("member", "Option<str>", None),
            ("ignore_case", "bool", False),
            ("after", "Option<str>", ""),
        ))
        self.assertEqual(result, DONE)
        argv, _ = self.invocation()
        self.assertEqual(argv[argv.index("find-types") + 1:], [
            "--name", "--structure imbriquée", "--kind", "struct", "--kind", "alias", "--kind", "struct",
            "--after", "", "--",
        ])

    def test_optional_positionals_and_options_can_be_omitted(self):
        reply = self.client._invoke("members", (("file", "str", "--archive.zip"), ("folder", "Option<str>", None)),
                                    (("limit", "Option<u64>", None), ("after", "Option<str>", "--")))
        self.assertEqual(reply, DONE)
        argv, _ = self.invocation()
        self.assertEqual(argv[argv.index("members") + 1:], ["--after", "--", "--", "--archive.zip"])
        self.assertNotIn("--output", argv)

    def test_u64_encodes_both_unsigned_boundaries(self):
        for value in (0, (1 << 64) - 1):
            with self.subTest(value=value):
                self.client._invoke("dump", (("place", "str", "entry"),), (("count", "u64", value),))
                argv, _ = self.invocation()
                self.assertEqual(argv[argv.index("--count") + 1], str(value))
                self.client._invoke("dump", (("place", "str", "entry"),), (("count", "Option<u64>", value),))
                argv, _ = self.invocation()
                self.assertEqual(argv[argv.index("--count") + 1], str(value))

    def test_invalid_values_are_refused_before_launch(self):
        for blood_type, value, error in [
            ("u64", -1, ValueError), ("u64", 1 << 64, ValueError), ("u64", True, TypeError),
            ("u64", 2.0, TypeError), ("Option<u64>", "2", TypeError), ("Option<u64>", False, TypeError),
            ("bool", "true", TypeError), ("bool", 1, TypeError), ("str", False, TypeError),
            ("Option<str>", 7, TypeError), ("Vec<str>", "name", TypeError),
            ("Vec<str>", b"name", TypeError), ("Vec<str>", Path("name"), TypeError),
            ("Vec<str>", {"name"}, TypeError), ("Vec<str>", ["name", 2], TypeError),
        ]:
            with self.subTest(blood_type=blood_type, value=value), self.assertRaises(error):
                self.client._invoke("fixture", options=(("field", blood_type, value),))
        with self.assertRaises(TypeError):
            self.client._invoke("open", (("file", "str", None),))
        self.run.assert_not_called()

    def test_structured_refusal_and_unstructured_process_failure(self):
        refusal = {"reason": "BadInput", "message": "Entrée introuvable.", "hint": "Sélectionnez une adresse."}
        self.respond(stderr=json_line(refusal), status=1)
        with self.assertRaises(_gut_cli.GuttedError) as failed:
            self.client._invoke("overview")
        self.assertEqual(failed.exception.returncode, 1)
        for field, value in refusal.items():
            self.assertEqual(getattr(failed.exception, field), value)

        self.respond(stderr="error: unexpected argument\n", status=2)
        with self.assertRaises(_gut_cli.GuttedError) as failed:
            self.client._invoke("overview")
        self.assertEqual(failed.exception.reason, "CliError")
        self.assertEqual(failed.exception.returncode, 2)
        self.assertIn("unexpected argument", str(failed.exception))

    def test_malformed_or_untagged_success_output_is_refused(self):
        for stdout in ("", "not JSON\n", "[]\n", "null\n", "{}\n", json_line(DONE) * 2,
                       json_line({**DONE, **IDENTIFIED[0]}), b"\xff", '{"Done":{},"Done":{}}',
                       '{"Done":{"message":NaN}}'):
            with self.subTest(stdout=stdout):
                self.respond(stdout)
                with self.assertRaises(_gut_cli.GuttedError) as failed:
                    self.client._invoke("overview")
                self.assertEqual(failed.exception.reason, "InvalidOutput")

    def test_identify_returns_multiple_answers_and_preserves_partial_failure(self):
        files = (("files", "Vec<str>", ["--préfixe", "archive de test", "--préfixe"]),)
        answers = [*IDENTIFIED, IDENTIFIED[0]]
        self.respond("".join(json_line(answer) for answer in answers))
        self.assertEqual(self.client._invoke("identify", files), answers)
        argv, _ = self.invocation()
        self.assertEqual(argv[argv.index("identify") + 1:], ["--", *files[0][2]])

        refusal = {"reason": "FileTrouble", "message": "Could not read the second file.", "hint": ""}
        self.respond(json_line(IDENTIFIED[0]), json_line(refusal), status=1)
        with self.assertRaises(_gut_cli.GuttedError) as failed:
            self.client._invoke("identify", files)
        self.assertEqual(failed.exception.reason, "FileTrouble")
        self.assertEqual(failed.exception.returncode, 1)
        self.assertEqual(failed.exception.partial_results, IDENTIFIED[:1])

    def test_identify_validates_stream_count_and_answer_lines(self):
        self.respond()
        self.assertEqual(self.client._invoke("identify", (("files", "Vec<str>", []),)), [])
        for suffix in ("", "broken answer\n"):
            with self.subTest(suffix=suffix):
                self.respond(json_line(IDENTIFIED[0]) + suffix)
                with self.assertRaises(_gut_cli.GuttedError) as failed:
                    self.client._invoke("identify", (("files", "Vec<str>", ["--préfixe", "archive de test"]),))
                self.assertEqual(failed.exception.reason, "InvalidOutput")
                self.assertEqual(failed.exception.partial_results, IDENTIFIED[:1])

    def test_output_path_and_done_summary_are_forwarded(self):
        output = Path("--image mémoire.bin")
        summary = {"Done": {"message": f"Wrote 2 bytes to '{output}'."}}
        self.respond(json_line(summary))
        result = self.client._invoke("export-memory", (("format", "MemoryFormat", "raw"),), output=output)
        self.assertEqual(result, summary)
        argv, _ = self.invocation()
        self.assertEqual(argv[argv.index("--output") + 1], str(output))
        self.assertLess(argv.index("--output"), argv.index("export-memory"))

    def test_timeout_is_propagated(self):
        timeout = subprocess.TimeoutExpired([str(self.executable), "overview"], 2.75)
        self.run.side_effect = timeout
        with self.assertRaises(subprocess.TimeoutExpired) as failed:
            self.client._invoke("overview")
        self.assertIs(failed.exception, timeout)
        _, kwargs = self.invocation()
        self.assertEqual(kwargs["timeout"], 2.75)


if __name__ == "__main__":
    unittest.main()

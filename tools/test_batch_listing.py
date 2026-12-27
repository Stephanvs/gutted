"""Test paginated listing output and partial-file cleanup."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools._batch_listing import write_listing


def function(at, name="example", text="RET\n", *, truncated=False):
    return {"at": at, "name": name, "text": {"text": text, "spans": []}, "truncated": truncated}


def page(*functions, more=None):
    return {"Listing": {"functions": list(functions), "more": more, "marker": ";"}}


class ListingFixture:
    def __init__(self, *responses):
        self.responses = iter(responses)
        self.calls = []

    def export(self, kind, *, limit, after):
        self.calls.append((kind, limit, after))
        response = next(self.responses)
        if isinstance(response, BaseException):
            raise response
        return response


class ListingWriterTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / "listing.txt"

    def test_streams_every_page_in_order_with_utf8_lf_and_function_boundaries(self):
        gut = ListingFixture(
            page(function("0xf", "café", "outer:\r\n    RET  \r\n"), more="0xf"),
            page(function("0x10", "second", "next:\r    RET"), function("0x12", "third\nname", "")),
        )
        self.assertEqual(write_listing(gut, self.path), 3)
        self.assertEqual([kind for kind, _, _ in gut.calls], ["listing", "listing"])
        self.assertEqual([after for _, _, after in gut.calls], [None, "0xf"])
        self.assertTrue(all(limit > 0 for _, limit, _ in gut.calls))
        self.assertEqual(self.path.read_bytes(), (
            "; Function 0xf  café\nouter:\n    RET  \n\n"
            "; Function 0x10  second\nnext:\n    RET\n\n"
            "; Function 0x12  third\\nname\n"
        ).encode("utf-8"))

    def test_empty_listing_creates_an_empty_file(self):
        self.assertEqual(write_listing(ListingFixture(page()), self.path), 0)
        self.assertEqual(self.path.read_bytes(), b"")

    def test_refuses_overwrite_before_exporting(self):
        self.path.write_bytes(b"existing artifact\r\n")
        gut = ListingFixture()
        with self.assertRaises(FileExistsError):
            write_listing(gut, self.path)
        self.assertEqual(gut.calls, [])
        self.assertEqual(self.path.read_bytes(), b"existing artifact\r\n")

    def test_cli_failure_or_interruption_removes_the_partial_file(self):
        for error in (RuntimeError("the current page failed"), KeyboardInterrupt()):
            with self.subTest(error=type(error).__name__):
                gut = ListingFixture(page(function("0xf"), more="0xf"), error)
                with self.assertRaises(type(error)) as failed:
                    write_listing(gut, self.path)
                self.assertIs(failed.exception, error)
                self.assertFalse(self.path.exists())

    def test_refuses_malformed_truncated_and_looping_pages_without_leaving_output(self):
        for bad_page, diagnostic in (
            ({"Done": {"message": "unexpected"}}, "Listing page"),
            ({"Listing": {"functions": []}}, "continuation field"),
            ({"Listing": {"functions": {}, "more": None}}, "list of functions"),
            (page(None), "function object"),
            (page(function("not an address")), "function address"),
            (page(function("0x10", text=None)), "Invalid function data"),
            (page(function("0x10", truncated=True)), "is truncated"),
            (page(function("0x10"), more=""), "continuation cursor"),
            (page(function("0x10"), more=16), "continuation cursor"),
            (page(function("0x10"), more="0x10000000000000000"), "continuation cursor"),
            (page(more="0x10"), "did not advance"),
            (page(function("0x10"), more="0xf"), "did not advance"),
            (page(function("0x10"), more="0x20"), "must name the last function"),
            (page(function("0x10"), function("0xf")), "out of address order"),
        ):
            with self.subTest(bad_page=bad_page):
                gut = ListingFixture(page(function("0xf"), more="0xf"), bad_page)
                with self.assertRaisesRegex(ValueError, diagnostic):
                    write_listing(gut, self.path)
                self.assertFalse(self.path.exists())


if __name__ == "__main__":
    unittest.main()

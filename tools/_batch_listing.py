"""Stream a project's function listings to a new UTF-8 file."""

import os
from pathlib import Path
import re

from .gutted import Gutted


_PAGE_SIZE = 100
_ADDRESS = re.compile(r"0x[0-9a-fA-F]{1,16}")


def _offset(address: object, field: str) -> int:
    if not isinstance(address, str) or not _ADDRESS.fullmatch(address):
        raise ValueError(f"Invalid {field} in the listing response.")
    return int(address, 16)


def write_listing(gut: Gutted, path: Path) -> int:
    """Write the complete listing to an exclusive new file and return its function count.

    Raise ValueError for malformed pages, invalid cursors, or truncated listings.
    Propagate CLI and I/O errors, removing the partial output created by this call.
    """
    created = None
    count = 0
    last = -1
    after = None
    try:
        with path.open("x", encoding="utf-8", newline="\n") as output:
            created = os.fstat(output.fileno())
            while True:
                answer = gut.export("listing", limit=_PAGE_SIZE, after=after)
                page = answer.get("Listing") if isinstance(answer, dict) else None
                if not isinstance(page, dict) or "more" not in page:
                    raise ValueError("Expected a Listing page with a continuation field.")
                functions = page.get("functions")
                if not isinstance(functions, list):
                    raise ValueError("Expected a list of functions in the Listing page.")
                more = page["more"]
                next_offset = None if more is None else _offset(more, "continuation cursor")
                if next_offset is not None and (next_offset <= last or not functions):
                    raise ValueError("The listing continuation cursor did not advance.")

                for function in functions:
                    if not isinstance(function, dict):
                        raise ValueError("Expected a function object in the Listing page.")
                    address = function.get("at")
                    offset = _offset(address, "function address")
                    if offset <= last:
                        raise ValueError("Listing functions are out of address order.")
                    name = function.get("name")
                    body = function.get("text")
                    text = body.get("text") if isinstance(body, dict) else None
                    truncated = function.get("truncated")
                    if not isinstance(name, str) or not isinstance(text, str) or not isinstance(truncated, bool):
                        raise ValueError(f"Invalid function data in the listing at {address}.")
                    if truncated:
                        raise ValueError(f"The listing at {address} is truncated.")

                    name = name.replace("\r", "\\r").replace("\n", "\\n")
                    text = text.replace("\r\n", "\n").replace("\r", "\n")
                    if count:
                        output.write("\n")
                    output.write(f"; Function {address}  {name}\n")
                    if text:
                        output.write(text)
                        if not text.endswith("\n"):
                            output.write("\n")
                    last = offset
                    count += 1

                if next_offset is None:
                    return count
                if next_offset != last:
                    raise ValueError("The listing continuation cursor must name the last function.")
                after = more
    except BaseException as error:
        if created is not None:
            try:
                # Leave the path alone if it was replaced while the export ran.
                if os.path.samestat(created, path.stat(follow_symlinks=False)):
                    path.unlink()
            except FileNotFoundError:
                pass
            except OSError as cleanup:
                error.add_note(f"Could not remove partial listing {path}: {cleanup}")
        raise

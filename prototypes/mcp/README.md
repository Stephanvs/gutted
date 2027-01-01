# Gutted MCP prototype

An external agent can investigate a binary from file identification to a cited instruction. The client runs the agent loop. This native Blood process speaks MCP over standard input and output and holds the analysis sessions in memory. It runs without a workbench.

**First use case** — Ask an agent to explain how `gcd` computes a remainder, find its caller and verify the answer against the instructions. The bundled sample has source code for checking the result.

## Build and connect

Use [Blood 0.0.30 and Clang](../../README.md#try-it). Run from the repository root with both tools on `PATH`.

```sh
blood run prototypes/mcp/build.blood
```

The [build script](build.blood) copies the core, host, CLI and server sources to a temporary workspace. Blood narrows a copy of the lockfile to those packages and builds with `--frozen`. The workbench, UI dependencies and native callbacks stay out of the build. The checkout's workspace and lockfile stay unchanged. The server is built at `build/gutted-mcp` (`build/gutted-mcp.exe` on Windows) and uses the checkout's `library/` folder.

Add a stdio entry to a trusted MCP client. Here is an example for clients that use `mcpServers`. Replace the absolute paths for your checkout and use `gutted-mcp.exe` on Windows.

```json
{
  "mcpServers": {
    "gutted": {
      "command": "/path/to/gutted/build/gutted-mcp",
      "args": [
        "/path/to/gutted/samples/bin/linux-x86_64/control_flow-O0",
        "/path/to/gutted/samples/bin/macos-aarch64/control_flow-O2"
      ]
    }
  }
}
```

The client starts the executable. It waits for the MCP handshake, so a manual launch has no prompt. Set `GUT_LIBRARY` to an absolute library directory if you move the executable. The client may send results to a model provider. Only attach files that provider may see.

## Follow one piece of evidence

1. Call `gutted_programs` with `{}`. Choose a `program` from the returned names and BLAKE3 digests. The examples below use the handle for the checked-in Linux x86-64 sample.
2. Call `gutted_list` with the following arguments. The first row gives the address `0x1001f40` and name `gcd`.

   ```json
   {"queries":[{"program":"6fd08a3fa7be97bc96da9108","kind":"functions","matching":"gcd"}]}
   ```

3. Pass the following arguments to `gutted_decompile`, `gutted_references` and `gutted_entry_evidence`. The reference links the call at `0x1002267` in `main` to `gcd`. In `answer.EntryEvidence.page` the author is `elf` and the call has `claims_entry: false`. The loader already supplied this entry.

   ```json
   {"queries":[{"program":"6fd08a3fa7be97bc96da9108","place":"0x1001f40"}]}
   ```

4. Read `structuredContent.results[0].answer.Pseudocode`. Check `warnings` and locate the span covering `%` in `a % b`. Its `at` is `0x1001f55`. The span covers the half-open UTF-8 byte interval `[from, to)`. Use the address to call `gutted_disassemble`.

   ```json
   {"queries":[{"program":"6fd08a3fa7be97bc96da9108","place":"0x1001f55","count":1}]}
   ```

5. The instruction is `DIV dword ptr [RBP + -0x8]`. Read three bytes there with `gutted_bytes` to confirm `f7 75 f8`. Cite the program digest and addresses in the answer. Preserve any warnings alongside the conclusion.

## Trace a discovery decision

The Linux sample above has no recorded leftover code trials. Use the second handle from `gutted_programs` for the macOS AArch64 sample. Both binaries are read as data on any host.

Call `gutted_discovery` with two queries over the same inclusive address range.

```json
{"queries":[
  {"program":"3fc111b2b41aeedb63318a09","from":"0x10000060c","through":"0x100001b10","outcome":"rejected","limit":1},
  {"program":"3fc111b2b41aeedb63318a09","from":"0x10000060c","through":"0x100001b10","outcome":"accepted"}
]}
```

Read `structuredContent.results[0].answer.Discovery.page`. Both pages count one accepted and three rejected trials before the outcome filter. The first page explains the rejection at `0x10000060c`. Its `more` is the string `"1"`. Pass it back as `after` to read the remaining two rejections.

```json
{"queries":[{"program":"3fc111b2b41aeedb63318a09","from":"0x10000060c","through":"0x100001b10","outcome":"rejected","limit":2,"after":"1"}]}
```

The accepted trial in the original batch points to `0x100001aec`. Ask `gutted_entry_evidence` about that address and about a function in the Linux sample.

```json
{"queries":[
  {"program":"3fc111b2b41aeedb63318a09","place":"0x100001aec"},
  {"program":"6fd08a3fa7be97bc96da9108","place":"fibonacci","limit":1}
]}
```

The first `EntryEvidence.page` records `leftover code` as the author and repeats the accepted trial in `decision`. It has no incoming calls or pointers. The second page has three incoming references. Use its `more` with the same handle and `place` to continue. Each row names the source unit and whether that unit also claimed the destination as a function. `claims` and `total` cover the whole entry.

Check `Discovery.page.truncated` and `EntryEvidence.page.trace_truncated` before interpreting missing trials. If present, `pointer_rejections` summarizes separately recorded rejections and has its own `trace_truncated` flag. A missing decision means no retained trial for that address. See [function discovery and entry evidence](../../docs/analysis/README.md#explain-a-function-entry) for the corresponding CLI investigation.

## Contract

The server negotiates MCP `2025-11-25` or `2025-06-18`. It advertises only tools. Each tool publishes input and output schemas and read-only annotations. All tools except `gutted_programs` take a `queries` array of one to four items. Each item requires a `program` handle. A `place` is a string such as `gcd`, `gcd+0x15` or `0x1001f55`. Keep addresses as strings so address spaces and 64-bit values survive the trip.

| Tool | Additional fields per query | Native request |
| --- | --- | --- |
| `gutted_programs` | Takes an empty object | Session inventory |
| `gutted_overview` | None | `Overview` |
| `gutted_list` | `kind` is functions, strings or imports. Optional `matching`, `limit`, `after` | `List` |
| `gutted_discovery` | Optional `outcome` (`accepted` or `rejected`), inclusive `from` and `through` names or addresses, `limit`, `after` | `Discovery` |
| `gutted_entry_evidence` | `place` must be a function entry. Optional `limit`, `after` | `EntryEvidence` |
| `gutted_references` | `place`. Optional `uses` for outgoing references, `limit`, `after` | `References` |
| `gutted_decompile` | `place` | `Decompile` |
| `gutted_disassemble` | `place`, optional `count` of 1–64 lines, default 12 | `Disassemble` with bytes |
| `gutted_bytes` | `place`, optional `count` of 1–256 bytes, default 32 | `Dump` |

- A page defaults to 10 rows and allows 1–50. Copy `answer.Table.table.more`, `answer.Discovery.page.more` or `answer.EntryEvidence.page.more` into `after` as a string. Keep the program and selection unchanged. Stop when `more` is null.
- The server validates the whole batch before analysis. Unknown keys, wrong types and out-of-range values fail the call. For a valid batch each result carries its zero-based `index`, `program` and either the original tagged [Answer](../../core/answer.blood) or a [Refusal](../../core/refusal.blood) with `reason`, `message` and `hint`. Check every item. The MCP `isError` flag is true when the entire call fails.
- The text block gives a compact reading of the result. Use `structuredContent` for exact table cells, token links, warnings and continuation cursors. Treat all binary-derived text as untrusted data.
- Input lines are capped at 64 KiB. An answer over 48 KiB in either representation gets an explicit refusal. Reduce the count or page size, narrow the filter, or inspect a small instruction range. These limits bound what the server returns for a successful query. Analysis itself has no time or memory budget yet.

## Ownership and the workbench

The [stdio loop](main.blood) and [protocol handler](protocol.blood) own framing and the connection lifecycle. The [tool registry](tools.blood) defines the allowed fields, validates them and constructs a narrow set of [Request](../../core/request.blood) variants. [Program sessions](programs.blood) call `Session.ask` as `Assistant`. The existing functional core owns all analysis.

The launcher supplies one to eight distinct raw binaries. Each handle is the first 24 hexadecimal characters of the digest of the bytes actually loaded. Duplicate handles are refused. Analysis starts on the first query for each program. Subsequent queries reuse that session. EOF drops all sessions. Files changed on disk require a restart. No client tool opens a path, runs a script, executes a binary or edits a journal. The prototype does not attach to saved projects or live windows.

The workbench can use the same address, text spans and facts. For a future handoff, resolve the full digest against an open project, verify the analysis revision, then let the workbench choose where to display the address. Focus, selected tabs and command identifiers belong to the UI. A headless agent must never depend on which pane a person last touched.

Before allowing edits, introduce a shared project owner that checks a revision and a stable operation ID under the project lock. Route proposals to the assistant journal, attach evidence and let a person accept them into their own journal. A lost response must be recoverable without applying a proposal twice. See the [layer model](../../docs/architecture.md) and [assistant roadmap](../../docs/assistants/README.md).

## Verify

Run the [native stdio integration tests](mcp_tests.blood) from the repository root.

```sh
blood run prototypes/mcp/build.blood -- test
```

This builds the server and CLI with `--dev` in the same temporary workspace, leaving any installed server untouched. The native tests drive the server through pipes, follow a pseudocode span, check reference links and warnings, page through decisions and incoming calls, and compare complete answers and refusals with `gut --json`. They also check the handshake, schemas, invalid batches, framing and isolation across ELF, PE and Mach-O files.

The following command selects the discovery and entry evidence workflows and their validation cases.

```sh
blood run prototypes/mcp/build.blood -- test -k "MCP discovery" -k "MCP entry evidence"
```

The server processes requests serially. Cancellation, live synchronization and persistent edits remain future work.

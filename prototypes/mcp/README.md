# Gutted MCP prototype

An external agent can investigate a binary from file identification to a cited instruction. The client runs the agent loop. This native Blood process speaks MCP over standard input and output and holds the analysis sessions in memory. It runs without a workbench.

**First use case** — Ask an agent to explain how `gcd` computes a remainder, find its caller and verify the answer against the instructions. The bundled sample has source code for checking the result.

## Build and connect

Use the repository's [Blood and Clang prerequisites](../../README.md#try-it). Run from the repository root with both tools on `PATH`.

```sh
blood run prototypes/mcp/build.blood
```

The [Blood build script](build.blood) stages the sources and a copy of the lockfile in a temporary workspace. Blood narrows that copy to the staged packages, so the server needs no workbench UI dependencies or native callbacks. The repository's workspace and lockfile stay unchanged. The server is built at `build/gutted-mcp` and uses the repository's `library/` folder.

Add a stdio entry to a trusted MCP client. Here is an example for clients that use `mcpServers`. Replace the absolute paths for your checkout and use `gutted-mcp.exe` on Windows.

```json
{
  "mcpServers": {
    "gutted": {
      "command": "/path/to/gutted/build/gutted-mcp",
      "args": ["/path/to/gutted/samples/bin/linux-x86_64/control_flow-O0"]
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

3. Pass the same arguments below to `gutted_decompile` and `gutted_references`. The latter identifies the call in `main` at `0x1002267`.

   ```json
   {"queries":[{"program":"6fd08a3fa7be97bc96da9108","place":"0x1001f40"}]}
   ```

4. Read `structuredContent.results[0].answer.Pseudocode`. Check `warnings` and locate the span covering `%` in `a % b`. Its `at` is `0x1001f55`. The span covers the half-open UTF-8 byte interval `[from, to)`. Use the address to call `gutted_disassemble`.

   ```json
   {"queries":[{"program":"6fd08a3fa7be97bc96da9108","place":"0x1001f55","count":1}]}
   ```

5. The instruction is `DIV dword ptr [RBP + -0x8]`. Read three bytes there with `gutted_bytes` to confirm `f7 75 f8`. Cite the program digest and addresses in the answer. Preserve any warnings alongside the conclusion.

## Contract

The server negotiates MCP `2025-11-25` or `2025-06-18`. It advertises only tools. Each tool publishes input and output schemas and read-only annotations. All tools except `gutted_programs` take a `queries` array of one to four items. Each item requires a `program` handle. A `place` is a string such as `gcd`, `gcd+0x15` or `0x1001f55`. Keep addresses as strings so address spaces and 64-bit values survive the trip.

| Tool | Additional fields per query | Native request |
| --- | --- | --- |
| `gutted_programs` | Takes an empty object | Session inventory |
| `gutted_overview` | None | `Overview` |
| `gutted_list` | `kind` is functions, strings or imports. Optional `matching`, `limit`, `after` | `List` |
| `gutted_references` | `place`. Optional `uses` for outgoing references, `limit`, `after` | `References` |
| `gutted_decompile` | `place` | `Decompile` |
| `gutted_disassemble` | `place`, optional `count` of 1–64 lines, default 12 | `Disassemble` with bytes |
| `gutted_bytes` | `place`, optional `count` of 1–256 bytes, default 32 | `Dump` |

- A page defaults to 10 rows and allows up to 50. Pass `answer.Table.table.more` back as `after` with the same program and filters until it is null.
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

This command builds the server and a temporary CLI from the same checkout, then runs the MCP tests with `blood test`. They follow a real span to its instruction, compare complete answers with the CLI, exercise two programs, and check errors and framing. The server processes requests serially. Cancellation, live synchronization and persistent edits remain future work.

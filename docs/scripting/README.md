# Scripting and extensions

A reverse engineering tool never does everything a particular binary needs. The scripting area covers how a person makes the tool do more: small scripts, installable extensions, unattended runs from the command line, and programs that load the engine as a library. It answers the question "how do I repeat this work on the next thousand files, or teach the tool something its authors did not know?"

The full list is in [features.tsv](features.tsv).

## Use the Python client

The checkout includes an optional Python 3.11 client built on the standard library. Run Python from the repository root to import it. No package install is needed. The default executable name is `gut`. Pass a path to your built CLI if it is not on `PATH`.

`Gutted(executable="gut", project=None, *, cwd=None, cache=None, library=None, suggest=False, timeout=None)` creates a client. `project`, request file paths and output paths are relative to `cwd`, which defaults to the current directory. An explicit executable path is resolved from the Python process directory. `suggest=True` forwards the CLI's `--suggest` option. `timeout` is a per-request timeout in seconds.

Pass `cache=` or `library=` to set `GUT_CACHE` or `GUT_LIBRARY` for the client's subprocesses. Both accept strings or path objects. Each `None` leaves the corresponding environment variable inherited from the Python process.

This example opens the Linux x86-64 control-flow sample in a temporary workspace, then reads the project with a client bound to that project.

```python
from pathlib import Path
from tempfile import TemporaryDirectory

from tools.gutted import Gutted, GuttedError

root = Path.cwd()
sample = root / "samples/bin/linux-x86_64/control_flow-O0"

with TemporaryDirectory(prefix="gutted-python-") as workspace:
    runner = Gutted(cwd=workspace, timeout=60)
    runner.open(str(sample))

    project_file, = Path(workspace).glob("*.gut/file")
    gut = Gutted(project=project_file.parent, cwd=workspace, timeout=60)

    page = gut.list("functions", limit=20)["Table"]["table"]
    pseudocode = gut.decompile("gcd")["Pseudocode"]["text"]["text"]
    listing = gut.export("listing", ["gcd"])["Listing"]["functions"][0]["text"]["text"]
    ir = gut.ir("gcd", stage="optimized")["Ir"]["text"]
    gut.export_memory("raw", from_="gcd+1", through="gcd+6", output="gcd.bin")

    if page["more"] is not None:
        next_page = gut.list("functions", limit=20, after=page["more"])["Table"]["table"]

    print(pseudocode)
    print(listing)
    print(ir)

    try:
        gut.decompile("missing_function")
    except GuttedError as error:
        print(error.reason, error.message, error.hint)
```

The generated client has one snake_case method for every current `Request`. Each method runs that CLI request with `--json` and returns the decoded answer as Python dictionaries and lists. Most answers have one tag, such as `Pseudocode`, `Listing`, `Ir` or `Table`. Styled text values contain `text` and token `spans`. `identify()` accepts a sequence of files and returns one tagged answer per file. If identification fails partway through, `GuttedError.partial_results` contains completed answers.

CLI positionals are regular arguments, and CLI options are keyword-only. Python keywords get a trailing underscore, so use `import_()` and `from_=`. Pass repeatable CLI fields as a sequence, such as `kind=("struct", "alias")`. Use `None` to omit an optional value and let the CLI apply its default.

`GuttedError` exposes `reason`, `message`, `hint` and `returncode` for CLI refusals or errors. Invalid Python argument types raise `TypeError` or `ValueError` before the CLI starts. A configured `timeout` is passed to `subprocess.run`. An expired timeout raises `subprocess.TimeoutExpired`.

`extract()` and `export_memory()` require a keyword-only `output` path. The CLI writes the extracted member or memory representation to that file and returns a `Done` summary instead of file bytes.

Use the `limit` and `after` options when a request returns pages. Follow that method's docstring for its row and output limits. The Python client does not raise them. `extract()` takes a container selector such as `archive.zip:docs/readme.txt`. Paths for `output` are relative to `cwd`.

The client starts the configured executable locally without a shell, inherits the current environment, and makes no network requests. The executable has the current account's file access. Project names, comments, strings and pseudocode in results may be sensitive.

## Use the local Python console

Use Python 3.11 or later. From the repository root, open the sample once with `./gut open samples/bin/linux-x86_64/control_flow-O0`, then start the console.

```sh
python -B -m tools.console --gut ./gut --project control_flow-O0.gut
```

The console starts a temporary namespace with `gut` bound to the project and with `Gutted` and `GuttedError` available. Omit `--project` for an unbound client. `--gut` defaults to `gut`. Python code runs locally with your account's usual permissions. Starting the console leaves the project untouched. Explicit edits through `gut` save to the project.

```pycon
>>> result = gut.decompile("gcd")
>>> print(result["Pseudocode"]["text"]["text"])
```

- `:history` lists up to 100 complete Python statements with their numbers. `:recall N` runs statement number `N` again, including any edits it makes.
- `:complete gut.de` lists matching client methods. A bare prefix also matches names in the current namespace. On terminals with `readline`, press Tab after `gut.de` to complete the method name. `:help` lists console commands and client methods. Use `:help decompile` or `:help gut.decompile` for a method's help.
- `:reset` restores the starting namespace and clears command history within the same Python session. Imported module state and saved project edits persist. Use `:quit` or send EOF to leave the console.

For offline method help without a project, run `python -B -m tools.console --help-method decompile`.

### Read and run the bundled examples

Type `:examples` in the console to list the examples. Filter names and descriptions with `:examples literal`. Use `:source literals` to see the implementation. To find the line that calls the decompiler, type `:search decompile`, then use the location from the result, such as `:source literals:3`.

| Command | Output |
|---|---|
| `:example functions` | All function addresses and names, following continuation cursors |
| `:example calls main` | Direct calls in syntax tree order and the number of arguments at each call |
| `:example literals main` | Index, instruction address and spelling of each printed number |

In the Linux x86-64 control-flow sample at O0, the literal report puts 84 at index 11. Run `gut.decompile("main", literal="11=complement")` in the console to [change its spelling](../decompiler/README.md#give-a-literal-a-symbolic-meaning).

You can run these examples without entering the console. The last two commands create an editable Python file in the repository root and run it from there. Choose a new filename. If you move the script elsewhere, add the checkout to `PYTHONPATH` so Python can import `tools.gutted`.

```sh
python -B -m tools.console --examples
python -B -m tools.console --source calls
python -B -m tools.console --gut ./gut --project control_flow-O0.gut --example literals main
python -B -m tools.console --create-script literals my_literals.py
python -B my_literals.py --gut ./gut --project control_flow-O0.gut main
```

## Analyze files in a batch

From the repository root, use the Python batch tool with your built `gut` executable to import and analyze the matching samples. Replace `NEW_DIR` and `NEW_LOG` with paths that do not yet exist.

```sh
python -B -m tools.batch --gut ./gut --output NEW_DIR --recursive --match 'control_flow-*' --jobs 2 --listing --log NEW_LOG samples/bin/linux-x86_64
```

Pass one or more files or directories. The tool takes paths in argument order and scans each directory in lexical name order. Use `--recursive` to include subdirectories. Repeat `--match` to include basenames matching any of the case-sensitive globs. Discovery skips symbolic links inside directories and rejects them as explicit inputs. Each discovered path is processed once and gets a private `GUT_CACHE`. Set `--jobs` from 1 to 64 to control how many inputs run concurrently. The default is 1.

Use `--projects` to select saved `.gut` directories and analyze them in place. Add `--read-only` to analyze temporary copies and discard changes. In import mode, `--read-only` imports into a temporary directory instead. You can export listings from either kind of temporary project.

Use a new `--output` directory for persistent imports or any run with `--listing`. For the first input, the imported project goes in `NEW_DIR/0001/name.work/name.gut` and its optional UTF-8 assembly listing goes in `NEW_DIR/0001/listing.txt`. Later inputs get their own numbered directories. For a run without listings, omit `--output` when reanalyzing projects or using temporary imports.

The tool writes one JSON record per input in discovery order, even with multiple jobs. `index` starts at 1 and `source` is an absolute path. `project` is `null` for temporary projects. `listing` and `functions` give the listing path and function count, or `null` when no listing was produced. `error` is `null` on success. Use `--log` to save the same JSON lines to a new file, and `--quiet` to suppress stdout. If any input fails, the run exits with a nonzero status. Successful inputs keep their results.

The parent directories for the log and output must already exist. A failed import can leave its numbered directory for inspection. Use the Python API for custom processing.

### Run a Python callback after analysis

From the repository root, open `samples/bin/linux-x86_64/control_flow-O0` with `gut open` once or reuse `control_flow-O0.gut`. Run this Python script from the same directory.

```python
from pathlib import Path

from tools.batch import run_batch


def print_gcd(source, gut):
    code = gut.decompile("gcd")["Pseudocode"]["text"]["text"]
    print(source.name)
    print(code)


for result in run_batch(
    [Path("control_flow-O0.gut")],
    executable=Path("./gut"),
    projects=True,
    read_only=True,
    after=print_gcd,
):
    if result.error is not None:
        raise RuntimeError(result.error)
```

For each input, the callback receives its source path and a project-bound `Gutted` client after successful analysis and before any listing export. Client edits persist by default, including edits made before a callback raises an exception. `read_only=True`, the Python equivalent of `--read-only`, discards project changes and still allows listing export. With `jobs` greater than 1, callbacks can overlap and finish in any order. `run_batch` still yields results in discovery order.

## What it covers

- **Languages and runtimes.** Which languages a script can use, how the tool finds the interpreter, and how scripts import other code.
- **Programming interfaces.** Reading and changing the program, starting analysis, decompiling, driving the debugger, and storing results from code.
- **Interaction.** Prompts, progress, tables, windows, menu commands, and events that call back into a script.
- **Extension points.** The places where new code plugs in, such as a file loader, an analysis pass, a debugger back end, or a view. New instruction sets and assembler extensions are in the [processors](../processors/README.md) area.
- **Plugins and packages.** How an extension starts and stops, how it is packed, installed, checked, and shared.
- **Script management.** Listing, editing, and running scripts inside the tool, and working on them in Eclipse, Visual Studio Code, or another editor.
- **Headless runs.** Importing, analyzing, and saving programs with no interface, including the switches that control each step.
- **Links and configuration.** Web-style links to an address in a program, plus settings files, environment variables, user folders, and limits on processor cores and memory.

## How Ghidra does it

Ghidra is a Java application, and its scripts are Java classes that extend `GhidraScript`. The tool compiles a script when it changed and loads it without a restart. Each script folder becomes an OSGi bundle, which is a module that declares the packages it imports and exports. Comments at the top of the file carry metadata such as `@category`, `@menupath`, and `@keybinding`, and the Script Manager reads them to build its list and menus.

Python 3 comes from PyGhidra, which connects a normal Python interpreter to the Java classes. Python 2 still exists as an optional Jython extension. A Python script that does not name a runtime with `@runtime` gets PyGhidra. Python packages can register code that PyGhidra calls each time it starts.

Larger features are plugins. A tool window in Ghidra is a set of plugins, and the user picks the set in a configuration dialog. Plugins find each other through services, and tools exchange events such as a cursor move. Other extension points, such as loaders and analyzers, are found by class name at startup and need no switch. An extension is a folder or zip file with an `extension.properties` file. It records the Ghidra version it was built for.

`analyzeHeadless` runs the engine without an interface. It always works on a project, which is a folder of saved programs, or on a shared repository named by a `ghidra://` URL. One command can import many files and descend into folders and archives. Scripts run before and after analysis of each program, and a script can tell the run to stop, keep the program, or delete it. A `.properties` file can supply the answers to a script's prompts.

## How IDA does it

IDA is a native application with three programming layers. IDC is a small C-like language that is built in. IDAPython exposes the C++ interface to Python 3. The Domain API sits on top of IDAPython with fewer and simpler calls. The C++ SDK is the lowest layer, and plugins, loaders, processor modules, and debugger modules use it.

Extension is driven by events. A plugin registers hooks and receives calls for database changes, interface actions, processor decisions, debugger events, and decompiler stages. Some hooks can replace the default result. A script can change how one instruction decodes, supply the contents of an address that is not loaded, or rewrite the decompiler's intermediate code and syntax tree.

Plugins live in a `plugins` folder and describe themselves in `ida-plugin.json`. The manifest lists supported versions, platforms, Python packages, and settings. A separate command-line program, HCLI, installs, checks, and upgrades plugins from a public index that is built from GitHub releases. IDA 9.5 extends the manifest idea to loaders, processor modules, type libraries, signatures, and themes, and an extension pack bundles several kinds.

There are two ways to run without the interface. The older one is the `idat` program with switches such as `-A`, `-B`, and `-S`. The newer one is idalib, which loads the engine into a Python or C++ process. Both work on one database at a time, so a batch over many files is a loop that the user writes.

The two tools differ most in three places:

- **Unit of work.** Ghidra's command line understands projects, folders, and wildcards. IDA's understands one file.
- **Depth of hooks.** IDA lets a plugin step into decoding and decompiling. Ghidra expects a new processor definition for the first and offers call replacements, not rewrite rules, for the second.
- **Distribution.** IDA has an index, dependency installation, and a package checker. Ghidra installs a zip file and compares versions.

## What this means for Gutted

The core library is the scripting interface. If the command-line tool, the MCP server, and the graphical interface all call the same functions, a script can do whatever they can do. That is easier to hold to from the first release than to add later.

The core has to hold these facts:

- a stable identity for each function, type, comment, and reference, so a script can keep one across an edit
- a change log that groups edits into one undo step and reports them as events
- key and value storage per address and per program, owned by a named extension
- registries of loaders, processors, analyzers, exporters, and formats, filled the same way for built-in and external code
- a progress and cancel object that every long operation accepts

This area depends on nearly all others, because each one contributes calls and extension points. It depends most on collaboration for projects and undo, on loading for the import that every unattended run starts with, on analysis for the pipeline that custom passes join, and on interface for prompts and windows.

These parts are hard:

- **Prompts without a user.** A script asks for an address, and the answer comes from a dialog, an argument, or a file. The request has to be data that the front end answers. It cannot be a direct call to a window.
- **Compatibility.** Both vendors ship layers that keep old scripts running. A small stable interface beside the full one limits what can break.
- **Threads.** Both tools make scripts hand interface calls to one thread. IDAPython also checks the thread and reports an error for every function that is not marked as safe. Gutted needs its rule for reads and writes from other threads before plugins exist.
- **Trust.** A script or extension runs with the rights of the user. Neither set of documents describes a sandbox.

A sensible order to build in:

1. The headless run: import, analyze, run a script, save, exit code, and log file.
2. The scripting interface over the core, with arguments, prompts as data, and one undo step per script.
3. The library form of the engine, because it is the same interface without the command line.
4. Registries for loaders, analyzers, and exporters, used by the built-in ones first.
5. Extension packages with a manifest, version checks, and install and remove commands.
6. Events and deeper hooks into decoding and decompiling.
7. The script list, editor, console, and links, once a graphical interface exists.

## Terms

- **Script.** A source file that the tool runs on request, without a separate build step.
- **Plugin.** Code that the tool loads and keeps, usually to add commands or react to events.
- **Extension.** An installable package that contains plugins, loaders, scripts, or data.
- **Extension point.** A place where the tool looks for outside code of a given kind.
- **Headless.** Running with no graphical interface and nobody to answer a dialog.
- **Hook.** A function that the tool calls when something happens, sometimes with the power to change the outcome.
- **Bundle.** In Ghidra, a script folder or jar file that declares which packages it uses and offers.
- **Manifest.** A small file that describes a package, such as its name, version, and requirements.
- **Virtual environment.** A private copy of a Python setup with its own packages.
- **Deep link.** A web-style address that opens a program at a given place.
- **Batch run.** One command that processes programs without further input.

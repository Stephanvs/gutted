# Workbench design system

The [native sketches](workbench.md) share the same [Blood styles](../../prototypes/workbench/design.blood). In the default theme, charcoal window controls frame a near-black document. Red follows the live location. Amber marks the pin.

## UI design principles

These are requirements for the native workbench and every module it hosts. The [command bar](workbench.md#use-the-command-bar) runs in both the main window and floating inspectors.

### Make every action available from the keyboard

**Every workbench action must be discoverable and executable through the command bar.** This includes actions exposed by modules, context menus, toolbar buttons, clicks, and drags. A command can have a shortcut. It must always have a searchable name.

Follow [Zed's command palette](https://zed.dev/docs/command-palette) for finding actions by typing and [VS Code's Quick Open](https://code.visualstudio.com/docs/getstarted/tips-and-tricks#_quick-open) for switching search modes with a prefix. Open the same bar in the focused window, including a floating inspector on another display.

- **Cmd+P** on macOS or **Ctrl+P** on Windows and Linux searches the current program. Include navigation actions and direct destinations from the loaded report. Use `@` for symbols and `!` for tagged addresses and notes.
- **Cmd+Shift+P** or **Ctrl+Shift+P** opens workbench actions with an editable `>` prefix. Include layout, panel, window, appearance, and menu commands.
- Show available modes and their prefixes in the footer. Switching modes keeps the window, focus origin and search terms. Reset the result selection when the query changes. Interpret prefixes only at the top level so a picker can accept literal punctuation.

- Search by partial name, alias, or shortcut. Show the owning module, action name, and current binding. Use the arrows to select a result and Enter to run it.
- Keep the originating view and selection as the command target while the bar has focus. Explain why an unavailable action is disabled. Recheck the target before execution if the layout or selection changed.
- Collect any missing arguments with keyboard controls. Esc cancels and restores focus to the originating view. When an action moves a view, focus follows it.

For example, **Move panel** lets the user choose a destination window, tab group, and placement. **Resize split** accepts a percentage. Both reach the same result as dragging, including in a floating window.

### Define each action once

Each module registers its commands with a stable ID, display name, search terms, argument types, availability rule, and handler. The command bar, key bindings, buttons, menus, and gestures use that same registration. A drag supplies the destination directly. The command bar asks for it. Both invoke the same operation.

Resolve shortcuts from the active dialog or command bar through the focused control, panel, window, and finally the workbench. Typing in a search field must never trigger a single-letter navigation shortcut. Keep each binding separate from the command ID so remapping a key updates every place that displays it.

The prototype uses the variants of [`Command`](../../prototypes/workbench/commands.blood) as IDs. A module contributes entries to the program or workbench part of the registry with an owner, display name, aliases and a typed command. Menus use both parts. The keymap maps each shortcut to a command for the current desktop and window. For example, **W** resolves to **Float Assembly** or **Dock window**. The status line and search results use the same binding.

The [search index](../../prototypes/workbench/search.blood) maps functions, import uses, instructions and bookmarks to destinations once per loaded report. Each destination issues the same `Visit` command as a linked row. The UI can filter by bookmark group, text, function or address without rerunning analysis or changing the pin.

Use [pickers](../../prototypes/workbench/pickers.blood) to turn missing arguments into choices. Each choice carries the next command. For example, both a placement result and a pointer drop supply `Drop { panel, target }`. Keep eligibility checks in `unavailable` so [the bar](../../prototypes/workbench/command_bar.blood) can show the reason and [the handler](../../prototypes/workbench/main.blood) can check again before applying the change. Search text never becomes executable input.

### Draw the frame and share the menus

The [title strip](../../prototypes/workbench/title.blood) belongs to the workbench. Use it in the main window and each floating inspector. Keep an uninterrupted drag region around the title, clear of the menu, command button, and caption controls. Measure this region after layout so hit testing follows changes in window width, font metrics and scale.

The [menu model](../../prototypes/workbench/menu.blood) groups typed commands into sections. Read names, shortcuts and availability from the registry. A check shows state, and an ellipsis signals a picker. The [popup](../../prototypes/workbench/menu_view.blood) handles pointer and keyboard input. Switching headings, opening a picker and cancelling should preserve the original focus. Window actions use the last focused pane that is still visible in that window.

Keep platform conventions behind the [frame adapter](../../prototypes/workbench/frame.blood). The operating system handles window moves, resize gestures and window state. Blood draws the controls and observes the resulting state.

| Platform | Frame behavior |
|---|---|
| [Windows](../../prototypes/workbench/native/windows.c) | Blood's unified frame reserves the right edge for three custom controls. Pass the remaining interactive rectangles to Win32 hit testing. Keep native resize edges, double-click and the maximize hit target for Snap. |
| [macOS](../../prototypes/workbench/native/macos.m) | Extend content into the title area, hide AppKit's title and buttons, and draw the three controls at left. The green button zooms. Mirror commands for the key window into the system menu, preserving AppKit's Edit, Window and full-screen actions. |
| [Linux](../../prototypes/workbench/native/linux_host.inc) | Request client decorations on Wayland and hide the window manager frame on X11. Hand off a press to the compositor with its original Wayland serial or send an X11 move or resize request. |

### Compose modules from shared UI components

The workbench provides native windows, floating windows, title bars, menus, split containers, tab groups, panels, the command bar, and reusable controls such as search fields and result lists. Main and floating windows host the same components. Modules can compose them at any level.

A module supplies its views, commands, and local state. The shell owns placement, focus, command routing, and layout restoration. A view keeps its identity, selection, and navigation links when it moves between hosts. For example, an Imports view can reuse the same searchable list as Functions and the same destination picker as Assembly. Adding it should require no special case in the docking or command bar code.

### Keep the functional core independent

The [core library](../../core/package.blood) owns analysis, domain rules, and operations shared by the CLI, native UI, planned MCP server, and a possible future API. Clients translate input into typed requests and present the answers. Host adapters supply external effects. The core has no dependency on windows, keyboard events, the command registry, or a transport.

**Find callers** uses facts from the core. Choosing which caller to display and where to open it belongs to the UI. **Float panel** changes only the layout. Neither a layout change nor a key binding belongs in the analysis journal.

### Check a new module

Run each action from the command bar without a mouse, including argument selection and cancellation. Compare its result with the corresponding control or gesture. Repeat from a floating window. Check that the view survives redocking and that any new domain operation can run through the library with no UI present.

## Color roles

The [Blood homepage](https://blood-lang.org/) supplies the near-black ground, signature red, ruby highlight, and gold literals. Both palettes use the same red for the mark and active tab rules. On the dark canvas its contrast is 4.05:1, so small labels and syntax use brighter reds. Light mode uses deep red text and pale red selections on warm white.

`palette(light)` supplies the colors. Views choose a role. A window creates its own style IDs each frame because Blood scopes an ID to the frame that created it.

| Role | Dark | Light | Use |
|---|---|---|---|
| `canvas` | `#0A0A0A` | `#FFFCFB` | Code and address strip |
| `chrome` | `#111111` | `#F9F5F4` | Toolbar, navigator, call sites, status |
| `panel` | `#1A1A1A` | `#F4EBEA` | Active tabs and pane headings |
| `line` | `#262626` | `#DDCFCD` | Dividers, separators, and pressed controls |
| `hover` | `#281619` | `#F9E6E7` | Pointer feedback |
| `signal` | `#DC1F3A` | `#DC1F3A` | Mark, active tab rule, and translucent drop fill |
| `selected`, `accent` | `#42151E`, `#FF7C83` | `#FFDDE0`, `#9C112B` | Current row, leading bar, and linked token |
| `held`, `pin` | `#342917`, `#FFE6A3` | `#FFEFD4`, `#824704` | Pinned row and token. Warning text also uses `pin`. |
| `ink`, `muted` | `#EDECE7`, `#A8A195` | `#241B1B`, `#665553` | Operands, identifiers, line numbers, addresses, and bytes |
| `keyword`, `typename`, `number` | `#FF6271`, `#CEC5B6`, `#D1BC8C` | `#AD1531`, `#663F3C`, `#864006` | Mnemonics and keywords, types, and literals |

Use at least 4.5:1 contrast for body text. The lowest WCAG contrast ratios across the seven text roles and six reading backgrounds are 4.90:1 in dark and 5.58:1 in light. Those checks use opaque sRGB values. They exclude native focus rings, separator lines, and antialiasing.

## Type and geometry

**OpenMono Regular** is the default coding font in every window. The [bundled font](../../prototypes/workbench/fonts/OpenMono-Regular.ttf) comes from [OpenMono 1.002](https://github.com/anomalyco/openmono/releases/tag/v1.002) under the [SIL Open Font License 1.1](../../prototypes/workbench/fonts/OFL.txt). The unmodified TTF has SHA-256 `bbda8a0991d8b6383c5c47dd4b77dbe7520bc8ccb4cf053958222bca2421be5b`. The runner registers it once in the first user face before opening windows. Use the platform system face for controls. Sizes below are logical points.

| Element | Font and size | Geometry |
|---|---|---|
| Title bar | System 13, product name bold 15 | 32 high. Windows controls are 46 wide each, Linux controls 36. macOS uses 12 diameter lights. |
| Menu | System 13 and OpenMono 12 for shortcuts | Up to 272 wide. Rows are 26 high. Use a compact trigger below 760 wide and on macOS. |
| Location | OpenMono 13, function name 15 | 36 high |
| Tab strip | System semibold 12 | 28 high, 2 high rule on the active tab |
| Pane heading | System and OpenMono 12 to 13 | 26 high, 12 side padding |
| Functions | OpenMono 12 | Rows 24 high. Hide addresses at 216 wide and below. |
| Assembly and Bytes | OpenMono 13, metadata 12 | Rows 21 high, 3 wide selection bar. Hide inline bytes below 458 wide and tighten operands below 365. |
| Pseudocode | OpenMono 13, compact 11 below 350 wide | Rows 21 high |
| Focus pseudocode | OpenMono 15 above 680 wide | Rows 26 high. Show five inline instructions when Assembly has no visible pane. |
| Status | System 12 and OpenMono 12 | 24 high |
| Command bar | System 15 for search, 13 for actions and OpenMono 12 for shortcuts | Up to 596 wide. Search is 44 high. Fit up to ten rows of 30 above a 30 high footer. |
| Divider | Highlight on hover and press | 6 wide or high. Arrow keys move it by five percentage points. |

The main window starts at 1260 by 760 with a minimum of 820 by 520. Small inspectors start at 384 by 256. Pseudocode, Pinned, and Assembly start at 580 by 480 when floated. Every tool window requests a 290 by 180 minimum. A short inspector shows menu scrolling controls below the visible commands.

## Docking rules

- A window contains tab groups separated by horizontal or vertical splits. Allocate each leaf at least 180 by 110 when space permits. Scale the minimums down proportionally under pressure.
- A tab moves after five points of pointer travel. The strip and middle of the body make a stack. The outer 24 percent of the body splits at the nearest edge. Shade the proposed area and name the destination in the status bar. New neighbors start with 40 percent of the space, subject to available room.
- **Move** offers four directions and a central **Tab** action in each available group. The arrows have accessible names. Use this path between windows. **Esc** cancels.
- Preserve the active tab when a group moves. Removing its last tab collapses a split. The last panel in the main window stays open.
- When a strip is narrow, show the selected tab and a count of the others. **+N** switches to the next tab. **Move** still offers a new window when **↗** does not fit.
- **Zoom** temporarily fills the current window with one group. Leave its split ratios intact. **Esc** restores the original arrangement.

## Reading states

| State | Visible behavior | Input |
|---|---|---|
| Linked | Mark the row with a leading bar. Highlight every source token for the selected address with inverse text. | Select a mapped token, instruction, or byte row. |
| Pinned | The tab says **Pinned** and the location strip gives its address. | **P** replaces the pin. **Go to pin** visits it. |
| Focused | Native focus identifies the control that receives keyboard input. | Tab and Shift+Tab traverse controls. Enter activates one. |
| Floating | The status line names the live address. A separate native window owns the tab group. | **Dock window** or the title bar's close control returns the tree. |
| No match | A line explains that the instruction has no source token. | Continue in Assembly. |
| Incomplete | Show the warning count above the code or the refusal text in place of it. | Open Warnings for details. Keep Assembly available. |

For a production pane, give the keyboard one stop per list and arrow movement within it. The sketch exposes individual rows and linked tokens to Tab. Keep focus, selected address, and pinned address distinct. A warning needs a text label even when its color matches a pin.

## Adding a panel to the prototype

Register a panel identity, its label, and its initial group in the [desktop](../../prototypes/workbench/dock.blood). Supply the [content](../../prototypes/workbench/views.blood) from core facts. Reuse the shared tab strip, heading, keyed rows, and address links. Keep colors and typography in [design.blood](../../prototypes/workbench/design.blood).

The panel list supplies **Show**, **Move**, **Float**, **Zoom** and **Close** entries automatically. Add any actions specific to the panel to the registry and route its controls through `Msg.Run`. Cover the keyboard path and its equivalent control in the [command tests](../../prototypes/workbench/commands_tests.blood).

Check the same jump in a narrow tab, a floating window, and a restored split. Check both palettes and a missing source token. Confirm that selection, history, and pin survive moving the panel. Inspect long labels, keyboard reachability, and the 820 by 520 layout before accepting a new default.

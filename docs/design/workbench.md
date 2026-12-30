# Native workbench experiment

**Start with Split and let people rebuild it.** A panel can be a tab, a neighbor, or a separate native window. A small window can have its own tabs and dividers. Moving a panel leaves the selected address, navigation history, and pin alone.

The [Blood prototype](../../prototypes/workbench) reads eleven functions from the [control flow sample](../../samples/bin/linux-x86_64/control_flow-O0). It opens at the remainder in `gcd`. It never writes a project. Use the sketches to decide how docking and navigation should work before building the production toolkit.

The [UI design principles](workbench-design.md#ui-design-principles) define how modules share components and expose every action through the keyboard and command bar. The instructions below cover the current prototype.

## Run it

Use Blood 0.0.25 and install the desktop prerequisites listed under **Add it to a project** in the [Blood UI guide](https://github.com/anomalyco/blood/tree/v0.0.25/pkg/ui#add-it-to-a-project). Start in the repository root so the sample, library, and bundled OpenMono font resolve. On Windows and macOS, run

```sh
blood pkg fetch
blood run gutted.workbench.main
```

On Linux, use `python3 prototypes/workbench/linux.py`. Add `--build-only` to produce `build/workbench-linux` without launching it. The [Linux build helper](../../prototypes/workbench/linux.py) verifies the locked packages, copies them to a temporary workspace and compiles the window adapter with Blood's private Linux host. The checkout and package cache keep their original sources. Recheck the adapter when upgrading Blood.

## Use the window and menus

The main window and floating inspectors share a custom title bar. Drag the document or inspector name to move the window. Double-click it to maximize or restore the window. The title bar's close control returns a floating inspector's panels to the workbench. Closing the main window quits Gutted.

On Windows and Linux, click a heading or press **F10**. **Alt+F**, **Alt+V**, **Alt+G**, **Alt+L**, **Alt+P**, and **Alt+W** open individual menus. Narrow windows put the headings behind **Menu**. On macOS, use the system menu bar or **Menu** beside the three window controls. Every heading has a searchable command, such as **Open Panels menu**.

With a menu open, point at another heading or press **←** or **→** to switch. **↑** and **↓** skip unavailable actions. **Home** and **End** jump to the first and last available actions. **Enter** runs the selection. **Esc**, a second **F10**, or a click outside dismisses the menu. A command with an ellipsis opens the appropriate picker.

| Menu | Try |
|---|---|
| File | Save the layout or restore the last saved arrangement. A floating inspector also offers to dock its window. |
| View | Open **Workbench commands…**, expand folded lines, or switch the theme. |
| Go | Choose **Search program…** and type `main`. Go back to return to the original address. |
| Layout | Switch presets or choose **Resize split…**. The check marks the current preset. |
| Panels | Show a tab or reopen a closed panel. A check means the panel exists in some window. |
| Window | Minimize or maximize the current window, move the last focused panel, or dock a floating window. |

## Use the command bar

Open the bar in the main window or a floating inspector. **Ctrl+P** on Windows and Linux or **Cmd+P** on macOS searches the loaded program. Add **Shift** to search workbench commands. The **Commands** button opens the workbench mode.

| Mode | How to open it | Try |
|---|---|---|
| Program | **Ctrl+P** or **Cmd+P**, no prefix | Type `fibonacci` to jump to the function, `0x1001f55` to visit an instruction, or `follow caller` to navigate. |
| Symbols | `@` | Type `@ gcd` to narrow the results to matching functions and import uses. |
| Tags & notes | `!` | Type `! recursion` to find the bookmark by group, or `! remainder` to find one by note text. |
| Workbench | **Ctrl+Shift+P** or **Cmd+Shift+P**, prefix `>` | Type `> move assembly`, `> hide bytes`, or `> theme`. The shortcut fills in `> ` for you. |

Change the prefix in the search field or click a mode in the footer. Spaces after the prefix are optional. **Backspace** clears a prefilled prefix in one step. The other shortcut switches modes and keeps the search text. Press the active shortcut again to dismiss the bar. Once a command asks for an argument, the picker treats punctuation as part of the argument.

Program search includes symbols, bookmark groups and notes, and actions such as following callers or visiting history. Enter a mapped instruction or function address in hexadecimal with or without `0x`. The sample supplies three example bookmarks in memory through the core's bookmark request. They belong only to this sample session.

Use **↑** and **↓** or **Shift+Tab** and **Tab** to select a result. **Page Up** and **Page Down** move by one page. Press **Enter** or click a row to run the command or choose its next argument. **Esc** cancels the entire operation and returns focus to the previous control. Unavailable commands explain why, such as **Save a layout first** beside **Restore layout**.

| Try | What happens |
|---|---|
| `> Move Assembly` → **Pseudocode / Pinned** → **Left of Pseudocode** | Assembly moves into a new split. Its tab receives focus. The same picker can target another window or create a floating one. |
| `> Resize split` → **Functions / Pseudocode** → type `63` and press **Enter** | The first side requests 63% of the space. The divider respects each pane's minimum size. Choose a whole percentage from 1 to 99. |
| **Go to function** → **main** → **Alt+Left** | The linked views visit `main` and return to the original address. The pin stays put. |
| `> Float Bytes` → open the bar in Bytes → search for `> theme` | Running the theme command updates every window. |

The [registry](../../prototypes/workbench/commands.blood) also exposes instruction addresses, source tokens, import uses, callers and history. Key bindings are defined in Blood. The prototype keeps one command bar open at a time.

## Arrange the workspace

1. Drag **Assembly** to the bottom of **Pseudocode**. A translucent red rectangle previews the split. Release to place it. Drag a divider to resize. With a divider focused, the arrow keys resize and Enter centers it.
2. Drag **Bytes** into the center of **Pseudocode**. They now share a tab strip. Select a tab to show it. When space runs out, **+N** cycles through the stack.
3. Choose **↗** to float the active panel, or drag a tab onto the address strip. Move the new window by its title and resize it by an edge. **W** toggles the window containing Assembly.
4. To move between windows, select **Move** beside a tab strip. Pick an arrow in the destination group for a split or **Tab** for a stack. Use **Tab** and **Enter** to reach and activate controls from the keyboard. **Esc** cancels. Direct dragging targets the current window.
5. Choose **Layout → Save layout**, select another preset, then **Layout → Restore layout**. The session keeps one snapshot of open windows, groups, tab selections, and divider ratios. Saving again replaces it. Window coordinates, zoom, and navigation are separate.
6. Close a floating window or choose **Dock window** to bring its contents back together. The **×** beside the tabs closes only the active panel. **Panels** reopens it. The main window keeps at least one panel.
7. Choose **Zoom** on a wide group to fill its window. **Unzoom** or **Esc** brings the other groups back.

The nine panels are Functions, Imports, Pseudocode, Assembly, Bytes, Call sites, History, Pinned, and Warnings. Each has one instance. A preset replaces the current arrangement, including floating windows. Save an arrangement you want to revisit before switching.

## Compare the same jump

| Preset | Try it | Tradeoff |
|---|---|---|
| **1 Split** | Select the loop comparison, then `%`. All 18 instructions of `gcd` fit at 1260 by 760 points. The assignment on line 5 and the remainder on line 3 both map to `DIV` at `0x1001f55`. | Five groups keep source, assembly, bytes, functions, and callers visible. Long expressions have less room. |
| **2 Focus** | Read the five instructions inserted below the first selected line. Float Assembly to remove the insert. | A wide reading area leaves room for longer expressions. The insert moves subsequent lines. |
| **3 Compare** | Press **P** at the remainder, then **C**. The pin stays at `gcd` while the live side shows `gcd(v2, 84)` in `main` and the call at `0x1002267`. | A second location stays visible. Functions shares space with the pin. |

**P** copies the current location. **C** follows the first caller in the report. Call sites lists callers of the pin in Compare and of the live function elsewhere. **Alt+Left** and **Alt+Right** travel through history. On macOS, use Option for Alt. **T** switches all windows between the dark and light [palettes](workbench-design.md).

Split earns the default on this sample because the whole loop and its caller stay in view. This is a design judgment from the experiment. No user study has taken place. Earlier versions landed on the right instruction with the call below the fold. The sketch now folds earlier lines and leaves the preceding four visible. **Show earlier lines** restores the beginning.

## What informed the design

| Reference | Behavior worth keeping | Decision for this sketch |
|---|---|---|
| [IDA subviews](https://docs.hex-rays.com/core/user-interface/concepts/subviews) and [desktops](https://docs.hex-rays.com/core/user-interface/concepts/desktops) | Address views can follow each other. Desktops store different arrangements for different tasks. | Use one live location and a separate layout snapshot. |
| [Ghidra docking](https://github.com/NationalSecurityAgency/ghidra/blob/master/Ghidra/Features/Base/src/main/help/help/topics/DockingWindows/Docking_Windows.htm) and [snapshots](https://github.com/NationalSecurityAgency/ghidra/blob/master/Ghidra/Features/Base/src/main/help/help/topics/Snapshots/Snapshots.html) | A view can sit beside another, join its stack, or float. Snapshots can navigate independently. | Give each window the same docking rules. A pin stays fixed until replaced. |
| [Visual Studio window layouts](https://learn.microsoft.com/en-us/visualstudio/ide/customizing-window-layouts-in-visual-studio) | A guide shows the destination before a drop. Horizontal and vertical groups can be combined. | Preview a drag with a shaded region. Offer explicit directional controls for moving between windows. |
| RAD Debugger reference image | A compact command strip leaves room for a central document, stacked tool groups, and a small inspector. | Keep controls on each tab strip and let inspectors host their own groups. |
| Zed's [application menus](https://github.com/zed-industries/zed/blob/main/crates/title_bar/src/application_menu.rs) and [platform title bar](https://github.com/zed-industries/zed/blob/main/crates/platform_title_bar/src/platform_title_bar.rs) | A single row holds commands and a drag region. Open menus follow the pointer across headings. macOS keeps its system menu. | Draw the title bar in Blood, adapt control placement by platform, and build menus from the same commands as the keyboard picker. |

## Where state belongs

The [entry point](../../prototypes/workbench/main.blood) supplies file, library, and task services. It opens a `gutted.Session`, analyzes the sample, and asks for a typed [Report](../../core/requests/report/export.blood) using the existing `.Html` export request. That request returns data before formatting. Blood draws the desktop directly. The [core package](../../core/package.blood) keeps its empty capability list. The CLI and future MCP server can use the same facts.

The [reading views](../../prototypes/workbench/reading.blood) use the core's [Text](../../core/model/text.blood) spans for syntax and correspondence. The [other panels](../../prototypes/workbench/views.blood) present the report's call records, import uses, warnings, and listing bytes. Only links inside the sample report are available.

One `ui.app.Runner` owns the main window and floating windows. The [desktop](../../prototypes/workbench/dock.blood) holds a tree per window. A split stores an axis, ratio, and two children. A group stores ordered tabs and an active panel. [Rendering and drop detection](../../prototypes/workbench/panes.blood) use the same rectangles. A drop names a neighboring panel so the destination survives removal of an empty source group. When a tool window returns, its tree joins its original neighbor if available. A missing neighbor falls back to the first group. A split tree that cannot fit into a tab stack goes beside it.

A location pairs a report index with a space-aware address. A visit changes the live position and history. A pin copies that position. For a live project, give each view its own identity and a navigation group. Share history within a group, even across windows. Persist project identity, function address, and location separately from the analysis journal.

## Reproduce the comparison

Run `blood test prototypes/workbench` for registry, menu, search, argument and dispatch tests. Use `blood run gutted.workbench.main -- --check-frame` on Windows and macOS or `python3 prototypes/workbench/linux.py --check-frame` on Linux to check a hidden desktop window. The probe checks the title drag region and the platform's frame configuration. On Windows it sends native hit tests for the menu, title, command button, caption buttons, and resize edge.

Use `blood run gutted.workbench.main -- --gallery` from the repository root with a working renderer. On Linux, run `python3 prototypes/workbench/linux.py --gallery`. The [gallery](../../prototypes/workbench/gallery.blood) posts keyboard, pointer, resize, and close events through the native host. It checks command selection, focus, cancellation, navigation and layout changes. It writes captures to `build/workbench/` and logs the address, pin, open window count, and group structure. Coordinates target the Windows 1× render. Inspect the results if font metrics or platform controls differ.

Run `blood run gutted.workbench.main -- --capture` to render the opening Split view at 2× and save `build/workbench/split-2x.png` at 2520 by 1520 pixels.

| Captures | What to check |
|---|---|
| `file-menu.png`, `view-menu.png`, `go-menu.png`, `from-menu.png` | Follow F10 and the arrow keys to the function picker. |
| `layout-menu.png`, `hover-menu.png`, `after-hover.png` | Move the pointer from Layout to Window. Press Left to switch to Panels with the pointer still over Window. |
| `small-menu-Bytes.png`, `detached-Assembly.png` | Inspect the compact menu and caption controls on both sizes of floating window. |
| `program-filter.png`, `switch-mode.png`, `back-to-program.png` | Keep `fibonacci` in the field while switching between program and workbench results. |
| `symbol-list.png`, `symbols.png`, `marks.png`, `tagged.png`, `note-location.png`, `address.png` | Compare symbol and bookmark searches, visit the recursive function and locate the pinned instruction by address. |
| `tool-program-Bytes.png`, `tool-marks-Bytes.png`, `tool-commands-Bytes.png` | Switch modes in a small inspector without closing the bar. |
| `commands.png`, `search.png`, `destinations.png`, `placements.png`, `moved.png` | Follow the keyboard move from the first search to the resulting split. |
| `disabled.png`, `dividers.png`, `size.png`, `sized.png` | Check the disabled reason and the 63% split. |
| `commands-light-Assembly.png`, `tool-commands-Bytes.png` | Compare the light and dark bar in two sizes of floating window. |
| `cross-window-Assembly.png`, `crossed.png` | Move the floating Assembly tab into the main Pseudocode group using only the keyboard. The empty window closes. |
| `split.png`, `focus.png`, `compare.png` and their `-light` counterparts | Compare density, highlighted tokens, and the pinned call across both palettes. |
| `preview.png`, `nested.png`, `stacked.png` | Check the preview against the drop and the resulting tab group. |
| `linked.png` and `linked-Assembly.png` | Clicking `CMP` in Assembly moves the live view to `0x1001f4a`. The pin remains at `0x1001f55`. |
| `tools.png`, `tools-Bytes.png`, `tools-Assembly.png`, `restored.png`, `regroup.png` | Save three windows, restore them, and redock the split inspector with its tabs intact. |
| `zoomed.png`, `unzoomed.png`, `compact.png` | Inspect group enlargement, return, and the 820 by 520 minimum. |

The Windows x86-64 gallery used Direct3D 12 and DirectWrite. The Linux x86-64 run used wgpu-native v29 with software Vulkan under WSL. Both exercised three windows and returned to one. The hidden window checks passed on Windows and on WSL's X11 and Wayland displays. The desktop checks below remain open.

| Target | Checks still needed |
|---|---|
| Windows | Check visible dragging, Snap flyouts, keyboard focus after redock, mixed DPI, and Narrator. |
| Linux | Check visible dragging, resizing, and decoration negotiation on desktop compositors. Blood 0.0.25 lists no screen reader support, no Wayland input method, and no horizontal scrolling. |
| macOS | Build on Apple Silicon with macOS 15+ and Xcode Command Line Tools 16.3+. Check the system menu as focus changes, the three window controls, full screen, Option shortcuts, and VoiceOver. |

The prototype has a fixed sample and a bounded instruction neighborhood. Very long lines can clip. Named layouts across restarts, monitor recovery, always-on-top windows, direct dragging between native windows, duplicate views, arbitrary files, and editing remain open. The [interface inventory](../interface/features.tsv) tracks product features separately.

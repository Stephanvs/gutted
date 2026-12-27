"""Check converter-generated offline graph viewers in a Chromium browser."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import html
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from threading import current_thread

from graph_filters_probe import PROBE as FILTERS
from graph_navigation_probe import PROBE as NAVIGATION
from graph_selection_probe import PROBE as SELECTION
from graph_colors_probe import PROBE as COLORS
from graph_display_probe import PROBE as DISPLAY
from graph_history_probe import PROBE as HISTORY
from graph_lasso_probe import PROBE as LASSO
from graph_overview_probe import PROBE as OVERVIEW
from graph_move_probe import PROBE as MOVE
from graph_bends_probe import PROBE as BENDS
from graph_relayout_probe import PROBE as RELAYOUT
from graph_auto_relayout_probe import PROBE as AUTO_RELAYOUT
from graph_groups_probe import PROBE as GROUPS
from graph_group_membership_probe import PROBE as GROUP_MEMBERSHIP
from graph_type_styles_probe import FIXTURE as STYLE_FIXTURE, LABELS, PROBE as TYPE_STYLES
from graph_traces_probe import LOOP_FIXTURE, LOOP_PROBE, PROBE as TRACES


DRAWING = """\
graph Viewport fixture
| Literal title <mark data-graph-label>name</mark> & 測試
node a entry size=156x54
| Anchor
node b size=1500x78
| Untrusted <script type="application/json" id="graph-label-probe">label</script> & 測試
node c size=270x96
| Other branch
node d return size=399x94
| Exit
edge a b branch
| Edge <mark data-graph-label>label</mark> & route
edge a c branch
edge b d jump
edge c d jump
edge d a call
entry c
"""

SMALL = "graph Small\nnode a size=100x45\n| A single node\nentry a\n"
EMPTY = "graph Empty\n"
EXPLORER = """\
graph Explorer fixture
node a entry
| Alpha
node b block
| Beta
node c return
| Betamax
node d function
| Delta
node e other
| Echo
edge a b jump
edge b c call
edge c b jump
edge d d call
edge a b call
entry a
"""

PROBE = r"""
<script>
(async () => {
    let count = 0;
    function check(ok, description) {
        if (!ok) throw new Error(description);
        count++;
    }
    function result(value) {
        document.body.dataset.graphProbe = value;
        if (window.parent !== window) window.parent.postMessage({graphProbe:value}, '*');
    }
    const el = id => document.getElementById(id);
    const click = id => el(id).click();
    const viewport = el('viewport'), svg = document.querySelector('#viewport > svg');
    const matrix = () => svg.getScreenCTM();
    const rect = node => node.getBoundingClientRect();
    const center = bounds => new DOMPoint(bounds.left + bounds.width/2, bounds.top + bounds.height/2);
    const worldCenter = () => center(rect(viewport)).matrixTransform(matrix().inverse());
    const near = (a,b,tolerance=0.8) => Math.abs(a-b) <= tolerance;
    const pointNear = (a,b,tolerance=0.8) => near(a.x,b.x,tolerance) && near(a.y,b.y,tolerance);
    const tick = () => new Promise(resolve => setTimeout(resolve,50));
    function visibleDrawing(description) {
        const view = rect(viewport);
    const shapes = Array.from(svg.querySelectorAll('rect,ellipse,path,polygon,text')).filter(node => node.getClientRects().length);
        check(shapes.length > 0 && shapes.every(node => {
            const box = rect(node);
            return box.left >= view.left-1 && box.top >= view.top-1 &&
                   box.right <= view.right+1 && box.bottom <= view.bottom+1;
        }), description);
    }
    function wheel(event) {
        viewport.dispatchEvent(new WheelEvent('wheel',{bubbles:true,cancelable:true,...event}));
    }
    function pointer(type,x,y,buttons) {
        viewport.dispatchEvent(new PointerEvent(type,{bubbles:true,cancelable:true,pointerType:'mouse',
            pointerId:23,isPrimary:true,button:0,buttons,clientX:x,clientY:y}));
    }
    function shifted(before,x,y,description) {
        const after = matrix();
        check(near(after.a,before.a,0.0001) && near(after.e-before.e,x) && near(after.f-before.f,y), description);
    }
    window.addEventListener('error', event => result('FAIL after ' + count + ': ' + event.message));
    try {
        await tick();
        check(viewport && svg && matrix(), 'offline SVG viewer loaded');
        /* checks */
        if (!document.body.dataset.graphProbe) result('PASS ' + count);
    } catch (error) {
        result('FAIL after ' + count + ': ' + error.message);
    }
})();
</script>
"""

INTERACTIVE = r"""
check(!document.querySelector('[data-graph-label],#graph-label-probe'), 'labels cannot introduce elements');
check(svg.textContent.includes('<mark data-graph-label>name</mark> & 測試') &&
      svg.textContent.includes('<script type="application/json" id="graph-label-probe">label<\/script> & 測試') &&
      svg.textContent.includes('Edge <mark data-graph-label>label</mark> & route'),
    'untrusted title, node and edge labels remain visible as literal text');
check(!document.querySelector('script[src],link[rel=stylesheet][href],img[src]'), 'viewer has no external assets');
check(document.body.scrollWidth <= innerWidth, 'the viewer controls fit the available width');
check(svg.querySelectorAll('path').length >= 5, 'fixture draws its five edge routes');
check(el('cap').checked && matrix().a < 1, 'initial fitting scales the large drawing down');
visibleDrawing('initial fitting shows the full drawing, including back edges');

const anchorNode = Array.from(svg.querySelectorAll('text')).find(node => node.textContent === 'Anchor').closest('[data-node]');
const anchor = center(rect(anchorNode)), initial = matrix();
wheel({ctrlKey:true,deltaY:-120,clientX:anchor.x,clientY:anchor.y});
check(near(matrix().a,initial.a*1.25,0.001), 'modified wheel zooms one step');
check(pointNear(center(rect(anchorNode)),anchor), 'the anchor node stays under the pointer');
wheel({metaKey:true,deltaY:120,clientX:anchor.x,clientY:anchor.y});
check(near(matrix().a,initial.a,0.001) && pointNear(center(rect(anchorNode)),anchor),
    'opposite zoom restores scale and the pointer anchor');

const viewCenter = worldCenter();
click('zoom-in');
check(near(matrix().a,initial.a*1.25,0.001) && pointNear(worldCenter(),viewCenter),
    'zoom button keeps the view center fixed');
click('zoom-out');
check(near(matrix().a,initial.a,0.001) && pointNear(worldCenter(),viewCenter), 'zoom-out reverses the button step');
click('actual');
check(near(matrix().a,1,0.001) && pointNear(worldCenter(),viewCenter) && el('scale').value === '100%',
    'actual size restores one-to-one around center and reports it');

const start = center(rect(viewport));
const drag = matrix();
pointer('pointerdown',start.x,start.y,1);
pointer('pointermove',start.x+53,start.y-27,1);
shifted(drag,53,-27,'drag moves the graph without changing scale');
pointer('pointerup',start.x+53,start.y-27,0);
pointer('pointermove',start.x+84,start.y+31,0);
shifted(drag,53,-27,'releasing the pointer stops the drag and keeps its displacement');

const cancel = matrix();
pointer('pointerdown',start.x,start.y,1);
pointer('pointermove',start.x-28,start.y+39,1);
pointer('pointercancel',start.x-28,start.y+39,0);
pointer('pointermove',start.x+12,start.y-40,1);
shifted(cancel,-28,39,'cancelling stops the gesture while retaining the last pan');

const scroll = matrix();
wheel({deltaX:31,deltaY:43,clientX:start.x,clientY:start.y});
shifted(scroll,-31,-43,'unmodified wheel pans in both axes at unchanged scale');
const keyboard = matrix();
viewport.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowRight',bubbles:true,cancelable:true}));
shifted(keyboard,-48,0,'arrow key pans without changing zoom');
click('fit');
visibleDrawing('fit restores the full graph after zooming and panning');
click('explore');
click('goEntry');
check(svg.querySelector('[data-node="2"]').classList.contains('selected'),
    'explicit graph entry takes precedence over node order and entry styling');
click('clearSelection');
click('explore');
click('fit');
"""

RESIZE = r"""
async function resize(width,height) {
    Object.assign(frameElement.style,{width:width+'px',height:height+'px'});
    check(innerWidth === width && innerHeight === height, 'iframe resize reached the viewer');
    // Virtual time can end before Chromium delivers the next frame's resize events.
    window.dispatchEvent(new Event('resize'));
    await tick();
}
await resize(800,720);
const wide = matrix().a;
visibleDrawing('fitting follows an enlarged viewport');
await resize(330,410);
check(matrix().a < wide, 'fit mode recomputes scale for a smaller viewport');
visibleDrawing('nodes and routes all fit after shrinking');

click('actual');
const fixed = worldCenter();
await resize(610,530);
check(near(matrix().a,1,0.001) && pointNear(worldCenter(),fixed), 'actual size keeps scale and center across resize');
click('fit');
visibleDrawing('fit uses the resized viewport after leaving actual size');
"""

SMALL_CHECKS = r"""
check(el('cap').checked && near(matrix().a,1,0.001), 'fit caps a small drawing at one-to-one by default');
el('cap').click();
check(!el('cap').checked && matrix().a > 1, 'uncapped fit enlarges a small drawing');
visibleDrawing('the uncapped drawing is still fully visible');
el('cap').click();
check(el('cap').checked && near(matrix().a,1,0.001), 'checking the cap refits immediately at one-to-one');
"""

EMPTY_CHECKS = r"""
check(!svg.querySelector('text,path,ellipse'), 'empty fixture draws no nodes or routes');
click('fit');
check(Number.isFinite(matrix().a) && matrix().a > 0, 'fitting an empty graph produces finite positive scale');
el('cap').click();
check(Number.isFinite(matrix().a) && matrix().a > 0, 'uncapped fit of an empty drawing stays finite');
click('actual');
check(near(matrix().a,1,0.001), 'empty graph can restore one-to-one');
"""

EXPLORER_CHECKS = r"""
{
    const byId = id => document.getElementById(id);
    const click = (element, extra={}) => element.dispatchEvent(new MouseEvent('click', {
        bubbles:true, cancelable:true, view:window, ...extra,
    }));
    const explore = byId('explore');
    check(explore?.getAttribute('aria-expanded') === 'false', 'explorer starts closed');
    click(explore);
    check(explore.getAttribute('aria-expanded') === 'true', 'explorer opens from the toolbar');
    const nodes = Array.from(svg.querySelectorAll('g[data-node]'));
    const edges = Array.from(svg.querySelectorAll('g[data-edge]'));
    const nodeOrder = nodes.map(node => `${node.dataset.node}:${node.dataset.kind}:${node.querySelector('text')?.textContent}`);
    check(nodeOrder.join() === '0:entry:Alpha,1:block:Beta,2:return:Betamax,3:function:Delta,4:other:Echo',
        'explorer fixture preserves node names, kinds and order: ' + nodeOrder.join());
    const edgeOrder = edges.map(({dataset}) => `${dataset.edge}:${dataset.from}-${dataset.to}:${dataset.kind}`);
    check(edgeOrder.join() === '0:0-1:jump,1:1-2:call,2:2-1:jump,3:3-3:call,4:0-1:call',
        'explorer fixture preserves edge endpoints, kinds and order: ' + edgeOrder.join());
    {
        /* explorer checks */
    }
}
"""

FIXTURES = {"drawing": DRAWING, "small": SMALL, "empty": EMPTY, "explorer": EXPLORER, "loops": LOOP_FIXTURE,
            "styles": STYLE_FIXTURE}
PROBES = {
    "desktop": ("drawing", INTERACTIVE, False),
    "narrow": ("drawing", 'check(innerWidth === 390, "use a 390px viewport");\n' + INTERACTIVE + RESIZE, True),
    "small": ("small", SMALL_CHECKS, False),
    "empty": ("empty", EMPTY_CHECKS, False),
    "overlapping-loops": ("loops", LOOP_PROBE, False),
    "type-labels": ("styles", LABELS, False),
}
for _name, _checks in {
    "selection": SELECTION, "filters": FILTERS, "navigation": NAVIGATION,
    "colors": COLORS, "display": DISPLAY, "history": HISTORY, "lasso": LASSO,
    "overview": OVERVIEW, "traces": TRACES,
    "move": MOVE, "bends": BENDS, "relayout": RELAYOUT, "auto-relayout": AUTO_RELAYOUT,
    "groups": GROUPS, "group-membership": GROUP_MEMBERSHIP, "type-styles": TYPE_STYLES,
}.items():
    PROBES["explorer-" + _name] = ("explorer", EXPLORER_CHECKS.replace("/* explorer checks */", _checks), False)


def run(folder, command):
    result = subprocess.run(command, cwd=folder, capture_output=True, timeout=60)
    if result.returncode:
        error = (result.stderr or result.stdout).decode("utf-8", errors="replace")
        raise RuntimeError(f"{command[0]} exited with {result.returncode}\n{error[-2000:]}")
    return result.stdout.decode("utf-8-sig")


def convert(folder, executable, name, text):
    source, output = (folder / f"{name}.{ext}" for ext in ("graph", "html"))
    source.write_text(text, encoding="utf-8")
    run(folder, [executable, source, output])
    page = output.read_text(encoding="utf-8-sig")
    if page.count("</body>") != 1:
        raise RuntimeError(f"{name} output has no unique HTML body")
    return page


def frame(page):
    source = json.dumps(page).replace("<", r"\u003c")
    return """\
<!doctype html><meta charset="utf-8"><body>
<iframe style="width:390px;height:740px;border:0"></iframe>
<script>
const frame = document.querySelector('iframe');
window.addEventListener('message', event => {
    if (event.source === frame.contentWindow && typeof event.data?.graphProbe === 'string')
        document.body.dataset.graphProbe = event.data.graphProbe;
});
frame.srcdoc = """ + source + ";\n</script></body>\n"


def browse(folder, browser, name, page, checks, *, framed=False):
    path = folder / f"probe-{name}.html"
    probe = PROBE.replace("/* checks */", checks)
    document = page.replace("</body>", probe + "</body>")
    path.write_text(frame(document) if framed else document, encoding="utf-8")
    dom = run(folder, [
        browser, "--headless=new", "--disable-background-networking", "--no-default-browser-check",
        "--no-first-run", "--disable-extensions", "--disable-sync", "--disable-component-update",
        "--disable-gpu", "--hide-scrollbars", "--host-resolver-rules=MAP * ~NOTFOUND",
        f"--user-data-dir={folder / 'browser-profile'}", f"--disk-cache-dir={folder / 'browser-cache'}",
        "--window-size=1280,860",
        "--virtual-time-budget=5000", "--dump-dom", path.as_uri(),
    ])
    body = re.search(r"<body\b[^>]*>", dom)
    result = body and re.search(r'data-graph-probe="([^"]*)"', body[0])
    status = html.unescape(result[1]) if result else "browser returned no test result"
    passed = re.fullmatch(r"PASS ([1-9]\d*)", status)
    if not passed:
        raise RuntimeError(status)
    return int(passed[1])


def browse_all(folder, browser, probes, jobs):
    def check(name, page, checks, framed):
        worker = folder / current_thread().name
        worker.mkdir(exist_ok=True)
        return browse(worker, browser, name, page, checks, framed=framed)

    failures = []
    with ThreadPoolExecutor(max_workers=jobs, thread_name_prefix="browser") as pool:
        pending = [(probe[0], pool.submit(check, *probe)) for probe in probes]
        for name, task in pending:
            try:
                passed = task.result()
            except (RuntimeError, OSError, subprocess.SubprocessError) as error:
                failures.append(f"[{name}] {error}")
            else:
                print(f"{name} passed {passed} browser checks.", flush=True)
    if failures:
        raise RuntimeError("\n".join(failures))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("graph", type=Path, nargs="?", help="path to the standalone graph converter")
    parser.add_argument("--browser", type=Path, help="path to a headless Chromium executable")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--list", action="store_true", help="list probe names and exit")
    modes.add_argument("--only", choices=PROBES, nargs="+", action="extend", metavar="NAME",
                       help="run only the named probes (repeatable)")
    parser.add_argument("--jobs", type=int, default=min(3, os.cpu_count() or 1),
                        help="maximum concurrent browsers (default up to 3, use 1 to run serially)")
    args = parser.parse_args(argv)
    if args.jobs < 1:
        parser.error("--jobs must be positive")
    if args.list:
        print(*PROBES, sep="\n")
        return
    if not args.graph or not args.browser:
        parser.error("graph and --browser are required unless you use --list")
    for path in (args.graph, args.browser):
        if not path.is_file():
            parser.error(f"Cannot find {path}")
    graph, browser = args.graph.resolve(), args.browser.resolve()
    selected = set(args.only or PROBES)
    with TemporaryDirectory(prefix="gutted graph view ") as temp:
        folder = Path(temp).resolve()
        pages = {}
        probes = []
        for name, (fixture, checks, framed) in PROBES.items():
            if name not in selected:
                continue
            if fixture not in pages:
                pages[fixture] = convert(folder, graph, fixture, FIXTURES[fixture])
            probes.append((name, pages[fixture], checks, framed))
        browse_all(folder, browser, probes, args.jobs)


if __name__ == "__main__":
    main()

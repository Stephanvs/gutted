"""Probe directed traces, path corridors and cycles in the offline graph viewer."""

# All four vertices belong to one strongly connected region. The reverse
# edges from c and d form detours that cannot be taken on a simple cycle at a.
LOOP_FIXTURE = """\
graph Overlapping loops
node a entry
| Start
node b
| Left
node c
| Right
node d
| Middle
edge a b jump
edge b c jump
edge c a jump
edge c b jump
edge b d jump
edge d c jump
edge c d jump
edge d b jump
edge a a jump
entry a
"""

LOOP_PROBE = r"""
{
    const items = [...svg.querySelectorAll('g[data-node]')];
    const marked = () => [...svg.querySelectorAll('g[data-edge].traced')].map(e => e.dataset.edge).join(',');
    const change = value => {
        el('traceFlow').value = value;
        el('traceFlow').dispatchEvent(new Event('change'));
    };
    click('explore');
    change('cycles');
    check(marked() === '0,1,2,3,4,5,6,7,8', 'all edges have a return path');
    items[0].dispatchEvent(new MouseEvent('click',{bubbles:true}));
    change('loops');
    check(marked() === '0,1,2,4,5,8', 'only simple directed cycles through Start remain: ' + marked());
    items[3].dispatchEvent(new MouseEvent('click',{bubbles:true}));
    check(marked() === '0,1,2,3,4,5,6,7', 'Middle belongs to both orientations of the inner triangle');
}
"""

PROBE = r"""
{
    const trace = byId('traceFlow');
    const selectTrace = byId('selectTrace');
    const status = byId('traceStatus');
    const marked = (items, style) => items.filter(item => item.classList.contains(style))
        .map(item => item.dataset.node ?? item.dataset.edge).join(',');

    function mode(value, event='change') {
        trace.value = value;
        trace.dispatchEvent(new Event(event,{bubbles:true}));
    }

    let hovered;
    function hover(node) {
        if (hovered) hovered.dispatchEvent(new PointerEvent('pointerout',{
            bubbles:true, pointerType:'mouse', relatedTarget:node ?? svg,
        }));
        hovered = node;
        if (node) node.dispatchEvent(new PointerEvent('pointerover',{bubbles:true, pointerType:'mouse'}));
    }

    function expectTrace(expectedNodes, expectedEdges, description) {
        const actualNodes = marked(nodes,'traced'), actualEdges = marked(edges,'traced');
        check(actualNodes === expectedNodes.join(',') && actualEdges === expectedEdges.join(','),
            `${description} (traced nodes [${actualNodes}], edges [${actualEdges}])`);
        if (expectedNodes.length) {
            const count = (items, noun) => `${items.length} ${noun}${items.length === 1 ? '' : 's'}`;
            check(status.textContent.trim() === `${count(expectedNodes,'node')} · ${count(expectedEdges,'edge')} highlighted`
                && !selectTrace.disabled, description + ' reports the trace and enables selection');
        }
    }

    check(trace.value === 'off' && selectTrace.disabled, 'trace starts off and cannot be selected');
    expectTrace([],[],'trace starts clear');
    mode('outgoing','input');
    hover(nodes[0]);
    expectTrace([],[],'flow modes need a selection');
    hover(null);
    click(nodes[0]);
    expectTrace([0,1,2],[0,1,2,4],'outgoing flow follows both parallel edges and the downstream cycle');
    click(nodes[3],{shiftKey:true});
    expectTrace([0,1,2,3],[0,1,2,3,4],'outgoing flow includes the reach of every selected node');
    click(nodes[0]);
    mode('incoming');
    expectTrace([0],[],'incoming flow includes its start even with no predecessors');
    click(nodes[1]);
    expectTrace([0,1,2],[0,1,2,4],'incoming flow follows predecessors through the cycle');
    mode('outgoing');
    expectTrace([1,2],[1,2],'outgoing flow from Beta stays within its downstream cycle');
    mode('both');
    expectTrace([0,1,2],[0,1,2,4],'both directions combine incoming and outgoing flow');
    mode('off');
    expectTrace([],[],'turning trace off clears the highlight');
    check(marked(nodes,'selected') === '1' && selectTrace.disabled, 'turning trace off preserves selection');

    click(nodes[0]);
    mode('between');
    expectTrace([],[],'between mode waits for a hovered endpoint');
    hover(nodes[2]);
    expectTrace([0,1,2],[0,1,2,4],'the corridor to Betamax includes parallel edges and its cycle detour');
    hover(nodes[4]);
    expectTrace([],[],'hovering an unreachable endpoint clears the corridor');
    check(selectTrace.disabled && status.textContent.trim() === 'No visible path.',
        'an unreachable endpoint explains the empty trace');
    hover(nodes[2]);
    expectTrace([0,1,2],[0,1,2,4],'hovering a reachable endpoint restores the corridor');
    hover(null);
    expectTrace([],[],'leaving the graph clears the live corridor');
    check(!selectTrace.disabled && status.textContent.trim() === 'Select trace uses the last highlighted path.',
        'the last corridor remains available when the pointer leaves');
    click(selectTrace);
    check(marked(nodes,'selected') === '0,1,2' && marked(edges,'selected') === '0,1,2,4',
        'Select trace captures the last corridor after the pointer moves to the controls');
    click(nodes[2]);
    hover(nodes[0]);
    expectTrace([],[],'the reverse search from Betamax to Alpha is empty');
    hover(null);

    const jumps = byId('edgeKinds').querySelector('input[value="jump"]');
    click(nodes[0]);
    jumps.click();
    hover(nodes[2]);
    expectTrace([0,1,2],[1,4],'the corridor respects edge filters and keeps the remaining parallel alternative');
    hover(null);
    click(byId('resetFilters'));

    click(byId('clearSelection'));
    mode('cycles');
    expectTrace([1,2,3],[1,2,3],'all cycles include the two-node cycle and the separate self-loop');
    click(nodes[4]);
    expectTrace([1,2,3],[1,2,3],'all cycles are independent of the selected node');
    check(marked(nodes,'selected') === '4' && !marked(edges,'selected'), 'tracing leaves the existing selection in place');
    click(selectTrace);
    check(marked(nodes,'selected') === '1,2,3' && marked(edges,'selected') === '1,2,3',
        'Select trace replaces the node and edge selection with the highlighted cycle items');
    jumps.click();
    expectTrace([3],[3],'filtering a back edge breaks the two-node cycle and leaves the self-loop');
    click(byId('resetFilters'));
    expectTrace([1,2,3],[1,2,3],'restoring the back edge restores its cycle');

    click(nodes[0]);
    mode('loops');
    expectTrace([],[],'an acyclic source has no loop through it');
    check(selectTrace.disabled, 'an acyclic source leaves nothing to select');
    click(nodes[1]);
    expectTrace([1,2],[1,2],'loops through Beta exclude incoming parallel edges and the separate self-loop');
    click(nodes[3]);
    expectTrace([3],[3],'loops through Delta include its self-loop');
    click(nodes[1],{ctrlKey:true});
    expectTrace([],[],'loop tracing requires exactly one selected node');
    check(selectTrace.disabled, 'multiple selected nodes disable selecting a block loop');
}
"""

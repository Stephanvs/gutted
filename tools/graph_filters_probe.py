"""Probe graph filters and manual hiding in the interactive viewer."""

PROBE = r"""
{
    const filterName = byId('filterName');
    const orphans = byId('orphans');
    const hideSelected = byId('hideSelected');
    const hideOthers = byId('hideOthers');
    const reset = byId('resetFilters');
    const nodeKinds = [...byId('nodeKinds').querySelectorAll('input[type="checkbox"]')];
    const edgeKinds = [...byId('edgeKinds').querySelectorAll('input[type="checkbox"]')];
    const kind = (boxes, name) => boxes.find(box => box.value === name);
    const ids = (items, matches) => items.map((item, index) => matches(item) ? index : null)
        .filter(index => index !== null).join(',');
    const visible = item => !item.classList.contains('hidden');
    const selected = item => item.classList.contains('selected');
    function expectGraph(visibleNodes, visibleEdges, description) {
        const actualNodes = ids(nodes, visible);
        const actualEdges = ids(edges, visible);
        check(actualNodes === visibleNodes.join(',') && actualEdges === visibleEdges.join(','),
            `${description} (visible nodes [${actualNodes}], edges [${actualEdges}])`);
        const totals = byId('graphCounts').textContent;
        const chosen = edges.filter(selected).length;
        check(totals === nodes.length + ' nodes · ' + nodes.filter(selected).length + ' selected · ' +
            (nodes.length-visibleNodes.length) + ' hidden' +
            (chosen ? ' · ' + chosen + (chosen === 1 ? ' edge' : ' edges') + ' selected' : ''),
            description + ' updates totals, selection and hidden counts');
    }
    function expectSelection(expected, description) {
        const actual = ids(nodes, selected);
        check(actual === expected.join(','), `${description} (selected nodes [${actual}])`);
    }
    function query(text) {
        filterName.value = text;
        filterName.dispatchEvent(new Event('input', {bubbles: true}));
    }
    const all = [0, 1, 2, 3, 4];
    const allKinds = [...nodeKinds, ...edgeKinds];
    const calls = kind(edgeKinds, 'call');
    const jumps = kind(edgeKinds, 'jump');
    const blocks = kind(nodeKinds, 'block');

    check(nodeKinds.map(box => box.value).sort().join(',') === 'block,entry,function,other,return' &&
          edgeKinds.map(box => box.value).sort().join(',') === 'call,jump' && allKinds.every(box => box.checked),
        'the filter panel starts with one enabled checkbox per node and edge kind');
    check(filterName.value === '' && !orphans.checked && hideSelected.disabled && hideOthers.disabled,
        'filters start clear and hiding actions require selection');
    hideSelected.click();
    hideOthers.click();
    expectGraph(all, all, 'hiding controls leave an unselected graph visible');
    click(edges[1]);
    expectGraph(all, all, 'edge selection updates the counts without hiding any nodes');
    click(byId('clearSelection'));

    orphans.click();
    expectGraph([0, 1, 2, 3], all, 'orphan filtering hides Echo and preserves Delta via its self-edge');
    orphans.click();
    expectGraph(all, all, 'turning off orphan filtering restores isolated nodes');

    click(nodes[0]);
    expectSelection([0], 'Alpha can be selected before filtering');
    query('  bEtA  ');
    expectGraph([1, 2], [1, 2], 'name matching trims and ignores case, and hides edges touching hidden nodes');
    expectSelection([], 'filtering out Alpha clears its selection');
    check(hideSelected.disabled && hideOthers.disabled, 'filtering out the selection disables hiding actions');

    blocks.click();
    expectGraph([2], [], 'the block kind narrows the name filter further');
    orphans.click();
    expectGraph([], [], 'a node whose connections are all filtered out becomes an orphan');
    blocks.click();
    expectGraph([1, 2], [1, 2], 're-enabling blocks reconnects both matching nodes');
    calls.click();
    expectGraph([1, 2], [2], 'disabling calls leaves the jump between the matching nodes');
    jumps.click();
    expectGraph([], [], 'disabling the last visible edge kind hides the remaining orphans');
    calls.click();
    query('');
    expectGraph([0, 1, 2, 3], [1, 3, 4], 'clearing the name leaves call and orphan filters active');
    query('No such node');
    expectGraph([], [], 'a query with no matches leaves the graph empty');
    click(reset);
    expectGraph(all, all, 'reset restores the full graph from combined filters');
    check(filterName.value === '' && !orphans.checked && allKinds.every(box => box.checked),
        'reset clears the name and orphan filters and re-enables all kinds');

    click(nodes[1]);
    click(nodes[3], {shiftKey: true});
    expectSelection([1, 3], 'Beta and Delta can both be selected for hiding');
    check(!hideSelected.disabled && !hideOthers.disabled, 'a visible selection enables both hiding actions');
    click(hideSelected);
    expectGraph([0, 2, 4], [], 'Hide Selected removes both chosen nodes and their incident edges');
    expectSelection([], 'Hide Selected removes hidden nodes from the selection');
    query('beta');
    expectGraph([2], [], 'manual hiding composes with the name filter');
    click(nodes[2]);
    calls.click();
    click(reset);
    expectGraph(all, all, 'reset clears manual hiding along with name and edge-kind filters');
    expectSelection([2], 'reset preserves Betamax as a visible selected node');

    click(nodes[0]);
    click(nodes[1], {shiftKey: true});
    expectSelection([0, 1], 'Alpha and Beta can be selected for isolation');
    click(hideOthers);
    expectGraph([0, 1], [0, 4], 'Hide Unselected keeps the chosen nodes and both parallel edges');
    expectSelection([0, 1], 'Hide Unselected preserves the visible selection');
    query('alpha');
    expectGraph([0], [], 'a name filter can narrow the manually isolated nodes');
    query('');
    expectGraph([0, 1], [0, 4], 'clearing the name restores the manually isolated set');
    expectSelection([0], 'restored nodes do not regain their pruned selection');
    click(reset);
    expectGraph(all, all, 'reset restores the nodes hidden by Hide Unselected');
}
"""

"""Check grouping, labels, folding, and edge restoration in the offline graph."""

PROBE = r"""
{
    const drawing = byId('viewport').querySelector(':scope > svg');
    const create = byId('groupNodes'), text = byId('groupText'), apply = byId('setGroupText');
    const toggle = byId('toggleGroup'), expandAll = byId('expandGroups'), collapseAll = byId('collapseGroups');
    const dissolve = byId('dissolveGroup');
    const drawn = element => element.getClientRects().length > 0 && getComputedStyle(element).visibility !== 'hidden';
    const shown = selector => Array.from(drawing.querySelectorAll(selector)).filter(drawn);
    const folded = () => shown('g[data-node][data-group]');
    const proxy = key => folded().find(node => node.dataset.group === key);
    const label = node => node.querySelector('text').textContent.trim();
    const original = [[0,0,1,'jump'],[1,1,2,'call'],[2,2,1,'jump'],[3,3,3,'call'],[4,0,1,'call']];
    const allNodes = [0,1,2,3,4];
    const signature = rows => rows.map(row => row.join(':')).sort().join(',');
    function expectTopology(visibleNodes,visibleEdges,description) {
        const actualNodes = shown('g[data-node]').map(node => node.dataset.node).sort().join(',');
        const actualEdges = signature(shown('g[data-edge]').map(({dataset}) => (
            [dataset.edge,dataset.from,dataset.to,dataset.kind])));
        check(actualNodes === visibleNodes.map(String).sort().join(',') && actualEdges === signature(visibleEdges),
            `${description} (nodes [${actualNodes}], edges [${actualEdges}])`);
    }
    function select(indices) {
        indices.forEach((index,position) => click(nodes[index],{shiftKey:position > 0}));
    }
    function rename(group,description) {
        click(group);
        text.value = description;
        text.dispatchEvent(new Event('input',{bubbles:true}));
        click(apply);
    }
    function crossing(group,includeDelta=true) {
        const routes = [[0,group,1,'jump'],[1,1,group,'call'],[2,group,1,'jump'],[4,group,1,'call']];
        if (includeDelta) routes.push([3,3,3,'call']);
        return routes;
    }
    function connectedGeometry(description) {
        const current = new Map(shown('g[data-node]').map(node => [node.dataset.node,node]));
        function inside(point,node) {
            const rect = node.querySelector(':scope > rect').getBoundingClientRect();
            return point.x >= rect.left-1 && point.x <= rect.right+1 &&
                point.y >= rect.top-1 && point.y <= rect.bottom+1;
        }
        const linked = shown('g[data-edge]').every(edge => {
            const shaft = edge.querySelector(':scope > path'), length = shaft.getTotalLength();
            const transform = shaft.getScreenCTM();
            const start = shaft.getPointAtLength(0).matrixTransform(transform);
            const end = shaft.getPointAtLength(length).matrixTransform(transform);
            return length > 0 && inside(start,current.get(edge.dataset.from)) && inside(end,current.get(edge.dataset.to));
        });
        check(linked,description);
    }

    check(create.disabled && dissolve.disabled, 'grouping and dissolving require a selection');
    create.click();
    dissolve.click();
    expectTopology(allNodes,original,'an empty selection does not change the graph');

    select([0,2,4]);
    check(!create.disabled, 'ungrouped selected nodes can form a group');
    click(create);
    check(folded().length === 1, 'creation shows exactly one folded proxy');
    const first = folded()[0], firstKey = first.dataset.group, firstId = first.dataset.node;
    check(first.classList.contains('selected') && label(first) === '3 nodes',
        'creation selects the folded proxy and shows its member count');
    expectTopology([1,3,firstId],crossing(firstId),
        'folding reconnects both directions and keeps parallel edges and their kinds');
    connectedGeometry('the rendered crossing routes connect the folded proxy and the remaining nodes');

    const literal = '<b data-group-probe>測試</b> &';
    rename(first,literal);
    check(label(proxy(firstKey)) === literal && !document.querySelector('[data-group-probe]'),
        'the folded group renders markup-like descriptions as literal text');
    click(toggle);
    expectTopology(allNodes,original,'expanding the group restores its nodes and original edge endpoints');
    select([2]);
    click(toggle);
    check(label(proxy(firstKey)) === literal && proxy(firstKey).dataset.node === firstId,
        'selecting an expanded member and folding again preserves the group and its description');
    expectTopology([1,3,firstId],crossing(firstId),'refolding reproduces the same crossing edges');

    select([3]);
    click(create);
    check(folded().length === 2, 'creating a singleton keeps both folded groups visible');
    const singleton = folded().find(node => node.dataset.group !== firstKey);
    const soloKey = singleton.dataset.group, soloId = singleton.dataset.node;
    check(label(singleton) === '1 node', 'a singleton group uses a singular default label');
    const oneFolded = () => expectTopology([1,3,firstId],crossing(firstId),'only the first group is folded');
    const bothFolded = () => expectTopology([1,firstId,soloId],crossing(firstId,false),
        'both groups are folded and the singleton self-loop stays hidden');
    bothFolded();
    rename(singleton,'Delta group');
    check(label(proxy(firstKey)) === literal && label(proxy(soloKey)) === 'Delta group',
        'editing the singleton description leaves the other label intact');

    for (let turn=0; turn<2; turn++) {
        click(proxy(soloKey));
        click(toggle);
        oneFolded();
        select([3]);
        click(toggle);
        bothFolded();
        check(label(proxy(firstKey)) === literal && label(proxy(soloKey)) === 'Delta group',
            'toggling the singleton preserves both group descriptions');
    }
    click(expandAll);
    expectTopology(allNodes,original,'expanding all groups restores every original endpoint and edge');
    click(collapseAll);
    bothFolded();
    check(label(proxy(firstKey)) === literal && label(proxy(soloKey)) === 'Delta group',
        'bulk expand and collapse keep both descriptions');

    rename(proxy(firstKey),'');
    check(label(proxy(firstKey)) === '3 nodes' && label(proxy(soloKey)) === 'Delta group',
        'clearing one description restores the member count and preserves the other label');
    select([1]);
    check(dissolve.disabled,'an ordinary node cannot be dissolved');
    dissolve.click();
    bothFolded();

    click(proxy(soloKey));
    click(dissolve);
    const remaining = proxy(firstKey);
    check(folded().length === 1 && remaining && label(remaining) === '3 nodes',
        'dissolving the singleton keeps the unrelated group folded');
    expectTopology([1,3,remaining.dataset.node],crossing(remaining.dataset.node),
        'dissolving the singleton restores Delta and its original self-loop');
    click(remaining);
    click(dissolve);
    expectTopology(allNodes,original,'dissolving the multi-node group restores all members and original endpoints');

    select([1,2]);
    click(create);
    check(folded().length === 1, 'Beta and Betamax form one new folded group');
    const internal = folded()[0], internalId = internal.dataset.node;
    expectTopology([0,3,4,internalId],[[0,0,internalId,'jump'],[3,3,3,'call'],[4,0,internalId,'call']],
        'folding Beta and Betamax hides their two internal edges while keeping both outside edge kinds');
    check([edges[1],edges[2]].every(edge => edge.classList.contains('hidden')),
        'the original internal edges remain available for expansion');
    click(dissolve);
    expectTopology(allNodes,original,'dissolution restores both formerly internal edges');
}
"""

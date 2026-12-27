"""Check group membership, nesting, inherited colors, and restored edge routes."""

PROBE = r"""
{
    const graph = byId('viewport').querySelector(':scope > svg');
    const target = byId('targetGroup'), add = byId('addGroupMembers'), remove = byId('removeGroupMembers');
    const toggle = byId('toggleTargetGroup'), create = byId('groupNodes');
    const picker = byId('nodeColor'), applyColor = byId('applyNodeColor');
    const amber = '#ffda80', violet = '#985ac8', blue = '#4268ac', green = '#1d9971', cyan = '#52badd';
    const neutral = '#c9eee4';
    const allNodes = [0,1,2,3,4];
    const original = [[0,0,1,'jump'],[1,1,2,'call'],[2,2,1,'jump'],[3,3,3,'call'],[4,0,1,'call']];
    const drawn = element => element.getClientRects().length > 0 && getComputedStyle(element).visibility !== 'hidden';
    const shown = selector => Array.from(graph.querySelectorAll(selector)).filter(drawn);
    const groups = () => shown('g[data-node][data-group]');
    const proxy = key => graph.querySelector(`g[data-node][data-group="${key}"]`);
    const fill = node => node.getAttribute('fill');
    const label = node => node.querySelector('text').textContent.trim();
    const signature = rows => rows.map(row => row.join(':')).sort().join(',');
    const routes = () => edges.map(edge => [...edge.querySelectorAll(':scope > path')]
        .map(path => path.getAttribute('d')).join(' / ')).join('\n');
    function expectTopology(visibleNodes,visibleEdges,description) {
        const actualNodes = shown('g[data-node]').map(node => node.dataset.node).sort().join(',');
        const actualEdges = signature(shown('g[data-edge]').map(({dataset}) =>
            [dataset.edge,dataset.from,dataset.to,dataset.kind]));
        check(actualNodes === visibleNodes.map(String).sort().join(',') && actualEdges === signature(visibleEdges),
            `${description} (nodes [${actualNodes}], edges [${actualEdges}])`);
    }
    function choose(group) {
        target.value = group;
        target.dispatchEvent(new Event('change',{bubbles:true}));
    }
    function pressTarget(control,group,description) {
        choose(group);
        check(!control.disabled,description);
        click(control);
    }
    function paint(node,color) {
        click(node);
        picker.value = color;
        picker.dispatchEvent(new Event('input',{bubbles:true}));
        click(applyColor);
    }
    function singleton(index) {
        const existing = new Set(groups().map(node => node.dataset.group));
        click(nodes[index]);
        click(create);
        const fresh = groups().filter(node => !existing.has(node.dataset.group));
        check(fresh.length === 1,'create a folded group for ' + nodes[index].querySelector('text').textContent);
        return fresh[0].dataset.group;
    }
    function alphaFolded(group,description) {
        const a = proxy(group).dataset.node;
        expectTopology([a,1,2,3,4],[[0,a,1,'jump'],[1,1,2,'call'],[2,2,1,'jump'],[3,3,3,'call'],[4,a,1,'call']],
            description);
    }
    function alphaBetaFolded(group,description) {
        const b = proxy(group).dataset.node;
        expectTopology([b,2,3,4],[[1,b,2,'call'],[2,2,b,'jump'],[3,3,3,'call']],description);
    }

    const originalRoutes = routes();
    paint(nodes[0],amber);
    const alpha = singleton(0);
    check(fill(proxy(alpha)) === amber, 'a one-member group inherits Alpha’s color');
    alphaFolded(alpha,'the singleton represents Alpha on both parallel edges');
    pressTarget(toggle,alpha,'expand the singleton by target');
    paint(nodes[0],violet);
    pressTarget(toggle,alpha,'refold the recolored singleton');
    check(fill(proxy(alpha)) === violet, 'refolding reflects the member’s new color');

    paint(nodes[1],blue);
    pressTarget(add,alpha,'the ungrouped Beta can join the selected target');
    alphaBetaFolded(alpha,'adding Beta routes both crossings through the group and hides both internal edges');
    check(fill(proxy(alpha)) === neutral && fill(nodes[0]) === violet && fill(nodes[1]) === blue,
        'mixed colors use the neutral group fill and leave both member colors alone');

    pressTarget(toggle,alpha,'expand the group to select a member');
    click(nodes[1]);
    choose(alpha);
    check(add.disabled,'an existing direct member cannot be added twice');
    add.click();
    expectTopology(allNodes,original,'re-adding Beta leaves the expanded graph intact');
    paint(nodes[1],violet);
    pressTarget(toggle,alpha,'fold the group with matching member colors');
    check(fill(proxy(alpha)) === violet && label(proxy(alpha)) === '2 nodes',
        'the two distinct members share a color that the group inherits');
    alphaBetaFolded(alpha,'the duplicate attempt created no extra member or edge');
    paint(proxy(alpha),green);
    check(fill(proxy(alpha)) === green && fill(nodes[0]) === green && fill(nodes[1]) === green,
        'explicitly painting a group paints both members');

    pressTarget(toggle,alpha,'expand the group before removing Beta');
    click(nodes[1]);
    pressTarget(remove,alpha,'remove Beta as a direct member');
    expectTopology(allNodes,original,'the removed member resumes its original endpoints');
    pressTarget(toggle,alpha,'the singleton still exists after removing Beta');
    alphaFolded(alpha,'Beta is outside the refolded group and both Alpha-to-Beta edges return');
    pressTarget(toggle,alpha,'expand the group before removing its last member');
    click(nodes[0]);
    pressTarget(remove,alpha,'remove the last member, Alpha');
    check(!Array.from(target.options).some(option => option.value === alpha) && !graph.querySelector('g[data-group]'),
        'removing the last member dissolves the empty group');
    expectTopology(allNodes,original,'the empty group leaves Alpha and both parallel endpoints visible');
    check(routes() === originalRoutes,'removing the last member restores original shaft and arrow geometry');

    const inner = singleton(0), middle = singleton(1), outer = singleton(2);
    click(proxy(inner));
    pressTarget(add,middle,'add the Alpha group as a child of the Beta group');
    const mid = proxy(middle).dataset.node, out = proxy(outer).dataset.node;
    expectTopology([mid,out,3,4],[[1,mid,out,'call'],[2,out,mid,'jump'],[3,3,3,'call']],
        'the first nesting level hides its contained group and projects both external directions');
    click(proxy(middle));
    pressTarget(add,outer,'add the Beta group as a child of the Betamax group');
    const membership = () => [inner,middle,outer].map(key => proxy(key).dataset.member || '').join(',');
    const onlyOuter = () => expectTopology([out,3,4],[[3,3,3,'call']],
        'a folded outer group represents all three levels and suppresses their internal edges');
    onlyOuter();
    check(membership() === `${middle},${outer},` && label(proxy(outer)) === '3 nodes',
        'the default label counts the three leaves through both child groups');

    click(proxy(outer));
    choose(outer);
    check(add.disabled,'a group cannot be its own parent');
    add.click();
    choose(inner);
    check(add.disabled,'a group cannot be put under its descendant');
    add.click();
    onlyOuter();
    check(membership() === `${middle},${outer},`, 'rejected cycle attempts preserve direct membership');
    check(fill(proxy(outer)) === neutral, 'mixed descendant colors do not produce a shared outer fill');
    paint(proxy(outer),cyan);
    check(fill(proxy(outer)) === cyan && [0,1,2].every(index => fill(nodes[index]) === cyan),
        'an outer group color reaches leaves at all three nesting levels');

    pressTarget(toggle,outer,'expand the outer group');
    expectTopology([mid,2,3,4],[[1,mid,2,'call'],[2,2,mid,'jump'],[3,3,3,'call']],
        'expanding the outer group restores Betamax and keeps the middle group folded');
    check(fill(proxy(middle)) === cyan, 'the nested middle proxy reflects the shared descendant color');
    pressTarget(toggle,middle,'expand the middle group');
    alphaFolded(inner,'expanding the middle group restores Beta and keeps the inner group folded');
    check(fill(proxy(inner)) === cyan, 'the innermost proxy reflects the color applied at the top');
    pressTarget(toggle,inner,'expand the inner group');
    expectTopology(allNodes,original,'expanding all three levels restores the original leaf endpoints');
    check(routes() === originalRoutes,'expanding nested groups restores the original rendered routes');

    pressTarget(toggle,inner,'refold just the inner group');
    pressTarget(toggle,outer,'fold the outer group around open and folded descendants');
    onlyOuter();
    pressTarget(toggle,outer,'expand the outer group without altering its children');
    alphaFolded(inner,'opening the parent preserves the expanded middle and folded inner states');
    pressTarget(toggle,inner,'reopen the last remaining folded group');
    expectTopology(allNodes,original,'the mixed-state cycle still restores all original node and edge IDs');
}
"""

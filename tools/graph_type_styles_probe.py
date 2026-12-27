"""Probe graph kind styles, color overrides and visible node-label limits."""

FIXTURE = """\
graph Graph style and label limits
node empty entry
node override block color=#4268ac
| A single block label with words beyond the visible limit
node plain block
| The ordinary block label
node loop function
| First line has enough words to reach the column limit
| SECRET_SECOND_LINE stays available to search and full view
| Third source line remains in the full label
edge loop loop call
entry empty
"""


PROBE = r"""
{
    const shapeOf = node => node.querySelector(':scope > :is(rect,ellipse,path):not(.simpleBox)');
    const edgePath = edge => edge.querySelector(':scope > path:first-of-type');
    const fillOf = node => getComputedStyle(shapeOf(node)).fill;
    const rgb = hex => `rgb(${[1,3,5].map(start => parseInt(hex.slice(start,start+2),16)).join(', ')})`;
    const selectValue = (id,value) => {
        const control = byId(id);
        control.value = value;
        control.dispatchEvent(new Event('input',{bubbles:true}));
        control.dispatchEvent(new Event('change',{bubbles:true}));
    };

    const originalFills = nodes.map(fillOf);
    const entryFill = '#d84f72';
    selectValue('nodeStyleKind','entry');
    selectValue('nodeStyleFill',entryFill);
    selectValue('nodeStyleShape','diamond');
    click(byId('applyNodeStyle'));
    check(nodes[0].dataset.kind === 'entry' && shapeOf(nodes[0]).localName === 'path' &&
          fillOf(nodes[0]) === rgb(entryFill),
        'the entry kind receives its selected fill and diamond shape');
    check(nodes.slice(1).every((node,index) => fillOf(node) === originalFills[index+1]),
        'a node-kind style leaves every other kind unchanged');

    const oldCall = getComputedStyle(edgePath(edges[1])).stroke;
    const oldJump = getComputedStyle(edgePath(edges[0])).stroke;
    const callColor = '#aa39b5';
    selectValue('edgeStyleKind','call');
    selectValue('edgeStyleColor',callColor);
    click(byId('applyEdgeStyle'));
    check(edges.filter(edge => edge.dataset.kind === 'call').every(edge =>
        getComputedStyle(edgePath(edge)).stroke === rgb(callColor)),
        'the call edge style reaches all visible call edges, including the self-loop');
    check(edges.filter(edge => edge.dataset.kind !== 'call').every(edge =>
        getComputedStyle(edgePath(edge)).stroke === oldJump),
        'changing call color leaves other edge kinds unchanged');
    check(oldCall !== rgb(callColor) && oldJump !== rgb(callColor), 'the fixture has distinct original edge colors');

    const loop = nodes.find(node => node.dataset.kind === 'function');
    const self = edges.find(edge => edge.dataset.from === loop.dataset.node && edge.dataset.to === loop.dataset.node);
    const route = edgePath(self);
    const beforeRoute = route.getAttribute('d');
    selectValue('nodeStyleKind','function');
    selectValue('nodeStyleShape','ellipse');
    click(byId('applyNodeStyle'));
    const ellipse = loop.querySelector(':scope > ellipse');
    const numbers = route.getAttribute('d').match(/-?(?:\d+(?:\.\d*)?|\.\d+)/g).map(Number);
    const [cx,cy,rx,ry] = ['cx','cy','rx','ry'].map(key => Number(ellipse.getAttribute(key)));
    const onOutline = (x,y) => Math.abs(((x-cx)/rx)**2 + ((y-cy)/ry)**2 - 1) < 0.02;
    check(ellipse && route.getAttribute('d') !== beforeRoute && numbers.length >= 4 &&
          onOutline(numbers[0],numbers[1]) && onOutline(numbers[numbers.length-2],numbers[numbers.length-1]),
        'a self-loop reattaches both endpoints to the changed ellipse outline');
}
"""


LABELS = r"""
{
    const byId = id => document.getElementById(id);
    const click = (element, extra={}) => element.dispatchEvent(new MouseEvent('click', {
        bubbles:true, cancelable:true, view:window, ...extra,
    }));
    const nodes = [...svg.querySelectorAll('g[data-node]')];
    const shapeOf = node => node.querySelector(':scope > :is(rect,ellipse,path):not(.simpleBox)');
    const fillOf = node => getComputedStyle(shapeOf(node)).fill;
    const rgb = hex => `rgb(${[1,3,5].map(start => parseInt(hex.slice(start,start+2),16)).join(', ')})`;
    const change = (id,value) => {
        const control = byId(id);
        control.value = value;
        control.dispatchEvent(new Event('input',{bubbles:true}));
        control.dispatchEvent(new Event('change',{bubbles:true}));
    };
    const byName = name => nodes.find(node => node.querySelector('desc').textContent.startsWith(name));
    const empty = nodes.find(node => node.querySelector('desc').textContent === '');
    const override = byName('A single block');
    const ordinary = byName('The ordinary block');
    const multiline = byName('First line');
    const descText = nodes.map(node => node.querySelector('desc').textContent);
    const originalLines = nodes.map(node => [...node.querySelectorAll('text')].map(text => text.textContent));
    const visibleLines = node => [...node.querySelectorAll('text')]
        .filter(text => text.getClientRects().length && getComputedStyle(text).display !== 'none')
        .map(text => text.textContent);

    check(empty && override && ordinary && multiline && originalLines[0].length === 0 &&
          originalLines[nodes.indexOf(override)].length === 1 && originalLines[nodes.indexOf(multiline)].length === 3,
        'the boundary fixture has empty, single-line and multiline labels');
    check(override.getAttribute('fill') === '#4268ac', 'the source graph carries an explicit node color override');

    change('nodeStyleKind','block');
    change('nodeStyleFill','#18a078');
    change('nodeStyleShape','rounded');
    click(byId('applyNodeStyle'));
    check(shapeOf(override).localName === 'rect' && shapeOf(ordinary).localName === 'rect' &&
          Number(shapeOf(override).getAttribute('rx')) > 0 && Number(shapeOf(ordinary).getAttribute('rx')) > 0,
        'a kind shape style applies to both block nodes');
    check(fillOf(override) === rgb('#4268ac') && fillOf(ordinary) === rgb('#18a078'),
        'a per-node fill override survives the kind fill change');

    change('labelColumns','12');
    change('labelLines','1');
    const emptyIndex = nodes.indexOf(empty), overrideIndex = nodes.indexOf(override);
    const multiIndex = nodes.indexOf(multiline);
    check(visibleLines(empty).length === 0 && visibleLines(override).length === 1 &&
          visibleLines(override)[0].length <= 13 && visibleLines(multiline).length === 1 &&
          visibleLines(multiline)[0].length <= 13,
        'one-line and column limits leave empty labels empty and restrict visible text');
    check(nodes.every(node => !node.classList.contains('hidden')) &&
          nodes.map(node => node.querySelector('desc').textContent).join('\u0000') === descText.join('\u0000'),
        'label limits neither hide nodes nor change the full graph descriptions');
    check(originalLines[emptyIndex].length === 0 && originalLines[overrideIndex].length === 1 &&
          originalLines[multiIndex].length === 3,
        'the test retains original empty, one-line and three-line source cases');

    const search = byId('findNode');
    search.value = 'SECRET_SECOND_LINE';
    search.dispatchEvent(new Event('input',{bubbles:true}));
    check(!multiline.classList.contains('hidden'), 'search still finds text beyond the visible label limit');
    click(multiline);
    click(byId('openNode'));
    check(byId('nodeDetail').open && byId('nodeText').textContent === descText[multiIndex],
        'full-node display keeps every line beyond the visible label limit');
    click(byId('closeNode'));
    click(byId('resetFilters'));

    click(byId('clearLabelLimits'));
    check(nodes.every((node,index) => node.querySelector('desc').textContent === descText[index] &&
          visibleLines(node).join('\n') === originalLines[index].join('\n')),
        'clearing both limits restores each original visible line');
}
"""

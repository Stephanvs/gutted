"""Check search, entry navigation, and directed edge walking in the offline graph."""

PROBE = r'''
{
    const graphViewport = byId('viewport');
    const drawing = graphViewport.querySelector('svg');
    const findNode = byId('findNode');
    const nextMatch = byId('nextMatch');
    const previousMatch = byId('previousMatch');
    const status = byId('navigationStatus');
    const goEntry = byId('goEntry');
    const neighbors = byId('neighbors');
    const goNeighbor = byId('goNeighbor');
    const selected = node => node.classList.contains('selected');
    const hidden = node => node.classList.contains('hidden');
    const view = () => drawing.getAttribute('viewBox');
    const scale = () => drawing.getScreenCTM().a;

    function type(field,value) {
        field.value = value;
        field.dispatchEvent(new Event('input',{bubbles:true}));
    }
    function pressEnter(shiftKey=false) {
        findNode.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',shiftKey,bubbles:true,cancelable:true}));
    }
    function centered(index,message) {
        const node = nodes[index], box = node.getBoundingClientRect(), viewport = graphViewport.getBoundingClientRect();
        const horizontal = box.left + box.width/2 - viewport.left - viewport.width/2;
        const vertical = box.top + box.height/2 - viewport.top - viewport.height/2;
        check(selected(node) && nodes.filter(selected).length === 1 && !edges.some(selected) &&
            Math.abs(horizontal) <= 1 && Math.abs(vertical) <= 1, message);
    }
    function choices(expected,message) {
        const values = Array.from(neighbors.options, option => option.value).filter(Boolean).sort();
        check(values.join(' ') === expected.slice().sort().join(' '), message + ' (found ' + values.join(', ') + ')');
    }
    function walk(value) {
        neighbors.value = value;
        neighbors.dispatchEvent(new Event('change',{bubbles:true}));
        check(!goNeighbor.disabled, 'can follow ' + value);
        click(goNeighbor);
    }

    click(nodes[3]);
    click(nodes[4],{ctrlKey:true});
    const searchStart = view(), originalScale = scale();
    type(findNode,'eTa');
    check(status.textContent.trim() === '2 matches' && selected(nodes[3]) && selected(nodes[4]) && view() === searchStart,
        'typing counts case-insensitive substring matches without moving or replacing the selection');
    click(nextMatch);
    centered(1,'the next-match button replaces the selection and centers on Beta');
    check(status.textContent.trim() === 'Match 1 of 2' && Math.abs(scale()-originalScale) < 0.0001,
        'matching reports its position and keeps the zoom');
    pressEnter();
    centered(2,'Enter advances to Betamax');
    click(nextMatch);
    centered(1,'forward search wraps to Beta');
    pressEnter(true);
    centered(2,'Shift+Enter wraps backward to Betamax');
    click(previousMatch);
    centered(1,'the previous-match button returns to Beta');

    const populatedView = view();
    type(findNode,'absent');
    check(status.textContent.trim() === 'No matching nodes' && nextMatch.disabled && previousMatch.disabled &&
        selected(nodes[1]) && view() === populatedView, 'an unmatched query leaves the view and selection in place');
    type(findNode,'BETA');
    click(previousMatch);
    centered(2,'a fresh backward search starts at the last match');

    type(byId('filterName'),'max');
    check(hidden(nodes[0]) && hidden(nodes[1]) && !hidden(nodes[2]) && goEntry.disabled &&
        ['1 match','Match 1 of 1'].includes(status.textContent.trim()), 'search and entry navigation respect hidden nodes');
    pressEnter();
    centered(2,'search only visits the remaining visible match');
    click(byId('resetFilters'));
    click(goEntry);
    centered(0,'Go to entry centers and selects Alpha');

    choices(['outgoing:1'],'parallel edges to Beta produce one outgoing neighbor');
    walk('outgoing:1');
    centered(1,'following the outgoing neighbor reaches Beta');
    choices(['incoming:0','incoming:2','outgoing:2'],
        'Beta lists unique neighbors separately for each direction');
    const names = Array.from(neighbors.options, option => option.textContent.trim());
    check(names.some(name => name.startsWith('Incoming') && name.includes('Alpha')) &&
          names.some(name => name.startsWith('Outgoing') && name.includes('Betamax')),
        'the picker identifies the direction and node name');
    walk('incoming:2');
    centered(2,'following an incoming edge reaches Betamax');

    click(edges[1]);
    check(selected(edges[1]), 'select the call edge from Beta to Betamax');
    choices(['source:1','target:2'],'a selected edge offers both endpoints');
    walk('source:1');
    centered(1,'walking to an edge source clears the edge selection and centers on Beta');
    click(edges[1]);
    walk('target:2');
    centered(2,'walking to an edge target clears the edge selection and centers on Betamax');

    click(nodes[1]);
    const jumps = byId('edgeKinds').querySelector('input[value="jump"]');
    jumps.checked = false;
    jumps.dispatchEvent(new Event('change',{bubbles:true}));
    check(hidden(edges[0]) && hidden(edges[2]) && !hidden(edges[4]), 'hide jump edges while retaining parallel calls');
    choices(['incoming:0','outgoing:2'],'edge walking omits hidden edges and keeps visible alternatives');
    click(byId('resetFilters'));

    click(nodes[3]);
    choices(['incoming:3','outgoing:3'],'a self-loop has one neighbor in each direction');
    walk('outgoing:3');
    centered(3,'walking a self-loop selects and centers its node');
    click(nodes[4]);
    choices([],'an isolated node has no neighbors');
    check(goNeighbor.disabled,'disable walking when no endpoint is available');
}
'''

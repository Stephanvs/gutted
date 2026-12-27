"""Check viewport and selection restoration in offline graph history."""

PROBE = r'''
{
    const graphViewport = byId('viewport');
    const drawing = graphViewport.querySelector('svg');
    const back = byId('backView');
    const forward = byId('forwardView');
    const marked = items => items.flatMap((item,index) => item.classList.contains('selected') ? [index] : []);

    function snapshot() {
        const {x,y,width,height} = drawing.viewBox.baseVal;
        return {view:[x + width/2,y + height/2,drawing.getScreenCTM().a], nodes:marked(nodes), edges:marked(edges)};
    }
    function expect(expected,message) {
        const actual = snapshot();
        check(actual.view.every((value,index) => Math.abs(value-expected.view[index]) < 0.001) &&
            actual.nodes.join() === expected.nodes.join() && actual.edges.join() === expected.edges.join(),
            message + ' (found ' + JSON.stringify(actual) + ', expected ' + JSON.stringify(expected) + ')');
    }
    function pan(key) {
        graphViewport.dispatchEvent(new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true}));
    }
    function hideKind(group,kind) {
        const input = byId(group).querySelector('input[value="' + kind + '"]');
        input.checked = false;
        input.dispatchEvent(new Event('change',{bubbles:true}));
    }

    check(back.disabled && forward.disabled,'open with no earlier or later graph visits');
    const opening = snapshot();
    click(byId('zoom-in'));
    pan('ArrowRight');
    click(nodes[3]);
    click(nodes[4],{ctrlKey:true});
    click(edges[0],{ctrlKey:true});
    click(edges[3],{ctrlKey:true});
    const first = snapshot();
    check(back.disabled && forward.disabled && first.view[0] !== opening.view[0] && first.view[2] > opening.view[2] &&
        first.nodes.join() === '3,4' && first.edges.join() === '0,3', 'pan, zoom and select without adding a visit');

    click(byId('goEntry'));
    check(!back.disabled && forward.disabled && marked(nodes).join() === '0', 'Entry starts a visit to Alpha');
    click(byId('zoom-in'));
    pan('ArrowLeft');
    click(edges[4],{ctrlKey:true});
    const entry = snapshot();

    byId('neighbors').value = 'outgoing:1';
    byId('neighbors').dispatchEvent(new Event('change',{bubbles:true}));
    click(byId('goNeighbor'));
    check(marked(nodes).join() === '1' && !marked(edges).length,'walking the edge starts a visit to Beta');
    click(byId('zoom-out'));
    click(byId('zoom-out'));
    pan('ArrowDown');
    click(nodes[2],{ctrlKey:true});
    const second = snapshot();
    check(entry.view[2] > first.view[2] && second.view[2] < first.view[2], 'prepare three distinguishable zoom levels');

    click(back);
    expect(entry,'Back restores the edited entry view, including its selected node and edge');
    check(!back.disabled && !forward.disabled,'the middle visit has history in both directions');
    click(back);
    expect(first,'Back restores the original panned view and its multiple selections');
    check(back.disabled && !forward.disabled,'reaching the first visit disables Back');
    click(forward);
    expect(entry,'Forward restores the entry view without adding a visit');
    click(forward);
    expect(second,'Forward restores changes made before leaving the latest visit');
    check(!back.disabled && forward.disabled,'reaching the newest visit disables Forward');

    hideKind('nodeKinds','other');
    hideKind('edgeKinds','jump');
    click(back);
    expect(entry,'filtering adds no visit, and Back restores the last view');
    click(back);
    expect({...first,nodes:[3],edges:[3]},'restore visible members of the saved selection');
    check(nodes[4].classList.contains('hidden') && edges[0].classList.contains('hidden') &&
        back.disabled && !forward.disabled,'history keeps current node and edge filters');
    click(forward);
    expect(entry,'Forward still reaches the entry visit with the existing filters');

    const search = byId('findNode');
    search.value = 'Betamax';
    search.dispatchEvent(new Event('input',{bubbles:true}));
    click(byId('nextMatch'));
    const branch = snapshot();
    check(branch.nodes.join() === '2' && !branch.edges.length && !back.disabled && forward.disabled,
        'a new search visit discards the old forward history');
    click(back);
    expect(entry,'the replacement visit keeps earlier history');
    click(forward);
    expect(branch,'Forward now returns to the replacement search visit');
    check(forward.disabled,'the discarded visit is no longer reachable');
}
'''

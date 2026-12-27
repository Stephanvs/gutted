"""Browser checks for graph detail, simplified drawing, shadows and printing."""

PROBE = r'''
{
    const drawing = svg;
    const view = () => drawing.getAttribute('viewBox');
    const selected = () => [
        nodes.map((node,index) => node.classList.contains('selected') ? index : null).filter(index => index !== null),
        edges.map((edge,index) => edge.classList.contains('selected') ? index : null).filter(index => index !== null),
    ];
    const dialog = byId('nodeDetail');
    const openNode = byId('openNode');
    const fullText = '<node detail>\n' + 'Long unabridged node text; '.repeat(24) + '& end.';
    nodes[1].querySelector('desc').textContent = fullText;

    check(dialog instanceof HTMLDialogElement && openNode.disabled,
        'the native node detail dialog starts closed and opening requires one selected node');
    click(nodes[1]);
    click(nodes[2],{ctrlKey:true});
    check(openNode.disabled, 'the full-window action is disabled for a multi-node selection');
    click(nodes[1]);
    check(!openNode.disabled, 'the full-window action is enabled for exactly one selected node');
    const stateBeforeDialog = {view:view(), selection:JSON.stringify(selected())};
    click(openNode);
    check(dialog.open && dialog.matches(':modal'), 'openNode presents the native modal dialog');
    check(byId('nodeText').textContent === fullText,
        'the full-window dialog displays the complete raw node description as text');
    click(byId('closeNode'));
    check(!dialog.open && view() === stateBeforeDialog.view && JSON.stringify(selected()) === stateBeforeDialog.selection,
        'closing node details restores the graph without changing view or selection');

    const simplify = byId('simplify');
    check(simplify.checked, 'simplified drawing is enabled by default');
    let turns = 0;
    while (drawing.getScreenCTM().a >= 0.4 && turns++ < 32) click(byId('zoom-out'));
    check(drawing.getScreenCTM().a < 0.4 && drawing.classList.contains('simplified'),
        'zooming below 40 percent enables simplified drawing');
    const textHidden = node => {
        const label = node.querySelector('text');
        if (!label) return true;
        const style = getComputedStyle(label);
        return !label.getClientRects().length || style.display === 'none' || style.visibility === 'hidden';
    };
    check(nodes.every(node => {
        const box = node.querySelector('rect');
        return box && textHidden(node) && getComputedStyle(box).display !== 'none' &&
            getComputedStyle(box).visibility !== 'hidden' &&
            (box.classList.contains('simpleBox') || parseFloat(getComputedStyle(box).rx) === 0);
    }), 'simplified nodes hide text and retain plain visible box shapes');

    const shadows = byId('shadows');
    check(shadows && !shadows.checked && nodes.every(node => getComputedStyle(node).filter === 'none'),
        'node shadows start disabled');
    shadows.click();
    check(shadows.checked && nodes.every(node => getComputedStyle(node).filter.includes('drop-shadow(')),
        'enabling shadows applies a visible drop-shadow to every node');
    shadows.click();
    check(!shadows.checked && nodes.every(node => getComputedStyle(node).filter === 'none'),
        'disabling shadows removes the node drop-shadows');

    click(byId('fit'));
    const fitView = view();
    const {x,y,width,height} = window.graphView.drawing;
    const fullView = [x,y,width,height].join(' ');
    click(byId('zoom-in'));
    const savedView = view();
    check(savedView !== fitView, 'prepare a zoomed graph view for print restoration');
    const selectionBeforePrint = JSON.stringify(selected());
    let viewAtPrint = null;
    const originalPrint = window.print;
    window.print = () => { viewAtPrint = view(); };
    try {
        click(byId('printGraph'));
        check(viewAtPrint === fullView, 'print receives the complete drawing viewBox');
        window.dispatchEvent(new Event('afterprint'));
        check(view() === savedView && JSON.stringify(selected()) === selectionBeforePrint,
            'afterprint restores the prior zoom and selection');
    } finally {
        window.print = originalPrint;
    }
}
'''

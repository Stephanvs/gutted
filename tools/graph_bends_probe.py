"""Check editing, cancelling, and restoring an edge's bends in the offline graph."""

PROBE = r"""
{
    const graphViewport = byId('viewport');
    const drawing = graphViewport.querySelector(':scope > svg');
    const edit = byId('editBends'), lock = byId('lockLayout'), restore = byId('restoreEdge');
    const edge = edges[1];
    const handles = () => Array.from(byId('bendHandles').querySelectorAll('[data-bend]'));
    const shaft = () => edge.querySelector(':scope > path');
    const arrow = () => edge.querySelector(':scope > path[stroke="none"]');
    const route = () => [shaft().getAttribute('d'),arrow().getAttribute('d')];
    const pointOf = handle => new DOMPoint(Number(handle.getAttribute('cx')),Number(handle.getAttribute('cy')));
    const near = (a,b,tolerance=1) => Math.abs(a-b) <= tolerance;
    const nearPoint = (a,b) => near(a.x,b.x) && near(a.y,b.y);
    const toWorld = at => at.matrixTransform(drawing.getScreenCTM().inverse());
    function toScreen(at) {
        const point = new DOMPoint(at.x,at.y).matrixTransform(drawing.getScreenCTM());
        return new DOMPoint(Math.round(point.x),Math.round(point.y));
    }
    function doubleClick(target,at) {
        target.dispatchEvent(new MouseEvent('dblclick',{bubbles:true,cancelable:true,button:0,
            clientX:at.x,clientY:at.y}));
    }
    function pointer(target,type,at,buttons=0) {
        target.dispatchEvent(new PointerEvent(type,{bubbles:true,cancelable:true,pointerType:'mouse',
            pointerId:71,isPrimary:true,button:0,buttons,clientX:at.x,clientY:at.y}));
    }
    function onBorder(point,node) {
        const box = node.getBBox();
        return point.x >= box.x-1 && point.x <= box.x+box.width+1 &&
            point.y >= box.y-1 && point.y <= box.y+box.height+1 &&
            (near(point.x,box.x) || near(point.x,box.x+box.width) || near(point.y,box.y) || near(point.y,box.y+box.height));
    }
    function checkArrow(description) {
        const line = shaft(), head = arrow(), length = line.getTotalLength();
        const start = line.getPointAtLength(0), tip = line.getPointAtLength(length);
        const before = line.getPointAtLength(length-1), base = head.getPointAtLength(8);
        const forward = (tip.x-before.x)*(tip.x-base.x) + (tip.y-before.y)*(tip.y-base.y);
        check(onBorder(start,nodes[1]) && onBorder(tip,nodes[2]) && nearPoint(head.getPointAtLength(0),tip) &&
            head.getTotalLength() > 8 && forward > 0,description);
    }
    function checkRoute(expected,description) {
        const actual = route();
        check(actual.every((part,index) => part === expected[index]),description);
    }
    const unrelated = () => JSON.stringify(edges.filter(item => item !== edge)
        .map(item => Array.from(item.querySelectorAll(':scope > path'),path => path.getAttribute('d'))));

    check(!edit.checked && !handles().length, 'bend editing starts inactive');
    click(edge);
    check(edge.classList.contains('selected') && !edge.classList.contains('hidden') && !edit.disabled,
        'selecting the visible Beta to Betamax edge enables bend editing');
    const initial = route(), initialLength = shaft().getTotalLength(), initialView = drawing.getAttribute('viewBox');
    const otherEdges = unrelated();
    edit.click();
    check(edit.checked && !handles().length, 'the straight edge has no existing bend handles');
    checkArrow('the initial edge enters Betamax with its arrow at the endpoint');

    const insertion = toScreen(shaft().getPointAtLength(initialLength/2));
    doubleClick(shaft(),insertion);
    check(handles().length === 1 && handles()[0].dataset.bend === '0' && nearPoint(pointOf(handles()[0]),toWorld(insertion)),
        'double-clicking the shaft inserts a handle at the clicked point');
    const grab = toScreen(pointOf(handles()[0]));
    const drop = new DOMPoint(grab.x+38,grab.y-6);
    pointer(handles()[0],'pointerdown',grab,1);
    pointer(drawing,'pointermove',drop,1);
    pointer(drawing,'pointerup',drop);
    const moved = pointOf(handles()[0]), committed = route();
    const detour = shaft().getBBox();
    check(nearPoint(moved,toWorld(drop)) && shaft().getTotalLength() > initialLength+8 &&
        detour.x+detour.width >= moved.x-6 && committed[0] !== initial[0],
        'dragging and releasing updates the bend and reroutes the edge');
    checkArrow('the arrow remains attached to the target and points along the edited segment');

    const cancelAt = new DOMPoint(drop.x+24,drop.y+18);
    pointer(handles()[0],'pointerdown',drop,1);
    pointer(drawing,'pointermove',cancelAt,1);
    check(nearPoint(pointOf(handles()[0]),toWorld(cancelAt)), 'the handle previews the next move');
    pointer(drawing,'pointercancel',cancelAt);
    pointer(drawing,'pointerup',cancelAt);
    check(handles().length === 1 && nearPoint(pointOf(handles()[0]),moved), 'cancelling restores the committed handle');
    checkRoute(committed,'cancelling and releasing leave the committed shaft and arrow unchanged');
    pointer(handles()[0],'pointerdown',drop,1);
    pointer(drawing,'pointermove',cancelAt,1);
    drawing.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true,cancelable:true}));
    pointer(drawing,'pointerup',cancelAt);
    check(handles().length === 1 && nearPoint(pointOf(handles()[0]),moved), 'Escape cancels a preview and keeps the bend');
    checkRoute(committed,'Escape leaves the committed shaft and arrow unchanged');

    const second = toScreen(shaft().getPointAtLength(shaft().getTotalLength()/5));
    doubleClick(shaft(),second);
    check(handles().length === 2 && nearPoint(pointOf(handles()[0]),toWorld(second)) && nearPoint(pointOf(handles()[1]),moved),
        'inserting on the first segment puts the new bend before the existing one');
    doubleClick(handles()[0],toScreen(pointOf(handles()[0])));
    check(handles().length === 1 && nearPoint(pointOf(handles()[0]),moved), 'double-clicking a handle deletes only that bend');
    checkRoute(committed,'deleting the added bend restores the previously edited shaft and arrow');

    lock.click();
    check(lock.checked && edit.disabled && !handles().length, 'locking the layout ends bend editing');
    doubleClick(shaft(),insertion);
    checkRoute(committed,'double-clicking an edge with the layout locked cannot edit it');
    lock.click();
    check(!lock.checked && !edit.disabled, 'unlocking makes the selected edge editable again');
    if (!edit.checked) edit.click();
    check(!restore.disabled && handles().length === 1, 'a modified edge can be restored');
    click(restore);
    check(!handles().length, 'restoring an edge removes the manual bend');
    checkRoute(initial,'restore reinstates the exact original shaft and arrow');
    check(drawing.getAttribute('viewBox') === initialView && unrelated() === otherEdges,
        'editing an edge leaves the view and other routes unchanged');

    byId('edgeKinds').querySelector('input[value="call"]').click();
    check(edge.classList.contains('hidden') && restore.disabled && !handles().length,
        'filtering out the edited edge removes its bend controls');
    doubleClick(shaft(),insertion);
    checkRoute(initial,'a hidden edge cannot be edited');
}
"""

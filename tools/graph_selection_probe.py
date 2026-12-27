"""Browser probe for graph selection, hover highlighting and zoom behavior."""

PROBE = r'''
const same = (actual, expected) => actual.length === expected.length && expected.every(index => actual.includes(index));
const selectedNodes = () => nodes.flatMap((node, index) => node.classList.contains('selected') ? [index] : []);
const selectedEdges = () => edges.flatMap((edge, index) => edge.classList.contains('selected') ? [index] : []);
const adjacentNodes = () => nodes.flatMap((node, index) => node.classList.contains('adjacent') ? [index] : []);
const adjacentEdges = () => edges.flatMap((edge, index) => edge.classList.contains('adjacent') ? [index] : []);
const clear = () => click(byId('clearSelection'));
const svg = nodes[0].ownerSVGElement;
const viewBox = () => svg.viewBox.baseVal;
const center = node => {
    const box = node.getBBox();
    return [box.x + box.width / 2, box.y + box.height / 2];
};
const centeredAt = node => {
    const box = viewBox(), [x, y] = center(node);
    return Math.abs(box.x + box.width / 2 - x) < 1 && Math.abs(box.y + box.height / 2 - y) < 1;
};
const hover = (item, entering) => {
    const relatedTarget = entering ? null : svg;
    for (const [type, EventType] of [
        [entering ? 'pointerover' : 'pointerout', PointerEvent],
        [entering ? 'pointerenter' : 'pointerleave', PointerEvent],
        [entering ? 'mouseover' : 'mouseout', MouseEvent],
        [entering ? 'mouseenter' : 'mouseleave', MouseEvent]
    ]) item.dispatchEvent(new EventType(type, {bubbles:true, relatedTarget}));
};

check(nodes.length === 5 && edges.length === 5 &&
      edges.map(edge => edge.dataset.from + '>' + edge.dataset.to).join() === '0>1,1>2,2>1,3>3,0>1',
      'use the shared five-node graph with parallel and self edges');
check(!selectedNodes().length && !selectedEdges().length, 'begin with no graph items selected');

click(nodes[1]);
check(same(selectedNodes(),[1]) && !selectedEdges().length, 'plain click replaces the selection with one node');
click(nodes[2],{ctrlKey:true});
click(nodes[1],{metaKey:true});
click(nodes[0],{shiftKey:true});
check(same(selectedNodes(),[0,2]), 'Control, Command and Shift clicks toggle individual nodes');
click(edges[4]);
check(!selectedNodes().length && same(selectedEdges(),[4]), 'plain edge click replaces selected nodes');
click(svg);
check(same(selectedEdges(),[4]), 'background click keeps the selection');
clear();
check(!selectedNodes().length && !selectedEdges().length, 'clear toolbar removes nodes and edges from selection');

click(edges[0]);
click(edges[4],{ctrlKey:true});
click(byId('endpoints'));
check(same(selectedNodes(),[0,1]) && same(selectedEdges(),[0,4]),
      'endpoints adds both ends of parallel selected edges and keeps the edges');

clear();
click(nodes[1]);
click(byId('sources'));
check(same(selectedNodes(),[0,1,2]), 'sources adds all one-hop predecessors');
clear();
click(nodes[1]);
click(byId('targets'));
check(same(selectedNodes(),[1,2]), 'targets adds all one-hop successors');
clear();
click(nodes[1]);
click(byId('component'));
check(same(selectedNodes(),[0,1,2]), 'component follows visible edges in both directions');
clear();

click(nodes[1]);
click(edges[1],{ctrlKey:true});
click(byId('invert'));
check(same(selectedNodes(),[0,2,3,4]) && same(selectedEdges(),[1]),
      'invert flips visible nodes and preserves selected edges');
clear();

nodes[2].classList.add('hidden');
click(nodes[1]);
click(byId('component'));
check(same(selectedNodes(),[0,1]), 'hidden nodes do not join component expansion');
clear();
nodes[2].classList.remove('hidden');

hover(nodes[1],true);
check(same(adjacentNodes(),[1]) && same(adjacentEdges(),[0,1,2,4]),
      'hovering a node highlights it and every incident edge');
hover(nodes[1],false);
check(!adjacentNodes().length && !adjacentEdges().length, 'leaving a node clears its hover highlight');
hover(edges[3],true);
check(same(adjacentNodes(),[3]) && same(adjacentEdges(),[3]), 'hovering a self edge highlights its edge and endpoint');
hover(edges[3],false);
check(!adjacentNodes().length && !adjacentEdges().length, 'leaving an edge clears its hover highlight');

click(nodes[1]);
click(byId('zoomSelection'));
check(centeredAt(nodes[1]), 'zoom selection centers the visible selected node');
nodes[3].dispatchEvent(new MouseEvent('dblclick',{bubbles:true,detail:2}));
check(centeredAt(nodes[3]), 'double click zooms to the clicked node');
clear();

const viewport = byId('viewport'), dragRectangle = byId('graph-drag-rectangle');
const visibleDragRectangle = () => !dragRectangle.hidden && getComputedStyle(dragRectangle).display !== 'none';
const pointer = (type, x, y, modifiers = {}) => viewport.dispatchEvent(new PointerEvent(type, {
    bubbles:true, cancelable:true, pointerId:41, pointerType:'mouse', isPrimary:true,
    button:0, buttons:type === 'pointerup' || type === 'pointercancel' ? 0 : 1,
    clientX:x, clientY:y, ...modifiers
}));
const dragRectangleAround = (targets, modifiers = {}, finish = 'pointerup') => {
    const area = viewport.getBoundingClientRect(), boxes = targets.map(node => node.getBoundingClientRect());
    const left = Math.min(...boxes.map(box => box.left)), top = Math.min(...boxes.map(box => box.top));
    const right = Math.max(...boxes.map(box => box.right)), bottom = Math.max(...boxes.map(box => box.bottom));
    const start = [Math.max(area.left + 2,left - 8), Math.max(area.top + 2,top - 8)];
    const end = [Math.min(area.right - 2,right + 8), Math.min(area.bottom - 2,bottom + 8)];
    const intersects = nodes.flatMap((node, index) => {
        const box = node.getBoundingClientRect();
        return !node.classList.contains('hidden') && box.right >= start[0] && box.left <= end[0] &&
            box.bottom >= start[1] && box.top <= end[1] ? [index] : [];
    });
    pointer('pointerdown',...start,modifiers);
    pointer('pointermove',...end,modifiers);
    check(visibleDragRectangle(), 'show a drag rectangle while the pointer is down');
    if (finish === 'escape') document.dispatchEvent(new KeyboardEvent('keydown',{
        key:'Escape',bubbles:true,cancelable:true
    }));
    else pointer(finish,...end,modifiers);
    return {start,end,intersects};
};
const dragAround = (node, modifiers = {}, finish = 'pointerup') =>
    dragRectangleAround([node],modifiers,finish);
click(byId('fit'));
click(nodes[4]);
click(edges[3],{ctrlKey:true});
const shiftDrag = dragRectangleAround([nodes[0],nodes[1]],{shiftKey:true});
check(shiftDrag.intersects.length >= 2 && same(selectedNodes(),[...new Set([...shiftDrag.intersects,4])]) &&
      same(selectedEdges(),[3]) && !visibleDragRectangle(),
      'Shift-drag adds intersecting visible nodes while retaining the existing selection');
const ctrlDrag = dragAround(nodes[1],{ctrlKey:true});
const ctrlExpected = [...new Set([...shiftDrag.intersects,4,...ctrlDrag.intersects])];
check(same(selectedNodes(),ctrlExpected) && same(selectedEdges(),[3]),
      'Control-drag adds visible nodes and retains edges');
const metaDrag = dragAround(nodes[2],{metaKey:true});
const metaExpected = [...new Set([...ctrlExpected,...metaDrag.intersects])];
check(same(selectedNodes(),metaExpected) && same(selectedEdges(),[3]),
      'Command-drag adds visible nodes and retains edges');

const beforeRectangleZoom = {width:viewBox().width,height:viewBox().height};
dragAround(nodes[1],{altKey:true});
check(centeredAt(nodes[1]) && (viewBox().width < beforeRectangleZoom.width ||
      viewBox().height < beforeRectangleZoom.height) && same(selectedNodes(),metaExpected) &&
      same(selectedEdges(),[3]) && !visibleDragRectangle(),
      'Alt-drag zooms to its rectangle and leaves the selection intact');

click(byId('fit'));
const selectionBeforeCancel = selectedNodes(), edgesBeforeCancel = selectedEdges();
dragAround(nodes[3],{shiftKey:true},'escape');
check(same(selectedNodes(),selectionBeforeCancel) && same(selectedEdges(),edgesBeforeCancel) &&
      !visibleDragRectangle(), 'Escape cancels a drag without changing selection');
const area = viewport.getBoundingClientRect(), echo = nodes[4].getBoundingClientRect();
const cancelStart = [Math.max(area.left + 2,echo.left - 8),Math.max(area.top + 2,echo.top - 8)];
const cancelEnd = [Math.min(area.right - 2,echo.right + 8),Math.min(area.bottom - 2,echo.bottom + 8)];
pointer('pointerdown',...cancelStart,{ctrlKey:true});
pointer('pointermove',...cancelEnd,{ctrlKey:true});
pointer('pointercancel',...cancelEnd,{ctrlKey:true});
check(same(selectedNodes(),selectionBeforeCancel) && same(selectedEdges(),edgesBeforeCancel) &&
      !visibleDragRectangle(), 'pointer cancellation clears the rectangle without selecting nodes');
clear();
'''

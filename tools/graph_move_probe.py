"""Exercise node dragging and edge attachment in the standalone graph viewer."""

PROBE = r"""
{
    const frame = byId('viewport');
    const drawing = nodes[0].ownerSVGElement;
    const moveNodes = byId('moveNodes');
    const lockLayout = byId('lockLayout');
    const pinNodes = byId('pinNodes');
    const restoreNodes = byId('restoreNodes');
    const shape = node => node.querySelector(':scope > :is(rect, ellipse, path, polygon)');
    const paths = edge => [...edge.querySelectorAll(':scope > path')].slice(0, 2);
    const geometry = () => edges.map(edge => paths(edge).map(path => path.getAttribute('d')).join('|'));
    const boxValues = ({x, y, width, height}) => [x, y, width, height];
    const view = (svg = drawing) => boxValues(svg.viewBox.baseVal);
    const near = (a, b, tolerance = 0.1) => Math.abs(a - b) <= tolerance;
    const equal = (a, b) => a.length === b.length && a.every((value, index) => near(value, b[index]));
    const inDrawing = (clientX, clientY) => new DOMPoint(clientX, clientY)
        .matrixTransform(drawing.getScreenCTM().inverse());
    const nodePosition = node => {
        const {x, y} = new DOMPoint().matrixTransform(node.getScreenCTM());
        const point = inDrawing(x, y);
        return [point.x, point.y];
    };
    const positions = () => nodes.map(nodePosition);
    const snapshot = () => ({positions: positions(), geometry: geometry(), view: view()});
    const selection = () => nodes.filter(node => node.classList.contains('selected')).map(node => node.dataset.node).join(',');
    const graphRect = node => {
        const {left, top, right, bottom} = node.getBoundingClientRect();
        const a = inDrawing(left, top), b = inDrawing(right, bottom);
        return [a.x, a.y, b.x - a.x, b.y - a.y];
    };
    const inside = ([x, y, width, height], [left, top, outerWidth, outerHeight]) =>
        x >= left - 0.1 && y >= top - 0.1 && x + width <= left + outerWidth + 0.1 && y + height <= top + outerHeight + 0.1;
    let pointerId = 80;

    function sendPointer(target, type, [clientX, clientY], modifiers = {}) {
        target.dispatchEvent(new PointerEvent(type, {
            bubbles: true, cancelable: true, pointerId, pointerType: 'mouse', isPrimary: true,
            button: 0, buttons: type === 'pointerup' ? 0 : 1, clientX, clientY, ...modifiers,
        }));
    }
    function startDrag(index, dx, dy) {
        const bounds = shape(nodes[index]).getBoundingClientRect();
        const start = [Math.round(bounds.left + bounds.width / 2), Math.round(bounds.top + bounds.height / 2)];
        const end = [start[0] + dx, start[1] + dy];
        const a = inDrawing(...start), b = inDrawing(...end);
        pointerId++;
        sendPointer(shape(nodes[index]), 'pointerdown', start);
        sendPointer(frame, 'pointermove', end);
        return {end, delta: [b.x - a.x, b.y - a.y]};
    }
    const endDrag = gesture => sendPointer(frame, 'pointerup', gesture.end);
    function selectArea(points, modifiers = {}) {
        pointerId++;
        sendPointer(frame, 'pointerdown', points[0], modifiers);
        for (const point of points.slice(1)) sendPointer(frame, 'pointermove', point, modifiers);
        sendPointer(frame, 'pointerup', points.at(-1), modifiers);
    }
    function change(input, value) {
        input.value = value;
        input.dispatchEvent(new Event('input', {bubbles: true}));
    }

    function expectShift(before, affected, delta, message) {
        check(positions().every((position, index) => {
            const [dx, dy] = affected.includes(index) ? delta : [0, 0];
            const [x, y] = before[index];
            return equal(position, [x + dx, y + dy]);
        }), message);
    }
    function expectSnapshot(before, message) {
        expectShift(before.positions, [], [], `${message} preserves node positions`);
        check(geometry().every((path, index) => path === before.geometry[index]), `${message} preserves shaft and arrow paths`);
        check(equal(view(), before.view), `${message} preserves pan and zoom`);
    }
    const screenPoint = (path, distance) => path.getPointAtLength(distance).matrixTransform(path.getScreenCTM());
    function onOutline(node, point) {
        const outline = shape(node);
        const center = point.matrixTransform(outline.getScreenCTM().inverse());
        const around = Array.from({length: 16}, (_, index) => {
            const angle = index * Math.PI / 8;
            return outline.isPointInFill(new DOMPoint(center.x + 3 * Math.cos(angle), center.y + 3 * Math.sin(angle)));
        });
        return around.some(Boolean) && around.some(inside => !inside);
    }
    function expectAttachment(indices, stage) {
        for (const index of indices) {
            const edge = edges[index], [shaft, arrow] = paths(edge);
            const first = screenPoint(shaft, 0), last = screenPoint(shaft, shaft.getTotalLength());
            const tip = screenPoint(arrow, 0);
            check(onOutline(nodes[edge.dataset.from], first) && onOutline(nodes[edge.dataset.to], last),
                `${stage} keeps edge ${index} on both node outlines`);
            check(near(tip.x, last.x, 0.5) && near(tip.y, last.y, 0.5),
                `${stage} keeps edge ${index}'s arrow tip at the shaft end`);
        }
    }

    check(nodes.every(node => JSON.parse(node.dataset.box).length === 4) &&
          edges.every(edge => JSON.parse(edge.dataset.route).length >= 2), 'the drawing exposes its original boxes and routes');
    check(!moveNodes.checked && !lockLayout.checked && restoreNodes.disabled && pinNodes.disabled,
        'node movement is opt-in and layout actions require selection');
    click(byId('fit'));
    const original = snapshot();
    const originalFills = nodes.map(node => node.getAttribute('fill'));
    const palette = [
        ['edgeColor', '--edge', '#195c91'], ['highlightColor', '--highlight', '#925319'],
        ['selectionColor', '--selection', '#edacc0'], ['paperColor', '--paper', '#f4e3ba'],
    ];
    const viewportColor = name => getComputedStyle(frame).getPropertyValue(name).trim();
    const originalPalette = palette.map(([id, name]) => [byId(id).value, viewportColor(name)]);
    expectAttachment([0, 1, 2, 3, 4], 'the original drawing');

    click(byId('zoom-in'));
    const zoomed = view();
    frame.dispatchEvent(new WheelEvent('wheel', {bubbles: true, cancelable: true, deltaX: 29, deltaY: -17}));
    const working = snapshot();
    check(!near(zoomed[2], original.view[2]) && !near(working.view[0], zoomed[0]) && near(working.view[2], zoomed[2]),
        'the drag test starts from a panned, zoomed view');
    endDrag(startDrag(1, 35, -20));
    expectSnapshot(working, 'dragging with movement disabled');

    moveNodes.click();
    click(nodes[1]);
    const single = startDrag(1, 40, -25);
    expectShift(working.positions, [1], single.delta, 'a drag moves only Beta by the drawing-space pointer delta');
    check(equal(view(), working.view), 'dragging a node keeps the panned, zoomed view');
    expectAttachment([0, 1, 2, 4], 'dragging Beta');
    check(geometry()[0] !== original.geometry[0] && geometry()[3] === original.geometry[3],
        'moving Beta redraws its routes and leaves the unrelated loop intact');
    const whileSingle = snapshot();
    endDrag(single);
    const afterSingle = snapshot();
    expectSnapshot(whileSingle, 'releasing a single moved node');
    expectAttachment([0, 1, 2, 4], 'releasing Beta');
    check(selection() === '1' && !restoreNodes.disabled, 'release keeps Beta selected and makes restoration available');

    click(pinNodes);
    check(nodes[1].classList.contains('pinned') && pinNodes.textContent === 'Unpin selected', 'pinning marks the selected node');
    click(nodes[2], {shiftKey: true});
    check(selection() === '1,2', 'Beta and Betamax are both selected for group dragging');
    const group = startDrag(2, -25, 30);
    expectShift(afterSingle.positions, [1, 2], group.delta, 'dragging the selection moves both nodes by the same delta');
    expectAttachment([0, 1, 2, 4], 'dragging Beta and Betamax');
    const whileGroup = snapshot();
    endDrag(group);
    const moved = snapshot();
    expectSnapshot(whileGroup, 'releasing the moved selection');
    check(selection() === '1,2' && equal(moved.view, working.view), 'group movement keeps both selection and view');
    expectAttachment([0, 1, 2, 4], 'releasing the moved selection');

    const cancelled = startDrag(1, 30, 20);
    expectShift(moved.positions, [1, 2], cancelled.delta, 'the cancelled drag begins by moving both nodes');
    document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true, cancelable: true}));
    expectSnapshot(moved, 'pressing Escape during a drag');
    endDrag(cancelled);
    expectSnapshot(moved, 'releasing after a cancelled drag');

    lockLayout.click();
    endDrag(startDrag(1, 40, -25));
    expectSnapshot(moved, 'attempting to move the locked layout');
    check(selection() === '1,2', 'the layout lock leaves the selection intact');
    lockLayout.click();

    click(nodes[1]);
    click(restoreNodes);
    const restored = positions();
    check(equal(restored[1], original.positions[1]) && equal(restored[2], moved.positions[2]),
        'restoring Beta returns it to its original position and leaves Betamax moved');
    check(selection() === '1' && equal(view(), working.view), 'restoring a node keeps the selection and view');
    check(nodes[1].classList.contains('pinned'), 'restoring a moved node preserves its pin');
    expectAttachment([0, 1, 2, 4], 'restoring Beta');
    check(geometry()[0] === original.geometry[0] && geometry()[4] === original.geometry[4],
        'restoring both endpoints restores the original parallel paths');

    const overview = byId('overview'), miniMap = byId('miniMap');
    overview.click();
    const originalMap = boxValues(drawing.querySelector(':scope > rect').getBBox());
    const originalRight = originalMap[0] + originalMap[2];
    const deltaShape = shape(nodes[3]);
    const beforeLoop = snapshot();
    const dragRight = Math.ceil((originalRight - graphRect(deltaShape)[0] + 120) * drawing.getScreenCTM().a);
    const loop = startDrag(3, dragRight, -40);
    expectShift(beforeLoop.positions, [3], loop.delta, 'dragging unselected Delta leaves the selected Beta in place');
    expectAttachment([3], 'dragging the self-loop node');
    endDrag(loop);
    check(geometry()[3] !== beforeLoop.geometry[3] && selection() === '1',
        'moving Delta redraws its self-loop without replacing the selection');
    expectAttachment([3], 'releasing the self-loop node');
    const shiftedDelta = graphRect(deltaShape);
    check(shiftedDelta[0] > originalRight && !inside(shiftedDelta, originalMap),
        'Delta now lies beyond the original drawing');
    check(overview.checked && inside(shiftedDelta, view(miniMap)) &&
          inside(shiftedDelta, boxValues(miniMap.querySelector('use').getBBox())),
        'the overview expands its bounds and renders the moved artwork');
    click(byId('fit'));
    check(nodes.every(node => inside(graphRect(shape(node)), view())), 'Fit includes the moved node and the original graph');

    endDrag(startDrag(3, 0, 0));
    nodes[3].dispatchEvent(new MouseEvent('dblclick', {bubbles: true, detail: 2}));
    const [left, top, width, height] = shiftedDelta;
    const [x, y, w, h] = view();
    check(near(x + w / 2, left + width / 2, 1) && near(y + h / 2, top + height / 2, 1),
        'double-click centers on Delta at its moved position');
    const screen = deltaShape.getBoundingClientRect();
    const cx = Math.round(screen.left + screen.width / 2), cy = Math.round(screen.top + screen.height / 2);
    click(byId('clearSelection'));
    selectArea([[cx - 12, cy - 12], [cx + 12, cy + 12]], {shiftKey: true});
    check(selection() === '3', 'rectangle selection hits Delta at its moved position');
    click(byId('clearSelection'));
    byId('lasso').click();
    selectArea([[cx - 14, cy + 10], [cx + 14, cy + 10], [cx, cy - 14], [cx - 14, cy + 10]]);
    check(selection() === '3', 'lasso selection hits Delta at its moved position');
    byId('lasso').click();

    click(pinNodes);
    click(nodes[1], {shiftKey: true});
    change(byId('nodeColor'), '#4268ac');
    click(byId('applyNodeColor'));
    check([1, 3].every(index => nodes[index].getAttribute('fill') === '#4268ac') &&
          nodes[3].classList.contains('pinned'), 'paint Beta and Delta and pin Delta before hiding it');
    for (const [id, name, value] of palette) change(byId(id), value);
    check(palette.every(([id, name, value]) => byId(id).value === value && viewportColor(name) === value),
        'customize the complete viewport palette before reset');

    const filter = byId('filterName');
    change(filter, 'Beta');
    check(nodes[3].classList.contains('hidden') && nodes[3].classList.contains('pinned') &&
          nodes[3].getAttribute('fill') === '#4268ac', 'filtering hides the moved, painted, pinned node');
    click(byId('resetGraph'));
    expectSnapshot(original, 'resetting the graph to its original drawing');
    check(selection() === '' && filter.value === '' &&
          nodes.every(node => !node.classList.contains('hidden') && !node.classList.contains('pinned')),
        'reset clears pins and selection and restores visibility');
    check(nodes.every((node, index) => node.getAttribute('fill') === originalFills[index]),
        'reset restores the original colors for visible and previously hidden nodes');
    check(palette.every(([id, name], index) => byId(id).value === originalPalette[index][0] &&
          viewportColor(name) === originalPalette[index][1]), 'reset restores the viewport palette and color pickers');
    check(equal(view(miniMap), originalMap), 'reset restores the original overview bounds');
    expectAttachment([0, 1, 2, 3, 4], 'the reset drawing');
}
"""

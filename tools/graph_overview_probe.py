"""Check the minimap frame, minimap dragging, and the graph magnifier."""

PROBE = r"""
{
    const graphViewport = byId('viewport');
    const drawing = graphViewport.querySelector(':scope > svg');
    const overview = byId('overview'), miniMap = byId('miniMap'), mapFrame = byId('mapFrame');
    const magnifier = byId('magnifier'), lens = byId('lens');
    const world = drawing.querySelector(':scope > rect').getBBox();
    const box = svg => svg.viewBox.baseVal;
    const view = () => drawing.getAttribute('viewBox');
    const scale = () => drawing.getScreenCTM().a;
    const center = bounds => new DOMPoint(bounds.x+bounds.width/2,bounds.y+bounds.height/2);
    const near = (a,b,tolerance=0.1) => Math.abs(a-b) <= tolerance;
    const nearPoint = (a,b,tolerance) => near(a.x,b.x,tolerance) && near(a.y,b.y,tolerance);
    const sameBox = (a,b) => ['x','y','width','height'].every(part => near(a[part],b[part]));
    const onScreen = node => {
        const bounds = node.getBoundingClientRect();
        return bounds.width > 0 && bounds.height > 0 && getComputedStyle(node).visibility !== 'hidden';
    };
    const hasDrawing = overlay => Array.from(overlay.querySelectorAll('use')).some(mark => {
        const bounds = mark.getBBox();
        return bounds.width > 0 && bounds.height > 0;
    });
    function sendPointer(target,type,point,buttons=0) {
        target.dispatchEvent(new PointerEvent(type,{bubbles:true,cancelable:true,pointerType:'mouse',
            pointerId:41,isPrimary:true,button:0,buttons,clientX:point.x,clientY:point.y}));
    }
    function checkFrame(description) {
        const main = box(drawing), left = Math.max(main.x,world.x), top = Math.max(main.y,world.y);
        const right = Math.min(main.x+main.width,world.x+world.width);
        const bottom = Math.min(main.y+main.height,world.y+world.height);
        check(sameBox(mapFrame.getBBox(),{x:left,y:top,width:right-left,height:bottom-top}),description);
    }

    check(!overview.checked && !onScreen(miniMap) && !magnifier.checked && !onScreen(lens),
        'overview and magnifier start off');
    const initial = view();
    overview.click();
    check(overview.checked && onScreen(miniMap) && view() === initial, 'opening the minimap does not move the drawing');
    check(sameBox(box(miniMap),world) && hasDrawing(miniMap), 'the minimap shows the full drawing in graph coordinates');
    checkFrame('the fitted viewport frame covers the drawing it displays');

    for (let step=0; step<24 && (box(drawing).width > world.width/2 || box(drawing).height > world.height/2); step++)
        click(byId('zoom-in'));
    check(box(drawing).width <= world.width/2 && box(drawing).height <= world.height/2,
        'zoom in far enough to separate the viewport frame from the drawing boundary');
    check(miniMap.getScreenCTM().a > 0 && miniMap.getScreenCTM().a < scale() && sameBox(box(miniMap),world),
        'zooming the main drawing leaves an overview at a smaller independent scale');
    checkFrame('minimap frame tracks the smaller visible area after zooming');

    const start = center(mapFrame.getBoundingClientRect());
    const end = new DOMPoint(Math.round(start.x+9),Math.round(start.y-7));
    const down = new DOMPoint(Math.round(start.x),Math.round(start.y));
    const mapCoordinates = miniMap.getScreenCTM().inverse();
    const oldPoint = down.matrixTransform(mapCoordinates), newPoint = end.matrixTransform(mapCoordinates);
    const oldCenter = center(box(drawing)), dragScale = scale();
    const expected = new DOMPoint(oldCenter.x+newPoint.x-oldPoint.x,oldCenter.y+newPoint.y-oldPoint.y);
    sendPointer(mapFrame,'pointerdown',down,1);
    sendPointer(miniMap,'pointermove',end,1);
    check(nearPoint(center(box(drawing)),expected,0.5) && near(scale(),dragScale,0.001),
        'dragging the minimap frame pans the main view by the mapped distance without zooming');
    checkFrame('the minimap frame follows the drag');
    sendPointer(miniMap,'pointerup',end);
    const released = view();
    sendPointer(miniMap,'pointermove',down);
    check(view() === released, 'pointer movement after release does not keep dragging the minimap');

    const edgeWorld = new DOMPoint(world.x+box(drawing).width/4,world.y+world.height/2);
    const edgeScreen = edgeWorld.matrixTransform(miniMap.getScreenCTM());
    const edgeClick = new DOMPoint(Math.round(edgeScreen.x),Math.round(edgeScreen.y));
    sendPointer(miniMap,'pointerdown',edgeClick,1);
    sendPointer(miniMap,'pointerup',edgeClick);
    check(nearPoint(center(box(drawing)),edgeClick.matrixTransform(mapCoordinates),0.5) &&
        box(drawing).x < world.x && near(scale(),dragScale,0.001),
        'clicking outside the frame recenters on the minimap without changing zoom');
    checkFrame('the minimap frame clips where the viewport extends past the drawing');
    const recentered = view();
    overview.click();
    check(!overview.checked && !onScreen(miniMap) && view() === recentered,
        'disabling the minimap leaves the last position and scale in place');

    click(byId('fit'));
    click(byId('zoom-in'));
    const mainView = view(), mainScale = scale();
    const positions = [nodes[0],nodes[2]].map(node => {
        const point = center(node.getBoundingClientRect());
        return new DOMPoint(Math.round(point.x),Math.round(point.y));
    });
    check(!nearPoint(positions[0],positions[1]), 'lens test uses two distinct positions on the drawing');
    magnifier.click();
    check(magnifier.checked, 'enable the magnifier');
    for (const point of positions) {
        const anchor = point.matrixTransform(drawing.getScreenCTM().inverse());
        sendPointer(graphViewport,'pointermove',point);
        check(onScreen(lens) && hasDrawing(lens) && near(lens.getScreenCTM().a,2*mainScale,0.002),
            'lens displays the same drawing at twice the main scale');
        check(nearPoint(center(box(lens)),anchor,0.8) && nearPoint(center(lens.getBoundingClientRect()),point,1.5),
            'moving the pointer centers the magnified area on the point beneath it');
        check(view() === mainView && near(scale(),mainScale,0.001), 'moving the lens leaves the main viewport unchanged');
    }
    sendPointer(graphViewport,'pointerleave',positions[1]);
    check(!onScreen(lens), 'the lens disappears when the pointer leaves the viewport');
    sendPointer(graphViewport,'pointermove',positions[0]);
    check(onScreen(lens), 'the lens reappears when the pointer returns');
    magnifier.click();
    sendPointer(graphViewport,'pointermove',positions[1]);
    check(!magnifier.checked && !onScreen(lens) && view() === mainView && near(scale(),mainScale,0.001),
        'disabling the lens hides it and preserves the main viewport');
}
"""

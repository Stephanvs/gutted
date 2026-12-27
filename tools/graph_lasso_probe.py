"""Browser probe for nonrectangular graph lasso selection."""

PROBE = r'''
const viewport = byId('viewport'), lasso = byId('lasso'), overlay = byId('graph-drag-lasso');
const selectedNodes = () => nodes.flatMap((node,index) => node.classList.contains('selected') ? [index] : []);
const selectedEdges = () => edges.flatMap((edge,index) => edge.classList.contains('selected') ? [index] : []);
const same = (actual,expected) => actual.length === expected.length && expected.every(index => actual.includes(index));
const overlayVisible = () => !overlay.hidden && getComputedStyle(overlay).display !== 'none';
const pointer = (type,point,more={}) => viewport.dispatchEvent(new PointerEvent(type,{
    bubbles:true,cancelable:true,pointerId:73,pointerType:'mouse',isPrimary:true,button:0,
    buttons:type === 'pointerup' || type === 'pointercancel' ? 0 : 1,
    clientX:point[0],clientY:point[1],...more
}));
const pointOf = node => {
    const box = node.getBoundingClientRect();
    return [box.left + box.width / 2,box.top + box.height / 2];
};
const pointInPolygon = ([x,y],polygon) => {
    let inside = false;
    for (let i=0,j=polygon.length-1;i<polygon.length;j=i++) {
        const [xi,yi] = polygon[i], [xj,yj] = polygon[j];
        if ((yi > y) !== (yj > y) && x < (xj-xi)*(y-yi)/(yj-yi)+xi) inside = !inside;
    }
    return inside;
};
const polygonBox = polygon => ({
    left:Math.min(...polygon.map(point => point[0])), right:Math.max(...polygon.map(point => point[0])),
    top:Math.min(...polygon.map(point => point[1])), bottom:Math.max(...polygon.map(point => point[1]))
});
const findTriangle = () => {
    const area = viewport.getBoundingClientRect(), centers = nodes.map(pointOf);
    const maxRadius = Math.hypot(area.width,area.height) * .7;
    for (const target of centers) for (let radius=18;radius<maxRadius;radius+=6) {
        for (let turn=0;turn<36;turn++) {
            const angle = turn * Math.PI / 18;
            const polygon = [0,1,2].map(side => {
                const theta = angle + side * 2 * Math.PI / 3;
                return [target[0] + radius*Math.cos(theta),target[1] + radius*Math.sin(theta)];
            });
            if (polygon.some(([x,y]) => x < area.left+2 || x > area.right-2 || y < area.top+2 || y > area.bottom-2)) continue;
            const bounds = polygonBox(polygon), inside = centers.flatMap((point,index) =>
                pointInPolygon(point,polygon) ? [index] : []);
            const rectangleOnly = centers.flatMap((point,index) =>
                point[0] >= bounds.left && point[0] <= bounds.right && point[1] >= bounds.top &&
                point[1] <= bounds.bottom && !pointInPolygon(point,polygon) ? [index] : []);
            if (inside.length && rectangleOnly.length) return {polygon,inside,rectangleOnly};
        }
    }
};
const draw = (polygon,finish='pointerup') => {
    pointer('pointerdown',polygon[0]);
    for (const point of polygon.slice(1)) pointer('pointermove',point);
    check(overlayVisible(), 'show the free-form path while drawing');
    if (finish === 'escape') document.dispatchEvent(new KeyboardEvent('keydown',{
        key:'Escape',bubbles:true,cancelable:true
    }));
    else pointer(finish,polygon[0]);
};

if (!lasso.checked) click(lasso);
check(lasso.checked && nodes.length === 5 && edges.length === 5, 'enable lasso on the explorer fixture');
click(byId('fit'));
const triangle = findTriangle();
check(triangle && triangle.inside.length && triangle.rectangleOnly.length,
      'find a triangle whose bounding rectangle also contains an outside node');
click(edges[3]);
draw(triangle.polygon);
check(same(selectedNodes(),triangle.inside) && same(selectedEdges(),[3]) && !overlayVisible(),
      'select polygon-contained nodes, exclude its rectangle-only node, and preserve edges');

click(edges[3]);
const hiddenIndex = triangle.inside[0], hiddenNode = nodes[hiddenIndex];
hiddenNode.classList.add('hidden');
draw(triangle.polygon);
const visibleInside = triangle.inside.filter(index => index !== hiddenIndex);
check(same(selectedNodes(),visibleInside) && same(selectedEdges(),[3]) && !overlayVisible(),
      'lasso skips hidden nodes and keeps selected edges');
hiddenNode.classList.remove('hidden');

click(edges[3]);
const beforeCancelNodes = selectedNodes(), beforeCancelEdges = selectedEdges();
draw(triangle.polygon,'escape');
check(same(selectedNodes(),beforeCancelNodes) && same(selectedEdges(),beforeCancelEdges) && !overlayVisible(),
      'Escape cancels a free-form selection');
pointer('pointerdown',triangle.polygon[0]);
for (const point of triangle.polygon.slice(1)) pointer('pointermove',point);
pointer('pointercancel',triangle.polygon[0]);
check(same(selectedNodes(),beforeCancelNodes) && same(selectedEdges(),beforeCancelEdges) && !overlayVisible(),
      'pointer cancellation clears the lasso without changing selection');
'''

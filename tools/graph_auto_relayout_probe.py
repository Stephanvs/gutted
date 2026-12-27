"""Check independent automatic relayout triggers in the offline graph."""

PROBE = r"""
{
    const topology = byId('autoLayout'), groups = byId('autoLayoutGroups');
    const redraw = byId('autoLayoutRedraw'), overlap = byId('autoLayoutOverlap');
    const lock = byId('lockLayout'), fit = byId('fit'), toggleGroup = byId('toggleGroup');
    const relayout = byId('relayout'), info = byId('layoutInfo'), name = byId('filterName');
    const calls = byId('edgeKinds').querySelector('input[value=call]');
    const visible = node => !node.classList.contains('hidden');
    const proxy = () => svg.querySelector('g[data-node][data-group]');
    const shape = node => node.querySelector(':scope > :is(rect, ellipse, path, polygon)');
    const center = node => {
        const {left, top, width, height} = shape(node).getBoundingClientRect();
        return {x:left+width/2, y:top+height/2};
    };
    const positions = () => nodes.map(node => node.getAttribute('transform')).join('|');
    function overlaps(a, b) {
        const x = shape(a).getBoundingClientRect(), y = shape(b).getBoundingClientRect();
        return Math.min(x.right,y.right) - Math.max(x.left,y.left) > 1 &&
            Math.min(x.bottom,y.bottom) - Math.max(x.top,y.top) > 1;
    }
    function change(input, checked) {
        input.checked = checked;
        input.dispatchEvent(new Event('change', {bubbles:true}));
    }
    function filter(value) {
        name.value = value;
        name.dispatchEvent(new Event('input', {bubbles:true}));
    }

    const frames = new Map(), requestFrame = window.requestAnimationFrame, cancelFrame = window.cancelAnimationFrame;
    let frameId = 0, pointerId = 80, starts = 0;
    const began = () => { starts++; };
    window.requestAnimationFrame = callback => { frames.set(++frameId, callback); return frameId; };
    window.cancelAnimationFrame = id => { frames.delete(id); };
    document.addEventListener('beforelayout', began);

    function idle(message) { check(frames.size === 0, message); }
    async function runOnce(message) {
        check(frames.size === 1, message + ' queues a single frame');
        const before = starts;
        for (const [id, callback] of [...frames]) if (frames.delete(id)) callback(performance.now());
        await Promise.resolve();
        check(starts === before + 1 && /Layout (settled|finished|reached its work limit)\./.test(info.textContent),
            message + ' runs one force pass');
        idle('publishing the new drawing does not schedule another pass');
    }
    function beginDrag(node, to) {
        const from = center(node);
        const id = ++pointerId;
        function send(target, type, at, buttons) {
            target.dispatchEvent(new PointerEvent(type, {
                bubbles:true, cancelable:true, pointerId:id, pointerType:'mouse', isPrimary:true,
                button:0, buttons, clientX:at.x, clientY:at.y,
            }));
        }
        click(node);
        send(shape(node), 'pointerdown', from, 1);
        send(viewport, 'pointermove', to, 1);
        return (type='pointerup') => send(viewport, type, to, 0);
    }

    try {
        const triggers = [topology,groups,redraw,overlap];
        check(triggers.every(input => input.type === 'checkbox' && !input.checked && input.labels[0]?.textContent.trim()),
            'offer four independent, opt-in automatic relayout choices');
        change(byId('animateLayout'),false);

        const initial = positions();
        filter('beta');
        check(nodes.filter(visible).map(node => node.dataset.node).join() === '1,2' && positions() === initial,
            'filtering changes visibility without moving nodes while its trigger is off');
        idle('visibility alone schedules no pass by default');
        filter('');
        change(topology,true);
        change(calls,false);
        check(nodes.every(visible) && edges.filter(visible).map(edge => edge.dataset.edge).join() === '0,2',
            'changing the edge filter leaves all nodes visible and hides the call edges');
        await runOnce('an edge-only visibility change');
        filter('beta');
        await runOnce('a node visibility change');
        const filtered = positions();
        filter(' BETA ');
        click(nodes[1]);
        check(positions() === filtered, 'an equivalent filter and a new selection preserve the layout');
        idle('equivalent filters and selections schedule no pass');

        filter('');
        check(frames.size === 1, 'a visible change queues work before the lock is applied');
        change(lock,true);
        change(redraw,true);
        check(relayout.disabled && /layout is locked/i.test(info.textContent), 'lock prevents force layout');
        idle('locking cancels the queued automatic pass');
        const locked = positions();
        change(calls,true);
        click(fit);
        check(positions() === locked, 'filter and redraw preserve positions while locked');
        idle('visibility and redraw changes schedule no work while locked');
        change(lock,false);
        idle('unlocking does not replay a missed pass');
        change(topology,false);
        change(redraw,false);

        click(nodes[0]);
        click(nodes[1], {shiftKey:true});
        click(byId('groupNodes'));
        check(proxy() && visible(proxy()), 'the group starts collapsed');
        idle('group creation schedules no pass with its trigger off');
        change(groups,true);
        click(toggleGroup);
        check(!visible(proxy()) && nodes.slice(0,5).every(visible), 'expand the group with filters unchanged');
        await runOnce('expanding a group with its trigger enabled');
        click(nodes[0]);
        click(toggleGroup);
        check(visible(proxy()), 'restore the collapsed group');
        await runOnce('collapsing a group with its trigger enabled');
        change(groups,false);
        click(byId('dissolveGroup'));
        check(!proxy() && nodes.every(visible), 'dissolve the group and restore all original nodes');
        idle('dissolving a group schedules no pass with its trigger off');

        const beforeRedraw = positions();
        click(fit);
        check(positions() === beforeRedraw, 'Fit preserves node positions with the redraw trigger off');
        idle('Fit schedules no pass with the redraw trigger off');
        change(redraw,true);
        click(byId('zoom-in'));
        viewport.dispatchEvent(new WheelEvent('wheel', {bubbles:true, cancelable:true, deltaX:28, deltaY:12}));
        check(positions() === beforeRedraw, 'zoom and pan preserve layout coordinates');
        idle('zoom and pan are independent of deliberate redraws');
        click(fit);
        click(fit);
        await runOnce('two redraw requests before the next animation frame');
        change(redraw,false);

        change(byId('moveNodes'),true);
        const echo = nodes[4], alpha = nodes[0];
        beginDrag(echo,center(alpha))();
        check(overlaps(echo,alpha), 'with auto overlap off, a completed drag can leave two nodes overlapping');
        idle('a collision schedules no pass with the overlap trigger off');
        const view = viewport.getBoundingClientRect();
        const corner = {x:view.right+100,y:view.bottom+100};
        beginDrag(echo,corner)();
        check(nodes.filter(node => node !== echo).every(node => !overlaps(node,echo)), 'move Echo clear of the drawing');
        change(overlap,true);
        const separated = positions();
        const cancel = beginDrag(echo,center(alpha));
        check(overlaps(echo,alpha), 'a drag can pass through overlapping geometry before release');
        idle('a collision during a drag schedules no work before release');
        cancel('pointercancel');
        check(positions() === separated, 'canceling the drag restores both nodes');
        idle('a canceled collision schedules no pass');

        beginDrag(echo,{x:corner.x+20,y:corner.y+20})();
        check(positions() !== separated && !overlaps(echo,alpha), 'a nonoverlapping manual move is kept');
        idle('moving a node without overlapping another one schedules no pass');
        const hiddenPosition = center(echo);
        click(byId('hideSelected'));
        check(!visible(echo), 'hide Echo before moving another node over its former position');
        beginDrag(alpha,hiddenPosition)();
        idle('moving over a hidden node does not trigger overlap relief');
        click(byId('resetFilters'));
        check(overlaps(alpha,echo), 'restoring visibility reveals the collision without a new manual move');
        idle('visibility alone does not run the manual-overlap trigger');

        const alphaCenter = center(alpha);
        beginDrag(echo,{x:alphaCenter.x+6,y:alphaCenter.y+6})();
        check(overlaps(echo,alpha), 'a completed manual move leaves two visible boxes overlapping before the frame');
        await runOnce('completing a manual move that overlaps visible nodes');
        check(!overlaps(echo,alpha), 'the resulting layout separates the overlapping pair');
    } finally {
        document.removeEventListener('beforelayout', began);
        window.requestAnimationFrame = requestFrame;
        window.cancelAnimationFrame = cancelFrame;
    }
}
"""

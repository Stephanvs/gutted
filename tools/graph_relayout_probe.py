"""Check visible relayout, tuning, pins, and animation in the offline graph."""

PROBE = r"""
{
    const graphViewport = byId('viewport');
    const drawing = graphViewport.querySelector('svg');
    const relayout = byId('relayout'), info = byId('layoutInfo');
    const auto = byId('autoLayout'), live = byId('liveLayout'), animate = byId('animateLayout');
    const continuous = byId('continuousLayout');
    const spring = byId('springStrength'), repel = byId('repelStrength'), gap = byId('layoutGap');
    const edgeLength = byId('edgeLength'), damping = byId('damping');
    const stopThreshold = byId('stopThreshold'), roundLimit = byId('roundLimit');
    const locked = byId('lockLayout'), nameFilter = byId('filterName');
    const position = node => {
        const box = node.getBoundingClientRect();
        return new DOMPoint(box.left + box.width/2, box.top + box.height/2)
            .matrixTransform(drawing.getScreenCTM().inverse());
    };
    const positions = () => nodes.map(position);
    const distance = (a,b) => Math.hypot(a.x-b.x,a.y-b.y);
    const same = (a,b) => distance(a,b) <= 0.1;
    const unchanged = (before,after) => before.every((point,i) => same(point,after[i]));
    const route = edge => [...edge.querySelectorAll('path')].slice(0,2).map(path => path.getAttribute('d'));
    const running = () => relayout.textContent.trim() === 'Stop layout';
    const finished = () => /Layout (settled|finished|reached its work limit)\./.test(info.textContent);
    const stopped = () => !running() && info.textContent.includes('Layout stopped.');

    function toggle(control,checked) {
        control.checked = checked;
        control.dispatchEvent(new Event('change',{bubbles:true}));
    }
    function input(control,value) {
        control.value = String(value);
        control.dispatchEvent(new Event('input',{bubbles:true}));
    }

    check([spring,repel,gap].map(control => control.value).join() === '50,50,28' &&
          [spring,repel,gap].every(control => control.min === '1' && control.max === '100'),
        'layout sliders expose the expected defaults and limits');
    const settings = [[edgeLength,0,200,12], [damping,1,99,58], [stopThreshold,1,100,8], [roundLimit,10,300,90]];
    check(settings.every(([control,min,max,value]) =>
        [control.min,control.max,control.value].join() === [min,max,value].join()),
        'edge length, damping, stop speed and round limit have bounded defaults');
    check(!continuous.checked && continuous.disabled, 'continuous layout starts off and requires Live');
    toggle(animate,false);
    const original = positions();
    toggle(locked,true);
    click(relayout);
    check(relayout.disabled && info.textContent.includes('Layout is locked.') && unchanged(original,positions()),
        'locking prevents manual relayout');
    toggle(locked,false);

    click(nodes[0]);
    click(byId('pinNodes'));
    check(nodes[0].classList.contains('pinned') && nodes.slice(1).every(node => !node.classList.contains('pinned')),
        'pin only the selected node');
    const oldRoutes = edges.map(route);
    click(relayout);
    const laidOut = positions();
    check(finished() && !running() && same(original[0],laidOut[0]) && !unchanged(original,laidOut),
        'an unanimated pass moves nodes while preserving the pinned position');
    check(edges.some((edge,i) => route(edge).length === 2 && route(edge).every((part,j) => part !== oldRoutes[i][j])),
        'moving nodes updates both the shaft and arrowhead of an edge');

    input(gap,90);
    check(unchanged(laidOut,positions()),'changing the gap while idle leaves the drawing in place');
    click(relayout);
    const spaced = positions();
    check(same(original[0],spaced[0]) && distance(spaced[0],spaced[1]) > distance(laidOut[0],laidOut[1]) + 0.5,
        'a larger gap increases the distance from the pinned node to its neighbor');

    const animationFrames = new Map();
    const layoutTimers = new Map();
    const requestFrame = window.requestAnimationFrame, cancelFrame = window.cancelAnimationFrame;
    const setTimer = window.setTimeout, clearTimer = window.clearTimeout;
    const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;
    let frameId = 0, timerId = 0, time = performance.now();
    window.requestAnimationFrame = callback => { animationFrames.set(++frameId,callback); return frameId; };
    window.cancelAnimationFrame = id => animationFrames.delete(id);
    function advance() {
        time += 16;
        for (const [id,callback] of [...animationFrames]) {
            if (animationFrames.delete(id)) callback(time);
        }
    }
    function drain(limit) {
        let steps = 0;
        while (animationFrames.size && steps < limit) {
            advance();
            steps++;
        }
        return steps;
    }
    try {
        toggle(auto,true);
        click(nodes[2]);
        check(!animationFrames.size && unchanged(spaced,positions()),'auto relayout ignores changes to the selection');
        input(nameFilter,'beta');
        check(animationFrames.size > 0, 'changing visibility schedules automatic relayout');
        advance();
        const filtered = [position(nodes[1]),position(nodes[2])];
        check(nodes[0].classList.contains('hidden') && nodes[3].classList.contains('hidden') &&
              finished() && !unchanged(spaced.slice(1,3),filtered),
            'automatic relayout moves the remaining visible pair');
        input(nameFilter,'BETA');
        check(!animationFrames.size && unchanged(filtered,[position(nodes[1]),position(nodes[2])]),
            'a filter edit with unchanged visibility does not relayout');
        toggle(auto,false);
        click(byId('resetFilters'));
        check([0,3,4].every(i => same(spaced[i],position(nodes[i]))) && nodes[0].classList.contains('pinned'),
            'hidden nodes retain their positions and pin state when the filter is cleared');

        input(spring,75);
        input(repel,64);
        input(gap,5);
        toggle(animate,true);
        const beforeAnimation = positions();
        click(relayout);
        if (reducedMotion) {
            check(finished() && !animationFrames.size && !unchanged(beforeAnimation,positions()),
                'reduced motion applies the new layout without animation');
        } else {
            check(running() && animationFrames.size > 0 && unchanged(beforeAnimation,positions()),
                'animated relayout queues work before moving the drawing');
            advance();
            check(running() && !unchanged(beforeAnimation,positions()) && same(original[0],position(nodes[0])),
                'an animation frame moves unpinned nodes while work remains');
            click(relayout);
            const cancelled = positions();
            advance();
            check(stopped() && !animationFrames.size && unchanged(cancelled,positions()),
                'Stop layout cancels queued movement');
        }

        input(gap,80);
        const beforeLive = positions();
        toggle(live,true);
        check(running() && animationFrames.size > 0 && info.textContent.includes('Live layout running'),
            'live mode schedules the force simulation');
        advance();
        check(unchanged(beforeLive,positions()) === reducedMotion && same(original[0],position(nodes[0])),
            'live motion keeps the pinned node fixed and honors reduced motion');
        const beforeRetune = positions();
        input(spring,35);
        input(repel,80);
        check(animationFrames.size === 1 && unchanged(beforeRetune,positions()),
            'changing spring and repulsion during live mode queues one tuned pass');
        advance();
        check(running() && info.textContent.includes('Live layout running'), 'retuning keeps the simulation in live mode');
        toggle(live,false);
        const cancelled = positions();
        advance();
        check(stopped() && !animationFrames.size && unchanged(cancelled,positions()),
            'turning off live mode cancels later frames');

        toggle(animate,false);
        input(nameFilter,'beta');
        input(gap,28);
        input(spring,50);
        input(repel,50);
        input(stopThreshold,1);
        input(roundLimit,30);
        const pairSpacing = () => distance(position(nodes[1]),position(nodes[2]));
        function restorePair() {
            click(nodes[1]);
            click(nodes[2],{ctrlKey:true});
            click(byId('restoreNodes'));
        }
        function tunedSpacing(length,retention) {
            restorePair();
            input(edgeLength,length);
            input(damping,retention);
            click(relayout);
            return pairSpacing();
        }
        const shortEdge = tunedSpacing(0,58), longEdge = tunedSpacing(140,58);
        check(longEdge > shortEdge + 0.5, 'a greater edge length spaces the same pair farther apart');
        check(Math.abs(tunedSpacing(140,1)-tunedSpacing(140,99)) > 0.1,
            'damping changes the resulting geometry over a fixed number of rounds');

        input(edgeLength,120);
        input(damping,58);
        function boundedFrames(threshold,rounds) {
            restorePair();
            input(stopThreshold,threshold);
            input(roundLimit,rounds);
            const before = pairSpacing();
            toggle(live,true);
            const frames = drain(100);
            check(finished() && !running() && !animationFrames.size && Math.abs(pairSpacing()-before) > 0.1,
                'bounded Live moves the pair and then stops scheduling work');
            toggle(live,false);
            return frames;
        }
        const highThreshold = boundedFrames(100,90);
        const lowThreshold = boundedFrames(1,90);
        const limited = boundedFrames(1,10);
        check(highThreshold < lowThreshold && limited < lowThreshold,
            'higher stop speed or fewer allowed rounds ends bounded Live sooner');

        window.setTimeout = (callback,delay,...args) => {
            layoutTimers.set(++timerId,{callback,delay,args});
            return timerId;
        };
        window.clearTimeout = id => layoutTimers.delete(id);
        restorePair();
        toggle(live,true);
        check(!continuous.disabled && !continuous.checked, 'Live enables the continuous option');
        toggle(continuous,true);
        drain(limited+12);
        if (reducedMotion || document.hidden) {
            check(info.textContent.includes('Continuous layout paused.') && !animationFrames.size && !layoutTimers.size,
                'continuous layout pauses when motion must stop');
        } else {
            check(running() && info.textContent.includes('Continuous layout running') && layoutTimers.size === 1,
                'continuous Live remains active after the bounded warm-up');
            const warm = pairSpacing();
            for (let i=0; i<6; i++) {
                const [id,task] = layoutTimers.entries().next().value;
                check(task.delay >= 160 && !animationFrames.size, 'continuous layout waits between animation frames');
                layoutTimers.delete(id);
                time += task.delay;
                task.callback(...task.args);
                advance();
            }
            check(running() && Math.abs(pairSpacing()-warm) > 0.1,
                'paced continuous frames still move the pair after the configured round limit');
        }
        click(relayout);
        const continuousStopped = pairSpacing();
        advance();
        check(stopped() && !live.checked && continuous.disabled && !animationFrames.size && !layoutTimers.size &&
              pairSpacing() === continuousStopped, 'Stop cancels continuous frames and timers');
        click(byId('resetFilters'));
    } finally {
        window.requestAnimationFrame = requestFrame;
        window.cancelAnimationFrame = cancelFrame;
        window.setTimeout = setTimer;
        window.clearTimeout = clearTimer;
    }

    click(byId('unpinAll'));
    check(nodes.every(node => !node.classList.contains('pinned')), 'unpin all releases the pinned node');
}
"""

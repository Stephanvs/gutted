"""Probe node colors, selection by color and the viewer palette."""

PROBE = r"""
{
    const colorPicker = byId('nodeColor');
    const applyColor = byId('applyNodeColor');
    const resetColor = byId('resetNodeColor');
    const sameColor = byId('selectSameColor');
    const filter = byId('filterName');
    const clearSelection = byId('clearSelection');
    const frame = byId('viewport');
    const defaults = nodes.map(node => node.getAttribute('fill'));
    const amber = '#ffda80';
    const custom = '#4268ac';
    const rgb = hex => `rgb(${[1, 3, 5].map(start => parseInt(hex.slice(start, start + 2), 16)).join(', ')})`;
    const shape = node => node.querySelector(':scope > :is(rect, ellipse, path)');
    const swatches = id => [...byId(id).querySelectorAll('button[data-color]')];
    const recent = () => swatches('recentColors').map(button => button.dataset.color).join(',');
    function change(input, value) {
        input.value = value;
        input.dispatchEvent(new Event('input', {bubbles: true}));
    }
    function expectFills(expected, message) {
        const fills = nodes.map(node => node.getAttribute('fill'));
        check(fills.join() === expected.join(), `${message} (fills ${fills.join()})`);
    }
    function expectSelection(expected, message) {
        const chosen = nodes.filter(node => node.classList.contains('selected')).map(node => Number(node.dataset.node));
        check(chosen.join() === expected.join(), `${message} (selected ${chosen.join()})`);
    }

    check(applyColor.disabled && resetColor.disabled && sameColor.disabled && recent() === '',
        'node color actions require a selection and start with no recent colors');
    const preset = swatches('presetColors').find(button => button.dataset.color === amber);
    check(!!preset, 'Amber is available as a preset');
    click(nodes[0]);
    click(nodes[1], {shiftKey: true});
    check(!applyColor.disabled && sameColor.disabled, 'paint accepts multiple nodes and select by color needs one source');
    change(colorPicker, custom);
    click(preset);
    check(colorPicker.value === amber, 'the Amber preset sets the color picker');
    expectFills(defaults, 'choosing a preset alone leaves all backgrounds intact');
    click(applyColor);
    expectFills([amber, amber, ...defaults.slice(2)], 'applying Amber colors only Alpha and Beta');
    check(recent() === amber, 'the applied preset becomes a recent color');
    click(clearSelection);
    check([0, 1].every(index => getComputedStyle(shape(nodes[index])).fill === rgb(amber)),
        'both painted backgrounds remain visible after clearing selection');

    click(nodes[4]);
    change(colorPicker, custom);
    click(applyColor);
    check(recent() === `${custom},${amber}`, 'a custom color becomes the most recent color');
    click(nodes[3]);
    click(swatches('recentColors').find(button => button.dataset.color === amber));
    check(colorPicker.value === amber && nodes[3].getAttribute('fill') === defaults[3],
        'choosing a recent color sets the picker without repainting Delta');
    click(applyColor);
    expectFills([amber, amber, defaults[2], amber, custom], 'Delta can reuse a recent color');
    check(recent() === `${amber},${custom}`, 'reusing a recent color moves it to the front without duplication');

    click(nodes[1]);
    click(edges[1], {shiftKey: true});
    check(!sameColor.disabled && edges[1].classList.contains('selected'),
        'a single selected node can supply its color with an edge also selected');
    click(sameColor);
    expectSelection([0, 1, 3], 'select by color finds all nodes with the same background');
    check(edges.every(edge => !edge.classList.contains('selected')), 'select by color clears the old edge selection');

    click(nodes[1]);
    change(filter, 'beta');
    check(nodes[0].classList.contains('hidden') && nodes[3].classList.contains('hidden'),
        'name filtering hides the other two matching backgrounds');
    click(sameColor);
    expectSelection([1], 'select by color excludes filtered nodes');
    click(resetColor);
    expectFills([amber, defaults[1], defaults[2], amber, custom], 'reset restores Beta while preserving hidden colors');
    click(byId('resetFilters'));
    click(nodes[0]);
    click(sameColor);
    expectSelection([0, 3], 'restored visibility makes Alpha and Delta available to select by color');
    click(resetColor);
    expectFills([...defaults.slice(0, 4), custom], 'reset restores the original fills of several selected nodes');
    click(clearSelection);

    const palette = [
        ['edgeColor', '--edge', '#195c91'], ['highlightColor', '--highlight', '#925319'],
        ['selectionColor', '--selection', '#edacc0'], ['paperColor', '--paper', '#f4e3ba'],
    ];
    const variable = name => getComputedStyle(frame).getPropertyValue(name).trim();
    const originalPalette = palette.map(([id, name]) => [byId(id).value, variable(name)]);
    const edgePath = edges[0].querySelector('path');
    const originalStroke = getComputedStyle(edgePath).stroke;
    const originalPaper = getComputedStyle(frame).backgroundColor;
    for (const [id, name, value] of palette) {
        change(byId(id), value);
        check(variable(name) === value, `${id} changes the corresponding viewport color`);
    }
    check(getComputedStyle(edgePath).stroke === rgb('#195c91'), 'the edge override changes the rendered route');
    check(getComputedStyle(frame).backgroundColor === rgb('#f4e3ba'), 'the paper override changes the rendered background');
    edges[0].dispatchEvent(new PointerEvent('pointerover', {bubbles: true}));
    check(getComputedStyle(edgePath).stroke === rgb('#925319'), 'the highlighted edge uses the custom highlight color');
    edges[0].dispatchEvent(new PointerEvent('pointerout', {bubbles: true}));
    click(nodes[0]);
    check(getComputedStyle(shape(nodes[0])).fill === rgb('#edacc0'), 'a selected node uses the custom selection color');
    click(clearSelection);
    click(byId('resetGraphColors'));
    check(palette.every(([id, name], index) => byId(id).value === originalPalette[index][0] &&
          variable(name) === originalPalette[index][1]), 'reset restores the original palette and picker values');
    check(getComputedStyle(edgePath).stroke === originalStroke && getComputedStyle(frame).backgroundColor === originalPaper,
        'reset restores the rendered edge and paper colors');
    expectFills([...defaults.slice(0, 4), custom], 'resetting graph settings preserves the node paint');
}
"""

"""Verify exact selection tables and stepping through selected or marked ranges."""

CHECKS = r"""
{
    const dialog = el('address-selection'), table = el('address-selection-table');
    const control = name => el('address-selection-table-' + name);
    const source = control('source'), mode = control('mode'), boundary = control('boundary');
    const previous = control('previous'), next = control('next');
    const rows = () => all('#address-selection-table tbody tr');
    const hex = at => '0x' + at.toString(16);
    const bounds = pairs => pairs.map(pair => pair.map(hex).join('–')).join(', ');
    const retained = (expected, message) => {
        const actual = bounds(addressSelection.snapshot());
        check(actual === bounds(expected), message + ' (found ' + actual + ')');
    };
    const activeAddress = () => one('#assembly .active .Address[data-at]')?.dataset.at;
    function choose(field, value) {
        field.value = value;
        field.dispatchEvent(new Event('change', {bubbles:true}));
    }
    function open() {
        click('#address-selection-open');
        check(dialog.open, 'open address selection');
        if (!table.open) click('#address-selection-table summary');
    }
    function close() {
        click('#address-selection-close');
        check(!dialog.open, 'close address selection');
    }
    function exactRows(expected, message) {
        const actual = rows().map(row => Array.from(row.cells, cell => cell.textContent.trim()));
        check(JSON.stringify(actual) === JSON.stringify(expected), message + ' (found ' + JSON.stringify(actual) + ')');
    }
    function fits() {
        const bounds = dialog.getBoundingClientRect();
        return bounds.left >= 0 && bounds.right <= innerWidth+1 && dialog.scrollWidth <= dialog.clientWidth+1;
    }
    const selection = [
        [0x1001f41n, 0x1001f44n],
        [0x1001f55n, 0x1001f58n],
        [0x1002267n, 0x1002267n],
    ];
    const far = 0xfffffffffffffffdn, top = 0xffffffffffffffffn;
    click('[data-layout=assembly]');
    check(addressSelection.replace(selection), 'set three disjoint ranges across two exported functions');
    open();
    choose(source, 'selected');
    check(table.open && fits(), 'show the selection table within the viewport');
    exactRows([
        ['0x1001f41', '0x1001f44', '4'],
        ['0x1001f55', '0x1001f58', '4'],
        ['0x1002267', '0x1002267', '1'],
    ], 'show every range in order with inclusive endpoints and decimal byte counts');
    check(all('#address-selection-table th').map(cell => cell.textContent.trim()).join() === 'Start,End,Bytes',
        'name the range columns');
    retained(selection, 'listing the ranges preserves the selection');

    const partial = [[0x1001f42n, 0x1001f45n], [0x1001f56n, 0x1001f56n]];
    check(addressSelection.replace(partial), 'select parts of three instructions');
    choose(mode, 'items');
    exactRows([
        ['0x1001f41', '0x1001f43', '3'],
        ['0x1001f44', '0x1001f46', '3'],
        ['0x1001f55', '0x1001f57', '3'],
    ], 'list each intersecting instruction once with its whole inclusive extent');
    retained(partial, 'switching to items preserves the byte selection');
    control('select-starts').click();
    retained([[0x1001f41n, 0x1001f41n], [0x1001f44n, 0x1001f44n], [0x1001f55n, 0x1001f55n]],
        'select the exact instruction starts in item mode');
    choose(mode, 'ranges');
    check(addressSelection.replace(selection), 'restore the disjoint ranges for selecting boundaries');

    control('select-starts').click();
    retained(selection.map(([first]) => [first,first]), 'select only the first address of each range');
    check(addressSelection.replace(selection), 'restore the wide ranges for selecting ends');
    control('select-ends').click();
    retained(selection.map(([,last]) => [last,last]), 'select only the last address of each range');
    check(addressSelection.replace(selection), 'restore ranges for navigation');

    choose(boundary, 'start');
    await navigate(() => next.click());
    check(!dialog.open && activeAddress() === '0x1001f41', 'step forward to the first selected start');
    open();
    check(previous.disabled && !next.disabled, 'disable previous at the first start without wrapping');
    await navigate(() => next.click());
    check(!dialog.open && activeAddress() === '0x1001f55', 'advance beyond the current start');
    open();
    await navigate(() => next.click());
    check(!dialog.open && el('name').textContent === 'main' && activeAddress() === '0x1002267',
        'step into the next exported function at the selected address');
    open();
    check(next.disabled && !previous.disabled, 'disable next at the last start without wrapping');
    choose(boundary, 'end');
    await navigate(() => previous.click());
    check(!dialog.open && el('name').textContent === 'gcd' && activeAddress() === '0x1001f58',
        'step backward to the previous selected range end');
    retained(selection, 'stepping forward and backward preserves the selection');

    const marks = [[0x1001f55n, 0x1001f55n], [0x1001f57n, 0x1001f57n], [far, top]];
    open();
    check(addressSelection.replace(marks), 'set up two marked bytes in the same instruction and one outside the export');
    click('#address-marks summary');
    click('#address-marks-mark');
    check(addressSelection.replace(selection), 'restore the independent selection');
    choose(source, 'marked');
    const outside = rows().at(-1);
    check([...outside.cells].slice(0,2).every((cell, index) =>
        cell.textContent.trim().match(/^0x[0-9a-f]+/)?.[0] === hex(marks[2][index]) &&
        /outside this export/i.test(cell.textContent) && !cell.querySelector('a')) &&
        outside.cells[2].textContent.trim() === '3', 'show exact 64-bit bounds and byte count without dead links');
    await navigate(() => previous.click());
    check(!dialog.open && activeAddress() === '0x1001f55' && el('status').textContent.includes('0x1001f57'),
        'go to the exact marked end inside its covering instruction');
    open();
    previous.click();
    check(!dialog.open && activeAddress() === '0x1001f55' && el('status').textContent === '0x1001f55',
        'step backward between marked ends that share a listing row');
    open();
    next.click();
    check(!dialog.open && activeAddress() === '0x1001f55' && el('status').textContent.includes('0x1001f57'),
        'step forward between marked ends that share a listing row');
    open();
    const before = location.hash;
    next.click();
    check(dialog.open && location.hash === before && /outside|unavailable|export/i.test(control('status').textContent),
        'report that the next marked end is unavailable without changing the route');
    check(bounds(addressMarks.snapshot()) === bounds(marks), 'step through marks without changing their bounds');
    retained(selection, 'step through marks without changing the selection');

    const many = Array.from({length:52}, (_, index) => {
        const at = 0x20000000000001n + 4n * BigInt(index);
        return [at,at+1n];
    });
    check(addressSelection.replace(many), 'populate more than one page with disjoint high addresses');
    choose(source, 'selected');
    const pageRows = () => rows().map(row => [...row.cells].slice(0,2)
        .map(cell => cell.textContent.trim().match(/^0x[0-9a-f]+/)?.[0]).join('–')).join(', ');
    const backPage = () => one('#address-selection-table-paging button:first-child');
    const nextPage = () => one('#address-selection-table-paging button:last-child');
    check(rows().length === 50 && pageRows() === bounds(many.slice(0,50)) && backPage().disabled && !nextPage().disabled,
        'page the first fifty precise ranges in order');
    nextPage().click();
    check(rows().length === 2 && pageRows() === bounds(many.slice(50)) && !backPage().disabled && nextPage().disabled,
        'page the remaining ranges without repeating or rounding addresses');
    check(fits(), 'keep the paginated table within the viewport');
    backPage().click();
    check(pageRows() === bounds(many.slice(0,50)), 'return to the same precise first page');
    retained(many, 'paging preserves the selection');
    close();
}
"""

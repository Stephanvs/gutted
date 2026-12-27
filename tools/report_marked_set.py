"""Exercise marked address ranges and set operations in offline reports."""

CHECKS = r"""
{
    const dialog = el('address-selection'), details = el('address-marks');
    const length = el('address-selection-length');
    const mark = el('address-marks-mark'), add = el('address-marks-add'), subtract = el('address-marks-subtract');
    const restore = el('address-marks-select'), clearMarks = el('address-marks-clear');
    const markStatus = el('address-marks-status');
    const row = at => one(`#assembly .Address[data-at="${at}"]`).closest('.row');
    const ranges = selector => all(`${selector} li`).map(item => item.textContent.trim());
    const selected = () => ranges('#address-selection-ranges');
    const marked = () => ranges('#address-marks-ranges');
    const hasMark = at => row(at).classList.contains('address-marked');
    const hasSelection = at => row(at).classList.contains('address-selected');
    const first = '0x1001f41', middle = '0x1001f44', neutral = '0x1001f55', last = '0x1001f6d';

    function expect(actual, expected, message) {
        check(actual.join(', ') === expected.join(', '), `${message} (${actual.join(', ')})`);
    }
    function open() {
        el('address-selection-open').click();
        check(dialog.open, 'open the address selection dialog');
        if (!details.open) details.querySelector('summary').click();
    }
    function close() {
        el('address-selection-close').click();
    }
    function choose(at) {
        const target = row(at).querySelector('.Keyword') ?? row(at);
        target.dispatchEvent(new PointerEvent('click', {pointerType:'mouse',button:0,detail:1,bubbles:true,cancelable:true}));
    }
    function selectLength(bytes) {
        length.value = String(bytes);
        length.dispatchEvent(new Event('input',{bubbles:true}));
        el('address-selection-apply').click();
        check(length.getAttribute('aria-invalid') !== 'true', 'the range dialog accepts ' + bytes + ' bytes');
    }
    function paint(at) {
        const style = getComputedStyle(row(at));
        return [style.backgroundColor, style.boxShadow, style.borderLeftColor, style.borderLeftStyle].join('|');
    }

    click('[data-layout=assembly]');
    const unpainted = paint(middle);
    open();
    check(markStatus.textContent === 'No marked addresses.' && restore.disabled && clearMarks.disabled,
        'the marked set starts empty and has nothing to restore or clear');
    const bounds = dialog.getBoundingClientRect();
    check(bounds.left >= 0 && bounds.right <= innerWidth + 1 && dialog.scrollWidth <= dialog.clientWidth + 1,
        'marked address controls fit inside the viewport');
    close();

    choose(first);
    open();
    selectLength(9);
    const initial = ['0x1001f41–0x1001f49'];
    expect(selected(), initial, 'the selected range spans three instructions');
    const selectionPaint = paint(middle);
    mark.click();
    expect(marked(), initial, 'mark copies the active address selection');
    expect(selected(), initial, 'marking leaves the active selection intact');
    check(hasMark(middle) && hasSelection(middle) && markStatus.textContent === '1 marked range · 9 bytes',
        'a row can show both marks and selection and the status counts the bytes');
    el('address-selection-clear').click();
    expect(selected(), [], 'clear live selection independently of the marks');
    expect(marked(), initial, 'the marked range survives clearing the selection');
    close();
    const markedPaint = paint(middle);
    check(hasMark(middle) && !hasSelection(middle) && !hasMark(neutral) &&
          markedPaint !== unpainted && markedPaint !== selectionPaint,
        'mark-only rows keep visible paint distinct from selection paint');

    await navigate(() => { location.hash = '#' + entries.find(entry => entry.listing.name === 'main').listing.at; });
    check(el('name').textContent === 'main' && !one('#assembly .address-marked'),
        'the other function has no rows in the marked range');
    await navigate(() => { location.hash = '#0x1001f40'; });
    check(el('name').textContent === 'gcd' && hasMark(first) && !hasSelection(first),
        'returning to gcd restores marks without reviving selection');
    open();
    restore.click();
    expect(selected(), initial, 'restore copies the marked range into the active selection');
    expect(marked(), initial, 'restore also keeps the marked range');
    close();

    choose(last);
    open();
    selectLength(1);
    add.click();
    const withLast = [...initial, '0x1001f6d–0x1001f6d'];
    expect(marked(), withLast, 'adding the RET byte keeps a disjoint marked range');
    expect(selected(), [withLast[1]], 'adding to marks leaves the selection unchanged');
    check(hasMark(last) && !hasMark(neutral), 'the disjoint marks leave intervening instructions unmarked');
    close();

    choose(middle);
    open();
    selectLength(1);
    subtract.click();
    const split = ['0x1001f41–0x1001f43', '0x1001f45–0x1001f49', withLast[1]];
    expect(marked(), split, 'subtracting one interior byte splits a range without rounding to instruction boundaries');
    expect(selected(), ['0x1001f44–0x1001f44'], 'subtracting from marks leaves the chosen byte selected');
    check(hasMark(middle) && markStatus.textContent === '3 marked ranges · 9 bytes',
        'the partially marked MOV row stays highlighted and the byte total decreases');
    add.click();
    expect(marked(), withLast, 'adding the byte back joins both adjacent fragments');
    subtract.click();
    close();

    // The fixture has no listing row at the address-space ceiling. Supply the
    // cursor address only; the range dialog and mark actions handle real BigInts.
    const currentAddress = reportHistory.currentAddress;
    try {
        reportHistory.currentAddress = () => '0xfffffffffffffffe';
        open();
        selectLength(2);
        add.click();
        expect(marked(), [...split, '0xfffffffffffffffe–0xffffffffffffffff'], 'marks can include the last 64-bit address');
        close();
        reportHistory.currentAddress = () => '0xffffffffffffffff';
        open();
        selectLength(1);
        subtract.click();
        expect(marked(), [...split, '0xfffffffffffffffe–0xfffffffffffffffe'],
            'subtracting the last address leaves its predecessor and all lower marks');
        clearMarks.click();
        expect(marked(), [], 'clear removes every marked address');
        expect(selected(), ['0xffffffffffffffff–0xffffffffffffffff'], 'clearing marks leaves the active endpoint selected');
        check(markStatus.textContent === 'No marked addresses.' && restore.disabled && clearMarks.disabled,
            'empty marks disable restore and clear again');
        close();
    } finally {
        reportHistory.currentAddress = currentAddress;
    }
    check(!one('#assembly .address-marked'), 'clearing the set removes the listing highlights');
}
"""

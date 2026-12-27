"""Exercise exact address selections in the offline assembly listing."""

CHECKS = r"""
{
    const assembly = one('#assembly .code');
    const dialog = el('address-selection'), openRanges = el('address-selection-open');
    const end = el('address-selection-end'), length = el('address-selection-length');
    const apply = el('address-selection-apply'), add = el('address-selection-add');
    const status = el('address-selection-status');
    const area = at => one('#assembly .row .Address[data-at="' + at + '"]').closest('.row');

    function pointer(at,options={}) {
        const row = area(at), target = row.querySelector('.Keyword') ?? row;
        return !target.dispatchEvent(new PointerEvent('click',{
            pointerType:'mouse',button:0,detail:1,bubbles:true,cancelable:true,...options
        }));
    }
    function key(name,options={}) {
        return !assembly.dispatchEvent(new KeyboardEvent('keydown',{
            key:name,bubbles:true,cancelable:true,...options
        }));
    }
    function ranges(expected,message) {
        const actual = addressSelection.snapshot().map(pair => pair.map(value => '0x' + value.toString(16)).join('–'));
        check(actual.join(', ') === expected.join(', '), message + ' (found ' + actual.join(', ') + ')');
    }
    function marked(at) {
        return area(at).classList.contains('address-selected');
    }
    function input(field,value) {
        field.value = value;
        field.dispatchEvent(new Event('input',{bubbles:true}));
    }
    function fill(field,value) {
        input(field === end ? length : end,'');
        input(field,value);
    }
    function close() {
        el('address-selection-close').click();
        check(!dialog.open,'close the address selection dialog');
    }
    function refuse(field,value,expected) {
        fill(field,value);
        apply.click();
        check(dialog.open && field.getAttribute('aria-invalid') === 'true' && status.textContent.trim(),
            'give visible validation for ' + JSON.stringify(value));
        ranges(expected,'refused input preserves existing bounds');
    }

    click('[data-layout=assembly]');
    check(!dialog.open,'the range dialog starts closed');
    ranges([],'a new report starts with no selected addresses');
    pointer('0x1001f41');
    assembly.focus();
    check(key('ArrowDown',{shiftKey:true}), 'Shift+Down extends from the current instruction');
    ranges(['0x1001f41–0x1001f46'],'keyboard selection includes all bytes of both instructions');
    check(marked('0x1001f41') && marked('0x1001f44') && !marked('0x1001f47'),
        'highlight only assembly rows intersecting the keyboard range');

    press('s',true);
    const bounds = dialog.getBoundingClientRect();
    check(dialog.open && dialog.contains(document.activeElement) && bounds.left >= 0 && bounds.right <= innerWidth+1 &&
          dialog.scrollWidth <= dialog.clientWidth+1, 'Alt+S opens the focused range dialog within the viewport');
    check(all('#address-selection-ranges li').map(item => item.textContent).join() === '0x1001f41–0x1001f46',
        'the dialog shows the exact keyboard range');
    el('address-selection-clear').click();
    ranges([],'Clear removes the selected addresses');
    close();

    const initialHash = location.hash;
    pointer('0x1001f40');
    check(pointer('0x1001f44',{shiftKey:true}), 'Shift-click selects a range in the assembly listing');
    ranges(['0x1001f40–0x1001f46'],'pointer bounds start at PUSH and end at the last byte of MOV');
    check(pointer('0x1001f6d',{ctrlKey:true}) && pointer('0x1001f55',{metaKey:true}),
        'Ctrl-click and Cmd-click each add an instruction');
    ranges(['0x1001f40–0x1001f46','0x1001f55–0x1001f57','0x1001f6d–0x1001f6d'],
        'disjoint ranges stay in address order regardless of selection order');
    check(marked('0x1001f55') && marked('0x1001f6d') && !marked('0x1001f47') && !marked('0x1001f58') &&
          location.hash === initialHash, 'show both disjoint instructions without selecting intervening rows or navigating');

    pointer('0x1001f44');
    openRanges.click();
    fill(end,String(BigInt('0x1001f55')));
    add.click();
    ranges(['0x1001f40–0x1001f57','0x1001f6d–0x1001f6d'],
        'a decimal inclusive end joins both overlapping ranges and keeps the separate range');
    close();
    pointer('0x1001f58',{ctrlKey:true});
    ranges(['0x1001f40–0x1001f5a','0x1001f6d–0x1001f6d'],'touching ranges merge without a gap');
    pointer('0x1001f6d');
    assembly.focus();
    check(key('ArrowUp',{ctrlKey:true,shiftKey:true}), 'Ctrl+Shift+Up adds a backward keyboard range');
    ranges(['0x1001f40–0x1001f5a','0x1001f6c–0x1001f6d'],'backward extension includes POP and RET only');

    pointer('0x1001f55');
    openRanges.click();
    fill(length,'0x2');
    apply.click();
    const partial = ['0x1001f55–0x1001f56'];
    ranges(partial,'a byte length replaces the previous selection without expanding to an instruction');
    check(marked('0x1001f55') && !marked('0x1001f53') && !marked('0x1001f58'),
        'a partially selected instruction is highlighted');
    refuse(length,'0',partial);
    refuse(length,'-1',partial);
    refuse(length,'2x',partial);
    refuse(end,'0x1001f54',partial);
    close();

    await navigate(() => { location.hash = '#' + entries.find(e => e.listing.name === 'main').listing.at; });
    ranges(partial,'bounds persist when visiting another function');
    check(!one('#assembly .address-selected'),'the other function has no rows in the selected range');
    await navigate(() => { location.hash = '#0x1001f40'; });
    check(marked('0x1001f55'),'returning to gcd restores the selection highlight');

    const currentAddress = reportHistory.currentAddress;
    reportHistory.currentAddress = () => '0xfffffffffffffffe';
    try {
        openRanges.click();
        fill(length,'2');
        apply.click();
        const top = ['0xfffffffffffffffe–0xffffffffffffffff'];
        ranges(top,'a two-byte selection can reach the last 64-bit address');
        refuse(length,'3',top);
        refuse(end,'0x10000000000000000',top);
        el('address-selection-clear').click();
        ranges([],'clear removes the range at the address-space boundary');
        close();
    } finally {
        reportHistory.currentAddress = currentAddress;
    }
}
"""

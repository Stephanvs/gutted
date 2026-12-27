"""Verify function selection, listing complements and restore in offline reports."""

CHECKS = r"""
{
    const dialog = el('address-selection'), section = el('address-selection-sets');
    const restore = el('address-selection-restore'), cancel = el('address-selection-sets-cancel');
    const setsStatus = el('address-selection-sets-status');
    const gcd = [['0x1001f40','0x1001f6d']], main = [['0x10021a0','0x1002322']];
    // Independent byte extents from the control_flow-O0 listing. first_pair_with_sum and in_box touch.
    const exported = [
        ['0x1001d00','0x1001d43'], ['0x1001d50','0x1001e09'], ['0x1001e10','0x1001e99'],
        ['0x1001ea0','0x1001f37'], ...gcd, ['0x1001f70','0x1001fa0'], ['0x1001fb0','0x1002095'],
        ['0x10020a0','0x10020e4'], ['0x10020f0','0x100219d'], ...main,
    ];

    function expect(wanted,message) {
        const actual = addressSelection.snapshot().map(pair => pair.map(value => '0x' + value.toString(16)));
        check(JSON.stringify(actual) === JSON.stringify(wanted), message + ' (found ' + JSON.stringify(actual) + ')');
    }
    function openSets() {
        el('address-selection-open').click();
        if (!section.open) section.querySelector('summary').click();
        check(dialog.open && section.open,'open the selection commands');
    }
    function closeSets() {
        el('address-selection-close').click();
    }
    async function apply(name,wanted,message) {
        const button = el('address-selection-' + name);
        check(!button.disabled,'enable ' + name + ' for the test selection');
        button.click();
        for (let tries = 0; !cancel.hidden && tries < 120; tries++) await new Promise(resolve => setTimeout(resolve,5));
        check(cancel.hidden,'finish the ' + name + ' operation');
        expect(wanted,message);
    }
    function seed(pairs) {
        check(addressSelection.replace(pairs.map(pair => pair.map(BigInt))),'seed the requested address operands');
    }
    function marked(at) {
        return one('#assembly .row .Address[data-at="' + at + '"]').closest('.row').classList.contains('address-selected');
    }

    click('[data-layout=assembly]');
    openSets();
    check(restore.disabled,'Restore starts disabled before any selection');
    await apply('function',gcd,'select every byte of the current gcd listing');
    restore.click();
    expect([],'Restore can bring back the previous empty set');
    restore.click();
    expect(gcd,'Restore swaps back to the gcd range');

    await apply('all-functions',exported,'select all exported bodies and leave the padding between them unselected');
    check(all('#address-selection-ranges li').length === exported.length && dialog.scrollWidth <= dialog.clientWidth+1,
        'the range list shows each disjoint interval without horizontal overflow');
    restore.click();
    expect(gcd,'Restore brings back the prior function selection');
    el('address-selection-clear').click();
    expect([],'clear the current ranges');
    restore.click();
    expect(gcd,'Restore recovers a range removed by Clear');
    el('address-selection-all-functions').click();
    check(!cancel.hidden,'offer cancellation during a deferred scan');
    cancel.click();
    expect(gcd,'cancelling an export-wide scan keeps the previous range');
    closeSets();

    await navigate(() => { location.hash = '#0x10021a0'; });
    openSets();
    check(el('name').textContent === 'main','navigation installs the next listing before the dialog reopens');
    await apply('function',main,'select the current main listing after navigation');
    closeSets();
    await navigate(() => { location.hash = '#0x1001f40'; });
    openSets();

    const gap = ['0x1001f6e','0x1001f6f'];
    seed([['0x1001f57','0x1001f57'], gap, ['0x1002268','0x1002268']]);
    await apply('touched-functions',[...gcd,...main],
        'touching an interior instruction byte expands both functions and drops the gap-only addresses');
    seed([gap]);
    await apply('touched-functions',[gap],'a gap-only selection touches no exported function and stays intact');
    check(/no.*function/i.test(setsStatus.textContent),'explain why the gap-only selection did not expand');

    const inside = [['0x1001f40','0x1001f40'], ['0x1001f42','0x1001f45'], ['0x1001f6c','0x1001f6d']];
    const complement = [['0x1001f41','0x1001f41'], ['0x1001f46','0x1001f6b']];
    seed([...inside,...main]);
    await apply('invert',complement,'invert exact bytes within gcd and drop the unrelated main selection');
    check(!marked('0x1001f40') && marked('0x1001f41') && marked('0x1001f44') && !marked('0x1001f6c'),
        'the complement highlights partial MOV instructions and leaves the removed instructions unmarked');
    await apply('invert',inside,'invert again to recover precisely the bytes originally selected inside gcd');
    el('address-selection-clear').click();
    await apply('invert',gcd,'inverting an empty selection selects all current listing bytes');
    await apply('invert',[],'inverting the complete current listing clears the selection');
    restore.click();
    expect(gcd,'Restore also recovers the selection cleared by inversion');
    closeSets();
}
"""

"""Exercise the Columns dialog and typed result tables in offline reports."""

CHECKS = r"""
{
    const dialog = el('columns-dialog'), tableMode = el('columns-table'), apply = el('columns-apply');
    const status = el('columns-status'), query = el('query');
    const header = () => all('#functions .columns-header [data-column]');
    const links = () => all('#functions a.item');
    const cells = link => [...link.querySelectorAll(':scope > [data-column]')];
    const keys = items => items.map(item => item.dataset.column).join(',');
    const column = name => one(`#columns-list > [data-column="${name}"]`);
    const field = (name, control) => column(name).querySelector(`.column-${control}`);
    const rowFor = href => links().find(link => link.getAttribute('href') === href);
    const cell = (href, key) => cells(rowFor(href)).find(node => node.dataset.column === key);

    function open() {
        click('#columns');
        check(dialog.open && dialog.contains(document.activeElement), 'Columns opens a focused dialog');
    }
    function change(input, value) {
        input.value = value;
        input.dispatchEvent(new Event('change',{bubbles:true}));
    }
    function visible(name, show) {
        const checkbox = field(name,'visible');
        if (checkbox.checked !== show) checkbox.click();
    }
    function enableTable() {
        if (!tableMode.checked) tableMode.click();
    }
    function applyDraft() {
        check(!apply.disabled, 'the draft can be applied');
        apply.click();
        check(!dialog.open, 'Apply closes the dialog and updates the result view');
    }
    function expectTable(expected, message) {
        const headings = header(), rows = links();
        check(keys(headings) === expected && rows.length > 0 && rows.every(link => keys(cells(link)) === expected),
            `${message} (${keys(headings)})`);
        const bounds = node => node.getBoundingClientRect();
        check(cells(rows[0]).every((node,index) => {
            const heading = bounds(headings[index]), value = bounds(node);
            return Math.abs(heading.left - value.left) < 1 && Math.abs(heading.width - value.width) < 1;
        }), message + ' keeps the headers aligned with the body cells');
    }
    function expectInvalid(message) {
        check(apply.disabled && status.textContent.trim(), message + ' reports validation and disables Apply');
        apply.click();
        check(dialog.open, message + ' leaves the valid table intact');
    }
    function expectOriginalExport(value, message) {
        click('#share');
        change(el('share-scope'),'all');
        check(el('share-output').value.includes(value), message);
        click('#share-close');
    }

    const gcd = '#0x1001f40';
    check(!header().length && rowFor(gcd).textContent.includes('gcd'), 'Functions begins in the original result list');
    open();
    const bounds = dialog.getBoundingClientRect();
    check(bounds.left >= 0 && bounds.right <= innerWidth + 1 && dialog.scrollWidth <= dialog.clientWidth + 1,
        'column controls fit the viewport');
    check(!tableMode.checked && !field('name','format'), 'table view is opt-in and plain text has no typed format control');
    enableTable();
    visible('status',false);
    const up = field('at','up');
    up.focus();
    up.click();
    check(el('columns-list').firstElementChild.dataset.column === 'at' &&
          document.activeElement.closest('[data-column]')?.dataset.column === 'at',
        'move Address before Function and keep keyboard focus with it');
    change(field('at','width'),'3');
    expectInvalid('a width smaller than the minimum');
    change(field('at','width'),'20');
    change(field('at','align'),'center');
    change(field('at','format'),'decimal');
    applyDraft();
    expectTable('at,name','Functions applies ordering and visibility');
    check(cell(gcd,'at').textContent.trim() === BigInt('0x1001f40').toString() &&
          cell(gcd,'at').style.width === '20ch' && cell(gcd,'at').style.textAlign === 'center',
        'format the address as decimal with its chosen width and alignment');

    open();
    visible('at',false);
    visible('name',false);
    expectInvalid('an all-hidden table draft');
    click('#columns-cancel');
    expectTable('at,name','Cancel keeps the last valid visible columns');

    open();
    const address = field('at','format');
    address.add(new Option('Unsupported format','invalid-format'));
    change(address,'invalid-format');
    expectInvalid('an unsupported typed format');
    click('#columns-cancel');
    check(cell(gcd,'at').textContent.trim() === BigInt('0x1001f40').toString(), 'an invalid format preserves decimal display');

    open();
    const stale = column('at');
    stale.dataset.column = 'retired-column';
    stale.dispatchEvent(new Event('change',{bubbles:true}));
    expectInvalid('a stale column identifier');
    click('#columns-cancel');
    expectTable('at,name','rejecting a stale identifier preserves the rendered table');

    search('classify');
    const classified = links()[0].getAttribute('href');
    query.focus();
    await navigate(() => query.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true,cancelable:true})));
    check(el('name').textContent === 'classify' && location.hash === classified && /^#0x[0-9a-f]+$/.test(classified),
        'keyboard result navigation uses the original address while the cell displays decimal');
    search('');

    click('#strings');
    check(links().length > 1 && !header().length, 'Strings starts with its own list layout');
    const [high, low] = Array.from(new Map(views.strings.rows.map(item => [item.href,item])).values());
    high.storage = '0xffffffffffffffff';
    low.storage = '0x0';
    open();
    enableTable();
    for (const name of ['storage','name','site']) visible(name,false);
    change(field('text','width'),'22');
    change(field('text','align'),'center');
    applyDraft();
    expectTable('text','Strings supports one visible column');
    check(cell(high.href,'text').style.textAlign === 'center', 'center the one visible text column');
    open();
    visible('storage',true);
    field('storage','up').click();
    change(field('storage','width'),'24');
    change(field('storage','format'),'decimal');
    applyDraft();
    expectTable('storage,text','show Storage again and move it before Text');
    check(cell(high.href,'storage').textContent.trim() === '18446744073709551615' &&
          cell(low.href,'storage').textContent.trim() === '0' && cell(high.href,'storage').style.width === '24ch' &&
          high.storage === '0xffffffffffffffff' && low.storage === '0x0',
        'format both 64-bit address endpoints without changing the original values');
    expectOriginalExport('0xffffffffffffffff','sharing string results retains the original hexadecimal address');

    click('#imports');
    check(links().length > 2 && !header().length, 'Imports initially keeps its own list layout');
    const [first, second, missing] = Array.from(new Map(views.imports.rows.map(item => [item.symbol,item])).values());
    first.symbol.ordinal = '#0';
    second.symbol.ordinal = '#65535';
    check(missing.symbol.ordinal === '', 'fixture includes an import without an ordinal');
    open();
    enableTable();
    visible('version',false);
    field('ordinal','up').click();
    field('ordinal','up').click();
    change(field('ordinal','format'),'hex');
    change(field('ordinal','width'),'12');
    applyDraft();
    expectTable('symbol,library,name,site,ordinal,target','Imports applies its own table columns');
    check(cell(first.href,'ordinal').textContent.trim() === '0x0' && cell(second.href,'ordinal').textContent.trim() === '0xffff' &&
          cell(missing.href,'ordinal').textContent.trim() === '', 'hex ordinals preserve both endpoints and leave absent cells empty');
    open();
    visible('version',true);
    change(field('ordinal','format'),'decimal');
    applyDraft();
    expectTable('symbol,library,name,site,ordinal,target,version','show the Imports Version column again');
    check(cell(first.href,'ordinal').textContent.trim() === '0' && cell(second.href,'ordinal').textContent.trim() === '65535' &&
          cell(second.href,'ordinal').style.width === '12ch' && first.symbol.ordinal === '#0' && second.symbol.ordinal === '#65535',
        'switch ordinal format without losing the underlying value');
    expectOriginalExport('#65535','sharing imports retains the original ordinal notation');

    click('#names');
    expectTable('at,name','Functions retains its settings after visiting Strings and Imports');
    open();
    click('#columns-reset');
    click('#columns-cancel');
    expectTable('at,name','cancelling a reset retains the custom columns');
    open();
    visible('status',true);
    applyDraft();
    expectTable('at,name,status','show the Functions Status column again');
    open();
    click('#columns-reset');
    applyDraft();
    check(!header().length && rowFor(gcd).textContent.includes('0x1001f40'), 'applied reset restores the original Functions list and address display');
    click('#imports');
    expectTable('symbol,library,name,site,ordinal,target,version','resetting Functions leaves the Imports configuration intact');
}
"""

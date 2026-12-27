"""Check optional report columns against the listing and file mapping payload."""

CHECKS = r"""
{
    const raw = JSON.parse(el('data').textContent);
    const dialog = el('columns-dialog'), table = el('columns-table'), apply = el('columns-apply');
    const heading = () => all('#functions .columns-header [data-column]');
    const links = () => all('#functions a.item');
    const draft = key => one(`#columns-list > [data-column="${key}"]`);
    const extra = ['file','bytes','entry'];
    const rendered = (item,key) => item.querySelector(`:scope > [data-column="${key}"]`);
    const encoder = new TextEncoder(), decoder = new TextDecoder();
    const hex = number => '0x' + number.toString(16);
    const entriesByAddress = new Map(raw.functions.map(entry => [entry.listing.at, entry.listing.text]));

    function open() {
        click('#columns');
        check(dialog.open && dialog.contains(document.activeElement),'open the Columns dialog with keyboard focus');
    }
    function save() {
        check(!apply.disabled,'the optional column configuration is valid');
        apply.click();
        check(!dialog.open,'apply the optional columns');
    }
    function setValue(input,value) {
        input.value = value;
        input.dispatchEvent(new Event('change',{bubbles:true}));
    }
    function enable(keys) {
        open();
        check(!table.checked && keys.every(key => draft(key) && !draft(key).querySelector('.column-visible').checked),
            'computed fields are discoverable and hidden by default');
        check(keys.includes('entry') === !!draft('entry'),'the entry column appears only when the row is a use');
        const bounds = dialog.getBoundingClientRect();
        check(bounds.left >= 0 && bounds.right <= innerWidth + 1 && dialog.scrollWidth <= dialog.clientWidth + 1,
            'the extra Columns controls fit the viewport');
        table.click();
        save();
        check(heading().length && heading().every(cell => !extra.includes(cell.dataset.column)),
            'enabling table view alone leaves all computed columns hidden');
        open();
        for (const key of keys) draft(key).querySelector('.column-visible').click();
        save();
    }
    function offsetAt(site) {
        const at = BigInt(site);
        const range = raw.file_offsets.find(({start,last}) => BigInt(start) <= at && at <= BigInt(last));
        return range ? hex(BigInt(range.file) + at - BigInt(range.start)) : '';
    }
    function instructionAt(owner,site) {
        const listing = entriesByAddress.get(owner);
        const address = listing?.spans.find(span => span.ink === 'Address' && span.about?.Cover && span.at === site);
        if (!address) return '';
        // Read the byte token from the original listing line after its structured address.
        const tail = decoder.decode(encoder.encode(listing.text).subarray(address.to)).split('\n',1)[0];
        return /^[ \t]+((?:[\da-f]{2})+)(?=\s|$)/i.exec(tail)?.[1] ?? '';
    }
    function expectResults(keys,missing = '') {
        const extras = heading().map(cell => cell.dataset.column).filter(key => extra.includes(key));
        check(extras.join() === keys.join() && links().length > 0,'render the requested optional headers and result rows');
        let backed = 0, instructions = 0, uses = 0;
        for (const item of links()) {
            const href = item.getAttribute('href');
            const [owner,use] = href.slice(1).split('/');
            const site = use ?? owner;
            const original = {file:site === missing ? '' : offsetAt(site), bytes:instructionAt(owner,site), entry:owner};
            const actual = keys.map(key => rendered(item,key)?.textContent.trim());
            check(actual.every((value,index) => value === original[keys[index]]),
                `computed values for ${href} match the original data (${actual.join(', ')})`);
            backed += Number(!!original.file);
            instructions += Number(!!original.bytes);
            uses += Number(!!use && owner !== site);
        }
        check(backed > 0 && instructions > 0 && (!keys.includes('entry') || uses > 0),
            'the fixture has known offsets and instructions, and use rows differ from their enclosing entries');
        const first = links()[0];
        check(keys.every(key => {
            const head = heading().find(node => node.dataset.column === key).getBoundingClientRect();
            const body = rendered(first,key).getBoundingClientRect();
            return Math.abs(head.left-body.left) < 1 && Math.abs(head.width-body.width) < 1;
        }), 'optional cells stay aligned with their headers');
    }
    function omitFileByte(site) {
        const at = BigInt(site);
        const result = [];
        for (const range of raw.file_offsets) {
            const start = BigInt(range.start), last = BigInt(range.last);
            if (at < start || at > last) result.push(range);
            else {
                if (start < at) result.push({...range,last:hex(at-1n)});
                if (at < last) result.push({...range,start:hex(at+1n),file:hex(BigInt(range.file)+at+1n-start)});
            }
        }
        return result;
    }

    const functionKeys = ['file','bytes'];
    enable(functionKeys);
    expectResults(functionKeys);
    const missing = '0x1001f40';
    check(offsetAt(missing) && instructionAt(missing,missing),'the known function has an offset and instruction in the original fixture');
    const originalRanges = report.file_offsets;
    report.file_offsets = omitFileByte(missing);
    try {
        search('');
        expectResults(functionKeys,missing);
        const row = () => links().find(item => item.getAttribute('href') === '#' + missing);
        check(row().textContent.includes('gcd') && rendered(row(),'file').textContent === '' && rendered(row(),'bytes').textContent.trim(),
            'an unavailable file mapping leaves the function readable and preserves the instruction bytes');
        click('#sort');
        const [sortKey,direction] = one('#sort-rules > div').querySelectorAll('select');
        check(Array.from(sortKey.options).some(option => option.value === 'file'),'File offset is offered as a sort key');
        setValue(sortKey,'file');
        setValue(direction,'asc');
        click('#sort-apply');
        const offsets = links().map(item => rendered(item,'file').textContent.trim()).filter(Boolean).map(BigInt);
        check(offsets.length === links().length - 1 && offsets.every((value,index) => !index || offsets[index-1] <= value),
            'sort available file offsets numerically while keeping the unmapped row');
        check(row().getAttribute('href') === '#' + missing,'sorting a missing offset preserves the result link');
    } finally {
        report.file_offsets = originalRanges;
        search('');
    }

    const useKeys = ['file','bytes','entry'];
    click('#strings');
    enable(useKeys);
    expectResults(useKeys);
    click('#imports');
    enable(useKeys);
    expectResults(useKeys);
    click('#share');
    check(!all('#share-columns input').some(input => extra.includes(input.value)),
        'optional presentation columns do not change the original sharing fields');
    click('#share-close');

    open();
    draft('bytes').dataset.column = 'file';
    draft('file').dispatchEvent(new Event('change',{bubbles:true}));
    check(apply.disabled && el('columns-status').textContent.trim(),'reject duplicate optional column identifiers');
    click('#columns-cancel');
    expectResults(useKeys);

    open();
    click('#columns-reset');
    check(!table.checked && useKeys.every(key => !draft(key).querySelector('.column-visible').checked),
        'Reset restores list mode and hides every computed field in the draft');
    save();
    check(!heading().length && links().length > 0,'applying Reset restores the readable import list');
    click('#strings');
    expectResults(useKeys);
}
"""

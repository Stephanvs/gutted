"""Exercise F4 shortcut assignment from controls and the command palette."""

CHECKS = r"""
{
    const editor = el('shortcut-editor'), palette = el('commands-dialog'), paletteQuery = el('commands-query');
    const assembly = one('#assembly .code'), findBar = el('find-bar');
    const findControl = el('find-code'), sourceControl = one('[data-layout=source]');
    const findCommand = 'Find in current function', sourceCommand = 'Show pseudocode only';
    const assemblyCommand = 'Show assembly only';
    const split = () => !el('source').hidden && !el('assembly').hidden;

    function key(name, options = {}) {
        const event = new KeyboardEvent('keydown', {key:name, bubbles:true, cancelable:true, ...options});
        (document.activeElement ?? document).dispatchEvent(event);
        return event.defaultPrevented;
    }
    function point(target) {
        const box = target.getBoundingClientRect();
        const position = {clientX:box.left + box.width / 2, clientY:box.top + box.height / 2};
        for (const type of ['pointerover','pointermove']) {
            target.dispatchEvent(new PointerEvent(type,{bubbles:true,pointerType:'mouse',...position}));
        }
    }
    function assertTarget(command) {
        check(editor.open, 'F4 opens the shortcut editor for ' + command);
        const rows = all('#shortcut-commands .shortcut-row[data-command]').filter(row => !row.hidden);
        check(rows.length === 1 && rows[0].dataset.command === command,
            'the editor targets only ' + command + ' (found ' + rows.map(row => row.dataset.command).join(', ') + ')');
        return rows[0];
    }
    function assign(row, letter, modifiers) {
        row.querySelector('.shortcut-record').click();
        check(document.activeElement === el('shortcut-capture'), 'the selected command captures a chord');
        key(letter,modifiers);
        const save = el('shortcut-save');
        check(!save.disabled, 'the recorded chord can be assigned');
        save.click();
        click('#shortcut-close');
        check(!editor.open, 'close the editor after assigning the shortcut');
    }

    check(!editor.open && !palette.open && findBar.hidden && split(), 'start in the normal report view');
    assembly.focus();
    point(assembly);
    check(!key('F4') && !editor.open, 'F4 on the unrelated listing leaves the shortcut editor closed');

    findControl.click();
    const disabled = el('find-next');
    check(disabled.disabled && !findBar.hidden, 'the empty Find bar shows a disabled Next match command');
    point(disabled);
    check(!key('F4') && !editor.open, 'F4 ignores a hovered disabled command');
    click('#find-close');

    assembly.focus();
    point(findControl);
    check(document.activeElement === assembly, 'the pointer targets Find without moving keyboard focus');
    check(key('F4'), 'F4 handles the hovered command');
    const hovered = assertTarget(findCommand);
    check(findBar.hidden, 'targeting Find does not run the command');
    const bounds = editor.getBoundingClientRect();
    check(bounds.left >= 0 && bounds.right <= innerWidth + 1 && editor.scrollWidth <= editor.clientWidth + 1,
        'the targeted shortcut editor fits the viewport');
    assign(hovered,'y',{altKey:true});
    assembly.focus();
    key('f',{altKey:true});
    check(findBar.hidden, 'the original Find binding no longer runs');
    check(key('y',{altKey:true}) && !findBar.hidden && document.activeElement === el('find-text'),
        'the chord assigned from the hovered control opens and focuses Find');
    click('#find-close');

    point(findControl);
    sourceControl.focus();
    check(document.activeElement === sourceControl && key('F4'), 'F4 handles a keyboard-focused control');
    assertTarget(sourceCommand);
    check(split(), 'targeting the focused layout control leaves the split view intact');
    click('#shortcut-close');

    click('#commands');
    check(palette.open && document.activeElement === paletteQuery, 'open the command palette');
    paletteQuery.value = 'no such report command';
    paletteQuery.dispatchEvent(new Event('input',{bubbles:true}));
    check(!key('F4') && palette.open && !editor.open, 'F4 does not choose a stale command in an empty palette');
    paletteQuery.value = 'only';
    paletteQuery.dispatchEvent(new Event('input',{bubbles:true}));
    const items = all('#commands-list button[data-command]');
    check(items.length === 2 && items[0].dataset.command === sourceCommand && items[1].dataset.command === assemblyCommand,
        'the narrowed palette offers two distinct layout commands');
    key('ArrowDown');
    check(paletteQuery.getAttribute('aria-activedescendant') === items[1].id && items[1].getAttribute('aria-selected') === 'true',
        'keyboard navigation highlights the assembly-only command');
    check(key('F4') && !palette.open, 'F4 transfers the active palette entry to the shortcut editor');
    const active = assertTarget(assemblyCommand);
    check(split(), 'targeting a palette entry does not run it');
    assign(active,'Y',{ctrlKey:true,shiftKey:true});
    assembly.focus();
    check(key('Y',{ctrlKey:true,shiftKey:true}) && el('source').hidden && !el('assembly').hidden,
        'the chord assigned from the palette switches the report to assembly only');
}
"""

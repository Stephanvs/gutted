"""Check shortcut recording, conflicts, dispatch, and restoration across reloads."""

CHECKS = r"""
const editor = el('shortcut-editor'), editorSearch = el('shortcut-search'), commands = el('shortcut-commands');
const recording = el('shortcut-recording'), capture = el('shortcut-capture'), save = el('shortcut-save');
const conflict = el('shortcut-conflict'), palette = el('commands-dialog'), paletteSearch = el('commands-query');
const commandFind = 'Find in current function', callTree = 'Call tree', previous = 'Previous result';
const assembler = one('#assembly .code'), storageKey = 'gutted.shortcuts.v1';
const phaseKey = 'gutted.test.shortcut-reopen:' + location.pathname;
const reloaded = sessionStorage.getItem(phaseKey) === 'restore';
const stored = () => JSON.parse(localStorage.getItem(storageKey));
const visibleRows = () => all('#shortcut-commands .shortcut-row').filter(row => row.getClientRects().length);
const isRecording = () => recording.getClientRects().length > 0;
const findOpen = () => !el('find-bar').hidden;
function type(field,value) {
    field.value = value;
    field.dispatchEvent(new Event('input',{bubbles:true}));
}
function key(target,key,modifiers={}) {
    const event = new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true,...modifiers});
    target.dispatchEvent(event);
    return event;
}
function row(label) {
    type(editorSearch,label);
    const result = visibleRows().find(item => item.dataset.command === label);
    check(!!result,'find the shortcut for ' + label);
    return result;
}
function binding(label) {
    return row(label).querySelector('.shortcut-key').textContent.trim();
}
function action(label,name) {
    const button = row(label).querySelector('.shortcut-' + name);
    check(button && !button.disabled,'can ' + name + ' the shortcut for ' + label);
    button.click();
}
function paletteCommand(label) {
    type(paletteSearch,label);
    const item = all('#commands-list button').find(button => button.firstChild.textContent.trim() === label);
    check(!!item,'find ' + label + ' in the command palette');
    return item;
}
function openEditor() {
    key(assembler,'p',{altKey:true});
    check(palette.open,'the fixed Alt+P shortcut opens the command palette');
    paletteCommand('Keyboard shortcuts').click();
    check(editor.open && !palette.open && document.activeElement === editorSearch,
          'Keyboard shortcuts opens the editor and focuses its search');
}
function record(label,name,modifiers={}) {
    action(label,'record');
    check(isRecording() && document.activeElement === capture,'start recording in the capture control');
    return key(capture,name,modifiers);
}
function expectPalette(newFind, newCalls) {
    key(assembler,'p',{altKey:true});
    check(palette.open,'open the palette to inspect active shortcuts');
    const displayed = label => paletteCommand(label).querySelector('kbd')?.textContent.trim() || '';
    check(displayed(commandFind) === newFind && displayed(callTree) === newCalls,
          'the command palette shows the current Find and Call tree bindings');
    click('#commands-close');
}

openEditor();
if (!reloaded) {
    if (stored()) click('#shortcut-reset-all');
    check(editor.scrollWidth <= editor.clientWidth && commands.scrollWidth <= commands.clientWidth &&
          el('shortcut-close').getBoundingClientRect().bottom <= innerHeight,
          'editor rows and the close control fit the viewport');
    type(editorSearch,'fInD iN cUrReNt fUnCtIoN');
    check(visibleRows().length === 1 && visibleRows()[0].dataset.command === commandFind &&
          visibleRows()[0].querySelector('.shortcut-key').textContent.trim() === 'Alt+F',
          'case-insensitive search shows the matching command and default binding');
    type(editorSearch,'alt+l');
    check(visibleRows().some(item => item.dataset.command === callTree), 'search can find a command by its shortcut');
    type(editorSearch,'no command matches this text');
    check(!visibleRows().length,'a search with no match shows no command rows');

    const print = row('Print listing');
    check(print.querySelector('.shortcut-key').textContent.trim() === 'Ctrl+P' && /fixed/i.test(print.textContent) &&
          ['record','clear','reset'].every(name => print.querySelector('.shortcut-' + name)?.disabled),
          'the fixed Print shortcut is visible and cannot be changed');
    record(commandFind,'p',{altKey:true});
    check(save.disabled && editor.open && !palette.open && el('shortcut-status').textContent.trim() && !stored(),
          'recording refuses the reserved palette shortcut without dispatching it');
    key(capture,'Escape');
    check(editor.open && !isRecording() && binding(commandFind) === 'Alt+F',
          'Escape cancels recording and leaves the editor and original binding open');

    record(commandFind,'l',{altKey:true});
    check(!save.disabled && save.textContent.trim() === 'Replace' && conflict.textContent.includes(callTree) &&
          recording.scrollWidth <= recording.clientWidth && !stored(),
          'recording identifies the conflict and fits the explicit replacement controls');
    click('#shortcut-cancel');
    check(!isRecording() && binding(commandFind) === 'Alt+F' && binding(callTree) === 'Alt+L' && !stored(),
          'cancelling a conflict keeps both existing bindings');
    record(commandFind,'l',{altKey:true});
    click('#shortcut-save');
    check(!isRecording() && binding(commandFind) === 'Alt+L' && binding(callTree) === 'Unassigned' &&
          stored()[commandFind] === 'Alt+L' && stored()[callTree] === '',
          'explicit replacement transfers the binding and persists both overrides');

    check(binding(previous) === 'K','the editor still shows Previous result while navigation is unavailable');
    action(previous,'clear');
    check(binding(previous) === 'Unassigned' && stored()[previous] === '', 'clear a binding and remember the unassignment');
    action(previous,'reset');
    check(binding(previous) === 'K' && !(previous in stored()), 'reset one binding without resetting other changes');
    record(previous,'y');
    check(!save.disabled && save.textContent.trim() === 'Assign','record an unused key without a conflict');
    click('#shortcut-save');
    check(binding(previous) === 'Y' && stored()[previous] === 'Y','assign and persist the recorded key');
    click('#shortcut-close');

    expectPalette('Alt+L','');
    await Promise.resolve();
    const finder = el('find-code'), calls = el('calls');
    check(finder.getAttribute('aria-keyshortcuts') === 'Alt+L' && finder.title.includes('Alt+L') &&
          !finder.title.includes('Alt+F') && !calls.hasAttribute('aria-keyshortcuts') && !calls.title.includes('Alt+L'),
          'show the new shortcut only on its new control and remove both stale hints');
    click('#settings');
    click('#settings-tooltips');
    check(!finder.title && finder.getAttribute('aria-keyshortcuts') === 'Alt+L',
          'suppress pointer tips without removing the accessible key assignment');
    click('#settings-cancel');
    check(finder.title.split('Alt+L').length === 2 && !finder.title.includes('Alt+F'),
          'restore just one copy of the active shortcut in hover text');
    const initialHash = location.hash;
    check(el('prev').disabled && !key(assembler,'y').defaultPrevented && location.hash === initialHash,
          'a bound but disabled command cannot take the key or change the location');
    check(!findOpen() && !key(assembler,'f',{altKey:true}).defaultPrevented && !findOpen(),
          'the replaced Find binding no longer dispatches');
    check(key(assembler,'l',{altKey:true}).defaultPrevented && findOpen() && el('calls-panel').hidden,
          'the new binding opens Find instead of the former Call tree action');
    click('#find-close');

    await navigate(() => click('#next'));
    const nextHash = location.hash;
    check(!el('prev').disabled,'Previous result becomes available on the second result');
    el('query').focus();
    check(!key(el('query'),'y').defaultPrevented && location.hash === nextHash,
          'typing a bound letter into a search input cannot navigate');
    check(!key(assembler,'y',{isComposing:true}).defaultPrevented && location.hash === nextHash,
          'a composing key event cannot dispatch a shortcut');
    click('#settings');
    check(el('settings-dialog').open && !key(el('settings-cancel'),'y').defaultPrevented && location.hash === nextHash,
          'a modal dialog protects its controls from report shortcuts');
    click('#settings-cancel');
    await navigate(() => {
        check(key(assembler,'y').defaultPrevented,'the available command consumes its assigned key');
    });
    check(el('name').textContent === 'gcd','the assigned key navigates to the previous result');

    sessionStorage.setItem(phaseKey,'restore');
    document.body.dataset.result = 'Reload did not restore the shortcut editor probe';
    location.reload();
    return;
}

check(binding(commandFind) === 'Alt+L' && binding(callTree) === 'Unassigned' && binding(previous) === 'Y',
      'reload restores assigned and explicitly cleared bindings');
click('#shortcut-close');
expectPalette('Alt+L','');
check(key(assembler,'l',{altKey:true}).defaultPrevented && findOpen(), 'the restored binding still dispatches after reload');
click('#find-close');
openEditor();
click('#shortcut-reset-all');
check(binding(commandFind) === 'Alt+F' && binding(callTree) === 'Alt+L' && binding(previous) === 'K' && !stored(),
      'reset all restores the defaults and removes the persisted overrides');
click('#shortcut-close');
expectPalette('Alt+F','Alt+L');
await Promise.resolve();
check(el('find-code').title.includes('Alt+F') && !el('find-code').title.includes('Alt+L') &&
      el('calls').getAttribute('aria-keyshortcuts') === 'Alt+L', 'reset restores the original metadata');
check(key(assembler,'f',{altKey:true}).defaultPrevented && findOpen(), 'the default Find shortcut dispatches again');
click('#find-close');
check(key(assembler,'l',{altKey:true}).defaultPrevented && !el('calls-panel').hidden && !findOpen(),
      'the default Call tree shortcut dispatches again');
click('#calls-close');
sessionStorage.removeItem(phaseKey);
"""

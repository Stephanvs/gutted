"""Verify keyboard operation and focus across offline report views and dialogs."""

FIXTURE = "paged"

CHECKS = r"""
const query = el('query'), results = el('functions');
const source = one('#source .code'), assembly = one('#assembly .code');
const palette = el('commands-dialog'), paletteQuery = el('commands-query');
const items = () => all('#functions a.item');
const focused = () => document.activeElement;
const site = () => focused().matches('#functions a.item') ? focused().hash.split('/')[1] : undefined;
const ctrl = {ctrlKey:true};
const alt = {altKey:true};
function key(name, modifiers = {}) {
    return !focused().dispatchEvent(new KeyboardEvent('keydown', {
        key:name, bubbles:true, cancelable:true, ...modifiers
    }));
}
function activate(name = 'Enter') {
    // Synthetic keyboard events have no browser default action. Supply the
    // native activation only for a focused, enabled link, button, or checkbox.
    const node = focused();
    if (key(name)) return;
    const control = node.matches('button:enabled') ||
        (name === 'Enter' && node.matches('a[href]')) ||
        (name === ' ' && node.matches('input[type=checkbox]:enabled'));
    if (control) node.click();
}
function focusControl(node) {
    check(node?.tabIndex >= 0 && !node.disabled, (node?.id || node?.title) + ' is in the tab sequence');
    node.focus();
    check(focused() === node, 'focus ' + (node.id || node.title));
}
function write(field, value) {
    check(focused() === field, 'type into the focused ' + field.id);
    field.value = value;
    field.dispatchEvent(new InputEvent('input',{bubbles:true}));
}
function commandSearch(label) {
    check(key('p', alt) && palette.open && focused() === paletteQuery, 'open Commands from the keyboard');
    write(paletteQuery,label);
}
function command(label) {
    commandSearch(label);
    check(one('#commands-list [aria-selected=true]')?.dataset.command === label, 'find ' + label + ' in Commands');
    activate();
    check(!palette.open, 'run ' + label + ' with Enter');
}
function exposed(node, view = node) {
    const rect = node.getBoundingClientRect(), bounds = view.getBoundingClientRect();
    return rect.width > 0 && rect.height > 0 && rect.bottom > Math.max(0,bounds.top) &&
        rect.top < Math.min(innerHeight,bounds.bottom) && rect.right > Math.max(0,bounds.left) &&
        rect.left < Math.min(innerWidth,bounds.right);
}
function resultAt(address, description) {
    check(site() === address && focused().isConnected && exposed(focused(),results), description);
}
const first = '0x1001f40', second = '0x1001f41', last = '0x1001fa4';

command('Browse imports');
check(el('imports').getAttribute('aria-pressed') === 'true' && items().length === 100,
    'switch to the first page of the import results');
focusControl(el('imports'));
check(key('ArrowLeft') && focused() === el('strings') && el('imports').getAttribute('aria-pressed') === 'true',
    'arrows inside the Browse by group move focus without switching the result list');
check(key('ArrowRight') && focused() === el('imports'), 'reverse focus movement within the Browse by group');
check(key('1',alt), 'use Alt+1 to reach the results panel');
resultAt(first,'focus is on the first visible result');
const initialHash = location.hash;
check(key('ArrowDown'), 'move forward in the result list with an arrow');
resultAt(second,'ArrowDown places focus on the next import');
check(key('ArrowUp') && !key('Tab') && location.hash === initialHash,
    'move through results without navigating or capturing Tab');
resultAt(first,'ArrowUp restores the previous focused import');
check(key('PageDown') && items().length === 1 && location.hash === initialHash,
    'PageDown moves focus across the result page boundary without opening a listing');
resultAt(last,'focus the only row on the final page');
check(key('PageUp') && items().length === 100, 'PageUp returns to the first result page');
resultAt(first,'focus remains visible after replacing the result rows');

focusControl(one('#functions .paging button:last-child'));
activate();
check(items().length === 1, 'activate the enabled result pager from the keyboard');
resultAt(last,'replacing the activated pager hands focus to the new page');
check(one('#functions .paging button:last-child').disabled, 'disable the unavailable forward page');
focusControl(one('#functions .paging button:first-child'));
activate();
resultAt(first,'keyboard paging backward also leaves focus on a result');
check(key('End') && items().length === 1, 'End reaches the final result across pages');
resultAt(last,'End makes the final import visible');
check(key('Home') && items().length === 100, 'Home reaches the initial result across pages');
resultAt(first,'Home makes the first import visible');
check(key('End'), 'reach the last result before opening it');
await navigate(() => activate());
check(location.hash.split('/')[1] === last && focused().getAttribute('aria-current') === 'location',
    'Enter opens the focused import and identifies it as current');
resultAt(last,'retain the activated result through navigation and re-render');

command('Choose result columns');
const tableDialog = el('columns-dialog'), tableToggle = el('columns-table');
check(tableDialog.open && focused() === tableToggle && !tableToggle.checked,
    'open column controls and focus the table-view toggle');
activate(' ');
check(tableToggle.checked, 'Space toggles table view');
focusControl(el('columns-apply'));
activate();
check(!tableDialog.open && results.dataset.table === 'imports' && one('#functions .columns-header'),
    'apply the import table layout with the keyboard');
resultAt(last,'retain the selected import as a visible focus target in table view');
check(key('ArrowRight'), 'move across the focused table row with a horizontal arrow');
const column = one('#functions [data-column-focus]');
check(column?.closest('a') === focused() && key('ArrowRight') && one('#functions [data-column-focus]') !== column,
    'move the column indicator while the row link retains focus');
check(key('ArrowLeft') && one('#functions [data-column-focus]') === column && site() === last,
    'reverse the table movement without opening a different result');

command('Filter options and column rules');
const filterDialog = el('filter-dialog'), filterQuery = el('filter-search');
check(filterDialog.open && filterDialog.contains(focused()), 'enter the filter dialog from the result table');
focusControl(filterQuery);
write(filterQuery,'keyboard-no-match');
activate();
check(!filterDialog.open && !items().length && focused() === query && exposed(query),
    'applying an empty filter leaves focus on the visible quick filter');
check(el('prev').disabled && el('next').disabled && el('share').disabled,
    'disable navigation and export actions for an empty result set');
const before = location.hash;
check(key('2',alt) && focused() === source, 'move from empty results to the source by keyboard');
check(!key('j') && location.hash === before, 'a disabled Next result shortcut cannot change the listing');
commandSearch('Next result');
activate();
check(palette.open && !one('#commands-list button') && location.hash === before,
    'the palette cannot run the disabled navigation command');
focusControl(el('commands-close'));
activate();
check(!palette.open && focused() === source, 'closing the palette returns focus to the pane that opened it');
check(key('1',alt) && focused() === query && exposed(query), 'return to the visible quick filter when no result exists');
check(key('Escape') && query.value === '' && focused() === query && items().length > 0,
    'Escape clears the quick filter and keeps focus ready for another search');
write(query,second);
check(items().length === 1 && focused() === query, 'restoring one result retains focus in the quick filter');
await navigate(() => activate());
resultAt(second,'Enter from the quick filter opens the result and leaves focus on its link');

command('Show pseudocode only');
check(el('assembly').hidden && key('2',alt) && focused() === source, 'reach the visible source in single-pane view');
check(key('F6') && focused() === one('#functions [aria-current=location]'), 'skip hidden assembly when cycling panes');
check(key('F6',{shiftKey:true}) && focused() === source, 'reverse the pane cycle without trapping focus in results');
check(key('Home',ctrl) && el('status').textContent.startsWith('Line 1 · Column 1'), 'start at the first source character');
const declaration = one('#source .row[data-line="1"]').textContent;
const nameColumn = declaration.indexOf('gcd(') + 1;
check(nameColumn > 1 && key('ArrowRight',ctrl) &&
    el('status').textContent.startsWith(`Line 1 · Column ${nameColumn} ·`) && focused() === source,
    'Ctrl+Right advances to the function name without moving focus out of code');
check(key('ArrowLeft',ctrl) && el('status').textContent.startsWith('Line 1 · Column 1 ·'),
    'Ctrl+Left returns to the preceding word');
check(key('ArrowDown') && el('status').textContent.startsWith('Line 2 · Column 1'),
    'plain arrow movement is still available');
check(key('Home',ctrl) && key('End') && key('Enter') && !el('pair').hidden &&
    one('#source .picked')?.textContent === '{' && focused() === source,
    'Enter on the code cursor selects the opening bracket without taking focus away');
check(key('3',alt) && focused() === assembly && !el('assembly').hidden,
    'the direct assembly shortcut reveals and focuses the other pane');

command('Settings');
const settings = el('settings-dialog'), settingsQuery = el('settings-query');
check(settings.open && focused() === settingsQuery && !key('Tab') && !key('F6'),
    'the settings dialog owns focus and leaves Tab to native dialog navigation');
write(settingsQuery,'scroll margin');
const margin = el('settings-scroll-margin');
focusControl(margin);
margin.value = '2';
margin.dispatchEvent(new Event('change',{bubbles:true}));
focusControl(el('settings-apply'));
activate();
check(!settings.open && focused() === assembly && exposed(assembly),
    'apply the setting and return focus to visible assembly');
command('Settings');
write(settingsQuery,'scroll margin');
check(margin.value === '2', 'reopening settings shows the applied value');
focusControl(el('settings-cancel'));
activate();
check(!settings.open && focused() === assembly, 'cancel leaves focus on the invoking pane');
check(key('F1') && el('help-dialog').open && key('Escape') && !el('help-dialog').open && focused() === assembly,
    'open and leave help with the keyboard and restore focus');

const longListing = Array.from({length:401}, (_, index) => 'Instruction ' + (index + 1)).join('\n');
panes[1] = pane('assembly',{text:longListing, spans:[]},'');
focusControl(one('#assembly .paging button:last-child'));
activate();
check(one('#assembly .row')?.dataset.line === '401' && focused() === assembly && exposed(assembly),
    'paging through a long listing returns focus to the visible code pane');
focusControl(one('#assembly .paging button:first-child'));
activate();
check(one('#assembly .row')?.dataset.line === '1' && focused() === assembly,
    'paging back exposes the first page and keeps the code pane focused');
"""

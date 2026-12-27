"""Verify custom command toolbars in desktop and narrow offline reports."""

CHECKS = r"""
const palette = el('commands-dialog'), paletteQuery = el('commands-query');
const dialog = el('toolbars-dialog'), strip = el('report-toolbar-strip');
const nameField = el('toolbar-name'), commandField = el('toolbar-command');
const toolbarStatus = el('toolbar-status');
const focused = () => document.activeElement;
const label = node => node.getAttribute('aria-label') || node.textContent.trim();
const button = (root, name) => Array.from(root.querySelectorAll('button')).find(node => label(node) === name);
const bars = () => Array.from(strip.querySelectorAll('nav'));
const bar = name => bars().find(node => label(node) === name);
const order = name => Array.from(bar(name).querySelectorAll('button'), label).join('|');
const exposed = node => node?.getClientRects().length > 0;
const refresh = () => new Promise(resolve => setTimeout(resolve,0));

function key(name, modifiers = {}) {
    return !focused().dispatchEvent(new KeyboardEvent('keydown', {
        key:name, bubbles:true, cancelable:true, ...modifiers
    }));
}

function focusControl(node) {
    check(node && node.tabIndex >= 0 && !node.disabled && exposed(node), 'control is reachable by keyboard');
    node.focus();
    check(focused() === node, 'control takes focus');
}

function activate(node, name = 'Enter') {
    focusControl(node);
    // Synthetic events do not perform native button or checkbox activation.
    if (!key(name)) node.click();
}

function dialogButton(name) {
    const node = button(dialog, name);
    check(node && !node.disabled, name + ' is available in the editor');
    return node;
}

function write(field, value) {
    field.value = value;
    field.dispatchEvent(new Event('input',{bubbles:true}));
}

function openEditor() {
    check(key('p',{altKey:true}) && palette.open && focused() === paletteQuery,
        'Alt+P opens Commands and focuses its search');
    write(paletteQuery,'Toolbars');
    check(one('#commands-list [aria-selected=true]')?.dataset.command === 'Toolbars',
        'Toolbars is discoverable in Commands');
    check(key('Enter') && !palette.open && dialog.open && dialog.contains(focused()),
        'Enter opens the toolbar editor and moves focus into it');
    const rect = dialog.getBoundingClientRect();
    check(rect.left >= 0 && rect.top >= 0 && rect.right <= innerWidth && rect.bottom <= innerHeight,
        'toolbar editor stays inside the viewport');
}

function selectToolbar(name) {
    dialogButton('Edit ' + name).click();
}

function addToolbar(name) {
    focusControl(nameField);
    write(nameField,name);
    activate(dialogButton('Add toolbar'));
}

function addButton(name) {
    const option = Array.from(commandField.options).find(node => node.value === name);
    check(option && !option.disabled, name + ' is offered by the command picker');
    focusControl(commandField);
    commandField.value = option.value;
    commandField.dispatchEvent(new Event('change',{bubbles:true}));
    activate(dialogButton('Add button'));
}

function visibility(name) {
    return Array.from(dialog.querySelectorAll('input[type=checkbox]')).find(node =>
        node.getAttribute('aria-label') === 'Show ' + name ||
        Array.from(node.labels ?? []).some(text => text.textContent.trim() === 'Show ' + name));
}

const find = 'Find in current function', next = 'Next text match', filter = 'Filter results';
check(!bars().some(exposed), 'the report starts with no custom toolbar');
focusControl(el('commands'));
openEditor();
addToolbar('Search tools');
selectToolbar('Search tools');
addButton(find);
addButton(next);
check(order('Search tools') === [find,next].join('|'), 'append two commands in the selected order');
addButton(next);
check(toolbarStatus.getAttribute('role') === 'status' && /already|duplicate/i.test(toolbarStatus.textContent) &&
    order('Search tools') === [find,next].join('|'), 'announce a duplicate command and keep the original button order');
activate(dialogButton('Move ' + next + ' up'));
check(order('Search tools') === [next,find].join('|'), 'move a command up');
activate(dialogButton('Move ' + next + ' down'));
check(order('Search tools') === [find,next].join('|'), 'move a command back down');
activate(dialogButton('Move ' + next + ' up'));

addToolbar('Review tools');
selectToolbar('Review tools');
addButton(filter);
check(order('Review tools') === filter && order('Search tools') === [next,find].join('|'),
    'edits stay with the selected toolbar');
addToolbar('Review tools');
check(/already|duplicate/i.test(toolbarStatus.textContent) && bars().length === 2 &&
    order('Review tools') === filter, 'announce a duplicate name without replacing the existing toolbar');
activate(dialogButton('Close'));
check(!dialog.open && exposed(bar('Search tools')) && exposed(bar('Review tools')),
    'both configured toolbars are visible after closing the editor');
for (const node of strip.querySelectorAll('nav button')) {
    const rect = node.getBoundingClientRect();
    check(rect.width > 0 && rect.left >= 0 && rect.right <= innerWidth,
        label(node) + ' fits horizontally in the current viewport');
}

check(button(bar('Search tools'),next).disabled, 'Next text match is disabled with Find closed');
activate(button(bar('Search tools'),find));
const findText = el('find-text'), findCount = el('find-count');
check(exposed(findText) && focused() === findText, 'a toolbar button runs the live Find command');
write(findText,'a');
await refresh();
const matchCount = findCount.textContent.match(/^1 \/ (\d+)/)?.[1];
check(Number(matchCount) > 1 && !button(bar('Search tools'),next).disabled,
    'finding multiple matches enables Next text match');
activate(button(bar('Search tools'),next));
check(findCount.textContent.startsWith('2 / '), 'the newly enabled toolbar command advances the match');
write(findText,'__no_toolbar_probe_match__');
await refresh();
check(button(bar('Search tools'),next).disabled && findCount.textContent === 'No matches',
    'a command becomes unavailable again when its report state changes');
click('#find-close');
activate(button(bar('Review tools'),filter));
check(focused() === el('query'), 'a command on the other toolbar focuses the result filter');

openEditor();
check(visibility('Search tools')?.checked && visibility('Review tools')?.checked,
    'the editor reflects current toolbar visibility');
activate(visibility('Search tools'),' ');
check(!exposed(bar('Search tools')) && exposed(bar('Review tools')), 'hide one toolbar independently');
activate(visibility('Search tools'),' ');
check(exposed(bar('Search tools')), 'show the same toolbar with its buttons');
activate(dialogButton('Hide all'));
check(!bars().some(exposed) && !visibility('Search tools').checked && !visibility('Review tools').checked,
    'Hide all updates both the report and the editor');
activate(dialogButton('Show all'));
check(bars().length === 2 && bars().every(exposed) && visibility('Search tools').checked && visibility('Review tools').checked,
    'Show all makes both toolbars visible again');

selectToolbar('Search tools');
activate(dialogButton('Remove ' + next));
check(order('Search tools') === find, 'remove one button and retain its neighbor');
selectToolbar('Review tools');
activate(dialogButton('Remove toolbar Review tools'));
check(!bar('Review tools') && !visibility('Review tools') && order('Search tools') === find,
    'remove a whole toolbar from the report and editor');
activate(dialogButton('Restore defaults'));
check(!bars().some(exposed) && !visibility('Search tools'), 'restore the default empty custom toolbar layout');
activate(dialogButton('Close'));
openEditor();
check(!bars().some(exposed) && !visibility('Search tools'), 'restored defaults survive reopening the editor');
activate(dialogButton('Close'));
"""

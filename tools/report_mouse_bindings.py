"""Verify offline mouse shortcut configuration and dispatch."""

FIXTURE = "functions"

CHECKS = r"""
const preferences = 'gutted.mouse.v1:' + location.pathname;
const keyboardPreferences = localStorage.getItem('gutted.shortcuts.v1');
const bytesCommand = 'Toggle instruction bytes', previous = 'Previous result', next = 'Next result';
const assembly = one('#assembly .code'), bytes = el('bytes');
const rows = () => all('#mouse-list [data-gesture][data-command]');
const binding = gesture => rows().find(row => row.dataset.gesture === gesture);
const stored = () => JSON.parse(localStorage.getItem(preferences) ?? '{}');
function change(field, value) {
    field.value = value;
    field.dispatchEvent(new Event('input',{bubbles:true}));
    field.dispatchEvent(new Event('change',{bubbles:true}));
}
function openEditor() {
    click('#commands');
    change(el('commands-query'), 'Mouse shortcuts');
    const option = all('#commands-list button').find(button => button.firstChild.textContent.trim() === 'Mouse shortcuts');
    check(option, 'find Mouse shortcuts in Commands');
    option.click();
    const dialog = el('mouse-bindings-dialog');
    check(dialog.open && !el('commands-dialog').open && dialog.contains(document.activeElement),
        'open a focused Mouse shortcuts dialog');
    return dialog;
}
function checkFit(dialog) {
    check(dialog.scrollWidth <= dialog.clientWidth + 1 &&
        el('mouse-list').scrollWidth <= el('mouse-list').clientWidth + 1 &&
        el('mouse-apply').getBoundingClientRect().right <= innerWidth + 1,
        'the shortcut assignments and Apply control fit the viewport');
}
function configure(command, button, mask = 0) {
    const commands = el('mouse-command');
    const option = Array.from(commands.options).find(item => item.value === command || item.textContent.trim() === command);
    check(option, 'offer the command ' + command + ' for assignment');
    change(commands, option.value);
    change(el('mouse-button'), String(button));
    for (const [index, modifier] of ['ctrl','alt','shift','meta'].entries()) {
        const field = el('mouse-' + modifier), expected = Boolean(mask & (1 << index));
        if (field.checked !== expected) field.click();
    }
}
function assign(command, button, mask = 0) {
    configure(command, button, mask);
    check(!el('mouse-add').disabled, 'allow the supported gesture for ' + command);
    click('#mouse-add');
    check(binding(button + ':' + mask)?.dataset.command === command, 'assign the gesture to ' + command);
}
function mouse(target, button, modifiers = {}) {
    const event = new MouseEvent(button === 0 ? 'click' : 'auxclick', {
        bubbles:true, cancelable:true, button, detail:1, ...modifiers
    });
    target.dispatchEvent(event);
    return event.defaultPrevented;
}
function apply() {
    click('#mouse-apply');
    check(!el('mouse-bindings-dialog').open, 'Apply closes Mouse shortcuts');
}

const editor = openEditor();
check(!rows().length && !Object.keys(stored()).length, 'begin with no custom mouse shortcuts');
checkFit(editor);
for (const button of [0,1]) {
    configure(bytesCommand, button);
    click('#mouse-add');
    check(!binding(button + ':0') && !rows().length, 'reserve an unmodified primary or middle click for normal interaction');
}
assign(bytesCommand, 0, 1);
assign(previous, 3);
assign(next, 4);
configure('Toggle line synchronization', 0, 1);
click('#mouse-add');
check(binding('0:1')?.dataset.command === bytesCommand && rows().length === 3 &&
    el('mouse-status').textContent.includes(bytesCommand),
    'explain the existing owner of a conflicting gesture and keep all draft assignments');
check(!Object.keys(stored()).length, 'changing the draft alone does not persist it');
checkFit(editor);
apply();
check(Object.keys(stored()).length === 3 && stored()['0:1'] === bytesCommand &&
    stored()['3:0'] === previous && stored()['4:0'] === next &&
    localStorage.getItem('gutted.shortcuts.v1') === keyboardPreferences,
    'persist exact mouse assignments without rewriting keyboard preferences');

const initialBytes = bytes.checked, initialLocation = location.hash;
check(!mouse(assembly,0) && bytes.checked === initialBytes && location.hash === initialLocation,
    'leave an unmodified click on the listing alone');
check(!mouse(assembly,0,{altKey:true}) && bytes.checked === initialBytes,
    'an unassigned modifier combination does not consume a click');
check(!mouse(el('query'),0,{ctrlKey:true}) && bytes.checked === initialBytes,
    'the same gesture leaves a search control alone outside the code listing');
const selection = window.getSelection(), instruction = one('#assembly .Keyword');
selection.selectAllChildren(instruction);
const selectedText = selection.toString();
check(selectedText && !mouse(assembly,0,{ctrlKey:true}) && selection.toString() === selectedText &&
    bytes.checked === initialBytes, 'preserve an existing text selection instead of dispatching a gesture');
selection.removeAllRanges();
check(mouse(assembly,0,{ctrlKey:true}) && bytes.checked !== initialBytes,
    'use the modified primary click for its assigned command');
check(el('prev').disabled && !mouse(assembly,3) && location.hash === initialLocation,
    'a disabled command leaves its extra mouse button unconsumed');

const second = all('#functions a.item')[1], secondHash = second.hash;
await navigate(() => second.click());
check(location.hash === secondHash && !el('prev').disabled, 'ordinary result-link clicks still navigate');
await navigate(() => check(mouse(assembly,3), 'consume the extra button when its command is available'));
check(el('name').textContent === 'gcd', 'the back mouse button moves to the previous result');
await navigate(() => check(mouse(assembly,4), 'consume the other extra button when its command is available'));
check(location.hash === secondHash, 'the forward mouse button moves to the next result');

openEditor();
binding('0:1').querySelector('.mouse-clear').click();
check(!binding('0:1') && rows().length === 2, 'clear one binding in the draft');
click('#mouse-reset');
check(!rows().length && Object.keys(stored()).length === 3, 'Reset clears the draft without persisting');
click('#mouse-cancel');
check(!editor.open && stored()['0:1'] === bytesCommand, 'Cancel keeps the applied assignments');
const beforeCanceledGesture = bytes.checked;
check(mouse(assembly,0,{ctrlKey:true}) && bytes.checked !== beforeCanceledGesture,
    'the canceled clear and reset leave the active gesture usable');

openEditor();
binding('0:1').querySelector('.mouse-clear').click();
apply();
check(!Object.hasOwn(stored(),'0:1') && stored()['3:0'] === previous && stored()['4:0'] === next &&
    !mouse(assembly,0,{ctrlKey:true}), 'apply a clear without discarding other shortcuts');
openEditor();
click('#mouse-reset');
apply();
check(!Object.keys(stored()).length && !mouse(assembly,3) && location.hash === secondHash,
    'apply Reset to remove all custom dispatch and storage');

const originalSet = Storage.prototype.setItem;
let deniedWrites = 0;
Storage.prototype.setItem = function(key, value) {
    if (key === preferences) {
        deniedWrites++;
        throw new DOMException('Storage denied', 'QuotaExceededError');
    }
    return originalSet.call(this,key,value);
};
try {
    openEditor();
    assign(bytesCommand, 1, 4);
    apply();
    check(deniedWrites === 1 && !Object.keys(stored()).length &&
        /only in this tab/i.test(el('mouse-status').textContent) && /only in this tab/i.test(el('status').textContent),
        'report that a storage failure limits the applied change to this tab');
    const before = bytes.checked;
    check(mouse(assembly,1,{shiftKey:true}) && bytes.checked !== before,
        'a modified middle-button shortcut works in memory after a storage failure');
    openEditor();
    check(binding('1:4')?.dataset.command === bytesCommand && /only in this tab/i.test(el('mouse-status').textContent),
        'reopening retains the assignment and explains its storage state');
    click('#mouse-cancel');
} finally {
    Storage.prototype.setItem = originalSet;
}
openEditor();
click('#mouse-reset');
apply();
check(!mouse(assembly,1,{shiftKey:true}), 'reset removes the in-memory fallback assignment');
"""

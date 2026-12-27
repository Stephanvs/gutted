"""Verify keyboard and pointer assistance in the report's local C editor."""

from report_type_view import PALETTE

FIXTURE = "types"

CHECKS = PALETTE + r"""
const packetKey = 'struct ViewerPacket';
// Extend the real catalog to exercise completion with more matches than can be shown.
for (let index = 0; index < 24; index++) {
    const tag = 'AssistRecord' + String(index).padStart(2, '0');
    const key = 'struct ' + tag;
    report.types.push({key, name:key, kind:'struct', declaration:key + ' { int member; };'});
}
report.types.push({key:'union AssistUnion', name:'union AssistUnion', kind:'union',
                   declaration:'union AssistUnion { int number; };'});

typeCommand().click();
click(`#types-list button[data-type="${packetKey}"]`);
click('#type-edit-c');
const types = el('types-dialog'), editor = el('type-draft-dialog');
const field = el('type-draft-input'), menu = el('type-draft-options');
check(types.open && editor.open && document.activeElement === field && field.value.includes(packetKey),
    'open the selected packet for local C editing and focus the textarea');

function key(name, modifiers = {}) {
    const event = new KeyboardEvent('keydown', {key:name, bubbles:true, cancelable:true, ...modifiers});
    document.activeElement.dispatchEvent(event);
    return event.defaultPrevented;
}
function draft(text, caret = text.length, options = {}) {
    field.value = text;
    field.setSelectionRange(caret, caret);
    field.dispatchEvent(new InputEvent('input', {bubbles:true, ...options}));
}
function edit(character) {
    field.setRangeText(character, field.selectionStart, field.selectionEnd, 'end');
    field.dispatchEvent(new InputEvent('input', {bubbles:true, inputType:'insertText', data:character}));
}
const openMenu = () => !menu.hidden && menu.getClientRects().length > 0;
const options = () => Array.from(menu.querySelectorAll('[role=option]'));
const active = () => el(field.getAttribute('aria-activedescendant'));
const completion = name => options().find(option => option.textContent.trim().split(/\s+/).includes(name));
const force = modifiers => key(' ', {code:'Space', ctrlKey:true, ...modifiers});
function unchanged(text, cursor, description) {
    check(field.value === text && field.selectionStart === cursor && field.selectionEnd === cursor &&
          document.activeElement === field, description);
}

draft('');
edit('V');
check(!openMenu(), 'typing one identifier character leaves completion closed');
check(force() && openMenu() && completion('ViewerDecode'), 'Ctrl+Space completes a one-character prefix');
check(key('Escape') && !openMenu() && types.open && editor.open,
    'Escape dismisses completion without closing either dialog');
unchanged('V', 1, 'dismissing completion retains the text, caret and focus');
edit('i');
check(openMenu() && completion('ViewerDecode') && completion('ViewerPacket') && !completion('AssistUnion'),
    'typing the second character completes only matching known types');
check(menu.getAttribute('role') === 'listbox' && field.getAttribute('aria-controls') === menu.id &&
      options().every(option => option.id && option.tabIndex === -1) && options().includes(active()),
    'expose the completion list and current option to assistive technology while the textarea owns focus');
const first = active();
check(key('ArrowDown') && options().includes(active()) && active() !== first && document.activeElement === field,
    'ArrowDown moves the active completion without moving DOM focus');
check(key('ArrowUp') && active() === first && field.value === 'Vi',
    'ArrowUp restores the previous completion without accepting it');

draft('ViewerDecSuffix entry;', 'ViewerDec'.length);
check(openMenu() && options().length === 1 && active() === completion('ViewerDecode'),
    'use the identifier prefix before the caret to find a single match');
check(key('Enter') && !openMenu(), 'Enter accepts the active completion');
unchanged('ViewerDecode entry;', 'ViewerDecode'.length, 'completion replaces the full identifier only');

draft('struct ViewerPac *item;', 'struct ViewerPac'.length);
check(openMenu() && options().length === 1 && active() === completion('ViewerPacket'),
    'offer the matching tag after an existing struct qualifier');
check(key('Tab') && !openMenu(), 'Tab accepts the active struct completion');
unchanged('struct ViewerPacket *item;', 'struct ViewerPacket'.length,
    'accepting a struct tag does not duplicate its qualifier');

draft('enum ViewerSt value;', 'enum ViewerSt'.length);
const enumOption = completion('ViewerStatus');
check(openMenu() && enumOption, 'offer a known enum after its qualifier');
const pointer = {bubbles:true, cancelable:true, pointerType:'mouse'};
if (enumOption.dispatchEvent(new PointerEvent('pointerdown', pointer)) &&
    enumOption.dispatchEvent(new MouseEvent('mousedown', pointer))) enumOption.focus();
enumOption.click();
check(!openMenu(), 'click accepts a completion');
unchanged('enum ViewerStatus value;', 'enum ViewerStatus'.length,
    'accepting an enum tag retains focus and avoids a duplicate qualifier');

draft('union AssistU value;', 'union AssistU'.length);
check(openMenu() && active() === completion('AssistUnion') && key('Enter'), 'complete a known union tag');
unchanged('union AssistUnion value;', 'union AssistUnion'.length,
    'accepting a union tag avoids a duplicate qualifier');

draft('AssistRecord');
check(openMenu() && options().length === 8 && options().every(option => /AssistRecord\d\d/.test(option.textContent)),
    'limit the menu to eight matching options when the catalog contains more');
const bounds = menu.getBoundingClientRect();
check(bounds.width > 0 && bounds.height > 0 && bounds.left >= -1 && bounds.right <= innerWidth + 1 &&
      editor.scrollWidth <= editor.clientWidth + 1, 'completion fits the editor and viewport');
check(key('F1') && el('help-dialog').open && editor.open, 'global context help remains available during editing');
check(key('Escape') && !el('help-dialog').open, 'closing context help leaves the editor active');
unchanged('AssistRecord', 'AssistRecord'.length, 'help preserves the draft and caret');

draft('struct Scratch ');
check(key('{', {shiftKey:true}), 'typing an opening brace inserts a block');
unchanged('struct Scratch {\n    \n}', 'struct Scratch {\n    '.length,
    'insert a closing brace and leave the caret on an indented blank line');
const nested = 'struct Scratch {\n\t  union Nested ';
draft(nested + '\n};', nested.length);
check(key('{', {shiftKey:true}), 'typing a brace also inserts a nested block');
unchanged(nested + '{\n\t      \n\t  }\n};', (nested + '{\n\t      ').length,
    'honor existing tab and space indentation and preserve the following text');

for (const start of ['// ', '/* ', '"', "'"]) {
    const text = start + 'ViewerPa';
    draft(text);
    check(!openMenu() && !force() && !key('{', {shiftKey:true}),
        'skip completion and brace insertion inside a comment or literal starting with ' + start);
    unchanged(text, text.length, 'leave comment or literal editing to the textarea');
}
draft('');
field.dispatchEvent(new CompositionEvent('compositionstart', {bubbles:true}));
draft('ViewerDec', 'ViewerDec'.length, {isComposing:true});
check(!openMenu() && !force({isComposing:true}) && !key('{', {shiftKey:true, isComposing:true}),
    'leave text and punctuation alone while the input method is composing');
unchanged('ViewerDec', 'ViewerDec'.length, 'retain the composed text and caret');
field.dispatchEvent(new CompositionEvent('compositionend', {bubbles:true, data:'ViewerDec'}));
draft('ViewerDec');
check(openMenu() && active() === completion('ViewerDecode') && key('Enter'),
    'normal completion resumes after the input method commits');
unchanged('ViewerDecode', 'ViewerDecode'.length, 'commit the completed identifier in the local draft');
"""

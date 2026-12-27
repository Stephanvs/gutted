"""Verify navigation through visited declarations in the Types dialog."""

from report_type_view import PALETTE

FIXTURE = "types"

CHECKS = PALETTE + r"""
const initialHash = location.hash, initialHistoryLength = history.length;
const initialFunction = el('name').textContent;
typeCommand().click();
const dialog = el('types-dialog'), back = el('type-back'), forward = el('type-forward');
const catalogQuery = el('types-search'), memberQuery = el('type-member-search');
const selectedType = () => one('#types-list button[aria-pressed=true]')?.dataset.type;
const selectedMember = () => one('#type-members tr[data-selected=true]')?.dataset.member;
const rows = () => all('#type-members tr[data-member]:not([hidden])').map(row => row.dataset.member);
const typeOption = name => one(`#types-list button[data-type="${name}"]`);
const memberLink = (name, target) => one(`#type-members tr[data-member="${name}"] .type-link[data-type="${target}"]`);
function key(target, name, modifiers = {}) {
    const event = new KeyboardEvent('keydown', {key:name, bubbles:true, cancelable:true, ...modifiers});
    target.dispatchEvent(event);
    return event.defaultPrevented;
}
function historyKey(name) {
    const heading = el('type-name');
    heading.focus();
    return key(heading, name, {altKey:true});
}
function checkControlsFit() {
    const dialogBounds = dialog.getBoundingClientRect();
    check(dialog.open && dialog.scrollWidth <= dialog.clientWidth + 1 &&
        [back, forward].every(button => {
            const bounds = button.getBoundingClientRect();
            return bounds.width > 0 && bounds.height > 0 && bounds.left >= dialogBounds.left &&
                bounds.right <= dialogBounds.right && bounds.top >= 0 && bounds.bottom <= innerHeight;
        }), 'both history controls fit at the current viewport size');
}

const first = selectedType();
check(first && back.disabled && forward.disabled, 'the initial type has no earlier or later visit');
checkControlsFit();
back.click();
forward.click();
check(selectedType() === first, 'disabled controls leave the initial declaration in place');

const packet = 'struct ViewerPacket', payloadAlias = 'ViewerPayloadAlias', payload = 'ViewerPayload';
input('types-search', 'VIEWERPACKET');
catalogQuery.focus();
check(key(catalogQuery, 'Enter') && selectedType() === packet && document.activeElement === typeOption(packet),
    'start a visit by choosing the filtered type with the keyboard');
input('type-member-search', 'payload');
memberQuery.focus();
check(key(memberQuery, 'ArrowDown') && selectedMember() === 'payload' && rows().join() === 'payload',
    'choose the visible member with the keyboard');
input('type-offset', '3');
click('#type-goto');
memberLink('payload', payloadAlias).click();
check(selectedType() === payloadAlias && back.disabled === false && forward.disabled &&
    catalogQuery.value === '' && memberQuery.value === '', 'follow a nested link into a fresh visit');
click(`#type-links .type-link[data-type="${payload}"]`);
check(selectedType() === payload && !back.disabled && forward.disabled,
    'extend history through another alias');
typeOption(payload).click();
check(historyKey('[') && selectedType() === payloadAlias && !forward.disabled,
    'Alt+[ returns to the previous type without revisiting a duplicate');
const radix = el('type-radix');
radix.value = 'hex';
radix.dispatchEvent(new Event('change', {bubbles:true}));
back.click();
check(selectedType() === packet && selectedMember() === 'payload' &&
    catalogQuery.value === 'VIEWERPACKET' && memberQuery.value === 'payload' && rows().join() === 'payload',
    'back restores the declaration, both filters, and the selected member');
check(radix.value === 'hex' && el('type-offset').value === '0x3',
    'restore the byte offset in the current display radix');
checkControlsFit();

check(historyKey(']') && selectedType() === payloadAlias && catalogQuery.value === '' && memberQuery.value === '' &&
    !selectedMember() && !forward.disabled, 'Alt+] restores the alias visit and its own filters');
const callback = 'ViewerDecode';
input('types-search', 'ViewerDecode');
typeOption(callback).click();
check(selectedType() === callback && forward.disabled, 'a new declaration replaces the previous forward branch');
input('type-member-search', 'return');
memberQuery.focus();
check(key(memberQuery, 'Enter') && selectedMember() === 'return', 'select the prototype result before following a parameter');
input('type-member-search', 'ENTRY');
memberLink('entry', payloadAlias).click();
check(selectedType() === payloadAlias && forward.disabled, 'a prototype parameter starts another alias visit');
back.click();
check(selectedType() === callback && selectedMember() === 'entry' &&
    catalogQuery.value === 'ViewerDecode' && memberQuery.value === 'ENTRY' && rows().join() === 'entry',
    'restore the parameter that launched the linked visit and both filters');
forward.click();
check(selectedType() === payloadAlias && forward.disabled, 'forward reaches the second alias visit');
back.click();
back.click();
back.click();
check(selectedType() === packet && selectedMember() === 'payload',
    'keep separate visits to the same declaration and retain the earlier record');
back.click();
check(selectedType() === first && back.disabled && !forward.disabled, 'stop at the first saved declaration');
checkControlsFit();

click('#types-close');
typeCommand().click();
check(dialog.open && selectedType() === first && back.disabled && !forward.disabled,
    'reopening Types keeps its history position');
forward.click();
check(selectedType() === packet && selectedMember() === 'payload', 'resume traversal after reopening Types');
click('#types-close');
check(location.hash === initialHash && history.length === initialHistoryLength &&
    el('name').textContent === initialFunction, 'Types traversal leaves the report location and browser history intact');
"""

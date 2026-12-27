"""Verify the opt-in Types browser against locally imported C declarations."""

FIXTURE = "types"

PALETTE = r"""
function input(id, value) {
    const field = el(id);
    field.value = value;
    field.dispatchEvent(new Event('input', {bubbles:true}));
}
function typeCommand() {
    click('#commands');
    input('commands-query', 'types');
    return all('#commands-list button').find(button => /\btypes\b/i.test(button.textContent));
}
"""

CHECKS = PALETTE + r"""
const catalog = JSON.parse(el('data').textContent).types;
const type = key => catalog.find(entry => entry.key === key);
const packet = type('struct ViewerPacket');
check(packet.size === '24' && packet.members.map(m => [m.name, m.offset, m.size].join(':')).join() ===
    'prefix:0:1,payload:8:8,trailer:16:1', 'export canonical byte offsets and sizes including layout gaps');
const prototype = type('ViewerDecode');
check(prototype.members.map(member => member.name).join() === 'return,entry' &&
    prototype.members.every(member => member.offset === null && member.size === null),
    'export the prototype result and parameter without pretending they occupy record bytes');
const note = 'CAFÉ <img src=x onerror=window.bad=true>';
const failure = type('enum ViewerStatus').members.find(member => member.name === 'ViewerFailed');
check(failure.value === '-1' && failure.comment === note, 'export the signed enum value and stored comment');

const command = typeCommand();
check(command && !command.disabled, 'offer the Types command in an opted-in report');
command.click();
const dialog = el('types-dialog');
check(dialog.open && !el('commands-dialog').open, 'open the Types dialog from the command palette');
const options = () => all('#types-list button.type-option[data-type]').filter(option => !option.hidden && option.offsetWidth);
const option = key => options().find(button => button.dataset.type === key);
const selectedType = () => one('#types-list button[aria-pressed=true]')?.dataset.type;
const rows = () => all('#type-members tbody tr[data-member]').filter(row => !row.hidden && row.offsetWidth);
const selectedMember = () => one('#type-members tbody tr[data-selected=true]')?.dataset.member;
const row = name => rows().find(member => member.dataset.member === name);
const link = (container, key) => Array.from(container.querySelectorAll('.type-link[data-type]'))
    .find(button => button.dataset.type === key);
const declaration = () => el('type-definition').textContent;
const goto = value => {
    input('type-offset', value);
    click('#type-goto');
};
const checkFit = () => check(dialog.scrollWidth <= dialog.clientWidth + 1 &&
    el('types-list').scrollWidth <= el('types-list').clientWidth + 1,
    'dialog and type list fit the viewport');

input('types-search', 'noViewerTypeMatchesThis');
check(!options().length, 'type list handles a filter with no matches');
input('types-search', 'vIeWeRpAcKeT');
check(options().map(button => button.dataset.type).join() === 'struct ViewerPacket',
    'filter the type list case-insensitively');
option('struct ViewerPacket').click();
check(selectedType() === 'struct ViewerPacket' && el('type-name').textContent.includes(packet.name) &&
    declaration().trim() === packet.declaration.trim(), 'select a type and show its complete definition');
checkFit();

goto('0');
check(selectedMember() === 'prefix', 'jump to a member on its starting byte');
goto('0x9');
check(selectedMember() === 'payload', 'jump to the member covering a hexadecimal offset');
goto('0');
goto('3');
check(selectedMember() === 'payload', 'jump to the next defined member from a layout gap');
for (const value of ['not-an-offset', '-1', '17', '18446744073709551616']) {
    goto(value);
    check(selectedMember() === 'payload' && el('type-status').textContent.trim(),
        'report an unusable offset and keep the selected member: ' + value);
}
const radix = el('type-radix');
radix.value = 'hex';
radix.dispatchEvent(new Event('change', {bubbles:true}));
check(selectedType() === 'struct ViewerPacket' && selectedMember() === 'payload' &&
    row('payload').dataset.offset === '8' && row('payload').dataset.size === '8' &&
    row('payload').cells[2].textContent === '0x8' && row('payload').cells[3].textContent === '0x8' &&
    row('trailer').cells[2].textContent === '0x10',
    'show hexadecimal offsets and byte counts without changing identifiers or selection');
radix.value = 'decimal';
radix.dispatchEvent(new Event('change', {bubbles:true}));
check(selectedType() === 'struct ViewerPacket' && selectedMember() === 'payload' &&
    row('payload').cells[2].textContent === '8' && row('payload').cells[3].textContent === '8' &&
    row('trailer').cells[2].textContent === '16',
    'restore decimal display while retaining the type and member');

input('type-member-search', 'TRAILER');
check(rows().map(member => member.dataset.member).join() === 'trailer', 'find in this type by member name');
input('type-member-search', '');
check(selectedMember() === 'payload' && rows().length === 3, 'restore the selected member after clearing Find');
input('type-member-search', 'pAyLoAdAlIaS');
check(rows().map(member => member.dataset.member).join() === 'payload',
    'find in this type by the displayed member type');
link(row('payload'), 'ViewerPayloadAlias').click();
check(selectedType() === 'ViewerPayloadAlias' && !el('type-member-search').value &&
    declaration().trim() === type('ViewerPayloadAlias').declaration.trim(), 'follow a filtered member to its alias');
link(dialog, 'ViewerPayload').click();
check(selectedType() === 'ViewerPayload' && declaration().trim() === type('ViewerPayload').declaration.trim(),
    'follow the second alias and refresh the declaration');
link(dialog, 'struct ViewerPayload').click();
check(selectedType() === 'struct ViewerPayload' && row('quantity') &&
    declaration().trim() === type('struct ViewerPayload').declaration.trim(),
    'reach the concrete definition through both aliases');

input('types-search', 'ViewerDecode');
option('ViewerDecode').click();
check(declaration().trim() === prototype.declaration.trim() && row('entry'),
    'show the complete named callback declaration and its parameters');
link(row('entry'), 'ViewerPayloadAlias').click();
check(selectedType() === 'ViewerPayloadAlias', 'open the named type from a prototype parameter');

input('types-search', 'ViewerStatus');
option('enum ViewerStatus').click();
input('type-member-search', 'café');
check(rows().map(member => member.dataset.member).join() === 'ViewerFailed', 'find in this type by member comment');
check(row('ViewerFailed').textContent.includes(note) && !dialog.querySelector('img') && !window.bad,
    'keep the stored markup inert when rendering a matching comment');
input('type-member-search', 'noMemberMatchesThis');
check(!rows().length && selectedType() === 'enum ViewerStatus' && declaration().includes('ViewerReady'),
    'no member matches leaves the complete selected declaration visible');
checkFit();
"""

OPT_OUT = PALETTE + r"""
const storageKey = 'gutted.shortcuts.v1';
const probe = 'gutted.test.no-catalog:' + location.pathname;
if (!sessionStorage.getItem(probe)) {
    sessionStorage.setItem(probe,'pending');
    localStorage.setItem(storageKey,JSON.stringify({'Types':'Y','Next result':'Z'}));
    document.body.dataset.result = 'Reload did not restore the shortcut profile';
    location.reload();
    return;
}
sessionStorage.removeItem(probe);
localStorage.removeItem(storageKey);
check(el('next').getAttribute('aria-keyshortcuts') === 'Z',
    'a Types binding in a shared profile preserves other shortcuts without a catalog');
const reportData = JSON.parse(el('data').textContent);
check(reportData.types == null && !typeCommand(),
    'exporting the populated project without --types omits the catalog and command');
click('#commands-close');
check(el('name').textContent === 'gcd' && one('#source .code').textContent.includes('a % b;'),
    'default export still opens the selected function with its source');
"""

EXTRA_PROBES = {"type-view-opt-out": ("types-default", OPT_OUT)}

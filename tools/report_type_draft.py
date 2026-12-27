"""Verify editing, retaining, and copying local C drafts in Types."""

from report_type_view import PALETTE

FIXTURE = "types"

CHECKS = PALETTE + r"""
const written = [];
let denied = false;
Object.defineProperty(navigator, 'clipboard', {value:{
    writeText: async text => {
        if (denied) throw new DOMException('Clipboard denied', 'NotAllowedError');
        written.push(text);
    }
}});
const packet = 'struct ViewerPacket', alias = 'ViewerPayloadAlias';
const originalReport = el('data').textContent;
const originalCatalog = JSON.stringify(report.types), originalSource = JSON.stringify(report.type_source);
const originalLocal = JSON.stringify(localStorage), originalSession = JSON.stringify(sessionStorage);
const sourceFor = key => report.type_source.find(row => row.keys.includes(key)).text;
const originalPacket = sourceFor(packet), originalAlias = sourceFor(alias);

typeCommand().click();
const types = el('types-dialog');
function choose(key) {
    click(`#types-list button[data-type="${key}"]`);
}
function openDraft() {
    check(!el('type-edit-c').disabled, 'editing is offered for a type with compiler source');
    click('#type-edit-c');
}
choose(packet);
const packetPreview = el('type-definition').textContent;
openDraft();
const dialog = el('type-draft-dialog'), title = el('type-draft-title'), field = el('type-draft-input');
const code = el('type-draft-code'), colors = el('type-draft-colors'), options = el('type-draft-options');
const status = el('type-draft-status');
check(types.open && dialog.open && dialog.matches(':modal') && title.textContent.includes(packet) &&
    dialog.getAttribute('aria-labelledby') === title.id &&
    document.activeElement === field && !field.readOnly && !field.disabled,
    'open a focused, editable modal draft identified by the selected type key');
check(field.value === originalPacket && !/typedef|struct ViewerPayload\s*\{/.test(field.value),
    'initialize the draft with just the selected compiler declaration');
check(code.contains(field) && code.contains(colors) && colors.tagName === 'PRE' &&
    colors.getAttribute('aria-hidden') === 'true' && Boolean(field.compareDocumentPosition(options) & Node.DOCUMENT_POSITION_FOLLOWING),
    'overlay an accessible textarea with visual syntax and place suggestions after it');
function fit() {
    const bounds = dialog.getBoundingClientRect(), inputBounds = field.getBoundingClientRect();
    check(dialog.scrollWidth <= dialog.clientWidth + 1 && bounds.left >= 0 && bounds.right <= innerWidth &&
        inputBounds.width > 0 && inputBounds.left >= bounds.left && inputBounds.right <= bounds.right,
        'the draft and its input fit the viewport');
}
fit();

const draft = [
    'struct ViewerPacket {',
    '\tViewerPayloadAlias payload;',
    '\tViewerPayloadAliasSuffix ordinary;',
    '\t/* ViewerPayloadAlias <img src=x onerror=window.bad=true> */',
    '\tconst char *literal = "escaped \\" ViewerPayloadAlias";',
    "\tchar quote = '\\''; // ViewerPayloadAlias",
    '}',
    ''
].join('\n');
input('type-draft-input', draft);
const paintedAliases = Array.from(colors.querySelectorAll('.draft-type')).map(token => token.textContent);
check(field.value === draft && field.classList.contains('draft-painted') && colors.textContent === draft,
    'paint the text without changing its whitespace, markup characters or incomplete declaration');
check(paintedAliases.filter(token => token === alias).length === 1 &&
    !paintedAliases.includes(alias + 'Suffix') &&
    Array.from(colors.querySelectorAll('.draft-comment')).some(span => span.textContent.includes('<img src=x')) &&
    Array.from(colors.querySelectorAll('.draft-literal')).some(span => span.textContent.includes(alias)) &&
    !colors.querySelector('img') && !window.bad,
    'highlight the complete known identifier outside comments and escaped literals, keeping markup inert');
check(el('type-definition').textContent === packetPreview && written.length === 0,
    'typing leaves the report preview and clipboard untouched');

click('#type-draft-copy');
await Promise.resolve();
check(written.length === 1 && written[0] === draft && /copied/i.test(status.textContent),
    'copy the exact draft including comments, tabs and final line break');
denied = true;
click('#type-draft-copy');
await Promise.resolve();
check(written.length === 1 && /clipboard unavailable/i.test(status.textContent) &&
    document.activeElement === field && field.selectionStart === 0 && field.selectionEnd === draft.length,
    'select the entire editable draft for manual copying when clipboard access fails');
denied = false;

click('#type-draft-close');
check(!dialog.open && types.open && el('type-definition').textContent === packetPreview,
    'close the editor back to the unchanged Types preview');
choose(alias);
openDraft();
check(dialog.open && title.textContent.includes(alias) && field.value === originalAlias,
    'give another type its own original declaration and empty draft history');
const aliasDraft = originalAlias + '\n/* independent alias draft */\n';
input('type-draft-input', aliasDraft);
click('#type-draft-close');
click('#types-close');
typeCommand().click();
choose(packet);
openDraft();
check(field.value === draft && colors.textContent === draft, 'retain the packet draft when reopening Types');
click('#type-draft-reset');
check(field.value === originalPacket && colors.textContent === originalPacket,
    'reset the selected draft to its exact original compiler declaration');
click('#type-draft-close');
openDraft();
check(field.value === originalPacket, 'reopening retains the reset version');
click('#type-draft-close');
choose(alias);
openDraft();
check(field.value === aliasDraft, 'resetting a different type does not discard the alias draft');
fit();
click('#type-draft-close');
check(el('data').textContent === originalReport && JSON.stringify(report.types) === originalCatalog &&
    JSON.stringify(report.type_source) === originalSource &&
    JSON.stringify(localStorage) === originalLocal && JSON.stringify(sessionStorage) === originalSession,
    'drafts stay in this document session and leave serialized report and source data untouched');
"""

UNAVAILABLE = PALETTE + r"""
report.type_source = null;
typeCommand().click();
click('#types-list button[data-type="struct ViewerPacket"]');
const edit = el('type-edit-c');
check(el('types-dialog').open && el('type-definition').textContent.includes('ViewerPacket') &&
    !edit.hidden && edit.disabled && /unavailable/i.test(edit.title),
    'a report without C source still previews types and explains why draft editing is unavailable');
edit.click();
check(!el('type-draft-dialog')?.open, 'unavailable compiler source cannot open an editable draft');
"""

EXTRA_PROBES = {"type-draft-unavailable": (FIXTURE, UNAVAILABLE)}

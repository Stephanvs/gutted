"""Verify that Types copies usable C for a selected declaration and its dependencies."""

from report_type_view import PALETTE

FIXTURE = "types"

CHECKS = PALETTE + r"""
const written = [];
let finishWrite, failWrite;
Object.defineProperty(navigator, 'clipboard', {value:{
    writeText(text) {
        written.push(text);
        return new Promise((resolve, reject) => {
            finishWrite = resolve;
            failWrite = () => reject(new DOMException('Clipboard denied', 'NotAllowedError'));
        });
    }
}});

const source = JSON.parse(el('data').textContent).type_source;
const packet = 'struct ViewerPacket', payload = 'struct ViewerPayload';
const alias = 'ViewerPayload', aliasOfAlias = 'ViewerPayloadAlias', callback = 'ViewerDecode';
const statusEnum = 'enum ViewerStatus';
const payloadKeys = [payload, alias];
const packetKeys = [...payloadKeys, aliasOfAlias, packet];
const callbackKeys = [...payloadKeys, aliasOfAlias, callback];
function bundled(keys) {
    const rows = source.filter(row => row.keys.some(key => keys.includes(key)));
    check(keys.every(key => rows.some(row => row.keys.includes(key))),
        'the embedded compiler source covers ' + keys.join(', '));
    return [...rows.map(row => row.forward), ...rows.map(row => row.text)].join('');
}
function ordered(text, patterns) {
    let remaining = text;
    for (const pattern of patterns) {
        const match = pattern.exec(remaining);
        if (!match) return false;
        remaining = remaining.slice(match.index + match[0].length);
    }
    return true;
}

typeCommand().click();
const dialog = el('types-dialog'), copy = el('type-copy-c'), status = el('type-copy-status');
const result = el('type-copy-result'), output = el('type-copy-output');
const choose = name => click(`#types-list button[data-type="${name}"]`);
const pendingText = () => written.at(-1);
const ready = () => result.hidden && output.hidden && !output.value && !status.textContent.trim();
choose(packet);
check(dialog.open && !copy.disabled && ready() && !written.length,
    'Copy as C is available for the selected type and waits for an explicit action');
copy.click();
const packetText = pendingText();
check(written.length === 1 && packetText === bundled(packetKeys),
    'copy exactly the selected packet and all of its compiler-source dependencies');
const payloadForward = /^struct ViewerPayload;$/m, packetForward = /^struct ViewerPacket;$/m;
const payloadAlias = /typedef\s+struct ViewerPayload\s+ViewerPayload\s*;/;
const secondAlias = /typedef\s+ViewerPayload\s+ViewerPayloadAlias\s*;/;
const payloadDefinition = /struct ViewerPayload\s*\{[^}]*\bquantity\s*;[^}]*\}\s*;/;
const packetDefinition = /struct ViewerPacket\s*\{[^}]*\bViewerPayloadAlias\s+payload\s*;[^}]*\}\s*;/;
check(payloadForward.test(packetText) && packetForward.test(packetText) &&
    ordered(packetText, [payloadAlias, secondAlias, packetDefinition]) &&
    ordered(packetText, [payloadDefinition, packetDefinition]) &&
    [payloadForward, packetForward].every(forward => forward.exec(packetText).index < packetText.search(payloadAlias)) &&
    !/ViewerDecode|ViewerStatus|ViewerFailed/.test(packetText),
    'forwards precede the typedef chain, the by-value field follows its complete definition, and unrelated types stay out');
finishWrite();
await Promise.resolve();
check(/copied/i.test(status.textContent) && output.hidden, 'successful copy announces completion without opening a manual field');

choose(callback);
check(ready(), 'choosing another type clears the previous copy status');
copy.click();
const callbackText = pendingText();
check(written.length === 2 && callbackText === bundled(callbackKeys) &&
    ordered(callbackText, [payloadForward, payloadAlias, secondAlias,
        /\(\*\s*ViewerDecode\s*\)\s*\(\s*ViewerPayloadAlias\s*\*\s*entry\s*\)/]) &&
    !/ViewerPacket|ViewerStatus/.test(callbackText), 'a callback includes the dependency chain for its parameter');
failWrite();
await Promise.resolve();
check(!result.hidden && output.readOnly && output.value === callbackText &&
    document.activeElement === output && output.selectionStart === 0 && output.selectionEnd === callbackText.length &&
    /copy/i.test(status.textContent), 'clipboard refusal selects the complete C text for manual copy');
check(dialog.scrollWidth <= dialog.clientWidth + 1 &&
    output.getBoundingClientRect().right <= dialog.getBoundingClientRect().right,
    'manual copy fits within the Types dialog');

choose(alias);
check(ready(), 'leaving the type dismisses the manual copy field');
copy.click();
const aliasText = pendingText(), denyAlias = failWrite;
check(aliasText === bundled(payloadKeys) && ordered(aliasText, [payloadForward, payloadAlias]) &&
    payloadDefinition.test(aliasText) && !/ViewerPayloadAlias|ViewerPacket|ViewerDecode/.test(aliasText),
    'copying an alias includes its definition without introducing its dependents');
choose(statusEnum);
copy.click();
check(pendingText() === bundled([statusEnum]) && /ViewerFailed\s*=\s*-1/.test(pendingText()),
    'a new copy writes the current enum');
finishWrite();
await Promise.resolve();
const newStatus = status.textContent;
denyAlias();
await Promise.resolve();
check(/copied/i.test(newStatus) && status.textContent === newStatus && output.hidden && document.activeElement !== output,
    'an older rejection cannot replace the success for the selected type');

copy.click();
const finishAfterClose = finishWrite;
click('#types-close');
typeCommand().click();
check(dialog.open && ready(), 'reopening Types clears the previous copy state');
finishAfterClose();
await Promise.resolve();
check(ready(), 'completion from before closing cannot change the reopened dialog');
"""

UNAVAILABLE = PALETTE + r"""
let attempts = 0;
Object.defineProperty(navigator, 'clipboard', {value:{writeText: async () => { attempts++; }}});
report.type_source = null;
typeCommand().click();
check(el('types-dialog').open && el('type-copy-c').disabled &&
    /not included/i.test(el('type-copy-status').textContent), 'a catalog without C source explains why copy is disabled');
click('#type-copy-c');
check(attempts === 0 && el('type-copy-output').hidden, 'an unavailable copy leaves the clipboard untouched');
"""

INCOMPLETE = PALETTE + r"""
let attempts = 0;
Object.defineProperty(navigator, 'clipboard', {value:{writeText: async () => { attempts++; }}});
report.type_source = report.type_source.filter(row => !row.keys.includes('struct ViewerPayload'));
typeCommand().click();
click('#types-list button[data-type="struct ViewerPacket"]');
click('#type-copy-c');
await Promise.resolve();
check(attempts === 0 && el('type-copy-output').hidden &&
    /unavailable/i.test(el('type-copy-status').textContent), 'a missing transitive declaration never copies partial C');
"""

EXTRA_PROBES = {
    "type-copy-unavailable": (FIXTURE, UNAVAILABLE),
    "type-copy-incomplete": (FIXTURE, INCOMPLETE),
}

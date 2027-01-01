"""Verify report diagnostics and the offline message log controls."""

FIXTURE = "startup"

COMMON = r"""
const log = el('message-log'), output = el('message-log-entries');
const rows = () => all('#message-log-entries [data-level]');
const contains = (level, text) => rows().some(row =>
    row.dataset.level === level && row.textContent.includes(text));

function runCommand(label) {
    click('#commands');
    const query = el('commands-query');
    query.value = label;
    query.dispatchEvent(new Event('input',{bubbles:true}));
    const action = one(`#commands-list button[data-command="${label}"]`);
    check(action, label + ' is available in the command palette');
    action.click();
    check(!el('commands-dialog').open, 'running ' + label + ' dismisses the command palette');
}

function openLog() {
    runCommand('Message log');
    const bounds = log.getBoundingClientRect();
    const controls = ['close','follow','timestamps','clear','copy','save','load-button'];
    check(log.open && bounds.left >= 0 && bounds.right <= innerWidth &&
        bounds.top >= 0 && bounds.bottom <= innerHeight && log.scrollWidth <= log.clientWidth + 1 &&
        controls.every(name => {
            const box = el('message-log-' + name).getBoundingClientRect();
            return box.width > 0 && box.height > 0 && box.left >= bounds.left &&
                box.right <= bounds.right && box.top >= bounds.top && box.bottom <= bounds.bottom;
        }), 'the log and its controls fit in the viewport');
}
"""

CHECKS = COMMON + r"""
const follow = el('message-log-follow'), timestamps = el('message-log-timestamps');
const picker = el('message-log-load'), status = el('message-log-status');
const encoder = new TextEncoder();

async function load(bytes) {
    const file = new File([bytes],'probe-log.txt',{type:'text/plain'});
    let read = false;
    // Keep the file read deterministic under Chromium's virtual-time scheduler.
    Object.defineProperty(file,'arrayBuffer',{value:async () => { read = true; return bytes.buffer; }});
    Object.defineProperty(picker,'files',{configurable:true,value:[file]});
    try {
        picker.dispatchEvent(new Event('change',{bubbles:true}));
        await new Promise(resolve => setTimeout(resolve,0));
    } finally { delete picker.files; }
    return read;
}

function save() {
    // Capture the UTF-8 input to the real Blob. Waiting for its backing
    // store can outlast Chromium's virtual-time budget during --dump-dom.
    const NativeBlob = window.Blob, content = new WeakMap();
    window.Blob = class extends NativeBlob {
        constructor(parts, options) {
            super(parts, options);
            if (parts.length === 1 && typeof parts[0] === 'string') content.set(this, encoder.encode(parts[0]));
        }
    };
    const oldCreate = URL.createObjectURL, oldRevoke = URL.revokeObjectURL;
    const oldClick = HTMLAnchorElement.prototype.click;
    const url = 'blob:null/message-log-probe';
    let download, blob;
    URL.createObjectURL = value => { blob = value; return url; };
    URL.revokeObjectURL = () => {};
    HTMLAnchorElement.prototype.click = function() {
        if (this.href === url) download = this.download;
        else oldClick.call(this);
    };
    try { click('#message-log-save'); }
    finally {
        window.Blob = NativeBlob;
        URL.createObjectURL = oldCreate;
        URL.revokeObjectURL = oldRevoke;
        HTMLAnchorElement.prototype.click = oldClick;
    }
    const bytes = content.get(blob);
    check(download === 'gutted-message-log.txt' && blob?.type.startsWith('text/plain') &&
        bytes && bytes.length === blob.size, 'Save downloads a local plain text file with the expected UTF-8 size');
    return bytes;
}

runCommand('Filter results');
click('#source [data-bracket]');
const footer = el('status').textContent.trim();
check(footer.startsWith('Line '), 'select a bracket to produce a report status');
await Promise.resolve();

const data = JSON.parse(el('data').textContent);
const startup = data.functions.find(entry => entry.listing.name === '_start');
const warning = startup.source.Recovered.warnings[0]?.what;
check(warning, 'the report fixture contains a real decompiler warning');
await navigate(() => { location.hash = startup.listing.at; });
openLog();
check(contains('info','Filter results'), 'record a command executed through the palette');
check(contains('info',footer), 'record the report status before changing functions');
check(contains('warning',warning), 'record the decompiler warning at warning level');

let chooserOpened = false;
const oldPick = picker.click;
picker.click = () => { chooserOpened = true; };
try { click('#message-log-load-button'); }
finally { picker.click = oldPick; }
check(chooserOpened, 'Load opens the local file chooser');
const beforeInvalid = rows().length;
const readInvalid = await load(Uint8Array.of(0xc3,0x28));
check(readInvalid && rows().length === beforeInvalid + 1 && contains('error','UTF-8') && /UTF-8/.test(status.textContent),
    'malformed UTF-8 produces an error without adding a partial import');

const readTimes = () => rows().map(row => row.querySelector('time'));
const times = readTimes();
check(timestamps.checked && times.every((time,i) => time?.getClientRects().length &&
    Number.isFinite(Date.parse(time.dateTime)) && (i === 0 || Date.parse(times[i-1].dateTime) <= Date.parse(time.dateTime))),
    'timestamps initially appear on all entries in arrival order');
const dates = times.map(time => time.dateTime).join('\n');
timestamps.click();
check(!timestamps.checked && !readTimes().some(time => time?.getClientRects().length), 'hide displayed timestamps');

const clipboard = Object.getOwnPropertyDescriptor(navigator,'clipboard');
const written = [];
let deny = false;
Object.defineProperty(navigator,'clipboard',{configurable:true,value:{async writeText(text) {
    written.push(text);
    if (deny) throw new DOMException('Clipboard denied','NotAllowedError');
}}});
try {
    click('#message-log-copy');
    await Promise.resolve();
    check(written.length === 1 && written[0].includes(warning) && written[0].includes(footer) &&
        written[0].includes('UTF-8') && !written[0].includes(times[0].dateTime) && /copied/i.test(status.textContent),
        'copy the retained messages without hidden timestamps and announce success');
    timestamps.click();
    check(timestamps.checked && readTimes().map(time => time.dateTime).join('\n') === dates &&
        readTimes().every(time => time.getClientRects().length), 'show the original timestamps again');
    deny = true;
    click('#message-log-copy');
    await Promise.resolve();
    const fallback = el('message-log-copy-text');
    check(written.length === 2 && written[1].includes(times[0].dateTime) && fallback.getClientRects().length &&
        fallback.readOnly && fallback.value === written[1] && document.activeElement === fallback &&
        fallback.selectionStart === 0 && fallback.selectionEnd === fallback.value.length,
        'clipboard denial selects all the same text, including visible timestamps, for manual copy');
} finally {
    if (clipboard) Object.defineProperty(navigator,'clipboard',clipboard);
    else delete navigator.clipboard;
}

click('#message-log-clear');
check(rows().length === 0, 'Clear drops all retained entries');
const markup = '測試 🦀 <img src=x> & \x3cscript>window.messageLogExecuted=true\x3c/script>';
const date = '2024-06-11T12:13:14.500Z';
const oldWarning = 'Previous café warning';
await load(encoder.encode(markup + '\r\n[' + date + '] [WARNING] ' + oldWarning + '\n'));
check(rows().length === 2 && contains('info',markup) && contains('warning',oldWarning) &&
    rows()[1].querySelector('time').dateTime === date && !output.querySelector('img,script') && !window.messageLogExecuted,
    'load plain Unicode text safely and restore the level and timestamp of a saved entry');

timestamps.click();
const bytes = save();
const saved = new TextDecoder('utf-8',{fatal:true}).decode(bytes);
check(saved.includes('[INFO] ' + markup) && saved.includes('[' + date + '] [WARNING] ' + oldWarning),
    'save UTF-8 with timestamps and levels even when timestamps are hidden');
await load(bytes);
check(rows().length === 4 && rows()[2].textContent.includes(markup) &&
    rows()[3].dataset.level === 'warning' && rows()[3].querySelector('time').dateTime === date,
    'loading a saved log appends its entries with their original data');

click('#message-log-clear');
check(follow.checked, 'follow newest is initially enabled');
const append = i => reportMessageLog.add('info','Scroll and retention entry ' + i);
for (let i=0; i<80; i++) append(i);
const atBottom = () => Math.abs(output.scrollHeight - output.clientHeight - output.scrollTop) <= 1;
check(output.scrollHeight > output.clientHeight && atBottom(), 'follow newest scrolls an overflowing log to the bottom');
follow.click();
output.scrollTop = 0;
append(80);
check(!follow.checked && output.scrollTop === 0 && !atBottom() && contains('info','entry 80'),
    'switching off follow newest keeps a manually chosen scroll position while entries arrive');
follow.click();
append(81);
check(follow.checked && atBottom(), 'switching follow newest on resumes scrolling to the newest entry');
for (let i=82; i<510; i++) append(i);
check(rows().length === 500 && rows()[0].textContent.endsWith('entry 10') &&
    rows().at(-1).textContent.endsWith('entry 509') && atBottom(), 'retain the newest 500 entries in order');

const readOversized = await load(new Uint8Array(256 * 1024 + 1));
check(!readOversized && rows().length === 500 && rows().at(-1).dataset.level === 'error' && /256/.test(status.textContent),
    'reject a file above the byte limit before reading it');
click('#message-log-clear');
check(rows().length === 0 && output.scrollTop === 0, 'clear also resets the overflowing log');
const wide = '測'.repeat(1024);
for (let i=0; i<100; i++) reportMessageLog.add('info',i + ' ' + wide);
const boundedBytes = save();
const lines = new TextDecoder('utf-8',{fatal:true}).decode(boundedBytes).trimEnd().split('\n');
check(lines.length === rows().length && lines.length < 100 && lines.at(-1).endsWith('99 ' + wide) &&
    boundedBytes.length <= 256 * 1024 && boundedBytes.length + encoder.encode(lines[0] + '\n').length > 256 * 1024,
    'retain as many recent entries as fit within 256 KiB of serialized UTF-8');
click('#message-log-close');
check(!log.open, 'close the log');
"""

REFUSAL = COMMON + r"""
const data = JSON.parse(el('data').textContent);
const refusal = data.functions[0].source.Refused?.refusal;
check(refusal?.message && one('#source .warning').textContent.includes(refusal.message),
    'the report fixture displays a real decompiler refusal');
openLog();
check(contains('error',refusal.message), 'record the decompiler refusal at error level');
"""

EXTRA_PROBES = {
    "message-log-refusal": ("refusal", REFUSAL),
    "message-log-refusal-narrow": ("refusal", REFUSAL, "390,844"),
}

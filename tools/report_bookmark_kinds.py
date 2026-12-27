"""Verify kind filters in the report's bookmark jump list."""

FIXTURE = "bookmark-kinds"

CHECKS = r"""
const catalog = JSON.parse(el('data').textContent).bookmarks;
const expected = [
    {text:'Remainder', group:'Arithmetic', kind:'Note'},
    {text:'Start', group:'Error', kind:'Analysis'},
    {text:'Review', group:'Analysis', kind:'Error'},
    {text:'Entry', group:'Functions', kind:'Info'}
];
const marks = el('marks'), kinds = el('mark-kind'), countLabel = el('mark-count');
check(catalog.length === expected.length && expected.every(item => {
    const actual = catalog.find(({bookmark}) => bookmark.text === item.text)?.bookmark;
    return actual?.group === item.group && (actual?.kind ?? 'Note') === item.kind;
}), 'export explicit kinds independently of similarly named bookmark groups');
check(!marks.hidden && !kinds.hidden && kinds.value === '' &&
    Array.from(kinds.options, option => option.value).join('|') === '|Note|Info|Analysis|Error',
    'offer All, Note, Info, Analysis and Error for the mixed report');

const address = text => catalog.find(({bookmark}) => bookmark.text === text).at;
const optionFor = text => Array.from(marks.options).find(option => option.value.endsWith('/' + address(text)));
const countIs = total => marks.options.length === total + 1 &&
    marks.options[0].textContent === 'Bookmarks · ' + total && marks.value === '' &&
    countLabel.textContent === (total === expected.length ? total : total + ' of ' + expected.length) + ' bookmarks shown.';
const assemblyNotes = () => all('#assembly .row[data-note]').map(row => row.dataset.note);
const activeNote = () => one('#assembly .active[data-note]')?.dataset.note;
const label = ({kind, group, text}) => (kind === 'Note' ? '' : kind + ' · ') + group + ' / ' + text;
function filter(kind) {
    kinds.value = kind;
    kinds.dispatchEvent(new Event('change', {bubbles:true}));
}
async function jump(text) {
    const option = optionFor(text);
    check(option, 'the current bookmark filter offers ' + text);
    await navigate(() => {
        marks.value = option.value;
        marks.dispatchEvent(new Event('change', {bubbles:true}));
    });
    check(marks.value === '' && el('status').textContent === address(text),
        'jump to the exact instruction and reset the jump list');
}
function checkFit() {
    check([kinds, marks].every(select => {
        const bounds = select.getBoundingClientRect();
        return bounds.width > 0 && bounds.left >= 0 && bounds.right <= innerWidth;
    }), 'both bookmark controls fit the viewport');
}

check(countIs(4), 'count all exported bookmarks by default');
for (const item of expected) {
    check(optionFor(item.text)?.textContent === label(item) + ' · ' + address(item.text),
        'show the group, text, destination and any nondefault kind for ' + item.text);
}
checkFit();

await jump('Remainder');
check(el('name').textContent === 'gcd' && activeNote() === 'Arithmetic / Remainder',
    'keep the original annotation and activate the Note instruction');
const gcdNotes = assemblyNotes();
check(gcdNotes.length === 3 && expected.slice(0, 3).every(item => gcdNotes.includes(label(item))),
    'annotate all bookmarked instructions in the current function');
const hash = location.hash, visits = history.length, active = one('#assembly .active');
for (const item of expected) {
    filter(item.kind);
    check(countIs(1) && optionFor(item.text) && expected.filter(other => other !== item)
        .every(other => !optionFor(other.text)), 'filter by kind even when another bookmark group is named ' + item.kind);
    check(location.hash === hash && history.length === visits && one('#assembly .active') === active &&
        JSON.stringify(assemblyNotes()) === JSON.stringify(gcdNotes),
    'filter only the jump list and retain the active instruction and all assembly notes');
}

check(kinds.value === 'Info', 'select the Info-only jump list');
await jump('Entry');
check(el('name').textContent === 'main' && activeNote() === 'Info · Functions / Entry' && kinds.value === 'Info',
    'jump across functions and retain the selected kind');
filter('Error');
check(countIs(1) && optionFor('Review') && !optionFor('Start'),
    'the Error kind does not match the group named Error');
await jump('Review');
check(el('name').textContent === 'gcd' && activeNote() === 'Error · Analysis / Review',
    'jump back to the Error bookmark in a different function');
filter('');
check(countIs(4) && expected.every(item => optionFor(item.text)) && el('status').textContent === address('Review') &&
    JSON.stringify(assemblyNotes()) === JSON.stringify(gcdNotes), 'restore all choices without changing the last jump');
checkFit();
"""

EXTRA_PROBES = {
    "bookmark-kinds-single-note": ("functions", r"""
const kind = el('mark-kind'), marks = el('marks');
check((!kind || kind.hidden) && !marks.hidden && marks.options.length === 2 &&
    marks.options[0].textContent === 'Bookmarks · 1' &&
    marks.options[1].textContent === 'Arithmetic / Remainder · 0x1001f55',
    'an ordinary Note-only export keeps its existing jump list without a kind filter');
"""),
    "bookmark-kinds-omitted": ("no-marks", r"""
const kind = el('mark-kind');
check(report.bookmarks == null && (!kind || kind.hidden) && el('marks').hidden && !one('#assembly [data-note]'),
    'omitting bookmarks hides both controls and the assembly annotations');
"""),
}

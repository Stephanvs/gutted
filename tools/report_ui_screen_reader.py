"""Verify the offline report's accessibility semantics and live feedback."""

FIXTURE = "paged"

COMMON = r"""
const query = el('query'), results = el('functions'), total = el('total');
const resultStatus = el('report-result-status'), locationStatus = el('report-location-status');
const cleanText = value => value.trim().replace(/\s+/g, ' ');
function named(node) {
    if (!node) return '';
    const references = (node.getAttribute('aria-labelledby') ?? '').trim().split(/\s+/).filter(Boolean);
    if (references.length) {
        return cleanText(references.map(id => el(id)?.textContent ?? '').join(' '));
    }
    return cleanText(node.getAttribute('aria-label') ||
        Array.from(node.labels ?? [], label => label.textContent).join(' ') ||
        node.textContent || node.title || '');
}
const live = node => node &&
    (node.getAttribute('role') === 'status' || node.getAttribute('aria-live') === 'polite');
const exposed = node => node && !node.closest('[hidden], [aria-hidden=true], [inert], dialog:not([open])') &&
    node.getClientRects().length > 0;
const currentResult = () => one('#functions [aria-current=location]');
const resultLinks = () => all('#functions a.item[href]');
function key(target, name) {
    const event = new KeyboardEvent('keydown', {key:name, bubbles:true, cancelable:true});
    target.dispatchEvent(event);
    return event.defaultPrevented;
}
function setQuery(field, value) {
    field.value = value;
    field.dispatchEvent(new Event('input',{bubbles:true}));
}
"""

CHECKS = COMMON + r"""
check(all('main, [role=main]').length === 1 && named(one('main')) === 'Code browser' &&
    named(one('main aside')) === 'Browse this export' && named(one('main nav')) === 'Code browser controls' &&
    named(one('header')) === 'Gutted report' && named(one('footer')) === 'Report location and shortcuts' &&
    named(query).includes('functions') && query.getAttribute('aria-controls') === results.id,
    'expose named browsing and navigation within the main landmark');
const source = one('#source .code'), asm = one('#assembly .code');
check(el('source').matches('section[aria-labelledby], [role=region]') &&
    el('assembly').matches('section[aria-labelledby], [role=region]') &&
    named(el('source')) === 'Pseudocode' && named(el('assembly')) === 'Assembly' &&
    source.getAttribute('role') === 'group' && asm.getAttribute('role') === 'group' &&
    named(source) === 'Pseudocode listing' && named(asm) === 'Assembly listing' &&
    source.tabIndex === 0 && asm.tabIndex === 0 && named(el('sync')) === 'Sync lines',
    'expose separately named, keyboard-focusable code panes and a named synchronization setting');
for (const [pane, name] of [[source, 'Pseudocode'], [asm, 'Assembly']]) {
    const list = pane.querySelector('.lines'), line = list?.querySelector('.row');
    check(list?.getAttribute('role') === 'list' && line?.getAttribute('role') === 'listitem' &&
        named(line).startsWith(name + ' line 1') && line.getAttribute('aria-posinset') === '1' &&
        Number(line.getAttribute('aria-setsize')) > 1, 'expose line names and positions in ' + name);
}
check(named(el('prev')) === 'Previous result' && named(el('next')) === 'Next result' && el('prev').disabled,
    'give the icon controls unique accessible names and use the native disabled state at the boundary');

check(resultLinks().length === 1 && currentResult() === resultLinks()[0] &&
    named(currentResult()).includes('gcd'), 'identify the current function with exactly one current result');
check(results.getAttribute('role') === 'region' && named(results) === 'Function results' &&
    live(resultStatus) && !live(total) && total.getAttribute('aria-hidden') === 'true' &&
    resultStatus.textContent === '1 function.',
    'announce the result count once through the named results experience');

click('[data-layout=source]');
check(!exposed(asm) && exposed(source) && one('[data-layout=source]').getAttribute('aria-pressed') === 'true',
    'a hidden pane is removed from navigation while the layout control exposes its state');
click('[data-layout=both]');

click('#imports');
check(el('imports').getAttribute('aria-pressed') === 'true' && /import uses/i.test(named(query)) &&
    named(results) === 'Import use results' && resultLinks().length === 100 &&
    /Import uses, showing 1 to 100 of 101/i.test(resultStatus.textContent),
    'switch the search label and announce the first accessible page of import uses');
click('#columns');
const columns = el('columns-dialog'), tableMode = el('columns-table');
check(columns.open && named(columns) && named(tableMode),
    'name the Columns dialog and its table-view setting');
if (!tableMode.checked) tableMode.click();
click('#columns-apply');
const header = one('#functions .columns-header');
const headings = all('#functions .columns-header [data-column]');
check(header?.getAttribute('role') === 'group' && named(header) === 'Result columns' &&
    headings.length >= 2 && headings.every(heading => named(heading)) &&
    new Set(headings.map(named)).size === headings.length,
    'table presentation exposes a named group of distinct column headings');
const firstCells = Array.from(resultLinks()[0].querySelectorAll(':scope > [data-column]'));
check(firstCells.length === headings.length && firstCells.every((cell, index) =>
    cell.dataset.column === headings[index].dataset.column && cell.getAttribute('role') === 'group' &&
    named(cell) === named(headings[index]) + ' ' + (cleanText(cell.textContent) || 'empty')) &&
    resultLinks()[0].href && named(resultLinks()[0]).trim(),
    'associate cell values with their column names and keep the result a named link');

const page = direction => one('#functions .paging button:' + (direction === 'next' ? 'last' : 'first') + '-child');
check(page('previous').disabled && !page('next').disabled && /next.*results/i.test(named(page('next'))) &&
    /previous.*results/i.test(named(page('previous'))), 'give both page directions distinct names and disable the earlier page');
page('next').focus();
page('next').click();
check(resultLinks().length === 1 && page('next').disabled && !page('previous').disabled &&
    (results.contains(document.activeElement) || document.activeElement === query) &&
    /Import uses, showing 101 to 101 of 101/i.test(resultStatus.textContent),
    'keep a reachable focus target and disable the forward page at the final result');
await navigate(() => resultLinks()[0].click());
await Promise.resolve();
check(currentResult() === resultLinks()[0] && live(el('status')) && /^0x[0-9a-f]+$/.test(el('status').textContent) &&
    one('#assembly .row.active')?.getAttribute('aria-current') === 'true',
    'mark the selected instruction result and expose an address announcement');

const settings = el('settings'), settingsDialog = el('settings-dialog'), settingsQuery = el('settings-query');
settings.focus();
settings.click();
check(settingsDialog.open && named(settingsDialog) === 'Settings' &&
    document.activeElement === settingsQuery && named(settingsQuery) === 'Find a setting',
    'open a named modal dialog and focus its labeled search');
setQuery(settingsQuery, 'noSuchAccessibleReportSetting');
const settingsStatus = el('report-settings-status');
check(document.activeElement === settingsQuery && live(settingsStatus) &&
    settingsStatus.textContent === 'No matching settings.' &&
    Array.from(settingsDialog.querySelectorAll('p')).some(node => exposed(node) && /No matching settings/i.test(node.textContent)),
    'surface the empty settings state while retaining search focus');
setQuery(settingsQuery, 'button tooltips');
const tooltips = el('settings-tooltips');
const description = el(tooltips.getAttribute('aria-describedby'));
check(exposed(tooltips) && named(tooltips) === 'Show button tooltips' && exposed(description) &&
    /1.*group/i.test(settingsStatus.textContent) &&
    named(description).includes('Screen reader labels'), 'keep the tooltip preference named and provide a separate description');
if (tooltips.checked) tooltips.click();
click('#settings-apply');
check(!settingsDialog.open && document.activeElement === settings &&
    named(el('prev')) === 'Previous result' && named(el('next')) === 'Next result',
    'closing settings restores focus and disabling tooltips preserves the icon labels');
"""

FUNCTIONS = COMMON + r"""
check(resultLinks().length > 2 && currentResult() === resultLinks()[0] && !el('next').disabled &&
    resultStatus.textContent === resultLinks().length + ' functions.',
    'announce function results and enable navigation when another function is available');
query.focus();
await navigate(() => key(query,'ArrowDown'));
check(document.activeElement === query && named(currentResult()).includes(el('name').textContent) &&
    currentResult() !== resultLinks()[0] && all('#functions [aria-current=location]').length === 1 &&
    live(locationStatus) && locationStatus.textContent.includes(el('name').textContent),
    'keyboard stepping updates the current result while retaining input focus');
const locationBeforeFilter = location.hash;
setQuery(query, 'noSuchAccessibleReportFunction');
check(!resultLinks().length && !currentResult() && el('prev').disabled && el('next').disabled &&
    document.activeElement === query && location.hash === locationBeforeFilter &&
    /No matching functions/i.test(resultStatus.textContent),
    'a filter with no matches clears the current result and disables navigation without moving focus');
let resultUpdates = 0;
const observer = new MutationObserver(records => { resultUpdates += records.length; });
observer.observe(resultStatus, {childList:true, characterData:true, subtree:true});
setQuery(query, 'noSuchAccessibleReportFunction');
await Promise.resolve();
check(resultUpdates === 0, 'repeating an unchanged filter does not prompt another result announcement');
setQuery(query, '');
await Promise.resolve();
observer.disconnect();
check(resultLinks().length > 2 && named(currentResult()).includes(el('name').textContent) &&
    document.activeElement === query && resultUpdates === 1 &&
    resultStatus.textContent === resultLinks().length + ' functions.',
    'clearing a filter announces restored results and retains the current location');
"""

EMPTY = COMMON + r"""
check(el('name').textContent === 'Empty export' && !resultLinks().length && !currentResult() &&
    el('prev').disabled && el('next').disabled && !exposed(el('coverage')) && !exposed(el('marks')),
    'an empty export omits unavailable actions and has no current result');
check(one('#functions .message')?.textContent === 'No functions on this page',
    'explain the difference between an empty export and an ordinary filtered result');
check(live(resultStatus) && /No functions on this page/i.test(resultStatus.textContent),
    'announce the empty page through the results live region');
query.focus();
setQuery(query, 'gcd');
check(document.activeElement === query && !resultLinks().length && location.hash === '',
    'typing in an empty export neither moves focus nor invents a destination');
click('#imports');
check(/import uses/i.test(named(query)) && /No referenced imports/i.test(results.textContent) &&
    /No referenced imports/i.test(resultStatus.textContent),
    'empty import browsing has a mode-specific search label and empty state');
const commands = el('commands');
commands.focus();
commands.click();
const palette = el('commands-dialog'), field = el('commands-query'), list = el('commands-list');
const selectedOption = () => el(field.getAttribute('aria-activedescendant'));
check(palette.open && named(palette) === 'Commands' && document.activeElement === field &&
    field.getAttribute('role') === 'combobox' && field.getAttribute('aria-controls') === list.id &&
    list.getAttribute('role') === 'listbox' && selectedOption()?.getAttribute('role') === 'option',
    'associate the named palette field with its options and active descendant');
setQuery(field, 'project coverage');
check(!selectedOption() && !list.querySelector('[role=option]') && document.activeElement === field,
    'the palette excludes an unavailable command without leaving a stale active option');
setQuery(field, '');
const first = selectedOption();
check(first && key(field,'ArrowDown') && selectedOption() && selectedOption() !== first &&
    selectedOption().getAttribute('aria-selected') === 'true' && document.activeElement === field,
    'announce keyboard movement through the selected option while retaining focus in the combobox');
click('#commands-close');
check(!palette.open && document.activeElement === commands, 'return focus to the Commands button');
"""

EXTRA_PROBES = {
    "ui-screen-reader-functions": ("functions", FUNCTIONS),
    "ui-screen-reader-functions-narrow": ("functions", FUNCTIONS, "390,844"),
    "ui-screen-reader-empty": ("empty", EMPTY),
}

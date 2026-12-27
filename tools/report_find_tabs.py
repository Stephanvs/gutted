"""Probe pinned Find result tabs, independent navigation and recent query state."""

CHECKS = r"""
const findBar = el('find-bar'), findText = el('find-text'), findCount = el('find-count');
const tabs = el('find-tabs'), searchTab = el('find-tab-search'), recent = el('find-recent');
const currentRange = () => Array.from(CSS.highlights.get('find-current') ?? [])[0];
const markedText = () => Array.from(CSS.highlights.get('find-all') ?? []);
const currentLine = () => currentRange()?.startContainer.parentElement.closest('.row');
const position = () => {
    const range = currentRange();
    return range ? [currentLine()?.dataset.line ?? '', range.startOffset, range.endOffset, String(range)].join(':') : '';
};
const pinnedTabs = () => all('#find-tabs button[role=tab]').filter(tab => tab !== searchTab);
const activeTab = () => one('#find-tabs button[role=tab][aria-selected=true]');
function find(value) {
    findText.value = value;
    findText.dispatchEvent(new Event('input', {bubbles:true}));
}
function findKey(key, shiftKey=false) {
    findText.dispatchEvent(new KeyboardEvent('keydown', {key,shiftKey,bubbles:true,cancelable:true}));
}
function tabKey(tab, key) {
    tab.dispatchEvent(new KeyboardEvent('keydown', {key,bubbles:true,cancelable:true}));
}
function snapshot(message) {
    check(!!currentRange(), message + ' has a current result');
    return position();
}
function pickRecent(match) {
    const option = Array.from(recent.options).find(item => item.value && match(item));
    check(!!option, 'recent queries contain the requested saved query');
    recent.value = option.value;
    recent.dispatchEvent(new Event('change', {bubbles:true}));
}

press('f',true);
check(!findBar.hidden && tabs.getAttribute('role') === 'tablist' &&
      searchTab.getAttribute('role') === 'tab' && searchTab.getAttribute('aria-selected') === 'true' &&
      activeTab() === searchTab && !findText.readOnly && !findText.disabled,
      'open Find on its editable Search tab');
check(recent.tagName === 'SELECT' && findBar.scrollWidth <= findBar.clientWidth + 1,
      'recent queries are a native select and the Find bar fits the viewport');

find('a');
check(!findCount.textContent.includes('No matches') && currentRange(), 'search on Search before pinning');
findKey('Enter');
const aPosition = snapshot('the second a match');
click('#find-pin');
let pins = pinnedTabs();
check(pins.length === 1 && activeTab() === pins[0] && (findText.readOnly || findText.disabled),
      'pin the result set and activate its read-only input');
check(el('find-case').disabled && el('find-regex').disabled && el('find-scope').disabled &&
      !el('find-next').disabled && !el('find-prev').disabled,
      'pinned results lock query settings while retaining independent navigation');

searchTab.click();
check(activeTab() === searchTab && !findText.readOnly && !findText.disabled,
      'switch back to the independent editable Search tab');
find('while');
const whilePosition = snapshot('the while result');
click('#find-pin');
pins = pinnedTabs();
check(pins.length === 2 && activeTab() === pins[1], 'pin a second independent result set');

pins[0].click();
check(activeTab() === pins[0] && findText.value === 'a' && position() === aPosition,
      'switching back restores the first query and exact match position');
pins[1].click();
check(activeTab() === pins[1] && findText.value === 'while' && position() === whilePosition,
      'switching tabs restores the other query and independent position');
pins[1].focus();
tabKey(pins[1], 'Home');
check(activeTab() === searchTab, 'Home switches to Search from a focused result tab');
tabKey(searchTab, 'End');
check(activeTab() === pins[1], 'End switches to the last pinned tab');
tabKey(pins[1], 'ArrowLeft');
check(activeTab() === pins[0], 'left and right arrows move between report result tabs');

click('#find-rename');
const title = el('find-tab-title');
check(!title.hidden && document.activeElement === title, 'rename the active pinned result tab');
title.value = 'Loop search';
title.dispatchEvent(new KeyboardEvent('keydown', {key:'Enter',bubbles:true,cancelable:true}));
check(pins[0].textContent.includes('Loop search'), 'save a named result tab with Enter');

click('[data-layout=assembly]');
const selectedRow = all('#assembly .row').find(row => row.textContent.includes('CMP'));
check(!!selectedRow, 'fixture includes an assembly CMP result for an exact scope');
selectedRow.dispatchEvent(new MouseEvent('click', {ctrlKey:true,bubbles:true,cancelable:true}));
searchTab.click();
click('#find-scope');
click('#find-case');
click('#find-regex');
find('CMP');
check(el('find-case').getAttribute('aria-pressed') === 'true' &&
      el('find-regex').getAttribute('aria-pressed') === 'true' &&
      el('find-scope').getAttribute('aria-pressed') === 'true' && findCount.textContent === '1 / 1' &&
      currentLine()?.closest('#assembly'),
      'search the exact selected assembly scope with case-sensitive regular expressions');
const scopedLine = currentLine();
click('#find-pin');
pins = pinnedTabs();
const scopedPin = activeTab();
check(pins.includes(scopedPin) && findText.value === 'CMP', 'pin a query together with its search settings');

searchTab.click();
find('noSuchResultCanExist');
check(findCount.textContent === 'No matches' && !currentRange() && !markedText().length &&
      el('find-next').disabled && el('find-prev').disabled,
      'a nonmatching Search query clears old current and marked ranges');
selectedRow.dispatchEvent(new MouseEvent('click', {ctrlKey:true,bubbles:true,cancelable:true}));
pickRecent(option => option.textContent.includes('CMP'));
check(activeTab() === searchTab && findText.value === 'CMP' &&
      el('find-case').getAttribute('aria-pressed') === 'true' &&
      el('find-regex').getAttribute('aria-pressed') === 'true' &&
      el('find-scope').getAttribute('aria-pressed') === 'true' && findCount.textContent === '1 / 1' &&
      currentLine() === scopedLine,
      'recent search restores case, regex, exact scope and its current match without stale results');

scopedPin.click();
click('#find-close-tab');
check(!pinnedTabs().includes(scopedPin) && !findBar.hidden,
      'close the active pinned tab without closing Find');
pins = pinnedTabs();
check(pins.length === 2, 'closing one tab leaves other pinned results intact');
searchTab.click();
check(activeTab() === searchTab && findText.value === 'CMP' && currentRange(),
      'return to the independent Search query after closing its pin');
pins[0].focus();
tabKey(pins[0], 'Delete');
check(!pinnedTabs().includes(pins[0]) && pinnedTabs().length === 1,
      'Delete closes only the focused pinned result tab');
check(!findBar.hidden && findText.value === 'CMP' && currentRange() &&
      currentLine()?.closest('#assembly'), 'closing pins leaves Search and its recent result active');
click('#find-close');
check(findBar.hidden && !currentRange() && !markedText().length,
      'closing Find removes the last result highlights');
"""

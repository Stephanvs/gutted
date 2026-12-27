"""Probe the Commands > Open windows chooser for main and snapshot code views."""

CHECKS = r"""
function paletteCommand(name) {
    click('#commands');
    const query = el('commands-query');
    query.value = name;
    query.dispatchEvent(new Event('input', {bubbles:true}));
    return all('#commands-list button').find(button => button.dataset.command === name);
}
function openWindows() {
    const command = paletteCommand('Open windows');
    check(!!command && !command.disabled, 'offer Open windows in the Commands palette');
    command.click();
    check(el('windows-dialog').open && el('windows-list').getAttribute('role') === 'listbox',
          'open the keyboard-accessible windows list');
}
const dialog = el('windows-dialog'), list = el('windows-list');
const options = () => all('#windows-list button[role=option]');
const option = key => options().find(item => item.dataset.window === key);
const key = (node, value) => node.dispatchEvent(new KeyboardEvent('keydown',
    {key:value,bubbles:true,cancelable:true}));
const hash = location.hash;
function createSnapshot(kind) {
    const commandName = kind === 'source' ? 'New pseudocode view' : 'New assembly view';
    const command = paletteCommand(commandName);
    check(!!command && !command.disabled, 'offer ' + commandName + ' while the report has a current function');
    command.click();
    const tab = one('#snapshot-tablist button[role=tab][aria-selected=true]');
    const panel = tab && el(tab.getAttribute('aria-controls'));
    check(!!tab && panel.dataset.kind === kind && panel.dataset.index === '0' &&
          panel.dataset.address === '0x1001f40', 'create a distinct ' + kind + ' snapshot');
    return {tab, panel, key:'snapshot-' + tab.dataset.tabId};
}
function selectSnapshot(view) {
    openWindows();
    const row = option(view.key);
    check(!!row && row.dataset.kind === view.panel.dataset.kind &&
          row.dataset.pinned === view.panel.dataset.pinned,
          'list the snapshot with its view kind and pinned/following state');
    row.click();
    check(!dialog.open && location.hash === hash &&
          one('#snapshot-tablist button[role=tab][aria-selected=true]') === view.tab &&
          document.activeElement === view.panel.querySelector('.snapshot-code'),
          'activate and focus the selected snapshot without navigating');
}

openWindows();
check(options().map(item => item.dataset.window).includes('results') &&
      !!option('source') && !!option('assembly'),
      'list the visible results, pseudocode and assembly windows');
for (const name of ['results','source','assembly']) {
    const row = option(name);
    check(row.dataset.kind === name && row.textContent.trim() &&
          row.textContent.toLowerCase().includes('0x1001f40'),
          'show a name, kind and address for the ' + name + ' window');
}
const invoker = el('commands');
key(dialog, 'Escape');
check(!dialog.open && document.activeElement === invoker && location.hash === hash,
      'Escape closes the chooser, restores its invoker and leaves the report location alone');

openWindows();
const mainRows = options();
const listFirst = mainRows[0], listLast = mainRows[mainRows.length - 1];
check(document.activeElement === listFirst, 'focus the first available window when the chooser opens');
key(listFirst, 'Home');
check(document.activeElement === listFirst, 'Home highlights the first main window');
key(listFirst, 'End');
check(document.activeElement === listLast,
      'End highlights the last main window without opening a location');
key(listLast, 'ArrowUp');
check(document.activeElement === mainRows[mainRows.length - 2], 'ArrowUp moves the highlighted main window');
key(mainRows[mainRows.length - 2], 'ArrowDown');
check(document.activeElement === listLast && location.hash === hash,
      'ArrowDown moves the highlight and does not navigate');
key(dialog, 'Escape');
check(!dialog.open && document.activeElement === invoker, 'Escape exits keyboard browsing without navigation');
openWindows();
option('assembly').focus();
key(option('assembly'), 'Enter');
check(!dialog.open && location.hash === hash && document.activeElement === el('assembly').querySelector('.code'),
      'Enter activates and focuses assembly without changing the report URL');

openWindows();
option('source').focus();
key(option('source'), ' ');
check(!dialog.open && location.hash === hash && document.activeElement === el('source').querySelector('.code'),
      'Space activates and focuses pseudocode without navigation');

const sourceView = createSnapshot('source');
const assemblyView = createSnapshot('assembly');
check(sourceView.key !== assemblyView.key && sourceView.panel !== assemblyView.panel &&
      sourceView.panel.dataset.pinned === 'true' && assemblyView.panel.dataset.pinned === 'true',
      'keep multiple snapshots separate and start each pinned');
selectSnapshot(sourceView);
click('#snapshot-rename');
const title = el('snapshot-tab-title');
title.value = 'Pinned review source';
title.dispatchEvent(new KeyboardEvent('keydown', {key:'Enter',bubbles:true,cancelable:true}));
check(sourceView.tab.textContent.includes('Pinned review source') &&
      document.activeElement === sourceView.tab && sourceView.panel.dataset.pinned === 'true',
      'rename the pinned snapshot while retaining its active panel and pin state');
openWindows();
check(option(sourceView.key).textContent.includes('Pinned review source') &&
      option(sourceView.key).dataset.pinned === 'true' && option(assemblyView.key).dataset.pinned === 'true',
      'refresh renamed window labels without changing independent pin states');
click('#windows-close');

selectSnapshot(assemblyView);
click('#snapshot-pin');
check(assemblyView.panel.dataset.pinned === 'false', 'change only the assembly snapshot to following');
openWindows();
check(option(sourceView.key).dataset.pinned === 'true' && option(assemblyView.key).dataset.pinned === 'false',
      'list pinned and following snapshots independently');
option(assemblyView.key).focus();
key(option(assemblyView.key), ' ');
check(!dialog.open && one('#snapshot-tablist button[role=tab][aria-selected=true]') === assemblyView.tab &&
      document.activeElement === assemblyView.panel.querySelector('.snapshot-code') && location.hash === hash,
      'Space opens and focuses the following snapshot without navigation');

selectSnapshot(sourceView);
click('#snapshot-close');
check(!document.getElementById(sourceView.panel.id) &&
      one('#snapshot-tablist button[role=tab][aria-selected=true]') === assemblyView.tab &&
      document.activeElement === assemblyView.tab,
      'close the renamed snapshot from its code view');
openWindows();
check(!option(sourceView.key) && !!option(assemblyView.key) && option(assemblyView.key).dataset.pinned === 'false',
      'remove only the closed snapshot from Open windows');
click('#windows-close');

click('[data-layout=source]');
check(!el('assembly').offsetHeight && el('source').offsetHeight,
      'source-only layout hides the main assembly pane');
openWindows();
check(!!option('source') && !option('assembly') && !!option('results'),
      'omit the hidden assembly main pane while retaining visible source and results');
click('#windows-close');
click('[data-layout=assembly]');
check(!el('source').offsetHeight && el('assembly').offsetHeight,
      'assembly-only layout hides the main pseudocode pane');
openWindows();
check(!option('source') && !!option('assembly') && !!option(assemblyView.key),
      'omit the hidden pseudocode pane while retaining assembly and following snapshot');
click('#windows-close');
"""


EMPTY = r"""
click('#commands');
const query = el('commands-query');
query.value = 'Open windows';
query.dispatchEvent(new Event('input', {bubbles:true}));
const command = all('#commands-list button').find(button => button.dataset.command === 'Open windows');
check(!!command && !command.disabled, 'offer Open windows for an empty export');
command.click();
const dialog = el('windows-dialog'), list = el('windows-list');
check(dialog.open && !all('#windows-list button[role=option]').length &&
      el('windows-empty')?.textContent.trim(),
      'an export with no functions has an explicit empty windows state');
const invoker = el('commands');
dialog.dispatchEvent(new KeyboardEvent('keydown', {key:'Escape',bubbles:true,cancelable:true}));
check(!dialog.open && document.activeElement === invoker,
      'close the empty chooser and restore focus to the Commands button');
"""


FIXTURE = "functions"
EXTRA_PROBES = {
    "windows-empty": ("empty", EMPTY),
}

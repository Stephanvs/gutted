"""Probe independent offline report code-view tabs and their ordering and close actions."""

CHECKS = r"""
const snapshots = el('snapshots'), strip = el('snapshot-tablist'), views = el('snapshot-views');
const tabs = () => all('#snapshot-tablist button[role=tab]');
const selected = () => one('#snapshot-tablist button[role=tab][aria-selected=true]');
const order = () => tabs().map(tab => tab.dataset.tabId);
const panelOf = tab => el(tab.getAttribute('aria-controls'));
function activate(tab) {
    tab.click();
    check(selected() === tab && document.activeElement === tab,
          'activate and focus tab ' + tab.dataset.tabId);
    check(!panelOf(tab).hidden && tabs().filter(other => !panelOf(other).hidden).length === 1,
          'show only the selected view panel');
}
function issueViewCommand(kind) {
    const commandName = kind === 'source' ? 'New pseudocode view' : 'New assembly view';
    click('#commands');
    const query = el('commands-query');
    query.value = commandName;
    query.dispatchEvent(new Event('input', {bubbles:true}));
    const command = all('#commands-list button').find(button => button.dataset.command === commandName);
    check(!!command, 'offer ' + commandName + ' in the command palette');
    if (!command.disabled) command.click();
    return command;
}
function tryViewCommandAtLimit() {
    click('#commands');
    const query = el('commands-query');
    query.value = 'New pseudocode view';
    query.dispatchEvent(new Event('input', {bubbles:true}));
    const command = all('#commands-list button').find(button => button.dataset.command === 'New pseudocode view');
    if (command && !command.disabled) command.click();
}
function openView(kind) {
    const commandName = kind === 'source' ? 'New pseudocode view' : 'New assembly view';
    const before = new Set(order());
    const command = issueViewCommand(kind);
    check(!command.disabled, 'enable ' + commandName + ' below the tab limit');
    const created = tabs().find(tab => !before.has(tab.dataset.tabId));
    check(!!created && selected() === created, 'create and activate ' + commandName);
    check(panelOf(created)?.dataset.kind === kind && panelOf(created).dataset.index === '0' &&
          panelOf(created).dataset.address === '0x1001f40',
          'bind ' + commandName + ' to an independent gcd panel');
    check(!panelOf(created).hidden && snapshots.offsetHeight,
          'show the new code view and its tab strip');
    return created;
}
function dispatchTabKey(tab, key, altKey=false) {
    tab.dispatchEvent(new KeyboardEvent('keydown', {key,altKey,bubbles:true,cancelable:true}));
}
function dragAfter(source, target) {
    const transfer = new DataTransfer();
    transfer.setData('application/x-gutted-snapshot', source.dataset.tabId);
    source.dispatchEvent(new DragEvent('dragstart', {bubbles:true,cancelable:true,dataTransfer:transfer}));
    const rect = target.getBoundingClientRect();
    const options = {bubbles:true,cancelable:true,dataTransfer:transfer,clientX:rect.left + rect.width - 1,
        clientY:rect.top + rect.height / 2};
    target.dispatchEvent(new DragEvent('dragover', options));
    target.dispatchEvent(new DragEvent('drop', options));
    source.dispatchEvent(new DragEvent('dragend', {bubbles:true,dataTransfer:transfer}));
}
function closeByMiddle(tab) {
    tab.dispatchEvent(new MouseEvent('auxclick', {button:1,bubbles:true,cancelable:true}));
}
function fillTo(target) {
    let cycle = 0;
    while (tabs().length < target) {
        openView(cycle++ % 2 ? 'assembly' : 'source');
    }
    check(tabs().length === target, 'create exactly ' + target + ' code view tabs');
}
function assertStable(records) {
    for (const [id, original] of records) {
        const tab = tabs().find(item => item.dataset.tabId === id);
        check(!!tab && tab.getAttribute('aria-controls') === original.panelId &&
              panelOf(tab) === original.panel && panelOf(tab).dataset.kind === original.kind &&
              panelOf(tab).dataset.index === original.index && panelOf(tab).dataset.address === original.address,
              'preserve tab and panel identity for ' + id);
    }
}

check(snapshots.hidden && !tabs().length, 'report starts without code-view snapshots');
const pseudocode = openView('source');
const assembly = openView('assembly');
const sourceId = pseudocode.dataset.tabId, assemblyId = assembly.dataset.tabId;
const sourcePanel = panelOf(pseudocode), assemblyPanel = panelOf(assembly);
const identities = new Map([[sourceId, {panelId:pseudocode.getAttribute('aria-controls'), panel:sourcePanel,
    kind:sourcePanel.dataset.kind,index:sourcePanel.dataset.index,address:sourcePanel.dataset.address}],
    [assemblyId, {panelId:assembly.getAttribute('aria-controls'), panel:assemblyPanel,
    kind:assemblyPanel.dataset.kind,index:assemblyPanel.dataset.index,address:assemblyPanel.dataset.address}]]);
check(sourceId !== assemblyId && sourcePanel !== assemblyPanel &&
      sourcePanel.dataset.kind === 'source' && assemblyPanel.dataset.kind === 'assembly',
      'pseudocode and assembly views have separate stable identities');

dispatchTabKey(assembly, 'F2');
const title = el('snapshot-tab-title');
check(!title.hidden && document.activeElement === title, 'F2 opens the selected tab rename field');
const initialName = assembly.textContent;
for (const invalid of ['   ', pseudocode.textContent.toUpperCase(), 'X'.repeat(65), 'Foo\u202eBar']) {
    title.value = invalid;
    dispatchTabKey(title,'Enter');
    check(title.getAttribute('aria-invalid') === 'true' && document.activeElement === title &&
          el('snapshot-tab-error').textContent && assembly.textContent === initialName,
          'reject a blank, duplicate, oversized or misleading title without changing the open view');
}
dispatchTabKey(title,'Escape');
check(document.activeElement === assembly && assembly.textContent === initialName,
      'cancel a rejected rename and restore focus to the unmodified tab');
click('#snapshot-rename');
title.value = 'Assembly focus';
title.dispatchEvent(new KeyboardEvent('keydown', {key:'Enter',bubbles:true,cancelable:true}));
check(tabs().find(tab => tab.dataset.tabId === assemblyId).textContent.includes('Assembly focus') &&
      selected().dataset.tabId === assemblyId && document.activeElement.dataset.tabId === assemblyId,
      'rename preserves identity, active selection and focus');
assertStable(identities);

assembly.focus();
dispatchTabKey(assembly, 'ArrowLeft', true);
check(order().join() === [assemblyId,sourceId].join() && selected().dataset.tabId === assemblyId &&
      document.activeElement.dataset.tabId === assemblyId,
      'keyboard reorder moves the focused tab without changing its active panel');
dragAfter(assembly, pseudocode);
check(order().join() === [sourceId,assemblyId].join() && selected().dataset.tabId === assemblyId &&
      panelOf(assembly) === assemblyPanel,
      'pointer reorder moves the same tab and keeps its panel selected');
assertStable(identities);

const edgeOrder = order().join();
activate(pseudocode);
dispatchTabKey(pseudocode, 'ArrowLeft', true);
check(order().join() === edgeOrder && selected().dataset.tabId === sourceId,
      'keyboard reorder at the first tab boundary does not change order');
activate(assembly);
dispatchTabKey(assembly, 'ArrowRight', true);
check(order().join() === edgeOrder && selected().dataset.tabId === assemblyId,
      'keyboard reorder at the last tab boundary does not change order');

dispatchTabKey(assembly, 'Delete');
check(!tabs().some(tab => tab.dataset.tabId === assemblyId) && tabs().length === 1 &&
      selected().dataset.tabId === sourceId && document.activeElement.dataset.tabId === sourceId,
      'Delete closes the focused selected tab and focuses its surviving neighbor');
check(!document.getElementById(assemblyPanel.id), 'closing a view removes only its owned panel');
const replacementAssembly = openView('assembly');
const replacementPanel = panelOf(replacementAssembly);
closeByMiddle(pseudocode);
check(!tabs().some(tab => tab.dataset.tabId === sourceId) && selected() === replacementAssembly &&
      document.activeElement === replacementAssembly && !document.getElementById(sourcePanel.id) &&
      panelOf(replacementAssembly) === replacementPanel,
      'middle click closes an inactive view without changing the selected view');
closeByMiddle(replacementAssembly);
check(!tabs().length && snapshots.hidden && !document.getElementById(replacementPanel.id),
      'middle click closes the last view and hides the empty snapshot shell');

fillTo(8);
const eight = tabs().slice();
const idsAtLimit = order();
const limitPanels = new Set(all('#snapshot-views .snapshot-panel').map(panel => panel.id));
tryViewCommandAtLimit();
check(tabs().length === 8 && order().join() === idsAtLimit.join() &&
      new Set(all('#snapshot-views .snapshot-panel').map(panel => panel.id)).size === limitPanels.size,
      'refuse a ninth view without replacing a tab or leaving an extra panel');
if (el('commands-dialog')?.open) click('#commands-close');

const eighthIds = idsAtLimit.slice();
activate(eight[4]);
click('#snapshot-close-left');
check(order().join() === eighthIds.slice(4).join() && selected().dataset.tabId === eighthIds[4],
      'close left tabs while preserving the chosen tab and tabs to its right');
fillTo(8);
const afterLeft = order();
activate(tabs()[2]);
const rightAnchor = selected().dataset.tabId;
click('#snapshot-close-right');
check(order().join() === afterLeft.slice(0,3).join() && selected().dataset.tabId === rightAnchor,
      'close right tabs while preserving the chosen tab and tabs to its left');
fillTo(8);
const beforeOthers = order();
activate(tabs()[5]);
const onlyId = selected().dataset.tabId;
const onlyPanel = panelOf(selected());
click('#snapshot-close-others');
check(order().join() === onlyId && selected().dataset.tabId === onlyId && tabs().length === 1,
      'close all other views while preserving the chosen view identity');
check(beforeOthers.includes(onlyId) && panelOf(tabs()[0]) === onlyPanel &&
      tabs()[0].getAttribute('aria-controls') === onlyPanel.id,
      'the surviving tab still controls its original panel');
click('#snapshot-close-left');
check(tabs().length === 1 && selected().dataset.tabId === onlyId,
      'close-left at the first-tab boundary is harmless');
click('#snapshot-close-right');
check(tabs().length === 1 && selected().dataset.tabId === onlyId,
      'close-right at the last-tab boundary is harmless');
click('#snapshot-close');
check(!tabs().length && snapshots.hidden, 'close selected view and return to the ordinary report');
"""

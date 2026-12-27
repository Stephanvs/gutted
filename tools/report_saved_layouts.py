"""Verify named and automatic offline report window layouts with real code views."""

FIXTURE = "functions"

COMMON = r"""
const layoutDialog = el('saved-layouts'), layoutName = el('saved-layouts-name');
const choices = el('saved-layouts-select'), feedback = el('saved-layouts-status');
const autosave = el('saved-layouts-autosave');
const key = 'gutted.layouts.v1:' + location.pathname;
const raw = () => localStorage.getItem(key);
const stored = () => JSON.parse(raw());
const gcd = entries.find(entry => entry.listing.name === 'gcd');
const main = entries.find(entry => entry.listing.name === 'main');
const action = name => el('saved-layouts-' + name);
const layoutNames = () => Array.from(choices.options).filter(option => option.value).map(option => option.textContent);
const tabs = () => all('#snapshot-tablist [role=tab]');
const activeTab = () => one('#snapshot-tablist [role=tab][aria-selected=true]');
const panelOf = tab => el(tab.getAttribute('aria-controls'));

function command(label) {
    click('#commands');
    const query = el('commands-query');
    query.value = label;
    query.dispatchEvent(new Event('input',{bubbles:true}));
    const button = one(`#commands-list button[data-command="${label}"]`);
    check(button && !button.disabled, label + ' is available in Commands');
    button.click();
    check(!el('commands-dialog').open, 'dismiss Commands when running ' + label);
}

function openLayouts() {
    command('Window layouts');
    const box = layoutDialog.getBoundingClientRect();
    check(layoutDialog.open && box.left >= -1 && box.right <= innerWidth + 1 &&
        layoutDialog.scrollWidth <= layoutDialog.clientWidth + 1 &&
        ['select','name','save','update','load','delete','reset','autosave','close'].every(name => {
            const control = action(name).getBoundingClientRect();
            return control.width > 0 && control.left >= box.left && control.right <= box.right + 1;
        }), 'the layout dialog and its controls fit in the viewport');
}

function closeLayouts() {
    action('close').click();
    check(!layoutDialog.open, 'close Window layouts');
}

function saveLayout(name) {
    layoutName.value = name;
    layoutName.dispatchEvent(new Event('input',{bubbles:true}));
    action('save').click();
}

function selectLayout(name) {
    const option = Array.from(choices.options).find(row => row.textContent === name);
    check(option, 'list the layout ' + name);
    choices.value = option.value;
    choices.dispatchEvent(new Event('change',{bubbles:true}));
}

function withLayout(name, operation) {
    selectLayout(name);
    check(!action(operation).disabled, 'enable ' + operation + ' for ' + name);
    action(operation).click();
}

function keypress(node,key,altKey=false) {
    node.dispatchEvent(new KeyboardEvent('keydown',{key,altKey,bubbles:true,cancelable:true}));
}

function openTab(kind, name, pinned) {
    command(kind === 'source' ? 'New pseudocode view' : 'New assembly view');
    const tab = activeTab();
    check(tab && panelOf(tab).dataset.kind === kind, 'open a ' + kind + ' snapshot');
    click('#snapshot-rename');
    const title = el('snapshot-tab-title');
    title.value = name;
    keypress(title,'Enter');
    if (!pinned) click('#snapshot-pin');
    check(tab.textContent === name && panelOf(tab).dataset.pinned === String(pinned), 'configure ' + name);
    return tab;
}

function go(entry) {
    const anchor = all('#functions a.item').find(link => link.hash === '#' + entry.listing.at);
    check(anchor, 'find ' + entry.listing.name + ' in the report');
    return navigate(() => anchor.click());
}

function setPanels(mode,bytes,sync) {
    if (el('bytes').checked !== bytes) click('#bytes');
    if (el('sync').checked !== sync) click('#sync');
    if (one('[data-layout][aria-pressed=true]').dataset.layout !== mode) click(`[data-layout="${mode}"]`);
}

function panelsAre(mode,bytes,sync) {
    return one('[data-layout][aria-pressed=true]')?.dataset.layout === mode &&
        el('source').hidden === (mode === 'assembly') && el('assembly').hidden === (mode === 'source') &&
        el('bytes').checked === bytes && one('#assembly .code').classList.contains('compact') === !bytes &&
        el('sync').checked === sync;
}

function expectTabs(expected, name) {
    const actual = tabs();
    check(actual.length === expected.length && activeTab()?.textContent === name &&
        el('snapshots').hidden === !expected.length, 'restore the number of tabs and selected view');
    for (const [index,[title,kind,pinned,entry]] of expected.entries()) {
        const tab = actual[index], panel = panelOf(tab);
        const code = kind === 'source' ? entry.source.Recovered.text.text : entry.listing.text.text;
        check(tab.textContent === title && panel.dataset.kind === kind &&
            panel.dataset.pinned === String(pinned) && panel.dataset.address === entry.listing.at &&
            panel.hidden === (title !== name) && panel.querySelector('pre')?.textContent === code,
            'restore the order, behavior, function and exported listing of ' + title);
    }
}
"""

CHECKS = COMMON + r"""
check(gcd && main && panelsAre('both',false,true) && !tabs().length, 'start in the default report layout');
openTab('source','Pinned pseudocode',true);
const followingAssembly = openTab('assembly','Following assembly',false);
await go(main);
const pinnedAssembly = openTab('assembly','Pinned assembly',true);
const followingSource = openTab('source','Following pseudocode',false);
keypress(followingSource,'ArrowLeft',true);
followingAssembly.click();
setPanels('both',true,false);
const pinnedSourceTab = ['Pinned pseudocode','source',true,gcd];
const pinnedAssemblyTab = ['Pinned assembly','assembly',true,main];
const at = entry => [pinnedSourceTab,['Following assembly','assembly',false,entry],
    ['Following pseudocode','source',false,entry],pinnedAssemblyTab];
expectTabs(at(main),'Following assembly');

openLayouts();
check(!layoutNames().length && !autosave.checked, 'start with no named layouts and automatic saving off');
saveLayout('  Review  ');
check(layoutDialog.open && layoutNames().join() === 'Review' && /Saved layout/.test(feedback.textContent),
    'save a named layout with a trimmed name');
closeLayouts();

setPanels('assembly',false,true);
pinnedAssembly.click();
await go(gcd);
openLayouts();
saveLayout('Compact');
check(layoutNames().length === 2 && layoutNames().includes('Compact'), 'save a distinct second layout');
withLayout('Review','load');
check(panelsAre('both',true,false) && el('name').textContent === 'gcd' && /Loaded layout/.test(feedback.textContent),
    'loading restores split, bytes and line sync while leaving the primary listing on its current function');
expectTabs(at(gcd),'Following assembly');
closeLayouts();

setPanels('source',false,true);
const removed = tabs()[2];
keypress(removed,'Delete');
tabs()[0].click();
const updated = at(gcd).filter(tab => tab[0] !== 'Following pseudocode');
expectTabs(updated,'Pinned pseudocode');
openLayouts();
withLayout('Review','update');
check(layoutNames().length === 2 && /Updated layout/.test(feedback.textContent), 'update only the selected layout');
withLayout('Compact','load');
check(panelsAre('assembly',false,true), 'the second layout retains its original pane settings');
expectTabs(at(gcd),'Pinned assembly');
withLayout('Review','load');
check(panelsAre('source',false,true), 'load the updated pane configuration');
expectTabs(updated,'Pinned pseudocode');

action('reset').click();
check(panelsAre('both',false,true) && /Reset/.test(feedback.textContent) && layoutNames().length === 2,
    'reset restores default pane settings and keeps the saved layouts');
expectTabs([],undefined);
withLayout('Review','delete');
check(layoutNames().join() === 'Compact' && /Deleted layout/.test(feedback.textContent), 'delete only the selected layout');
withLayout('Compact','load');
check(panelsAre('assembly',false,true), 'the surviving saved layout is still loadable');
expectTabs(at(gcd),'Pinned assembly');
closeLayouts();
"""

AUTOSAVE = COMMON + r"""
const exit = () => window.dispatchEvent(new Event('pagehide'));
// Re-run the report's startup hook without replacing the browser probe document.
const reopen = () => reportLayouts.initialize();

openTab('assembly','Exit snapshot',true);
setPanels('assembly',true,false);
openLayouts();
saveLayout('Named arrangement');
check(!autosave.checked, 'creating a named layout leaves automatic saving off');
closeLayouts();
const beforeExit = raw();
exit();
check(raw() === beforeExit && stored().last === null, 'closing with automatic saving off does not write a layout');

openLayouts();
autosave.click();
check(autosave.checked && stored().autosave && /saved on exit/i.test(feedback.textContent),
    'enable automatic saving explicitly');
closeLayouts();
await go(main);
openTab('source','Exit follower',false);
setPanels('both',true,false);
exit();
check(stored().last.mode === 'both' && stored().last.bytes && !stored().last.sync &&
    stored().last.snapshots.active === 1 && stored().last.snapshots.tabs.length === 2 &&
    stored().items.map(item => item.name).join() === 'Named arrangement',
    'closing records the current arrangement independently of the named layout');

openLayouts();
action('reset').click();
closeLayouts();
check(panelsAre('both',false,true) && !tabs().length, 'reset the live workspace before reopening');
reopen();
check(panelsAre('both',true,false), 'startup restores the opted-in last layout');
expectTabs([['Exit snapshot','assembly',true,gcd],['Exit follower','source',false,main]],'Exit follower');

openLayouts();
check(autosave.checked, 'reopen shows the saved automatic layout preference');
autosave.click();
check(!autosave.checked && !stored().autosave && stored().last === null && /disabled/i.test(feedback.textContent),
    'opt out and discard the automatic snapshot');
action('reset').click();
closeLayouts();
const afterOptOut = raw();
exit();
reopen();
check(raw() === afterOptOut && panelsAre('both',false,true) && !tabs().length &&
    stored().items.map(item => item.name).join() === 'Named arrangement',
    'closing and reopening after opt-out leaves the default workspace and named layouts intact');
"""

STORAGE = COMMON + r"""
openTab('source','Storage snapshot',true);
setPanels('assembly',true,false);
openLayouts();
saveLayout('Original');
const baseline = raw();
check(layoutNames().join() === 'Original' && baseline, 'persist a valid named arrangement');
for (const [name,problem] of [['  ',/1 to 64/],['x'.repeat(65),/1 to 64/],['  Original  ',/already exists/i]]) {
    saveLayout(name);
    check(layoutDialog.open && problem.test(feedback.textContent) && raw() === baseline && layoutNames().join() === 'Original',
        'invalid or duplicate names leave the saved layout unchanged');
}
for (let i=2; i<=8; i++) saveLayout('Layout ' + i);
const atLimit = raw();
check(layoutNames().length === 8 && stored().items.length === 8, 'save eight distinct layouts');
saveLayout('Layout 9');
check(raw() === atLimit && layoutNames().length === 8 && /8 saved layouts/i.test(feedback.textContent),
    'reject a ninth name without evicting an existing layout');
withLayout('Layout 8','delete');
saveLayout('Layout 9');
check(layoutNames().length === 8 && layoutNames().includes('Layout 9') && !layoutNames().includes('Layout 8'),
    'deleting a named layout makes room for another');

const {getItem,setItem} = Storage.prototype;
try {
    const saved = raw();
    Storage.prototype.setItem = function(name,value) {
        if (name === key) throw new DOMException('Full','QuotaExceededError');
        return setItem.call(this,name,value);
    };
    withLayout('Original','delete');
    check(raw() === saved && layoutNames().includes('Original') && /storage|could not/i.test(feedback.textContent),
        'a failed write keeps its selected layout and explains the failure');
    autosave.click();
    check(!autosave.checked && raw() === saved && /storage|could not/i.test(feedback.textContent),
        'a failed preference write reverts the checkbox');
    Storage.prototype.setItem = setItem;
    closeLayouts();

    const changedAddress = at => {
        const preferences = JSON.parse(baseline);
        const layout = preferences.items[0].layout;
        if (at === undefined) delete layout.snapshots.tabs[0].at;
        else layout.snapshots.tabs[0].at = at;
        preferences.autosave = true;
        preferences.last = layout;
        return JSON.stringify(preferences);
    };
    setPanels('source',false,true);
    const existing = [['Storage snapshot','source',true,gcd]];
    for (const [label,invalid] of [
        ['invalid JSON','{'],
        ['oversized preferences',' '.repeat(64 * 1024) + baseline],
        ['a malformed address',changedAddress('bad address')],
        ['a missing address field',changedAddress(undefined)],
        ['an address outside the report',changedAddress('0xdeadbeef')],
    ]) {
        localStorage.setItem(key,invalid);
        reportLayouts.initialize();
        openLayouts();
        check(!layoutNames().length && !autosave.checked && !!feedback.textContent.trim() && panelsAre('source',false,true),
            'reject ' + label + ' and preserve the current pane settings');
        expectTabs(existing,'Storage snapshot');
        closeLayouts();
    }

    localStorage.setItem(key,baseline);
    Storage.prototype.getItem = function(name) {
        if (name === key) throw new DOMException('Denied','SecurityError');
        return getItem.call(this,name);
    };
    reportLayouts.initialize();
    openLayouts();
    check(!layoutNames().length && !autosave.checked && /unavailable|could not/i.test(feedback.textContent) &&
        panelsAre('source',false,true), 'blocked storage leaves the report usable and explains the failure');
    expectTabs(existing,'Storage snapshot');
    closeLayouts();
} finally {
    Storage.prototype.getItem = getItem;
    Storage.prototype.setItem = setItem;
}
"""

EXTRA_PROBES = {
    "saved-layouts-autosave": (FIXTURE, AUTOSAVE),
    "saved-layouts-storage": (FIXTURE, STORAGE),
}

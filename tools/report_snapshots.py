"""Verify pinned and following pseudocode and assembly views in an offline report."""

FIXTURE = "functions"

COMMON = r"""
const snapshots = el('snapshots');
const palette = el('commands-dialog'), query = el('commands-query');
const panel = () => one('#snapshot-views .snapshot-panel:not([hidden])');
const selectedTab = () => one('#snapshot-tabs [role=tab][aria-selected=true]');
const code = () => panel()?.querySelector('.snapshot-code');
const text = () => code()?.querySelector('pre')?.textContent;
const warning = () => panel()?.querySelector('.snapshot-warning');
const paging = () => panel()?.querySelector('.snapshot-paging');
const pager = label => Array.from(paging()?.querySelectorAll('button') ?? []).find(button =>
    button.textContent.trim() === label);
const lines = value => value.replace(/\n$/, '').split('\n');
function searchCommand(label) {
    click('#commands');
    query.value = label;
    query.dispatchEvent(new Event('input',{bubbles:true}));
    return all('#commands-list button').find(button => button.dataset.command === label);
}
function openView(label, kind) {
    const command = searchCommand(label);
    check(palette.open && command && !command.disabled, 'offer ' + label + ' in Commands');
    command.click();
    check(!palette.open && !snapshots.hidden && panel()?.dataset.kind === kind &&
          selectedTab()?.getAttribute('aria-controls') === panel().id,
        'open the new companion panel with its selected tab');
    return selectedTab();
}
function show(tab) {
    tab.click();
    check(selectedTab() === tab && panel()?.id === tab.getAttribute('aria-controls'),
        'show the corresponding companion panel');
}
function view(entry, kind, pinned) {
    const pin = el('snapshot-pin'), location = el('snapshot-location');
    check(panel()?.dataset.address === entry.listing.at && panel()?.dataset.kind === kind &&
          pin.getAttribute('aria-pressed') === String(pinned) && location.textContent.includes(entry.listing.name),
        `identify the ${pinned ? 'pinned' : 'following'} ${entry.listing.name} ${kind} view`);
}
function findMain(entry) {
    const anchor = all('#functions a.item').find(link => link.hash === '#' + entry.listing.at);
    check(anchor, 'find ' + entry.listing.name + ' in the primary report');
    return navigate(() => anchor.click());
}
function checkCode(expected, description) {
    const output = code();
    check(output?.tabIndex === 0 && output.getAttribute('role') === 'region' &&
          (output.getAttribute('aria-label') || output.getAttribute('aria-labelledby')) && typeof text() === 'string' &&
          text() === expected, description);
    check(!output.querySelector('a,.code,.row,[data-at]'),
        'companion text has no primary navigation targets or selection rows');
}
"""

CHECKS = COMMON + r"""
const gcd = entries.find(entry => entry.listing.name === 'gcd');
const main = entries.find(entry => entry.listing.name === 'main');
check(snapshots?.hidden && el('name').textContent === 'gcd' && gcd && main,
    'start with the ordinary report and no companion views');
const initialHash = location.hash, gcdSource = gcd.source.Recovered.text.text;
const sourceTab = openView('New pseudocode view','source');
view(gcd,'source',true);
checkCode(gcdSource,'read the actual exported gcd pseudocode in a focusable companion listing');
check(location.hash === initialHash && warning().hidden && paging().hidden,
    'a pinned companion opens without navigation, warnings or unnecessary paging');

// Retain the real declaration and add a long, scrollable source listing to the disposable report.
const originalMain = main.source.Recovered.text.text;
const extension = Array.from({length:850}, (_, index) =>
    `/* snapshot line ${index + 1} ${'x'.repeat(320)} */`);
const longMain = [...lines(originalMain), ...extension];
const sourcePage = (begin, end) => longMain.slice(begin,end).join('\n') + (end < longMain.length ? '\n' : '');
main.source.Recovered.text = {text:longMain.join('\n'), spans:[]};
await findMain(main);
check(el('name').textContent === 'main' && selectedTab() === sourceTab, 'navigate the primary report alongside the companion');
view(gcd,'source',true);
checkCode(gcdSource,'primary navigation leaves a pinned snapshot on its original function');

const assemblyTab = openView('New assembly view','assembly');
const mainAssembly = main.listing.text.text;
view(main,'assembly',true);
checkCode(mainAssembly,'read the actual exported main assembly in a separate companion');
check(warning().hidden && paging().hidden, 'keep the short assembly companion unpaged');
show(sourceTab);
click('#snapshot-pin');
view(main,'source',false);
checkCode(sourcePage(0,400),'unpinning follows the current function immediately and starts on its first page');
check(pager('Previous').disabled && !pager('Next').disabled &&
      paging().textContent.includes(`Lines 1–400 of ${longMain.length}`), 'show the first page bounds and disable Previous');

const primary = one('#source .code');
primary.scrollTop = 67;
const mainScroll = primary.scrollTop, mainText = primary.textContent, mainHash = location.hash;
pager('Next').click();
check(!pager('Previous').disabled && paging().textContent.includes(`Lines 401–800 of ${longMain.length}`),
    'advance the source companion independently to its second page');
checkCode(sourcePage(400,800),'the second page shows the exact corresponding source lines');
const scroller = code();
scroller.scrollTop = 173;
scroller.scrollLeft = 111;
const savedTop = scroller.scrollTop, savedLeft = scroller.scrollLeft;
check(savedTop > 0 && savedLeft > 0 && location.hash === mainHash &&
      primary.scrollTop === mainScroll && primary.textContent === mainText,
    'scroll both axes of the companion without paging, scrolling or navigating the primary listing');
show(assemblyTab);
checkCode(mainAssembly,'switching companions leaves the assembly listing on its own page');
show(sourceTab);
check(paging().textContent.includes(`Lines 401–800 of ${longMain.length}`) &&
      code().scrollTop === savedTop && code().scrollLeft === savedLeft && primary.scrollTop === mainScroll,
    'switching back restores the source page and both scroll positions');
pager('Next').click();
check(pager('Next').disabled && paging().textContent.includes(`Lines 801–${longMain.length} of ${longMain.length}`),
    'disable Next on the final source page');
checkCode(sourcePage(800,longMain.length),'show only the remaining source lines on the last page');

await findMain(gcd);
view(gcd,'source',false);
checkCode(gcdSource,'an unpinned snapshot follows subsequent main navigation');
check(paging().hidden, 'following a shorter function removes the old paging controls');
const pinnedSource = openView('New pseudocode view','source');
view(gcd,'source',true);
show(assemblyTab);
view(main,'assembly',true);
click('[data-layout=source]');
check(el('assembly').hidden && el('name').textContent === 'gcd', 'hide the primary assembly while keeping its companion');
await navigate(() => click('#snapshot-open'));
check(el('name').textContent === 'main' && !el('assembly').hidden &&
      document.activeElement === one('#assembly .code') && selectedTab() === assemblyTab && !snapshots.hidden,
    'open a pinned assembly snapshot in the primary workspace and focus the revealed pane');
checkCode(mainAssembly,'opening the primary listing leaves the mounted companion intact');
show(pinnedSource);
view(gcd,'source',true);
checkCode(gcdSource,'a second pseudocode view stays pinned alongside the following view');
show(sourceTab);
view(main,'source',false);
checkCode(sourcePage(0,400),'the following snapshot starts at the new function after returning to the main workspace');

const bounds = snapshots.getBoundingClientRect();
check(bounds.width > 0 && bounds.height > 0 && bounds.left >= -1 && bounds.right <= innerWidth + 1 &&
      [el('snapshot-pin'),el('snapshot-open')].every(button => {
          const box = button.getBoundingClientRect();
          return box.width > 0 && box.left >= -1 && box.right <= innerWidth + 1;
      }), 'the snapshot and its actions fit this viewport while wide code scrolls inside the listing');
"""

REFUSAL = COMMON + r"""
const entry = entries[0], reason = entry.source.Refused?.refusal;
check(reason?.message, 'the export contains a real decompiler refusal');
const sourceTab = openView('New pseudocode view','source');
view(entry,'source',true);
check(!warning().hidden && warning().textContent.includes(reason.message) &&
      code().textContent.includes('No pseudocode available.') && text() === undefined && paging().hidden,
    'explain the refusal without rendering empty code or offering phantom pages');
openView('New assembly view','assembly');
view(entry,'assembly',true);
checkCode(entry.listing.text.text,'the same function still has readable assembly after a decompiler refusal');
show(sourceTab);
check(warning().textContent.includes(reason.message) && text() === undefined,
    'switching back retains the original refusal instead of stale assembly');
"""

EMPTY = COMMON + r"""
check(entries.length === 0 && el('name').textContent === 'Empty export' && snapshots?.hidden,
    'an empty export starts with no companion panel');
for (const label of ['New pseudocode view','New assembly view']) {
    const action = searchCommand(label);
    check(!action || action.disabled, 'do not offer an enabled ' + label + ' for an empty export');
    query.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true,cancelable:true}));
    check(snapshots.hidden && !panel() && el('name').textContent === 'Empty export',
        'keyboard activation leaves the empty report intact');
    click('#commands-close');
}
"""

EXTRA_PROBES = {
    "snapshots-refusal": ("refusal", REFUSAL),
    "snapshots-empty": ("empty", EMPTY),
}

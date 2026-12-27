"""Explore confirmed call sites and follow code in an offline report."""

CONTROLS = r"""
const panel = el('calls-panel'), tree = el('calls-tree'), follow = el('calls-follow');
const items = () => all('#calls-tree [role=treeitem]');
const selected = () => one('#calls-tree [aria-selected=true]');
const named = name => items().filter(item => item.querySelector('b').textContent === name);
const root = () => items()[0].querySelector('b').textContent;
const sites = rows => rows.map(item => item.querySelector('.call-site').textContent);
function key(key,shiftKey=false) {
    tree.dispatchEvent(new KeyboardEvent('keydown',{key,shiftKey,bubbles:true,cancelable:true}));
}
function fits() {
    return panel.scrollWidth <= panel.clientWidth && tree.scrollWidth <= tree.clientWidth &&
        panel.getBoundingClientRect().bottom <= innerHeight && one('#assembly .code').clientHeight > 0;
}
"""

CHECKS = CONTROLS + r"""
check(panel.hidden && el('calls').getAttribute('aria-expanded') === 'false', 'call tree begins closed');
press('l',true);
check(!panel.hidden && tree === document.activeElement && follow.checked && fits(),
    'Alt+L opens the tree without covering the code');
check(root() === 'gcd' && items().length === 1 && el('calls-site').disabled,
    'an incoming reference in the listing never becomes a callee');
click('#calls-callers');
check(named('main').length === 1 && sites(named('main'))[0] === '0x1002267',
    'incoming edge shows caller and exact call instruction');
key('ArrowRight');
check(selected() === named('main')[0] && tree.getAttribute('aria-activedescendant') === selected().id,
    'right enters a branch');
key('ArrowLeft');
key('ArrowLeft');
check(items().length === 1 && selected().getAttribute('aria-expanded') === 'false', 'left returns and collapses');
click('#calls-tree .call-arrow');
named('main')[0].click();
follow.click();
click('[data-layout=source]');
check(el('calls').offsetWidth && el('calls').closest('#source'), 'keep the control in code-only view');
await navigate(() => key('Enter',true));
check(el('name').textContent === 'main' && root() === 'gcd' && !el('assembly').hidden &&
    one('#assembly .active')?.textContent.includes('CALL gcd') && location.hash.endsWith('/0x1002267'),
    'go to the incoming instruction from a pinned tree and reveal its assembly');
await navigate(() => click('#calls-target'));
check(el('name').textContent === 'gcd' && location.hash === '#0x1001f40',
    'target goes to the receiver even when the row names the caller');
await navigate(() => key('Enter'));
check(el('name').textContent === 'main' && root() === 'gcd', 'open the highlighted caller while pinned');
follow.click();
check(root() === 'main', 'resume following the current function immediately');
click('#calls-callees');
named('fibonacci')[0].querySelector('.call-arrow').click();
check(sites(named('fibonacci').slice(1)).join() === '0x10020bf,0x10020cd' &&
    named('fibonacci').slice(1).every(row => row.textContent.includes('recursive') && !row.hasAttribute('aria-expanded')),
    'keep both recursive call sites without expanding a cycle');
key('ArrowLeft');
check(named('fibonacci').length === 1, 'collapse one branch independently');
named('copy_twice')[0].click();
click('#calls-center');
check(!follow.checked && root() === 'copy_twice' && items().length === 8 &&
    sites(named('snprintf')).join() === '0x100214f,0x100216e', 'use a new root and retain repeated calls');
named('snprintf')[1].click();
check(el('calls-open').disabled && el('calls-target').disabled && !el('calls-site').disabled &&
    selected().textContent.includes('import'), 'allow only real navigation for external destinations');
click('#calls-full');
check(root() === 'int copy_twice(char *a)' && selected().textContent.includes('libc.so.6!snprintf') && fits(),
    'long labels use the recovered function signature and actual import library');
click('#calls-full');
await navigate(() => click('#calls-site'));
check(one('#assembly .active')?.textContent.includes('snprintf') && location.hash.endsWith('/0x100216e'),
    'go to the second of two calls through the import stub');
click('#calls-center');
check(root() === 'snprintf' && named('copy_twice').length === 2 &&
    el('calls-callers').getAttribute('aria-pressed') === 'true', 'inspect all callers of an import');
follow.click();
check(root() === 'copy_twice', 'return from the import to current code');
await navigate(() => click('#next'));
check(root() === el('name').textContent && root() === 'main', 'follow ordinary result navigation');
key('Escape');
check(panel.hidden && document.activeElement === el('calls'), 'escape returns focus to the control');
click('#commands');
all('#commands-list button').find(node => node.textContent.startsWith('Call tree')).click();
check(!panel.hidden && root() === 'main' && fits(), 'reopen from commands');
click('#calls-close');
"""

LEVEL_CONTROLS = CONTROLS + r"""
const layer = depth => items().filter(item => Number(item.getAttribute('aria-level')) === depth+1);
const hiddenCalls = row => row.querySelector('.call-hidden')?.textContent.trim();
function setNumber(id,value) {
    const input = el(id);
    input.value = value;
    input.dispatchEvent(new Event('change',{bubbles:true}));
}
function actAtDepth(action,depth) {
    setNumber('calls-depth',depth);
    click('#calls-' + action + '-level');
}
"""

PAGES = LEVEL_CONTROLS + r"""
// A synthetic fan-out exercises page boundaries independently of sample size.
const owner = functions[0].at, target = functions[1].at;
report.calls = Array.from({length:205},(_,i) => ({function:owner,site:'0x'+(205-i).toString(16),target}));
click('#calls');
setNumber('calls-fan-out',2);
check(sites(layer(1)).join() === '0x1,0x2' && hiddenCalls(items()[0]) === '203 hidden',
    'take the first two numeric call sites from shuffled outgoing edges');
setNumber('calls-fan-out','');
check(items().length === 100 && sites(items().slice(1)).slice(0,2).join() === '0x1,0x2' && fits(),
    'page a large tree in numeric call-site order even when report records are shuffled');
click('#calls-pages button:last-child');
check(selected().dataset.index === '100' && items().length === 100 && sites([selected()])[0] === '0x64',
    'next page picks the next call site in order');
key('ArrowUp');
check(selected().dataset.index === '99', 'arrow up crosses a page boundary');
key('End');
check(items().length === 6 && selected().dataset.index === '205' && fits(), 'end selects the last site');
key('ArrowLeft');
check(selected().dataset.index === '0', 'return to an ancestor on another page');
key('ArrowLeft');
check(items().length === 1 && !one('#calls-pages button'), 'collapsing removes stale page controls');
actAtDepth('expand',0);
layer(1)[0].click();
click('#calls-center');
click('#calls-callers');
setNumber('calls-fan-out',2);
check(sites(layer(1)).join() === '0x1,0x2' && hiddenCalls(items()[0]) === '203 hidden',
    'take the first two numeric call sites from shuffled incoming edges');
"""

EXPANSION = LEVEL_CONTROLS + r"""
const main = functions.find(entry => entry.label === 'main');
const expected = suffixes => suffixes.split(' ').map(site => '0x100' + site);
const mainSites = expected('21d1 2207 221a 2227 2238 2240 2248 225a 2267 2278 2280 2291 22a2 22b3 22c5 22d6 22de 22ef 22fb 231e');
const countdownSites = expected('1e43 1e4f 1e5b 1e67 1e73 1e81 1e8f');
const putsSites = [...countdownSites,'0x1002177'];
await navigate(() => { location.hash = main.href; });
click('#calls');
check(root() === 'main' && sites(layer(1)).join() === mainSites.join() && fits(),
    'show every direct callee in call-site order by default');
setNumber('calls-fan-out',6);
check(sites(layer(1)).join() === mainSites.slice(0,6).join() && hiddenCalls(items()[0]) === '14 hidden',
    'cap main at its first six calls and report the hidden count');
actAtDepth('expand',1);
check(sites(layer(2)).join() === countdownSites.slice(0,6).join() &&
    hiddenCalls(named('countdown')[0]) === '1 hidden', 'apply the limit within an expanded descendant');
setNumber('calls-fan-out','');
check(sites(layer(1)).join() === mainSites.join() && sites(layer(2)).join() === countdownSites.join() &&
    !items().some(hiddenCalls), 'restore omitted calls at both depths without closing countdown');

actAtDepth('expand',1);
check(['countdown','copy_twice','fibonacci'].every(name => named(name)[0].getAttribute('aria-expanded') === 'true') &&
    sites(named('snprintf')).join() === '0x100214f,0x100216e', 'expand all siblings at depth one and keep distinct repeated calls');
const recursive = named('fibonacci').slice(1);
check(sites(recursive).join() === '0x10020bf,0x10020cd' &&
    recursive.every(row => row.textContent.includes('recursive') && !row.hasAttribute('aria-expanded')),
    'both recursive rows remain terminal after bulk expansion');
actAtDepth('collapse',1);
check(sites(layer(1)).join() === mainSites.join() && !layer(2).length,
    'collapse all branches at depth one and retain their rows');
actAtDepth('expand',2);
check(!layer(2).length, 'leave children of collapsed branches hidden when expanding depth two');
actAtDepth('collapse',0);
check(items().length === 1 && items()[0].getAttribute('aria-expanded') === 'false', 'depth zero collapses the root');
actAtDepth('expand',0);
check(sites(layer(1)).join() === mainSites.join(), 'depth zero reopens the root');

actAtDepth('expand',1);
named('puts')[0].click();
click('#calls-center');
check(root() === 'puts' && el('calls-callers').getAttribute('aria-pressed') === 'true' &&
    sites(layer(1)).join() === putsSites.join(), 'inspect puts callers in call-site order');
setNumber('calls-fan-out',2);
check(sites(layer(1)).join() === putsSites.slice(0,2).join() && hiddenCalls(items()[0]) === '6 hidden',
    'limit callers and retain separate calls from the same function');
actAtDepth('expand',1);
check(sites(layer(2)).join() === '0x1002240,0x1002240', 'expand both occurrences of countdown in the callers tree');
setNumber('calls-fan-out','');
check(sites(layer(1)).join() === putsSites.join() && !items().some(hiddenCalls) && layer(2).length === 2,
    'restore omitted callers and keep the surviving paths open');
actAtDepth('expand',1);
check(sites(layer(2)).join() === [...Array(7).fill('0x1002240'),'0x10022fb'].join(),
    'expand the callers of every restored row in order');
actAtDepth('collapse',1);
check(!layer(2).length && sites(layer(1)).join() === putsSites.join() && fits(),
    'collapse all callers at the chosen depth and keep the report usable');
"""

CAPS = LEVEL_CONTROLS + r"""
// Reuse report functions for the wide tree and synthesize a distinct chain for the depth cap.
const [owner, wide, branch, leaf] = functions;
const chain = Array.from({length:65},(_,i) => {
    const at = '0x' + (0x700000+i*16).toString(16), name = 'level-' + (i+1), index = functions.length;
    functions.push({at,name,label:name,i:index,href:'#'+at});
    addresses.set(at,index);
    return at;
});
const callsBetween = (source,target,start) => Array.from({length:256},(_,i) => (
    {function:source.at,target:target.at,site:'0x'+(start+i).toString(16)}));
report.calls = [
    ...chain.map((at,i) => ({function:i ? chain[i-1] : owner.at,target:at,site:'0x'+(i+1).toString(16)})),
    {function:owner.at,target:wide.at,site:'0x100'},
    ...callsBetween(wide,branch,0x1000), ...callsBetween(branch,leaf,0x2000),
];
click('#calls');
setNumber('calls-fan-out',1);
for (let depth=1; depth<64; depth++) actAtDepth('expand',depth);
const last = named('level-64')[0];
check(items().length === 65 && layer(64)[0] === last && last.textContent.includes('depth limit') &&
    !last.hasAttribute('aria-expanded'), 'stop a unique chain at depth 64');
actAtDepth('expand',64);
check(!named('level-65').length && items().length === 65, 'bulk expansion respects the depth limit');

setNumber('calls-fan-out','');
named(wide.label)[0].click();
click('#calls-center');
actAtDepth('expand',1);
check(el('calls-status').textContent.includes('Tree limit reached'), 'report when the batch reaches the total tree limit');
key('End');
check(Number(selected().dataset.index) === 65536 && items().length <= 100,
    'stop bulk expansion at 65,537 model rows while paging the rendered nodes');
actAtDepth('collapse',1);
key('Home');
check(items().length === 100 && !layer(2).length, 'collapse all wide branches across pages');
setNumber('calls-fan-out',2);
actAtDepth('expand',1);
check(items().length === 7 && layer(1).length === 2 && layer(2).length === 4 &&
    [items()[0],...layer(1)].every(row => hiddenCalls(row) === '254 hidden'),
    'a smaller fan-out permits both branches to expand within the total limit');
"""

EXTRA_PROBES = {
    "calls-pages": ("functions", PAGES, "390,844"),
    "calls-expansion": ("functions", EXPANSION, "390,844"),
    "calls-caps": ("functions", CAPS),
}

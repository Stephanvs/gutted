"""Check function entry evidence in the offline Coverage dialog."""

FIXTURE = "stripped"

CHECKS = r"""
const box = () => el('entry-evidence');
const heading = () => one('#entry-evidence summary').textContent;
const fits = () => [el('coverage-dialog'), box()].every(node => node.scrollWidth <= node.clientWidth) &&
    el('coverage-dialog').getBoundingClientRect().right <= window.innerWidth;
click('#coverage');
check(!box().open && one('#entry-evidence summary strong').textContent === 'Function entry evidence' &&
      heading().includes('entry · 0x1001930'), 'start with the active function and a collapsed disclosure');
click('#entry-evidence summary');
check(one('#entry-evidence .entry-author').textContent === 'Recorded by elf' &&
      one('#entry-evidence .entry-empty').textContent.includes('No incoming calls or pointers') &&
      !one('#entry-evidence .entry-unavailable'), 'distinguish an empty incoming list from missing evidence');
click('#discovery summary');
click('#close-coverage');
await navigate(() => click('.item[href="#0x1001cc0"]'));
click('[data-layout=source]');
click('#coverage');
check(box().open && el('discovery').open && all('#entry-evidence').length === 1 &&
      heading().includes('main · 0x1001cc0') && !one('#entry-evidence .entry-empty'),
      'update the active entry without resetting the project decisions');
check(one('#entry-evidence .entry-author').textContent === 'Recorded by constants' &&
      /^1 reference\b\D+1\b.*claim/.test(one('#entry-evidence .entry-counts').textContent),
      'show the analysis that recorded main and the number of supporting claims');
const rows = all('#entry-evidence li.entry-reference');
check(rows.length === 1 && rows[0].textContent.includes('also claimed entry') &&
      rows[0].textContent.includes('function 0x1001930 · operand 0'), 'identify the claiming unit and operand');
const link = rows[0].querySelector('.entry-site a');
check(link.textContent === 'Pointer from entry · 0x100194d' && link.hash === '#0x1001930/0x100194d' && fits(),
      'link the pointer to the exact exported instruction and fit the dialog');
await navigate(() => link.click());
check(!el('coverage-dialog').open && el('name').textContent === 'entry' && el('assembly').offsetHeight &&
      el('status').textContent === '0x100194d' && one('#assembly .active').textContent.includes('LEA RDI,[main]'),
      'close Coverage and select the pointer instruction even from source-only layout');
click('#coverage');
check(box().open && heading().includes('entry · 0x1001930') && one('#entry-evidence .entry-empty') &&
      !one('#entry-evidence .entry-reference') && fits(), 'replace the previous references on return');
"""

SELECTION = r"""
click('#coverage');
click('#entry-evidence summary');
const row = one('#entry-evidence .entry-reference');
check(one('#entry-evidence summary').textContent.includes('gcd · 0x1001f40') &&
      /^1 reference\b\D+0\b.*claim/.test(one('#entry-evidence .entry-counts').textContent),
      'an incoming call alone does not establish an entry claim');
check(row.querySelector('.entry-site span').textContent === 'Call from 0x1002267' &&
      row.textContent.includes('Site outside this export') && !row.querySelector('a'),
      'show the omitted caller as text without a dead link');
check(row.textContent.includes('flow') && row.textContent.includes('reference only') &&
      row.textContent.includes('function 0x10021a0 · operand 0'), 'retain the omitted caller’s provenance');
"""

LIMITS = r"""
const literal = '測試 <img src=x>\u202e' + 'x'.repeat(180);
const escaped = '測試 <img src=x>\\u202e';
report.functions[0].evidence = {
    at:'0x1001930', author:literal, trace_truncated:true,
    decision:{at:'0x1001930', accepted:true, reason:literal},
    claims:1, total:11, more:'2',
    rows:[
        {from:'0x101', operand:1, kind:'Call', author:literal, unit:'Whole', claims_entry:true},
        {from:'0x102', operand:2, kind:'Pointer', author:'flow', unit:{Place:{at:'0x100'}}, claims_entry:false}
    ]
};
report.functions[1].evidence = null;
click('#coverage');
click('#entry-evidence summary');
const box = el('entry-evidence'), list = box.querySelector('ul');
const rows = all('#entry-evidence .entry-reference');
check(/^11 references\b\D+1\b.*claim/.test(box.querySelector('.entry-counts').textContent) && rows.length === 2 &&
      box.querySelector('.limited').textContent.includes('Showing 2 of 11 references.') &&
      box.querySelector('.limited code').textContent === 'gut entry-evidence 0x1001930 --after 2',
      'retain whole counts and the continuation command for a partial page');
check(box.querySelector('.entry-trial').textContent.includes('Leftover code trial · Accepted') &&
      box.querySelector('.entry-trace').textContent.includes('not retained'),
      'distinguish a recorded trial from incomplete discovery history');
check([box.querySelector('.entry-author'), box.querySelector('.entry-trial'), rows[0]]
      .every(node => node.textContent.includes(escaped)) && !box.querySelector('img'),
      'render markup literally and expose direction controls in authors and reasons');
check(rows[0].textContent.includes('whole program · operand 1') &&
      rows[1].textContent.includes('region piece 0x100 · operand 2'), 'distinguish program and region evidence');
check(list.tabIndex === 0 && list.getAttribute('aria-label') === 'Incoming calls and pointers' &&
      [el('coverage-dialog'), box, list].every(node => node.scrollWidth <= node.clientWidth),
      'keep long labels within the focusable list on narrow screens');
click('#close-coverage');
await navigate(() => click('#next'));
click('#coverage');
check(one('#entry-evidence summary').textContent.includes('0x1001960') &&
      one('#entry-evidence .entry-unavailable').textContent.includes('unavailable') &&
      !one('#entry-evidence :is(.entry-empty, .entry-counts, .entry-trial, .entry-trace, .limited, ul)'),
      'missing evidence replaces stale counts, trials and references without implying zero');
"""

OVERVIEW_NAVIGATION = r"""
check(report.functions.length === 1 && el('name').textContent === 'gcd', 'use the single-function coverage export');
await navigate(() => { location.hash = '#0x1001f40/0x1001f55'; });
click('[data-layout=source]');
click('#coverage');
const dialog = el('coverage-dialog');
const strip = el('address-overview');
const readout = el('overview-location');
const functionsOnStrip = Array.from(strip.querySelectorAll('button.overview-segment[data-kind=Function]'));
const exported = functionsOnStrip.find(segment => segment.dataset.start === '0x1001f40');
const omitted = functionsOnStrip.find(segment => segment !== exported);
check(dialog.open && exported && omitted && strip.querySelector('[data-kind=Data]'),
      'the mapped strip distinguishes data and includes both exported and omitted code');
const current = location.hash;
omitted.click();
check(dialog.open && location.hash === current && readout.textContent.includes(omitted.dataset.start) &&
      /outside.*export/i.test(readout.textContent), 'describe omitted code at its address and keep the report in place');
await navigate(() => exported.click());
check(!dialog.open && el('name').textContent === 'gcd' && el('assembly').offsetHeight &&
      el('status').textContent === exported.dataset.start && one('#assembly .active')?.textContent.includes('PUSH'),
      'activate the exported function address and show its assembly from source-only layout');
"""

OVERVIEW_FIXTURE = r"""
const first = '#2a:0x20000000000001', start = '#2a:0x20000000000002', last = '#2a:0x20000000000005';
const padding = '#2a:0x20000000000006', undefinedStart = '#2a:0x20000000000007';
const distant = '#2a:0x200000000f0001', imported = 'external:0x20000000000001';
const segment = (kind,start,last=start) => ({kind,start,last});
report.coverage.overview = {
    regions: [
        {name:'Bank <img data-test-overview>', space:'bank', start:first, last:undefinedStart, segments:[
            segment('Data',first), segment('Function',start,last), segment('Padding',padding),
            segment('Undefined',undefinedStart),
        ]},
        {name:'Far bank', space:'bank', start:distant, last:distant, segments:[segment('Data',distant)]},
        {name:'External imports', space:'external', start:imported, last:imported, segments:[segment('Import',imported)]},
    ],
    truncated:false,
};
click('#coverage');
const strip = el('address-overview'), overviewReadout = el('overview-location');
const overviewSegments = () => all('#address-overview button.overview-segment');
const atOverview = at => overviewSegments().find(item => item.dataset.start === at);
"""

OVERVIEW_SPARSE = OVERVIEW_FIXTURE + r"""
const regions = Array.from(strip.querySelectorAll('.overview-region'));
check(regions.length === 3 && regions.every(row => row.querySelector('.overview-strip')) &&
      regions[0].textContent.includes('Bank <img data-test-overview>') && !strip.querySelector('img') &&
      regions[1].textContent.includes('Far bank') && regions[2].textContent.includes('External imports'),
      'keep sparse mapped ranges and their literal names in separate rows');
check(overviewSegments().map(item => item.dataset.start).join() === [first,start,padding,undefinedStart,distant,imported].join() &&
      atOverview(first).dataset.kind === 'Data' && atOverview(imported).dataset.kind === 'Import',
      'keep exact and distinct addresses, including equal offsets in different spaces');
const range = atOverview(start);
check(range.dataset.last === last, 'retain the inclusive endpoint above the safe integer limit');
range.focus();
check(document.activeElement === range && overviewReadout.textContent.includes(start) &&
      overviewReadout.textContent.includes(last) && /function/i.test(overviewReadout.textContent),
      'focusing a segment reports its exact qualified range and classification');
range.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowRight',bubbles:true,cancelable:true}));
check(document.activeElement === atOverview(padding) && overviewReadout.textContent.includes(padding) &&
      /padding/i.test(overviewReadout.textContent), 'move focus to the next classified segment with the keyboard');
const importSegment = atOverview(imported);
importSegment.dispatchEvent(new PointerEvent('pointerenter',{pointerType:'mouse'}));
check(overviewReadout.textContent.includes(imported) && /import/i.test(overviewReadout.textContent),
      'hovering an import preserves its exact address and space');
const current = location.hash;
const bounds = range.getBoundingClientRect();
range.dispatchEvent(new MouseEvent('click',{bubbles:true,detail:1,
    clientX:bounds.left + bounds.width * 0.875, clientY:bounds.top + bounds.height / 2}));
check(location.hash === current && overviewReadout.textContent.includes(last) &&
      /outside.*export/i.test(overviewReadout.textContent), 'map a mouse click to the exact high byte inside a segment');
atOverview(distant).click();
check(location.hash === current && el('coverage-dialog').open && overviewReadout.textContent.includes(distant) &&
      /outside.*export/i.test(overviewReadout.textContent), 'report a distant outside-export address without navigating');
check(el('coverage-dialog').scrollWidth <= el('coverage-dialog').clientWidth, 'fit the mapped overview in the dialog');
"""

OVERVIEW_LEGEND = OVERVIEW_FIXTURE + r"""
const legend = el('overview-legend');
const swatches = Array.from(legend.querySelectorAll('input[type=color][data-kind]'));
const classifications = ['Data','Function','Import','Padding','Undefined'];
check(swatches.map(input => input.dataset.kind).sort().join() === classifications.join() &&
      swatches.every(input => {
          const label = input.getAttribute('aria-label') ?? input.labels?.[0]?.textContent;
          return label?.toLowerCase().includes(input.dataset.kind.toLowerCase());
      }), 'label a color control for every overview classification');
const fill = item => getComputedStyle(item).backgroundColor;
const defaults = swatches.map(input => input.value);
const original = overviewSegments().map(fill);
const data = swatches.find(input => input.dataset.kind === 'Data');
const functions = swatches.find(input => input.dataset.kind === 'Function');
function change(input,value) {
    input.value = value;
    input.dispatchEvent(new Event('input',{bubbles:true}));
}
change(data,'#123456');
check(data.value === '#123456' && fill(atOverview(first)) === 'rgb(18, 52, 86)' &&
      fill(atOverview(distant)) === 'rgb(18, 52, 86)' && fill(atOverview(imported)) === original[5],
      'changing one legend color updates its segments throughout the strip');
change(functions,'#a25476');
check(fill(atOverview(start)) === 'rgb(162, 84, 118)' && fill(atOverview(first)) === 'rgb(18, 52, 86)',
      'edit another classification independently');
click('#close-coverage');
click('#coverage');
check(fill(atOverview(start)) === 'rgb(162, 84, 118)' && fill(atOverview(distant)) === 'rgb(18, 52, 86)',
      'keep the chosen colors while the report stays open');
click('#overview-reset');
check(all('#overview-legend input[type=color][data-kind]').map(input => input.value).join() === defaults.join() &&
      overviewSegments().map(fill).join() === original.join(), 'reset restores the legend controls and strip colors together');
"""

OVERVIEW_ZOOM = r"""
const base = 0x20000000000001n, firstLast = base + 0x7fffn;
const far = base + 0x9000n, end = far + 6n;
const hex = value => '0x' + value.toString(16);
const region = (name,start,last) => ({
    name, space:'memory', start:hex(start), last:hex(last), segments:[{start:hex(start), last:hex(last), kind:'Data'}],
});
report.coverage.overview = {regions:[region('Large region',base,firstLast), region('Distant region',far,end)], truncated:false};
click('#coverage');
const envelope = end - base + 1n;
function viewport() {
    const view = el('overview-view');
    const first = BigInt(view.dataset.start), last = BigInt(view.dataset.last);
    return {view, first, last, size:last-first+1n};
}
function fixedScale(value,numerator,denominator,apply) {
    el('overview-scale').value = value;
    apply();
    const state = viewport();
    const pixels = BigInt(Math.floor(state.view.getBoundingClientRect().width * 1024));
    const unit = 1024n * denominator;
    const bytes = (pixels * numerator + unit - 1n) / unit;
    const shown = el('overview-viewport').textContent;
    check(state.view.dataset.scale === value && state.size === bytes && shown.includes(hex(state.first)) &&
          shown.includes(hex(state.last)) && state.first >= base && state.last <= end,
          'use the exact requested bytes per pixel and display the inclusive viewport');
    return state;
}

check(all('#address-overview .overview-region').length === 2, 'fit starts with both sparse regions');
click('#overview-zoom-in');
const zoomed = viewport();
check(zoomed.size < envelope && zoomed.first >= base && zoomed.last <= end, 'zoom in narrows the space above 2^53');
click('#overview-zoom-out');
const afterOut = el('overview-view')?.dataset.start ? viewport().size : envelope;
check(afterOut > zoomed.size && afterOut <= envelope, 'zoom out shows a wider window within the mapped envelope');

const fixed = fixedScale('1.5',3n,2n,() => el('overview-scale').form.requestSubmit());
const bounds = fixed.view.getBoundingClientRect();
const visibleData = fixed.view.querySelector('.overview-segment[data-kind=Data]');
function clickPixel(x) {
    visibleData.dispatchEvent(new MouseEvent('click',{bubbles:true,detail:1,
        clientX:bounds.left + x, clientY:bounds.top + bounds.height / 2}));
    return BigInt(el('overview-location').textContent.match(/0x[0-9a-f]+/i)[0]);
}
const nearByte = clickPixel(12), farByte = clickPixel(20);
check(nearByte >= fixed.first && farByte <= fixed.last && farByte - nearByte === 12n,
      'eight CSS pixels step by exactly twelve bytes at the fixed 1.5 scale');
const half = (fixed.size + 1n) / 2n;
const limit = end - fixed.size + 1n;
const right = fixed.first + half < limit ? fixed.first + half : limit;
click('#overview-pan-right');
const panned = viewport();
check(panned.first === right && panned.first > fixed.first && panned.size === fixed.size &&
      panned.view.dataset.scale === '1.5', 'pan right by half a viewport at the same scale');
click('#overview-pan-left');
const left = right - half > base ? right - half : base;
const back = viewport();
check(back.first === left && back.first < panned.first && back.size === fixed.size, 'pan left by half a viewport');

const expanded = fixedScale('3.25',13n,4n,() => click('#overview-apply-scale'));
check(expanded.size > fixed.size, 'the Apply control uses the new decimal scale');
el('overview-scale').value = '0';
click('#overview-apply-scale');
const retained = viewport();
check(el('overview-scale').getAttribute('aria-invalid') === 'true' &&
      retained.first === expanded.first && retained.last === expanded.last && retained.view.dataset.scale === '3.25',
      'a zero scale leaves the previous viewport and valid scale in place');
click('#overview-fit');
check(!one('#overview-view[data-start],#overview-view[data-last],#overview-view[data-scale]') &&
      all('#address-overview .overview-region').length === 2 &&
      one(`#address-overview [data-start="${hex(base)}"]`)?.dataset.last === hex(firstLast) &&
      one(`#address-overview [data-start="${hex(far)}"]`)?.dataset.last === hex(end),
      'fit clears the viewport and restores both mapped ranges at exact addresses');
"""

OVERVIEW_SELECT = r"""
const lo = '0x1001f42', hi = '0x1001f49';
const before = '0x1001f40', lowerSegment = '0x1001f41', after = '0x1001f4a', lowEnd = '0x1001f6d';
const highStart = '0x20000000000001', highEnd = '0x20000000000007', highStop = '0x20000000000005';
const qualified = '#2a:0x20000000000005';
const segment = (kind,start,last=start) => ({kind,start,last});
report.coverage.overview = {
    regions: [
        {name:'Exported function', space:'memory', start:before, last:lowEnd, segments:[
            segment('Function',before), segment('Function',lowerSegment,hi), segment('Function',after,lowEnd),
        ]},
        {name:'Distant main memory', space:'memory', start:highStart, last:highEnd,
            segments:[segment('Data',highStart,highEnd)]},
        {name:'Qualified data', space:'bank', start:qualified, last:qualified,
            segments:[segment('Data',qualified)]},
    ],
    truncated:false,
};
click('#coverage');
const selection = el('overview-selection');
const at = value => one(`#address-overview button.overview-segment[data-start="${value}"]`);
const listingRow = value => one(`#assembly .Address[data-at="${value}"]`).closest('.row');
const ranges = () => addressSelection.snapshot().map(([first,last]) =>
    '0x' + first.toString(16) + '–0x' + last.toString(16)).join();
function shiftClick(item,value) {
    const offset = text => BigInt(text.split(':').at(-1));
    const first = offset(item.dataset.start), last = offset(item.dataset.last);
    const fraction = (Number(offset(value) - first) + 0.5) / Number(last - first + 1n);
    const box = item.getBoundingClientRect();
    item.dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true,detail:1,shiftKey:true,
        clientX:box.left + box.width * fraction, clientY:box.top + box.height / 2}));
}

const hash = location.hash;
shiftClick(at(lowerSegment),hi);
check(!ranges() && selection.textContent.includes(hi) && at(lowerSegment).dataset.anchor === 'true',
      'the first Shift-click marks the segment containing its exact anchor byte');
shiftClick(at(lowerSegment),lo);
const lowRange = lo + '–' + hi;
check(ranges() === lowRange && selection.textContent.includes(lo) && selection.textContent.includes(hi) &&
      at(lowerSegment).dataset.selected === 'true' && at(lowerSegment).dataset.anchor !== 'true' &&
      at(before).dataset.selected !== 'true' &&
      listingRow(lowerSegment).classList.contains('address-selected') && !listingRow(before).classList.contains('address-selected') &&
      !listingRow(after).classList.contains('address-selected') && location.hash === hash && el('coverage-dialog').open,
      'reversed endpoints select exact inclusive bytes and paint their assembly rows without navigating');

addressSelection.replace([[BigInt(lowerSegment),BigInt(lo)],[BigInt(hi),BigInt(hi)]]);
const pieces = at(lowerSegment).querySelectorAll('.overview-selected-bytes');
check(pieces.length === 2 && pieces[0].getBoundingClientRect().right < pieces[1].getBoundingClientRect().left,
      'non-touching byte selections keep a visible gap within the same overview segment');
addressSelection.replace([[BigInt(lo),BigInt(hi)]]);
shiftClick(at(highStart),highStop);
check(ranges() === lowRange && selection.textContent.includes(highStop), 'an odd high address starts a new anchor');
shiftClick(at(qualified),qualified);
check(ranges() === lowRange && at(highStart).dataset.anchor === 'true' &&
      selection.textContent.includes('Address selection uses main memory.'),
      'a qualified endpoint leaves the applied range intact and explains the restriction');
shiftClick(at(highStart),highStart);
const highRange = highStart + '–' + highStop;
check(ranges() === highRange && selection.textContent.includes(highStart) && selection.textContent.includes(highStop) &&
      at(highStart).dataset.selected === 'true' && at(lowerSegment).dataset.selected !== 'true' &&
      !listingRow(lowerSegment).classList.contains('address-selected'),
      'the pending high anchor survives the qualified click and commits an exact main-memory range');

click('#close-coverage');
click('#address-selection-open');
check(el('address-selection').open && one('#address-selection-ranges li')?.textContent === highRange &&
      /1 range.*5 bytes/.test(el('address-selection-status').textContent),
      'the report selection dialog shows the identical range and inclusive byte count');
"""

EXTRA_PROBES = {
    "coverage-entry-selection": ("coverage-selected", SELECTION, "390,844"),
    "coverage-entry-limits": (FIXTURE, LIMITS, "390,844"),
    "coverage-overview-navigation": ("coverage-selected", OVERVIEW_NAVIGATION),
    "coverage-overview-sparse": ("coverage-selected", OVERVIEW_SPARSE, "390,844"),
    "coverage-overview-legend": ("coverage-selected", OVERVIEW_LEGEND, "390,844"),
    "coverage-overview-zoom": ("coverage-selected", OVERVIEW_ZOOM, "390,844"),
    "coverage-overview-select": ("coverage-selected", OVERVIEW_SELECT, "390,844"),
}

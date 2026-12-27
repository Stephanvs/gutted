"""Verify bundled release notes, startup tips, and their local preferences."""

FIXTURE = "functions"

COMMON = r"""
const guidance = el('startup-guidance'), notice = el('startup-release-notice'), tip = el('startup-tip');
const notes = el('release-notes-dialog');
const notesKey = 'gutted.startup-guidance.notes.v1', tipsKey = 'gutted.startup-guidance.tips.v1';
const indexKey = 'gutted.startup-guidance.tip.v1';
const guidanceKeys = [notesKey,tipsKey,indexKey];
const seen = () => JSON.parse(localStorage.getItem(notesKey) ?? '[]');
const visible = node => !!node.getClientRects().length;
const tipText = () => el('startup-tip-text').textContent.trim();
function restart(bundle) {
    reportStartupGuidance.initialize(bundle);
}
async function withCleanGuidance(probe) {
    const saved = guidanceKeys.map(key => localStorage.getItem(key));
    const originalFetch = window.fetch, originalOpen = XMLHttpRequest.prototype.open;
    let requests = 0;
    window.fetch = () => { requests++; return Promise.reject(new Error('Unexpected guidance fetch')); };
    XMLHttpRequest.prototype.open = () => { requests++; throw new Error('Unexpected guidance request'); };
    try {
        guidanceKeys.forEach(key => localStorage.removeItem(key));
        await probe();
        check(requests === 0, 'start and reopen guidance using only the bundled contents');
    } finally {
        window.fetch = originalFetch;
        XMLHttpRequest.prototype.open = originalOpen;
        for (const [i,key] of guidanceKeys.entries()) {
            if (saved[i] === null) localStorage.removeItem(key);
            else localStorage.setItem(key,saved[i]);
        }
    }
}
function openNotes() {
    click('#commands');
    const field = el('commands-query');
    field.value = 'Release notes';
    field.dispatchEvent(new Event('input',{bubbles:true}));
    const command = one('#commands-list button[aria-selected=true]');
    check(command?.textContent.includes('Release notes'), 'find Release notes in Commands');
    command.click();
    check(notes.open && !el('commands-dialog').open, 'open local release notes from Commands');
}
"""

CHECKS = COMMON + r"""
check(localStorage.getItem(tipsKey) === 'off' || visible(tip) && tipText(),
      'the report initializes bundled startup guidance when it opens');
await withCleanGuidance(() => {
    const query = el('query'), initial = location.hash;
    query.focus();
    restart();
    const versionLabel = notice.querySelector('.release-version')?.textContent ?? '';
    const version = versionLabel.match(/\d+\.\d+\.\d+(?:[-+][\w.-]+)?/)?.[0];
    check(visible(guidance) && visible(notice) && version && seen().join() === version,
          'a fresh start shows and records the current bundled release');
    check(visible(tip) && tipText() && document.activeElement === query && !one('dialog[open]') &&
          location.hash === initial && el('name').textContent === 'gcd',
          'show startup guidance inline with the original report location and focus');
    const preview = el('startup-release-text').textContent.trim();
    click('#startup-release-open');
    const bundledNotes = notes.innerText;
    check(notes.open && bundledNotes.includes(version) && preview && bundledNotes.includes(preview) &&
          notes.scrollWidth <= notes.clientWidth + 1 && el('release-notes-close').getBoundingClientRect().right <= innerWidth,
          'open the full notes with the bundled preview in a dialog that fits the viewport');
    click('#release-notes-close');
    restart();
    check(!visible(notice) && !notes.open && seen().join() === version, 'startup shows each version notice once');
    openNotes();
    check(notes.innerText === bundledNotes && !notes.querySelector('iframe,script,link[rel=stylesheet],img[src]'),
          'reopen the same bundled notes without external content');
    click('#release-notes-close');

    const previousTip = tipText(), priorIndex = localStorage.getItem(indexKey);
    check(!el('startup-tip-next').disabled && /^\d+$/.test(priorIndex ?? ''), 'multiple bundled tips offer Next');
    click('#startup-tip-next');
    const advanced = localStorage.getItem(indexKey), displayed = tipText();
    check(displayed && displayed !== previousTip && advanced !== priorIndex, 'advance the tip and save the following index');
    click('#startup-tip-dismiss');
    check(!visible(tip) && localStorage.getItem(indexKey) === advanced && localStorage.getItem(tipsKey) !== 'off',
          'dismiss this tip while keeping the rotation and startup preference');
    restart();
    check(visible(tip) && tipText() !== displayed && !one('dialog[open]'), 'reopening advances the tip without a modal');

    click('#settings');
    check(el('settings-startup-tips').checked, 'startup tips default to enabled in Settings');
    click('#settings-startup-tips');
    click('#settings-cancel');
    check(localStorage.getItem(tipsKey) !== 'off', 'cancel leaves the startup tips preference enabled');
    click('#settings');
    check(el('settings-startup-tips').checked, 'reopen Settings with the applied preference');
    click('#settings-startup-tips');
    click('#settings-apply');
    check(localStorage.getItem(tipsKey) === 'off', 'apply stores the disabled startup tips preference');
    restart();
    check(!visible(tip) && !visible(notice) && !one('dialog[open]') &&
          el('name').textContent === 'gcd', 'a disabled tip setting leaves a normal report on startup');
});
"""

PERSISTENCE = COMMON + r"""
await withCleanGuidance(() => {
    const old = {version:'7.1.0',notes:['Older offline release.'],tips:[]};
    const newerNote = 'Current note <img data-guidance-injection> 漢字';
    const newer = {version:'7.2.0',notes:[newerNote],tips:['A single local tip.']};
    restart(old);
    check(visible(notice) && notice.textContent.includes(old.notes[0]) && !visible(tip) &&
          seen().join() === old.version, 'show the first release while an empty tip list keeps the card clear of tips');
    click('#startup-release-dismiss');
    check(!visible(notice) && !visible(guidance) && !notes.open && seen().join() === old.version,
          'dismiss the inline release notice and retain its seen version');
    restart(old);
    check(!visible(notice), 'a second start at that version leaves the notice dismissed');
    restart(newer);
    check(visible(notice) && notice.textContent.includes(newerNote) && !notice.querySelector('img') &&
          seen().includes(old.version) && seen().includes(newer.version),
          'an upgrade shows and records the new notes as literal local text');
    check(visible(tip) && tipText() === newer.tips[0] && el('startup-tip-next').disabled,
          'one available tip renders with the Next control disabled');
    click('#startup-tip-dismiss');
    check(!visible(tip) && visible(notice), 'dismissing the lone tip leaves release notes available');
    restart(newer);
    check(!visible(notice) && visible(tip) && tipText() === newer.tips[0],
          'tip dismissal is local to the current start while release dismissal is versioned');
    restart(old);
    check(!visible(notice) && !visible(tip), 'the older version remains seen after visiting a newer one');

    const missing = {version:'7.3.0',notes:null,tips:[]};
    restart(missing);
    check(!visible(guidance) && !notes.open && !seen().includes(missing.version) && el('name').textContent === 'gcd',
          'a missing notes document and empty tips leave the report available');
    click('#commands');
    const field = el('commands-query');
    field.value = 'Release notes';
    field.dispatchEvent(new Event('input',{bubbles:true}));
    check(!all('#commands-list button').some(button => button.textContent.includes('Release notes')),
          'Commands omits release notes when no local document is available');
    click('#commands-close');
    restart({...missing,notes:['Notes now available.']});
    check(visible(notice) && notice.textContent.includes('Notes now available.') && seen().includes(missing.version),
          'show the replacement document when it becomes available');
    click('#startup-release-dismiss');
    openNotes();
    check(notes.innerText.includes('Notes now available.') && notes.innerText.includes(missing.version),
          'manually reopen the current version after dismissing its notice');
    click('#release-notes-close');
});
"""

EXTRA_PROBES = {"ui-local-guidance-persistence": (FIXTURE, PERSISTENCE, "390,844")}

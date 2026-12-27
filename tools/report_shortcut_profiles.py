"""Verify keyboard shortcut presets and local JSON profiles in an offline report."""

FIXTURE = "functions"

COMMON = r"""
const preferences = 'gutted.shortcuts.v1';
const editor = el('shortcut-editor'), feedback = el('shortcut-status');
const row = label => one(`#shortcut-commands .shortcut-row[data-command="${label}"]`);
const binding = label => row(label).querySelector('.shortcut-key').textContent.trim();
const stored = () => localStorage.getItem(preferences);

async function withShortcutSettings(probe) {
    const saved = stored();
    try { await probe(); }
    finally {
        if (saved === null) localStorage.removeItem(preferences);
        else localStorage.setItem(preferences,saved);
    }
}
function openEditor() {
    click('#commands');
    const field = el('commands-query');
    field.value = 'Keyboard shortcuts';
    field.dispatchEvent(new Event('input',{bubbles:true}));
    const action = one('#commands-list button[aria-selected=true]');
    check(action?.textContent.includes('Keyboard shortcuts'), 'locate Keyboard shortcuts in Commands');
    action.click();
    check(editor.open && !el('commands-dialog').open && editor.scrollWidth <= editor.clientWidth + 1,
          'open the shortcut editor without horizontal overflow');
}
function key(name,modifiers={}) {
    document.activeElement.dispatchEvent(new KeyboardEvent('keydown',{key:name,bubbles:true,cancelable:true,...modifiers}));
}
async function move(name,delta,modifiers={}) {
    const order = all('#functions .item').map(item => item.hash);
    const current = location.hash.split('/')[0] || order[0];
    const index = order.indexOf(current);
    check(index >= 0 && order.length > 1, 'use the current result and its displayed neighbors');
    one('#functions .item').focus();
    await navigate(() => key(name,modifiers));
    check(location.hash === order[(index + delta + order.length) % order.length],
          'the active shortcut moves to the expected result');
}
function stay(name,modifiers={}) {
    const previous = location.hash;
    one('#functions .item').focus();
    key(name,modifiers);
    check(location.hash === previous, 'the inactive shortcut keeps the current result');
}
"""

CHECKS = COMMON + r"""
await withShortcutSettings(async () => {
    openEditor();
    click('#shortcut-preset-default');
    check(binding('Next result') === 'J' && binding('Previous result') === 'K' &&
          el('shortcut-preset-default').getAttribute('aria-pressed') === 'true',
          'Defaults restores the traditional result bindings');
    click('#shortcut-close');
    await move('j',1);
    await move('k',-1);

    openEditor();
    click('#shortcut-preset-navigation');
    check(binding('Next result') === 'N' && binding('Previous result') === 'P' &&
          el('shortcut-preset-navigation').getAttribute('aria-pressed') === 'true' &&
          el('shortcut-preset-default').getAttribute('aria-pressed') === 'false',
          'Navigation shows its own next and previous bindings');
    click('#shortcut-close');
    stay('j');
    stay('k');
    await move('n',1);
    await move('p',-1);

    click('#commands');
    const field = el('commands-query');
    field.value = 'Next result';
    field.dispatchEvent(new Event('input',{bubbles:true}));
    check(one('#commands-list [aria-selected=true]')?.querySelector('kbd')?.textContent === 'N',
          'the command palette shows the active preset shortcut');
    click('#commands-close');

    openEditor();
    click('#shortcut-preset-default');
    click('#shortcut-close');
    stay('n');
    await move('j',1);
});
"""

FILES = COMMON + r"""
await withShortcutSettings(async () => {
    openEditor();
    click('#shortcut-preset-default');
    const chosen = 'Ctrl+Shift+Y', modifiers = {ctrlKey:true,shiftKey:true};
    row('Next result').querySelector('.shortcut-record').click();
    const capture = el('shortcut-capture');
    capture.dispatchEvent(new KeyboardEvent('keydown',{key:'Y',bubbles:true,cancelable:true,...modifiers}));
    click('#shortcut-save');
    row('Previous result').querySelector('.shortcut-clear').click();
    check(binding('Next result') === chosen && binding('Previous result') === 'Unassigned',
          'record and clear shortcuts before exporting');

    const picker = el('shortcut-file');
    const oldCreate = URL.createObjectURL, oldRevoke = URL.revokeObjectURL;
    const oldClick = HTMLAnchorElement.prototype.click, oldPick = picker.click;
    let download, blob, picks = 0;
    URL.createObjectURL = value => { blob = value; return 'blob:null/shortcut-profile-test'; };
    URL.revokeObjectURL = () => {};
    HTMLAnchorElement.prototype.click = function() {
        if (this.href === 'blob:null/shortcut-profile-test') download = this.download;
        else oldClick.call(this);
    };
    picker.click = () => picks++;
    let text;
    try {
        click('#shortcut-export');
        check(download === 'gutted-shortcuts.json' && blob?.type.startsWith('application/json'),
              'export a downloadable local shortcut JSON file');
        text = await blob.text();
        const exported = JSON.parse(text), names = Object.keys(exported.bindings).sort();
        check(exported.version === 1 && names.join() === 'Next result,Previous result' &&
              exported.bindings['Next result'] === chosen && exported.bindings['Previous result'] === '',
              'the versioned download contains the custom and explicitly cleared bindings');
        click('#shortcut-import');
        check(picks === 1, 'Import opens the local chooser on request');
    } finally {
        URL.createObjectURL = oldCreate;
        URL.revokeObjectURL = oldRevoke;
        HTMLAnchorElement.prototype.click = oldClick;
        picker.click = oldPick;
    }

    function importProfile(text,done) {
        const bytes = new TextEncoder().encode(text);
        const file = new File([bytes],'shortcuts.json',{type:'application/json'});
        // Resolve the read in JavaScript without relying on Chromium's virtual-time file scheduler.
        Object.defineProperty(file,'arrayBuffer',{value:async () => bytes.buffer});
        Object.defineProperty(picker,'files',{configurable:true,value:[file]});
        return new Promise((resolve,reject) => {
            const finish = () => {
                if (!done()) return;
                observer.disconnect();
                clearTimeout(timer);
                resolve();
            };
            const observer = new MutationObserver(finish);
            const timer = setTimeout(() => {
                observer.disconnect();
                reject(new Error('Shortcut import did not finish: ' + feedback.textContent));
            },1000);
            observer.observe(editor,{subtree:true,childList:true,characterData:true,attributes:true});
            picker.dispatchEvent(new Event('change',{bubbles:true}));
        });
    }

    click('#shortcut-preset-navigation');
    check(binding('Next result') === 'N' && binding('Previous result') === 'P',
          'switch away from the exported custom profile');
    await importProfile(text,() => feedback.textContent.startsWith('Imported shortcuts.'));
    const applied = stored();
    const current = JSON.parse(applied);
    check(current['Next result'] === chosen && current['Previous result'] === '' &&
          binding('Next result') === chosen && binding('Previous result') === 'Unassigned',
          'reimport restores the binding and the explicit removal from the file');
    const previous = binding('Previous result');

    const conflicting = JSON.stringify({version:1,bindings:{
        'Filter results':'Alt+Y', 'Next result':'Ctrl+Shift+U', 'Previous result':'Ctrl+Shift+U',
    }});
    for (const [invalid,message] of [
        ['{',/JSON/i],
        [' '.repeat(16384) + text,/16 KiB/i],
        [JSON.stringify({version:1,bindings:{'Unknown command':'Alt+Y'}}),/unknown/i],
        [JSON.stringify({version:1,bindings:{'Next result':'F4'}}),/reserved/i],
        [JSON.stringify({version:1,bindings:{'Next result':true}}),/string/i],
        [JSON.stringify({version:2,bindings:{'Next result':'Alt+Y'}}),/version/i],
        ['{"version":1,"bindings":{"Next result":"Ctrl+Shift+U","Next result":"Alt+Y"}}',/unique/i],
        [conflicting,/conflict|already|share|duplicate|assigned|used/i],
    ]) {
        await importProfile(invalid,() => feedback.textContent.startsWith('Shortcuts unchanged.'));
        check(message.test(feedback.textContent) && stored() === applied &&
              binding('Next result') === chosen && binding('Previous result') === previous,
              'reject an invalid profile without replacing any applied bindings');
    }
    click('#shortcut-close');
    stay('j');
    stay('k');
    stay('n');
    stay('U',{ctrlKey:true,shiftKey:true});
    await move('Y',1,modifiers);
});
"""

EXTRA_PROBES = {"shortcut-profiles-files": (FIXTURE, FILES, "390,844")}

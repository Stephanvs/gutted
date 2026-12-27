"""Check type definitions and sizes in hover and keyboard previews."""

FIXTURE = "types"

CHECKS = r"""
const packetKey = 'struct ViewerPacket', enumKey = 'enum ViewerStatus', aliasKey = 'ViewerPayloadAlias';
const catalog = new Map(JSON.parse(el('data').textContent).types.map(type => [type.key,type]));
const pause = ms => new Promise(resolve => setTimeout(resolve,ms));
const option = key => all('#types-list .type-option').find(button => button.dataset.type === key);
const payload = () => one('#type-members tr[data-member="payload"] .type-link[data-type="ViewerPayloadAlias"]');
const selectedType = () => one('#types-list .type-option[aria-pressed=true]')?.dataset.type;
const selectedMember = () => one('#type-members tr[data-selected=true]')?.dataset.member;
function type(id,value) {
    el(id).value = value;
    el(id).dispatchEvent(new Event('input',{bubbles:true}));
}
function openTypes() {
    click('#commands');
    type('commands-query','types');
    const command = all('#commands-list button').find(button => button.textContent.trim() === 'Types');
    check(!!command,'the Types command is available in this export');
    command.click();
    check(el('types-dialog').open,'open the Types dialog');
}
function selectPacket() {
    type('types-search','Viewer');
    option(packetKey).click();
    click('#type-members tr[data-member="payload"] .type-member-name');
    check(selectedType() === packetKey && selectedMember() === 'payload','select a concrete type and one member');
}
function point(anchor,event='pointerover',pointerType='mouse') {
    anchor.dispatchEvent(new PointerEvent(event,{bubbles:true,pointerType,relatedTarget:document.body}));
}
async function reveal(anchor) {
    anchor.scrollIntoView({block:'nearest',inline:'nearest'});
    await pause(25);
    point(anchor);
}
function key(anchor,key) {
    const event = new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true});
    anchor.dispatchEvent(event);
    return event;
}
function configure(mode,delay) {
    click('#types-close');
    click('#settings');
    type('settings-query','hover');
    el('settings-preview-mode').value = mode;
    el('settings-preview-delay').value = delay;
    click('#settings-apply');
    openTypes();
}

openTypes();
const tip = el('type-hover');
check(tip?.hidden && tip.getAttribute('role') === 'tooltip','the accessible type preview starts hidden');
selectPacket();
const definition = el('type-definition').textContent, initialHash = location.hash;
function unchanged(description) {
    check(selectedType() === packetKey && selectedMember() === 'payload' &&
          el('type-definition').textContent === definition && location.hash === initialHash,description);
}
function preview(anchor,key,bytes,signature,description) {
    const item = catalog.get(key), unit = bytes === 1 ? 'byte' : 'bytes';
    const bounds = tip.getBoundingClientRect();
    const declaration = el('type-hover-definition').textContent.trim();
    check(!tip.hidden && anchor.getAttribute('aria-describedby')?.split(/\s+/).includes(tip.id) &&
          el('type-hover-name').textContent.trim() === item.name && el('type-hover-size').textContent.trim() ===
          `Size: ${bytes} ${unit}` && declaration === item.declaration.trim() && declaration.includes(signature),description);
    check(bounds.left >= -1 && bounds.top >= -1 && bounds.right <= innerWidth+1 && bounds.bottom <= innerHeight+1 &&
          tip.scrollWidth <= tip.clientWidth+1,'the definition preview fits within the viewport');
}

const status = option(enumKey);
await reveal(status);
check(tip.hidden,'hover waits for a pointer dwell');
point(status,'pointerout');
await pause(400);
check(tip.hidden,'leaving early cancels the queued preview');
await reveal(status);
await pause(400);
preview(status,enumKey,1,'ViewerFailed','hover an unselected enum to see its complete definition and one-byte size');
unchanged('hovering a type row leaves the chosen type and member intact');
point(status,'pointerout');
await pause(190);
check(tip.hidden && !status.hasAttribute('aria-describedby'),'leaving the row dismisses its preview and description');

const packet = option(packetKey);
el('types-search').focus();
check(packet.tabIndex === 0,'the chosen row can receive keyboard focus');
packet.focus();
preview(packet,packetKey,24,'ViewerPayloadAlias','keyboard focus immediately previews the complete struct and its size');
check(document.activeElement === packet,'the preview does not take keyboard focus');
key(packet,'Escape');
check(tip.hidden && el('types-dialog').open && document.activeElement === packet && !packet.hasAttribute('aria-describedby'),
      'Escape closes only the preview and retains the focused row');
unchanged('dismissing the preview leaves the type selection unchanged');

const alias = payload();
check(!!alias,'the selected member links to its alias type');
alias.focus();
preview(alias,aliasKey,8,'ViewerPayload','keyboard focus on a member reference previews the referenced alias');
unchanged('focusing a referenced type does not open it or clear the selected member');
el('type-member-search').focus();
check(tip.hidden && !alias.hasAttribute('aria-describedby'),'moving keyboard focus away clears the link preview');
await reveal(alias);
await pause(400);
preview(alias,aliasKey,8,'ViewerPayload','pointer hover also previews the referenced definition and its size');
unchanged('the pointer can preview a member type without selecting it');
option(enumKey).click();
await pause(0);
check(!alias.isConnected && tip.hidden && !alias.hasAttribute('aria-describedby') && selectedType() === enumKey,
      'replacing the member rows dismisses the detached preview anchor');

configure('focus','0');
selectPacket();
const focusLink = payload();
await reveal(focusLink);
await pause(15);
check(tip.hidden,'keyboard-focus mode suppresses pointer previews even at zero delay');
focusLink.focus();
preview(focusLink,aliasKey,8,'ViewerPayload','keyboard-focus mode retains type details for keyboard users');

configure('off','0');
selectPacket();
const offRow = option(enumKey), offLink = payload();
await reveal(offRow);
await pause(15);
offRow.focus();
await reveal(offLink);
await pause(15);
offLink.focus();
check(tip.hidden && !offRow.hasAttribute('aria-describedby') && !offLink.hasAttribute('aria-describedby'),
      'turning previews off suppresses pointer and keyboard tooltips on both types and links');
unchanged('disabled hover and focus leave the type and member selection unchanged');
offLink.click();
check(selectedType() === aliasKey && tip.hidden,'the referenced type remains navigable with previews disabled');
click('#types-close');
"""

"""Check concise source annotations and full paths in the assembly report."""

import json


FIXTURE = "source-lines"
ANNOTATIONS = (
    ("0x1001f40", "/source/零/alpha/same.c:26:3", True),
    ("0x1001f4e", r"C:\project\include\same.c:26:3", True),
    ("0x1001f50", "/notes/not-a-source/same.c:99:2", False),
)


def with_source_lines(page):
    """Add source comments to a real listing whose sample has no DWARF lines."""
    start = '<script id="data" type="application/json">'
    payload = page.split(start, 1)[1].split("</script>", 1)[0]
    report = json.loads(payload)
    listing = next(entry["listing"] for entry in report["functions"] if entry["listing"]["name"] == "gcd")
    text = listing["text"]
    spans = text["spans"]
    raw = text["text"].encode("utf-8")
    source_lines = []
    for address, location, is_source in ANNOTATIONS:
        offset = next(span["from"] for span in spans if span["at"] == address and span["ink"] == "Address"
                      and "Cover" in (span["about"] or {}))
        if offset and raw[offset - 1] != 10:
            raise ValueError(f"Source annotation does not precede an instruction row at {address}")
        comment = f"; {location}".encode("utf-8")
        added = len(comment) + 1
        for span in spans:
            if span["from"] >= offset:
                span["from"] += added
                span["to"] += added
        raw = raw[:offset] + comment + b"\n" + raw[offset:]
        spans.append({"from": offset, "to": offset + len(comment), "ink": "Comment", "at": address, "about": None})
        if is_source:
            source_lines.append(offset)
    spans.sort(key=lambda span: span["from"])
    text["text"] = raw.decode("utf-8")
    listing["source_lines"] = source_lines
    return page.replace(payload, json.dumps(report).replace("<", "\\u003c"), 1)


CHECKS = r"""
const tooltip = el('source-line-tooltip');
const annotations = () => all('#assembly .source-line');
const shown = () => tooltip.getClientRects().length > 0 && getComputedStyle(tooltip).visibility !== 'hidden';
const firstPath = '/source/零/alpha/same.c:26:3';
const secondPath = 'C:\\project\\include\\same.c:26:3';
const comment = '/notes/not-a-source/same.c:99:2';
const expected = [['0x1001f40',firstPath],['0x1001f4e',secondPath]];
const currentListing = entries.find(entry => entry.listing.name === 'gcd').listing;
const bytes = new TextEncoder().encode(currentListing.text.text);
const sources = currentListing.source_lines.map(offset => {
    const span = currentListing.text.spans.find(span => span.from === offset && span.ink === 'Comment');
    return new TextDecoder().decode(bytes.subarray(span.from,span.to));
});
check(sources.join('\n') === '; ' + firstPath + '\n; ' + secondPath && currentListing.text.text.includes('; ' + comment),
      'the raw JSON listing retains full recorded paths and UTF-8 annotation offsets');
check(annotations().length === 2 && !shown(), 'only typed source comments become annotations, with the tooltip initially hidden');
for (const [index,[address,path]] of expected.entries()) {
    const token = annotations()[index];
    check(token.textContent.trim() === '; same.c:26:3' && token.dataset.sourceLocation === path && token.tabIndex === 0,
          'show the shared basename and line with a focusable full-path annotation at ' + address);
    check(token.dataset.at === address && token.closest('.row').nextElementSibling
          .querySelector('.Address[data-at="' + address + '"]'), 'the annotation precedes its mapped instruction');
}
const lookalike = all('#assembly .Comment').find(token => token.textContent.includes(comment));
check(lookalike && !lookalike.classList.contains('source-line') &&
      !one('#assembly .source-line[data-at="0x1001f41"]'), 'ordinary comments and unmapped instructions have no source tooltip');

const [first,second] = annotations();
first.scrollIntoView({block:'nearest',inline:'nearest'});
first.dispatchEvent(new PointerEvent('pointerover',{bubbles:true,pointerType:'mouse'}));
check(shown() && tooltip.getAttribute('role') === 'tooltip' && tooltip.textContent === firstPath,
      'hover reveals only the first recorded directory');
first.dispatchEvent(new PointerEvent('pointerout',{bubbles:true,pointerType:'mouse',relatedTarget:document.body}));
check(!shown(), 'leaving the annotation dismisses its full path');
second.scrollIntoView({block:'nearest',inline:'nearest'});
second.focus();
check(document.activeElement === second && shown() && tooltip.textContent === secondPath &&
      second.getAttribute('aria-describedby')?.split(/\s+/).includes(tooltip.id),
      'keyboard focus reveals the other directory and associates it with the annotation');
const tip = tooltip.getBoundingClientRect();
check(tip.left >= -1 && tip.right <= innerWidth+1, 'full paths remain readable at the current viewport width');
one('#assembly .code').focus();
check(!shown(), 'moving focus away dismisses the tooltip');
check(currentListing.text.text.includes('; ' + firstPath) && currentListing.text.text.includes('; ' + secondPath),
      'annotation display leaves the full listing text unchanged');

const branch = second.closest('.row').nextElementSibling;
const destination = currentListing.at + '/0x1001f69';
const jump = [...branch.querySelectorAll('a')].find(link => link.hash === '#' + destination);
check(jump && jump.textContent === 'place_1001f69', 'the annotated branch retains its original operand link');
await navigate(() => jump.click());
check(location.hash === '#' + destination && el('status').textContent === '0x1001f69',
      'the operand link selects the target instruction');
const main = functions.find(entry => entry.name === 'main');
const call = all('#assembly a').find(link => link.hash === main.href + '/0x1002267');
check(!!call, 'retain the incoming call-site link');
await navigate(() => call.click());
check(el('name').textContent === 'main' && location.hash === main.href + '/0x1002267' &&
      !annotations().length && !shown(), 'navigation to an unmapped function does not carry over source annotations');
"""

# Review a batch of prototype suggestions

Use `gut suggest-prototypes FUNCTION... [--apply TOKEN]` to review one or more
functions together. Each name or address selects one function. An address inside
a function selects its entry. Select each function only once.

Try this with the Linux x86-64 `control_flow-O0` sample.

```sh
gut suggest-prototypes gcd first_pair_with_sum
```

The preview shows each address and C declaration without changing the project.
Check the return types and argument counts against the callers. Inference can
miss unused arguments. With `--json`, `SuggestPrototypes.preview.rows` contains
`at`, `declaration` and the structured `prototype` for each function.

To record the whole batch, replace `TOKEN` with `SuggestPrototypes.preview.token`
or the token printed by the preview.

```sh
gut suggest-prototypes gcd first_pair_with_sum --apply TOKEN
gut list suggestions
```

This adds one entry to the suggestions journal and leaves your personal journal
unchanged. While the batch is the latest suggestion, `gut --suggest undo`
takes back all its prototypes together.
To keep a suggestion as your own, use `gut accept FUNCTION`. This accepts all
suggestions at that place.

Repeat the same selectors in the same order. The token survives reopening the
project and expires if the binary, symbols, either journal or the reviewed
declarations change. Run the preview again after an edit.

Gutted checks up to 100 functions including reachable local callees and 4,096
call links. Only selected functions can receive suggestions. If a caller needs
a callee's prototype, review and apply the callee first, then preview the caller
again. An unresolved dependency, an existing declaration or denial at a selected
entry, or a failed recovery stops the whole batch.
Run [`gut prototype-dependencies FUNCTION`](proposals.md) to see the review order
and follow paths to unresolved calls.

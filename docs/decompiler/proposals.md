# Review prototype proposals

Both commands read the current analysis. They leave the project and both journals unchanged.

```sh
gut prototypes --limit 10
gut prototypes --limit 10 --after 0x1001f40
gut prototype-dependencies main
gut --json prototype-dependencies main --limit 50
```

`gut prototypes` lists main-memory functions in entry-address order. Each row shows the name and entry, then a stored declaration with its author and strength, an inferred declaration, or the reason recovery failed. Each counts toward the page size, which defaults to 20 and ranges from 1 to 100. Use the printed `--after` address to continue. In JSON, `Prototypes.page.rows` includes the structured result for each function and `Prototypes.page.more` gives the last entry when another page remains.

`gut prototype-dependencies FUNCTION` accepts a name or an address inside the function. Read `PrototypeDependencies.page.root` for the caller's status. Review the `pending` callees in order with [`gut prototype ADDRESS`](README.md#review-a-recovered-prototype). Each path runs from the caller to the callee. Follow `blocked` paths to find a denial, recursion, an unresolved call site or a recovery failure. A visible declaration stops the review along that path.

The dependency limit counts the caller and its recorded local callees. It defaults to 100 and accepts 1 to 100. If the graph exceeds the limit, Gutted refuses the request. Start with a smaller callee or increase the limit. After changing a declaration, rerun the dependency check and review the caller again. An inferred signature can miss unused arguments.

Once you have checked a group of independent functions, [review and save them together](suggest-prototypes.md) in the suggestions journal.

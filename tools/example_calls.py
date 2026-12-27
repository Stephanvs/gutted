def calls(gut, function="main"):
    """Print direct calls and their argument counts in syntax-tree order."""
    nodes = gut.tree(function)["SyntaxTree"]["nodes"]
    ancestors = []
    arguments = {}
    for index, node in enumerate(nodes):
        # The tree lists each node before its children.
        del ancestors[node["depth"]:]
        if ancestors and node["role"] == "argument":
            parent = ancestors[-1]
            arguments[parent] = arguments.get(parent, 0) + 1
        ancestors.append(index)

    print("address\tcallee\targuments")
    for index, node in enumerate(nodes):
        if node["kind"] == "Call":
            print(node.get("at") or "-", node["detail"], arguments.get(index, 0), sep="\t")

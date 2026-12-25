#!/usr/bin/env python3
"""
Enable the bundled llm plugin on existing snap installations for 5.0.1.

The llm plugin ships inside the snap starting with 5.0.1 and runs no
background jobs or polling loops; requests only happen when a user explicitly
invokes LLM text improvement, and users configure their own API key in their
profile unless the server provides one. New installations get it from the
default configuration template; this adds it to existing configurations.
"""
import ast
import os

SNAP_DATA = os.environ.get("SNAP_DATA")
CONFIGURE_PATH = f"{SNAP_DATA}/configuration.py"

if not os.path.isfile(CONFIGURE_PATH):
    raise SystemExit(0)

with open(CONFIGURE_PATH) as f:
    content = f.read()


def current_app_lists(source):
    tree = ast.parse(source)
    installed = []
    removed = []
    found_installed = False
    for node in tree.body:
        targets = []
        value = None
        if isinstance(node, ast.Assign):
            targets = node.targets
            value = node.value
        elif isinstance(node, ast.AugAssign) and isinstance(node.op, ast.Add):
            targets = [node.target]
            value = node.value
        for target in targets:
            if isinstance(target, ast.Name) and target.id == "INSTALLED_APPS":
                try:
                    items = ast.literal_eval(value)
                except Exception:
                    continue
                if isinstance(items, (list, tuple)):
                    if not found_installed:
                        installed = list(items)
                        found_installed = True
                    else:
                        installed += list(items)
            elif isinstance(target, ast.Name) and target.id == "REMOVED_APPS":
                try:
                    items = ast.literal_eval(value)
                except Exception:
                    continue
                if isinstance(items, (list, tuple)):
                    removed += list(items)
    return tree, installed, removed


tree, installed, removed = current_app_lists(content)
if "llm" in installed or "llm" in removed:
    raise SystemExit(0)

# Try inserting as the first item of the literal INSTALLED_APPS list so
# comments and formatting elsewhere in the file are preserved.
new_content = None
for node in tree.body:
    if not isinstance(node, ast.Assign):
        continue
    if not any(
        isinstance(t, ast.Name) and t.id == "INSTALLED_APPS"
        for t in node.targets
    ):
        continue
    if not isinstance(node.value, ast.List):
        continue
    line_idx = node.value.lineno - 1
    lines = content.splitlines(keepends=True)
    line = lines[line_idx]
    bracket_idx = line.index("[", node.value.col_offset)
    insertion = "\n    'llm',"
    lines[line_idx] = (
        line[: bracket_idx + 1] + insertion + line[bracket_idx + 1 :]
    )
    candidate = "".join(lines)
    try:
        _, new_installed, _ = current_app_lists(candidate)
        # Verify only 'llm' changed in the top-level literal list
        before_first = next(
            ast.literal_eval(n.value)
            for n in ast.parse(content).body
            if isinstance(n, ast.Assign)
            and any(
                isinstance(t, ast.Name) and t.id == "INSTALLED_APPS"
                for t in n.targets
            )
        )
        after_first = next(
            ast.literal_eval(n.value)
            for n in ast.parse(candidate).body
            if isinstance(n, ast.Assign)
            and any(
                isinstance(t, ast.Name) and t.id == "INSTALLED_APPS"
                for t in n.targets
            )
        )
        if (
            len(after_first) == len(before_first) + 1
            and list(after_first[1:]) == list(before_first)
            and after_first[0] == "llm"
            and new_installed.count("llm") == 1
        ):
            new_content = candidate
    except Exception:
        new_content = None
    break

if new_content is None:
    sep = "\n" if content.endswith("\n") else "\n\n"
    new_content = (
        content
        + sep
        + "\n# Added by the 5.0.1 snap migration\n"
        + "INSTALLED_APPS = list(INSTALLED_APPS) + ['llm']\n"
    )
    # Validate syntax and result before writing
    _, final_installed, _ = current_app_lists(new_content)
    assert "llm" in final_installed

with open(CONFIGURE_PATH, "w") as f:
    f.write(new_content)

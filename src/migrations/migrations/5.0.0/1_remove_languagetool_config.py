#!/usr/bin/env python3
"""
Remove obsolete LanguageTool and legacy 2FA settings for Fidus Writer 5.0.

Fidus Writer 5.0 removes the server-side LanguageTool plugin and daemon.
Spell and grammar checking now happens in the browser through LingoTweaker.
Existing snap configurations still contain "languagetool" in INSTALLED_APPS
and the LT_PORT/LT_URL settings, which prevent Django from starting because
the plugin package no longer exists.

Also remove legacy two-factor admin apps from older configurations; Fidus
Writer 5.0 enables and configures two-factor authentication automatically.
"""
import os
import re
import sys

SNAP_DATA = os.environ.get("SNAP_DATA")
CONFIGURE_PATH = f"{SNAP_DATA}/configuration.py"

if not os.path.isfile(CONFIGURE_PATH):
    sys.exit(0)

with open(CONFIGURE_PATH) as f:
    content = f.read()

LIST_ITEMS = (
    "languagetool",
    "two_factor_authentication.FidusConfig",
    "two_factor_admin_config.FidusConfig",
)

# Remove obsolete list entries (both multiline and inline forms) and the
# LT_PORT/LT_URL settings together with comments referring to them.
lines = []
for line in content.splitlines():
    stripped = line.strip()
    if re.match(
        r"^['\"](?:"
        + "|".join(re.escape(item) for item in LIST_ITEMS)
        + r")['\"]\s*,?\s*(?:#.*)?$",
        stripped,
    ):
        continue
    if re.match(r"^LT_(?:PORT|URL)\s*=", stripped):
        continue
    if stripped.startswith("#") and any(
        marker in stripped
        for marker in (
            "Languatool",
            "LT_PORT",
            "LT_URL",
            "languagetool",
            "daemon will not run",
        )
    ):
        continue
    if not stripped.startswith("#"):
        for item in LIST_ITEMS:
            escaped = re.escape(item)
            # Item with comma after it.
            line = re.sub(
                rf"(['\"]){escaped}\1[ \t]*,[ \t]*",
                "",
                line,
            )
            # Item at the end of a one-line list.
            line = re.sub(
                rf",[ \t]*(['\"]){escaped}\1",
                "",
                line,
            )
    lines.append(line)

content = "\n".join(lines) + ("\n" if content.endswith("\n") else "")

# Clean up leftover leading commas and empty list assignments.
content = re.sub(r"\[\s*,\s*", "[", content)
content = re.sub(
    r"^INSTALLED_APPS\s*\+=\s*\[\s*\]\s*\n?",
    "",
    content,
    flags=re.MULTILINE,
)
content = re.sub(r"\n{3,}", "\n\n", content)

with open(CONFIGURE_PATH, "w") as f:
    f.write(content)

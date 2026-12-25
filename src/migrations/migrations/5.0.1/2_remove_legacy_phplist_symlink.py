#!/usr/bin/env python3
"""
Remove legacy SNAP_DATA/phplist symlink so the packaged phplist app is used.

Older installations sometimes had a git clone of fiduswriter-phplist inside
SNAP_DATA with a symlink SNAP_DATA/phplist -> fiduswriter-phplist/fiduswriter/phplist.
Because SNAP_DATA is prepended to sys.path (for configuration.py), that symlink
shadows the phplist package installed in site-packages. Only the symlink is
removed; the git clone directory itself is left untouched.
"""
import os

SNAP_DATA = os.environ.get("SNAP_DATA")
if not SNAP_DATA:
    raise SystemExit(0)

link_path = os.path.join(SNAP_DATA, "phplist")
if os.path.islink(link_path):
    target = os.readlink(link_path)
    if "phplist" in target:
        os.unlink(link_path)
        print(
            f"Removed legacy phplist symlink ({target}); using bundled package."
        )

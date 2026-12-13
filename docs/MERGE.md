# Merging the base branch

    python tools/merge_main.py --check    # would this merge be clean? nothing is touched
    python tools/merge_main.py            # fetch, merge, take derived conflicts

## Why this exists

Round 66 sat unmerged for a day. The conflict list was nineteen files long and
every single one of them was an artefact some gate in this repository writes:
`docs/parity-board.html`, `docs/refs-report.json`, `governance/export-bundle.json`
and so on. None of them needed a decision. All of them needed a rerun. Meanwhile
`main` moved every fifteen minutes, so the conflict list was regenerated just as
fast as it was cleared.

Resolving those by hand is not the interesting part. The interesting part is the
question underneath: *which* conflicts may a machine settle without asking?

The answer this repository gives is a partition, not a threshold:

- a conflict on a path that a tool in this repository writes is taken from the
  other side, and the tree is re-derived afterwards;
- a conflict on any other path stops the merge **before the worktree is
  touched**, names the path, and exits non-zero.

A real conflict in `uibc_core/` and a stale `docs/*.json` look identical to
`git`, so the only safe rule is one that treats "we wrote this file" as a
property of the file, not of the merge.

## What it does not do

It does not claim the merged bytes are correct. Taking a derived file from the
other side produces a file that nothing has verified; the merge is only a
starting point. The tool therefore prints the re-derivation sequence and stops
there:

    python tools/competitor_gate_parity.py --render
    python tools/refs_check.py --run      # only if citations changed
    python tools/reseal.py --run
    python tools/build_evidence_index.py --write
    python tools/outsider_rerun.py --inventory-write, commit, --run, --stamp

`tools/check_prepush_obligations.py` is what decides whether that sequence
actually finished, and it is the gate that has caught every stale artefact so
far. This tool only gets you to a tree that is ready to be checked.

It also does not install a git merge driver. A `merge=ours` entry in
`.gitattributes` would make the conflict disappear without a tool call, but it
needs `git config` in every clone to take effect, so a fresh clone would silently
get the old behaviour and the file would look governed when it is not. The
explicit command is the honest version: it either runs or it does not.

## The registry

`tools/merge_main.py` does not keep its own copy of the artefact list. The paths
each reseal step writes come from `tools/reseal.py`'s step declarations, so a
new artefact is added in one place and both tools know about it. `EXTRA` holds
the outputs that are produced outside the reseal sequence (parity board, refs
report, outsider receipt, case-origins).

`tests/test_merge_main.py` fails if a registry entry names a file that is not on
the tree, and builds real repositories to check both outcomes: a conflict on a
derived path merges, a conflict on a source file stops with the worktree
unchanged.
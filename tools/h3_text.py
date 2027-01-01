"""H3 display text only. The caller authenticates the H2 payload and rc3 manifest."""
import re

from tools import base_assets, perks070, phase4_audit as audit, phase511, table_syntax
from tools.integrated070 import require
from tools.phase12_inputs import sha
from tools.tables import entries

# Skip markup, substitutions and control labels. Only match the uppercase
# standalone names, never an editor ID, a UI key, a filename or a path.
_DISPLAY = re.compile(
    r"<[^<>\r\n]*>|\{[^{}\r\n]*\}|\[[^\[\]\r\n]*\]|(?:https?|file)://\S+"
    r"|(?<![\w$@#%./\\])V(?:\.[ \t]*)?A(?:\.[ \t]*)?([TN])(?:\.[ \t]*)?S(\.*)(?![\w%./\\])"
)


def normalize(text: str) -> str:
    """Punctuate the visible abbreviations, preserving an existing ellipsis."""
    def expand(match):
        mode, stops = match.groups()
        if not mode:
            return match[0]
        return f"V.A.{mode}.S" + (stops if len(stops) >= 3 else ".")

    return _DISPLAY.sub(expand, text) if "V" in text else text


def _perk_scope(tables, references):
    """Use rc3 bindings, never a coincidental ID match in another master."""
    require(references.keys() == perks070.SCOPE.keys(), "unexpected rc3 owners")
    reviewed, seen, inherited = set(), set(), {}
    for owner, rows in references.items():
        for row in rows:
            kind = row["kind"]
            require(re.fullmatch("[0-9A-F]{8}", row["id"]), "invalid rc3 StringID")
            sid = int(row["id"], 16)
            raw = tables.get((owner, kind), {}).get(sid)
            require(raw is not None and sha(raw) == row["sha256"], "rc3 field digest mismatch")
            reviewed.add((owner, kind, sid))
            key = owner, row["form_owner"], row["local_id"], row["field"]
            if key not in perks070.RC3_TEXT:
                require(row["policy"] != "rc3", "unexpected rc3 correction")
                continue
            require(key not in seen and row["policy"] == "rc3" and row["occurrence"] == 1
                    and kind == (".strings" if row["field"] == "FULL" else ".dlstrings")
                    and raw == perks070.RC3_TEXT[key].encode(), "ambiguous or incorrect rc3 correction")
            seen.add(key)
            if row["form_owner"] == audit.BASE:
                # perks070.translate checks identical Base/DLC bindings and
                # copies the Base bytes before correct_text records their hash.
                old = tables.get((audit.BASE, kind), {}).get(sid)
                require(old is not None and sha(old) == row.get("previous_sha256")
                        and (kind, sid) not in inherited, "rc3 Base source mismatch")
                inherited[kind, sid] = raw
    require(seen == perks070.RC3_TEXT.keys() and len(inherited) == 2, "incomplete rc3 corrections")
    return reviewed, inherited


def patch_tables(members: dict[bytes, bytes], *, references=None) -> list[dict]:
    """Apply verified no-DLC fixes and visible punctuation as an atomic delta."""
    owners = (audit.BASE, audit.MODULES["workshop01"], *perks070.SCOPE)
    paths = {(owner, kind): name for owner in owners for name, kind in audit.table_names(owner).items()
             if name in members}
    tables = {k: dict(entries(members[path], k[1])) for k, path in paths.items()}
    if references is None:
        require(not any(owner in perks070.SCOPE for owner, _ in tables), "missing rc3 bindings")
        reviewed, inherited = set(), {}
    else:
        reviewed, inherited = _perk_scope(tables, references)

    changes, replacements = [], {}
    for (owner, kind), path in sorted(paths.items()):
        values = tables[owner, kind]
        edits = {}
        for sid, raw in values.items():
            if owner in perks070.SCOPE and (owner, kind, sid) not in reviewed:
                continue  # These are unselected English slots in the complete DLC tables.
            base_fix = inherited.get((kind, sid)) if owner == audit.BASE else None
            if base_fix is None and b"V" not in raw:
                continue
            old = phase511.stock_text(raw)
            new = base_fix.decode() if base_fix is not None else normalize(old)
            if old == new:
                continue
            try:
                pair = (kind, sid) if owner == audit.BASE else None
                table_syntax.check_field(old, new, pair=pair)
            except ValueError as exc:
                raise ValueError(f"{owner} {kind} {sid:08X}: {exc}") from exc
            # Preserve the original encoding in any inherited legacy entry.
            value = new.encode("utf-8" if old.encode() == raw else "cp1252")
            edits[sid] = value
            changes.append({"owner": owner, "path": path.decode("ascii"), "kind": kind,
                            "id": f"{sid:08X}", "policy": "rc3-base" if base_fix is not None else "punctuation",
                            "previous_sha256": sha(raw), "sha256": sha(value)})
        if edits:
            # encode_table decodes its result and compares every ID and value.
            replacements[path] = base_assets.encode_table(kind, {**values, **edits})
    members.update(replacements)
    return changes

"""Opt-in reviewed text corrections for the Phase 5.1 record set."""
import csv
import io
import re
from collections import defaultdict

from tools.phase511_text import BOOK_FONTS, MARKUP, REPLACEMENTS, REVIEWED_LONG_CELLS
from tools.phase12_inputs import sha
from tools.tables import TOKEN


def apply_text(english, baseline, mapping):
    slots = defaultdict(list)
    for owner in (*REPLACEMENTS, *MARKUP, *BOOK_FONTS):
        slots[owner[-2:]].append(owner)
    actual = defaultdict(list)
    rows = csv.DictReader(io.StringIO(mapping.decode("ascii")))
    for row in rows:
        pair = "." + row["table"], int(row["string_id"], 16)
        if pair in slots:
            if row["owner"] != "Fallout4.esm" or not row["form_id"]:
                raise ValueError(f"unexpected owner of {pair}")
            actual[pair].append((int(row["form_id"], 16), row["signature"], row["field"], *pair))
    if actual != slots:
        raise ValueError("reviewed localized field ownership differs from base mapping")

    texts = {kind: values.copy() for kind, values in baseline.items()}
    changes = {}
    report = []
    for pair, (owner,) in sorted(slots.items()):
        kind, key = pair
        _, sig, field, _, _ = owner
        source = english[kind][key].decode()
        before = baseline[kind][key]
        if owner in BOOK_FONTS:
            face, count = BOOK_FONTS[owner]
            source_attribute = " face='$Papier_font'"
            target_attribute = f" face='{face}'" if face else ""
            original = before.decode()
            if original.count(source_attribute) != count or (face and face not in source):
                raise ValueError(f"unexpected book font binding in {key:08X}")
            text = original.replace(source_attribute, target_attribute)
            # Require that both the text and the remaining markup are byte-for-byte unchanged.
            if re.sub("<font [^>]*>", "", original) != re.sub("<font [^>]*>", "", text):
                raise ValueError(f"book font repair outside an opening font tag in {key:08X}")
        elif owner in MARKUP:
            old, new, count = MARKUP[owner]
            text = before.decode()
            if text.count(old) != count:
                raise ValueError(f"unexpected markup in {key:08X}")
            text = text.replace(old, new)
            if sig == "TERM":
                text = text.rstrip("\r\n") + source[len(source.rstrip("\r\n")):]
        else:
            text = REPLACEMENTS[owner]
        value = text.encode()
        if not text.strip() or "\0" in text or "\ufffd" in text:
            raise ValueError(f"damaged replacement for {kind} {key:08X}")
        if owner not in BOOK_FONTS and (TOKEN.findall(source) != TOKEN.findall(text)
                or re.findall(r"\r\n|\r|\n", source) != re.findall(r"\r\n|\r|\n", text)):
            raise ValueError(f"unsafe replacement for {kind} {key:08X}")
        if sig == "CELL" and (len(before) <= 33 or (len(value) > 33) != (key in REVIEWED_LONG_CELLS)):
            raise ValueError(f"unexpected CELL byte length for {key:08X}")
        if before == value:
            raise ValueError(f"redundant correction for {key:08X}")
        texts[kind][key] = value
        changes[pair] = "phase511"
        report.append(dict(owner="Fallout4.esm", form_id=f"{owner[0]:08X}", signature=sig, field=field,
                           table=kind, string_id=f"{key:08X}", before_sha256=sha(before), after_sha256=sha(value)))
    return texts, changes, report

"""Opt-in reviewed text corrections for the Phase 5.1 record set."""
import csv
import io
import re
from collections import defaultdict

from tools.phase511_text import BOOK_FONTS, MARKUP, REPLACEMENTS, REVIEWED_LONG_CELLS
from tools.phase12_inputs import sha
from tools.phase511_articles import ARTICLES, render_article
from tools.phase511_display import EDITS
from tools.phase511_contracts import DISPLAY_CONTRACTS
from tools.table_syntax import check_field


def stock_text(raw):
    """Decode an entry from an already authenticated stock English table."""
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("cp1252")


def apply_text(english, baseline, mapping):
    slots = defaultdict(list)
    for owner in dict.fromkeys((*REPLACEMENTS, *MARKUP, *BOOK_FONTS, *ARTICLES, *EDITS)):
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
        source = stock_text(english[kind][key])
        before = baseline[kind][key]
        if owner in ARTICLES:
            text = render_article(source, ARTICLES[owner])
        elif owner in BOOK_FONTS:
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
        elif owner in REPLACEMENTS:
            text = REPLACEMENTS[owner]
        else:
            text = before.decode()
        if owner in EDITS:
            digest, edits = EDITS[owner]
            if sha(text.encode()) != digest:
                raise ValueError(f"reviewed display input differs at {key:08X}")
            for start, end, replacement in reversed(edits):
                text = text[:start] + replacement + text[end:]
        value = text.encode()
        if not text.strip() or "\0" in text or "\ufffd" in text:
            raise ValueError(f"damaged replacement for {kind} {key:08X}")
        check_field(source, text, DISPLAY_CONTRACTS.get(pair), pair=pair)
        if owner in REPLACEMENTS or owner in ARTICLES or owner in MARKUP:
            if re.findall(r"\r\n|\r|\n", source) != re.findall(r"\r\n|\r|\n", text):
                raise ValueError(f"changed line structure for {kind} {key:08X}")
        if sig == "BOOK" and any(text.count(c) > before.decode().count(c) for c in ("—", "…")):
            raise ValueError(f"unsupported CK book punctuation for {key:08X}")
        if sig == "CELL" and (len(before) <= 33 or (len(value) > 33) != (key in REVIEWED_LONG_CELLS)):
            raise ValueError(f"unexpected CELL byte length for {key:08X}")
        if before == value:
            raise ValueError(f"redundant correction for {key:08X}")
        texts[kind][key] = value
        changes[pair] = "phase511"
        report.append(dict(owner="Fallout4.esm", form_id=f"{owner[0]:08X}", signature=sig, field=field,
                           table=kind, string_id=f"{key:08X}", before_sha256=sha(before), after_sha256=sha(value)))
    return texts, changes, report

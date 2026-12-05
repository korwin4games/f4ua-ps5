"""Write a private per-key audit of the pinned source tables, dictionary, and built companion."""
import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import re
import subprocess

from tools.base_assets import extract, ui_lines, UI
from tools.phase12_inputs import ba2_directory, base_tables, parse_tables
from tools.tables import TOKEN, entries
from tools.phase511_articles import ARTICLES
from tools.phase511_contracts import DISPLAY_CONTRACTS
from tools.phase511_display import EDITS
from tools.table_syntax import check_field

PERCENT_WORD = re.compile(r"(?<=\d)%\s+[a-zA-Z]+")
DYNAMIC = re.compile(r"<(?:alias|global|token|mag>|dur>|area>)", re.I)


CONTEXT_EDITS = {owner[-2:] for owner in (*ARTICLES, *EDITS)}


def token_status(source, target, delivered, pair=None):
    if pair is not None:
        try:
            check_field(source, delivered, DISPLAY_CONTRACTS.get(pair), pair=pair)
        except ValueError as exc:
            return "actionable", str(exc)
        if pair in CONTEXT_EDITS:
            return "corrected", "The reviewed field preserves the required substitutions, cues and formatting."
        if pair in DISPLAY_CONTRACTS:
            return "reviewed display difference", "The delivered, balanced display tokens match the individual field review."
    before, after = TOKEN.findall(source), TOKEN.findall(delivered)
    if pair is not None and before != after and [t.casefold() for t in before] == [t.casefold() for t in after]:
        return "equivalent token spelling", "The same case-insensitive expansion is present in this field."
    if pair is not None and before != after and sorted(before) == sorted(after) and all(DYNAMIC.match(t) for t in before + after):
        return "named tokens reordered", "The same named expansions occur with identical multiplicities."
    if pair is not None and before != after and not any(DYNAMIC.match(t) for t in before + after):
        # check_field above has already verified formatting and decoded every named value.
        if all(t.startswith("<") for t in before + after):
            return "equivalent token spelling", "The normalized markup attributes agree."
    if before == after and target != delivered:
        return "corrected", "Reviewed replacement matches stock token sequence"
    # The legacy expression recognizes the start of English prose after a percentage as a conversion.
    clean = lambda s: PERCENT_WORD.sub(lambda m: m[0].replace("%", " percent "), s)
    if TOKEN.findall(clean(source)) == TOKEN.findall(clean(delivered)):
        return "scanner false positive", "Percentage followed by prose matched the legacy printf expression"
    if Counter(before) == Counter(after) and all(DYNAMIC.match(t) for t in before + after):
        return "named tokens reordered", "Same names and multiplicities; translated syntax changes display order"
    if Counter(t.lower() for t in before if DYNAMIC.match(t)) != Counter(t.lower() for t in after if DYNAMIC.match(t)):
        return "unresolved dynamic text", "Validate grammatical gender, referent and repetition for each expansion"
    if any(re.match(r"</?(?:font|p\b|br\b|i>|b>)", t, re.I) for t in before + after):
        return "markup review", "Check the intended typeface, nesting, paragraph layout and wrapping in the reader"
    return "text review", "Compare the literal angle-bracket text or dialogue performance cue in context"


def audit(stock, f4ua, candidate, mapping, tar):
    en, ua = map(parse_tables, base_tables(stock, f4ua, tar))
    uses = defaultdict(list)
    with mapping.open(encoding="ascii", newline="") as f:
        for r in csv.DictReader(f):
            if r["form_id"]:
                uses["." + r["table"], int(r["string_id"], 16)].append(
                    {k: r[k] for k in ("owner", "form_id", "signature", "field", "field_occurrence", "delivery")})
    with candidate.open("rb") as f:
        members = {r[0]: extract(f, r) for r in list(ba2_directory(f))}
    for kind in sorted(en):
        actual = dict(entries(members[("strings/fallout4_en" + kind).encode()], kind))
        if actual.keys() != en[kind].keys():
            raise ValueError(f"delivered key set differs from stock {kind}")
        for key in sorted(en[kind].keys() | ua[kind].keys()):
            src, target = en[kind].get(key), ua[kind].get(key)
            row = dict(table=kind, string_id=f"{key:08X}", uses=uses[kind, key])
            value = actual[key].decode() if key in actual else None
            if src is None or target is None:
                status = ("no stock ID" if src is None else "no mapped stock field" if not row["uses"]
                          else "translated" if actual[key] != src else "English fallback")
                yield dict(row, category="StringID gap", status=status, delivered=value)
                continue
            translation = target.decode()
            missing_face = "face='$Papier_font'"
            if missing_face in translation:
                yield dict(row, category="unavailable book font", status="corrected" if missing_face not in value else "markup review",
                           occurrences=translation.count(missing_face), before=translation, delivered=value)
            try:
                source = src.decode()
            except UnicodeDecodeError:
                legacy = src.decode("cp1252")
                if legacy.encode("cp1252") != src:
                    raise ValueError("legacy text did not round-trip")
                yield dict(row, category="stock encoding", status="Windows-1252 compatible",
                           source_hex=src.hex(), interpretation=legacy, translated=translation, delivered=value)
                continue
            if TOKEN.findall(source) != TOKEN.findall(translation) or (kind, key) in CONTEXT_EDITS:
                status, reason = token_status(source, translation, value, (kind, key))
                yield dict(row, category="token difference", status=status, reason=reason,
                           stock=source, translation=translation, delivered=value)
    with stock.open("rb") as f:
        original = ui_lines(extract(f, next(r for r in ba2_directory(f) if r[0] == UI)))[1]
    translated = ui_lines(subprocess.check_output([tar, "-xOf", str(f4ua), "Interface/Translate_en.txt"]))[1]
    actual = ui_lines(members[UI])[1]
    if original.keys() != actual.keys():
        raise ValueError("delivered UI key set differs from stock")
    for k in sorted(original.keys() ^ translated.keys()):
        status = ("no stock key" if k not in original else "translated" if original[k] != actual[k]
                  else "language neutral" if k == "$?" or original[k].isdigit()
                  else "cross-title text" if "Starfield" in original[k] else "English fallback")
        yield dict(category="dictionary gap", key=k, status=status, stock=original.get(k),
                   translation=translated.get(k), delivered=actual.get(k))


def evidence(row):
    status = row["status"]
    dispositions = {
        "reviewed display difference": ("F4UA", "Localized display markup or a literal cue differs", "Verified against the reviewed display tokens"),
        "equivalent token spelling": ("F4UA", "Case or equivalent markup syntax differs", "Normalized display or named tokens agree"),
        "actionable": ("undetermined", "Delivered field failed strict verification", "Inspect the field diagnostic"),
        "translated": ("F4UA", "The stock entry had no translation", "Added a reviewed Ukrainian value"),
        "corrected": ("F4UA", "The translated tokens or font references differ from stock", "Applied the reviewed field correction"),
        "scanner false positive": ("validation tool", "A prose percentage matched a printf pattern", "Preserve the percentage and wording"),
        "named tokens reordered": ("F4UA", "The same named substitutions occur in a different order", "Preserve their multiplicities and verify expanded text"),
        "unresolved dynamic text": ("F4UA", "The set of dynamic substitutions differs", "Test referent, gender and expanded values in context"),
        "markup review": ("F4UA", "Rich-text markup differs", "Compare rendered paragraphs, typefaces and nesting"),
        "text review": ("F4UA", "Literal text or performance cues differ", "Check the cue against the line and English voice"),
        "Windows-1252 compatible": ("Bethesda", "Stock bytes reject UTF-8 and round-trip through Windows-1252", "Preserve source bytes and verify the delivered UTF-8"),
        "no mapped stock field": ("Bethesda", "The input key has no mapped owning field", "Keep stock value pending evidence of a consumer"),
        "no stock ID": ("F4UA", "The translation's ID has no stock counterpart", "Keep outside the pinned stock table"),
        "no stock key": ("F4UA", "The translation's dictionary key has no stock counterpart", "Check other versions before declaring it obsolete"),
        "language neutral": ("Bethesda", "The stock value is numeric or punctuation only", "Keep the language-neutral value"),
        "cross-title text": ("Bethesda", "The stock promotion explicitly names a different game", "Retain pending evidence of Fallout 4 usage"),
        "English fallback": ("F4UA", "The translated source lacks this stock entry", "Identify its consumer and translate the active value"),
    }
    origin, cause, correction = dispositions[status]
    return dict(row, tool="Python localization audit", severity="source discrepancy", origin=origin,
                root_cause=row.get("reason", cause), correction_or_blocker=correction,
                risk="display", verification="Pinned source tables or dictionary compared with the delivered BA2")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("stock", "f4ua", "candidate", "mapping", "output"):
        p.add_argument("--" + name, type=Path, required=True)
    p.add_argument("--tar", default="tar")
    a = p.parse_args()
    with a.output.open("w", encoding="utf8") as f:
        for row in audit(a.stock, a.f4ua, a.candidate, a.mapping, a.tar):
            f.write(json.dumps(evidence(row), ensure_ascii=False) + "\n")

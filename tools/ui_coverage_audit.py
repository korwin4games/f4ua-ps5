"""Read-only reconciliation of the 176 historical UI sites against final BA2s.

A text readback is not a retail observation. Never infer reachability from a
designer sample, missing override, dictionary key, or a changed movie hash.
"""
import argparse
from collections import Counter
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import re
import tempfile
import zlib


ROOT = Path(__file__).resolve().parents[1]
HISTORICAL = ROOT / "reports/phase52-ui-coverage.csv"
COLUMNS = ("resource", "rendering_site", "reference", "delivery",
           "runtime_context", "status", "restriction")
EXPECTED = {"stock initial field": 137, "stock GFX field": 22,
            "stock GFX": 4, "runtime display": 12, "stock outlines": 1}
PLACEHOLDERS = frozenset(("Item", "Message", "Quest Name", "TEXT", "Title",
                          "$DescriptionText", "$NameOfCreation", "$Title",
                          "$Author", "$Direction"))
STAT_LABELS = frozenset(("HP", "Weight"))
KEY = re.compile(r"\$[A-Za-z_0-9:.-]{1,55}\Z")
CYRILLIC = re.compile(r"[А-Яа-яІіЇїЄєҐґ]")
SITE = re.compile(r"(.+\.as)#([^@]+)@(\d+)\Z")
FIELD = re.compile(r"DefineEditText (\d+)\Z")
FUNCTION = re.compile(r"\bfunction\s+(?:(?:get|set)\s+)?([\w$]+)")
LITERAL = re.compile(r'"((?:\\.|[^"\\])*)"')
MARKUP = re.compile(r"</?(?:p|font|b|i|u|br|a|textformat|li)\b[^>]*>", re.I)
PUBLIC_COLUMNS = ("archive_view", "archive_sha256", "resource", "rendering_site",
                  "reference", "delivery", "classification", "priority",
                  "source_verified", "overlay_member", "resource_changed",
                  "dictionary_status", "text_readback", "runtime_comparison", "retail_status", "evidence")
PRIVATE_COLUMNS = PUBLIC_COLUMNS + ("original_or_expression", "final_initial_text",
                                    "dictionary_target")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def reference(value):
    if not value:
        return ""
    return value if KEY.fullmatch(value) else "text-" + digest(value.encode())[:16]


def historical_rows(path=HISTORICAL):
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != COLUMNS:
            raise ValueError("unexpected historical coverage columns")
        rows = [r for r in reader if r["status"] == "Unresolved"]
    keys = [(r["resource"], r["rendering_site"], r["reference"]) for r in rows]
    if Counter(r["delivery"] for r in rows) != EXPECTED or len(set(keys)) != len(rows):
        raise ValueError("historical unresolved inventory changed or contains duplicate sites")
    return rows


def priority(row):
    resource = row["resource"]
    if row["delivery"].startswith("stock GFX") or row["delivery"] == "stock outlines":
        return "P3"
    if resource.startswith("programs/"):
        return "P2"
    return "P1"


def classify_initial(old, new, english, ukrainian):
    """Return a text-level decision, not a statement about runtime visibility."""
    if old != new:
        if new and "\ufffd" not in new and CYRILLIC.search(new):
            return "Localized initial text", "Cyrillic initial text differs from stock"
        return "Changed initial text - review", "Initial text differs; localization not established"
    if old in PLACEHOLDERS:
        return "Placeholder candidate", "Prove overwrite before first visible frame or non-use"
    if old in STAT_LABELS:
        return "Renderer verification pending", "Check existing scoped item/stat renderer"
    if old in ukrainian and ukrainian[old] != english.get(old, old):
        return "Dictionary delivery pending", "Translated dictionary entry; verify actual lookup"
    if KEY.fullmatch(old):
        return "Potential translation gap", "Key has no demonstrated translated dictionary value"
    return "Unclassified initial text", "Identify owner and runtime visibility before changing"


def dictionary_status(old, english, ukrainian):
    if old not in english:
        return "not a stock dictionary key"
    if old not in ukrainian:
        return "missing"
    return "changed" if english[old] != ukrainian[old] else "unchanged"


def read_gfx(blob):
    """Decode the pinned stock CFX representation without altering its bytes."""
    if len(blob) < 8 or blob[:3] != b"CFX":
        raise ValueError("unexpected optimized movie signature")
    length = int.from_bytes(blob[4:8], "little")
    if length < 8:
        raise ValueError("invalid optimized movie length")
    raw = zlib.decompress(blob[8:])
    if len(raw) < length - 8:
        raise ValueError("truncated optimized movie")
    return b"FWS" + blob[3:8] + raw[:length-8]


def runtime_source(row, scripts):
    match = SITE.fullmatch(row["rendering_site"])
    if not match or scripts is None:
        return None
    path, method, line = match.groups()
    file = scripts / Path(row["resource"]).name / "scripts" / path
    if not file.is_file():
        raise ValueError("stock ActionScript source missing: " + row["rendering_site"])
    lines = file.read_text("utf-8-sig").splitlines()
    n = int(line)
    if not 1 <= n <= len(lines):
        raise ValueError("stock ActionScript line missing: " + row["rendering_site"])
    owner = "initializer"
    for value in lines[:n]:
        found = FUNCTION.search(value)
        if found:
            owner = found[1]
    if owner != method:
        raise ValueError("stock ActionScript method mismatch: " + row["rendering_site"])
    return lines[n-1].strip()


def runtime_comparison(row, expression, scripts):
    """Locate the original expression in the final method, not at a stale line number."""
    if scripts is None:
        return "not checked"
    path, method, _ = SITE.fullmatch(row["rendering_site"]).groups()
    file = scripts / Path(row["resource"]).name / "scripts" / path
    if not file.is_file():
        return "final script missing - review"
    owner = "initializer"
    matched, present = False, False
    for line in file.read_text("utf-8-sig").splitlines():
        found = FUNCTION.search(line)
        if found:
            owner = found[1]
        if owner == method:
            matched = True
            present |= line.strip() == expression
    if not matched:
        return "final method missing - review"
    return "stock expression present" if present else "stock expression not found - review"


def runtime_hint(expression):
    # Merely a review hint, never an exemption. A literal can be an attribute,
    # an identifier or a visible word; control flow and the target still matter.
    literals = LITERAL.findall(expression)
    if literals and all(not re.search(r"[A-Za-z]{2,}", MARKUP.sub("", s))
                        for s in literals):
        return "Only markup/symbol-like literals found in stock expression; review method"
    return "Inspect stock and final method, literal semantics and actual rendered output"


def reconcile(rows, stock, overlay, english, ukrainian, *, view, archive_sha,
              field_reader, scripts=None, final_scripts=None):
    """One result per historical site; caller supplies the exact archive view."""
    field_cache = {}

    def contents(resource, blob, side):
        cache_key = (resource, side)
        if cache_key not in field_cache:
            field_cache[cache_key] = field_reader(read_gfx(blob) if resource.endswith(b".gfx") else blob)
        return field_cache[cache_key]

    results = []
    for row in rows:
        resource = row["resource"].encode()
        site = row["rendering_site"]
        kind = row["delivery"]
        if resource not in stock:
            raise ValueError("historical resource absent from pinned stock: " + row["resource"])
        before = stock[resource]
        after = overlay.get(resource, before)
        old = new = target = ""
        verified = "not applicable"
        dictionary = "not applicable"
        readback = "not applicable"
        runtime = "not applicable"
        if kind in ("stock initial field", "stock GFX field"):
            match = FIELD.fullmatch(site)
            if not match:
                raise ValueError("unexpected historical field site: " + site)
            field = int(match[1])
            original_fields = contents(resource, before, "stock")[0]
            if field not in original_fields:
                raise ValueError("historical initial field missing: " + site)
            old = original_fields[field]
            if reference(old) != row["reference"]:
                raise ValueError("historical text fingerprint mismatch: " + row["resource"] + " " + site)
            verified = "yes"
            dictionary = dictionary_status(old, english, ukrainian)
            target = ukrainian.get(old, "")
            final_fields = contents(resource, after, "final")[0]
            if field not in final_fields:
                classification = "Field identity review"
                evidence = "Field ID absent from final movie; removal does not prove non-use"
                readback = "field absent"
            else:
                new = final_fields[field]
                readback = "unchanged" if new == old else "changed"
                classification, evidence = classify_initial(old, new, english, ukrainian)
                if kind == "stock GFX field":
                    evidence += "; optimized resource loader not established"
        elif kind == "runtime display":
            expression = runtime_source(row, scripts)
            classification = "Runtime verification pending"
            runtime = "not checked"
            if expression is None:
                verified = "not checked"
                evidence = "Export pinned stock scripts with JPEXS to verify historical expression"
            else:
                if reference(expression) != row["reference"]:
                    raise ValueError("historical expression fingerprint mismatch: " + row["resource"] + " " + site)
                old = expression
                verified = "yes"
                evidence = runtime_hint(expression)
                runtime = runtime_comparison(row, expression, final_scripts)
        elif kind == "stock GFX":
            classification = "Resource reachability pending"
            evidence = "Establish which SWF/GFX is loaded on each retail platform"
        elif kind == "stock outlines":
            if not site.startswith("static glyph text "):
                raise ValueError("unexpected historical glyph site: " + site)
            ident = int(site.split()[-1])
            if ident not in contents(resource, before, "stock")[3]:
                raise ValueError("historical glyph tag missing: " + site)
            verified = "yes"
            classification = "Artwork review pending"
            evidence = "Decode glyph run and establish visibility before modifying artwork"
            readback = "present" if ident in contents(resource, after, "final")[3] else "tag absent"
        else:
            raise ValueError("unsupported historical delivery type")
        results.append(dict(archive_view=view, archive_sha256=archive_sha,
                            resource=row["resource"], rendering_site=site,
                            reference=row["reference"], delivery=kind,
                            classification=classification, priority=priority(row),
                            source_verified=verified, overlay_member="yes" if resource in overlay else "no",
                            resource_changed="yes" if before != after else "no",
                            dictionary_status=dictionary, text_readback=readback, runtime_comparison=runtime,
                            retail_status="not established", evidence=evidence,
                            original_or_expression=old, final_initial_text=new, dictionary_target=target))
    return results


def csv_bytes(rows, *, private=False):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=PRIVATE_COLUMNS if private else PUBLIC_COLUMNS,
                            extrasaction="ignore", quoting=csv.QUOTE_ALL, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8")


def audit(data, packages, out, *, java="java", jpexs=None, allow_candidate=False):
    from tools import phase52, phase52_coverage, phase52_verify, phase53, phase54
    from tools.base_assets import UI, extract, ui_lines
    from tools.base_port import ARCHIVE, PLAYSTATION_ARCHIVE, PLUGIN
    from tools.phase12_inputs import ba2_directory, file_sha

    rows = historical_rows()
    stock_path = data / "Fallout4 - Interface.ba2"
    if file_sha(stock_path) != phase52.STOCK_SHA:
        raise ValueError("unknown stock interface archive; historical sites cannot be trusted")
    wanted = {r["resource"].encode() for r in rows} | {UI}
    with stock_path.open("rb") as stream:
        stock = {r[0]: extract(stream, r) for r in list(ba2_directory(stream)) if r[0] in wanted}
    english = ui_lines(stock[UI])[1]
    specs = (("pc", "pc", ARCHIVE, phase54.GENERAL_SHA),
             ("xbox", "xbox", phase54.XBOX_ARCHIVE, phase54.XBOX_SHA),
             ("ps5-general", "ps5", ARCHIVE, phase54.GENERAL_SHA),
             ("ps5-native", "ps5", PLAYSTATION_ARCHIVE, phase54.PLAYSTATION_SHA))
    for platform in ("pc", "xbox", "ps5"):
        if file_sha(packages / platform / "Data" / PLUGIN) != phase53.ESP_B:
            raise ValueError("shared ESP differs from reviewed 0.6.6: " + platform)
    out = out.resolve()
    if not any(parent in out.parents for parent in (ROOT / "build", ROOT / "local")):
        raise ValueError("audit output must be a subdirectory of build/ or local/")
    # Do not leave stale reports masquerading as successful evidence.
    if out.exists() and any(out.iterdir()):
        raise ValueError("choose a new empty audit output directory")
    views, hashes, results = {}, {}, []
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="f4ua55-", dir=out.parent) as temporary:
        scripts = None
        runtime_exports = {}
        if jpexs is not None:
            runtime_movies = {r["resource"].encode() for r in rows if r["delivery"] == "runtime display"}
            scripts = phase52_verify.export(java, jpexs.resolve(strict=True), Path(temporary),
                                            "stock", {n: stock[n] for n in sorted(runtime_movies)})
        for view, platform, name, expected in specs:
            path = packages / platform / "Data" / name
            actual = file_sha(path)
            if not allow_candidate and actual != expected:
                raise ValueError("archive differs from reviewed 0.6.6: " + view)
            with path.open("rb") as stream:
                overlay = phase52.members(stream)
            if file_sha(path) != actual:
                raise ValueError("archive changed during readback: " + view)
            views[view] = {name: digest(blob) for name, blob in overlay.items()}
            hashes[view] = actual
            ukrainian = ui_lines(overlay[UI])[1]
            if ukrainian.keys() != english.keys():
                raise ValueError("final dictionary key inventory differs: " + view)
            final_scripts = None
            if scripts is not None:
                movies = {n: overlay.get(n, stock[n]) for n in sorted(runtime_movies)}
                signature = tuple((n, digest(blob)) for n, blob in movies.items())
                if signature not in runtime_exports:
                    runtime_exports[signature] = phase52_verify.export(
                        java, jpexs.resolve(strict=True), Path(temporary), view, movies)
                final_scripts = runtime_exports[signature]
            results.extend(reconcile(rows, stock, overlay, english, ukrainian, view=view,
                                     archive_sha=actual, field_reader=phase52_coverage.contents, scripts=scripts,
                                     final_scripts=final_scripts))
    if not views["pc"] == views["xbox"] == views["ps5-general"]:
        raise ValueError("general archive members differ across targets")
    if len(results) != len(rows) * len(specs):
        raise ValueError("incomplete historical reconciliation")
    summary = dict(historical_sites=len(rows), archive_views=len(specs), observations=len(results),
                   archive_sha256=hashes, stock_sha256=phase52.STOCK_SHA,
                   historical_csv_sha256=file_sha(HISTORICAL),
                   reviewed_release_only=not allow_candidate,
                   stock_runtime_source_checked=jpexs is not None,
                   final_runtime_source_compared=jpexs is not None,
                   general_member_parity=True, retail_verified=False,
                   classifications={v: dict(Counter(r["classification"] for r in results
                                                     if r["archive_view"] == v)) for v in hashes})
    out.mkdir(parents=True, exist_ok=True)
    (out / "ui-coverage-current.csv").write_bytes(csv_bytes(results))
    (out / "ui-coverage-private.csv").write_bytes(csv_bytes(results, private=True))
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=os.environ.get("F4UA_DATA"), required=not os.environ.get("F4UA_DATA"))
    parser.add_argument("--packages", type=Path, default=ROOT / "build/phase54")
    parser.add_argument("--out", type=Path, default=ROOT / "build/phase55/audit")
    parser.add_argument("--java", default=os.environ.get("F4UA_JAVA", "java"))
    parser.add_argument("--jpexs", type=Path, help="verify stock ActionScript fingerprints and compare the corresponding final methods")
    parser.add_argument("--allow-candidate", action="store_true",
                        help="explicitly audit changed BA2s; stock, shared ESP and member parity remain pinned")
    args = parser.parse_args()
    print(json.dumps(audit(args.data, args.packages, args.out, java=args.java, jpexs=args.jpexs,
                           allow_candidate=args.allow_candidate), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

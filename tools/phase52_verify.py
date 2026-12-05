"""Independently rebuild and inspect the private Phase 5.2 retail test packages."""
import argparse
from collections import Counter
import csv
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from tools import phase52, phase52_coverage, phase52_credits
from tools.base_assets import UI, extract, ui_lines
from tools.base_port import ARCHIVE, BUILD, PLAYSTATION_ARCHIVE, PLUGIN
from tools.install_phase12 import DEFAULT_DATA
from tools.phase12 import ROOT, write_atomic
from tools.phase12_inputs import ba2_directory, file_sha, sha
from tools.phase52_terminal import REQUIRED
from tools.phase52_records import CAPTIONS, MAP_SHA
from tools.tables import entries
from tools.ui_font_audit import faces

OUT = BUILD / "phase52"
BASE = BUILD / "phase51"
RECORD_SCREEN = {"INFO":"dialogue", "DIAL":"dialogue", "LSCR":"loading", "TERM":"terminal",
                 "PERK":"perk chart", "AVIF":"SPECIAL", "GMST":"engine settings / messages", "MESG":"modal",
                 "SNCT":"audio category", "WRLD":"world map", "LCTN":"current location", "QUST":"objectives"}


def invoke(command, log, *, env=None):
    with log.open("wb") as target:
        subprocess.run(command, cwd=ROOT, stdout=target, stderr=subprocess.STDOUT, check=True, env=env)
    return log.read_text("utf-8", errors="replace")


def export(java, jar, root, name, movies):
    source, target = root / (name+"-in"), root / (name+"-out")
    source.mkdir()
    for path, movie in movies.items():
        dest = source / Path(path.decode()).name
        if dest.exists():
            raise ValueError(f"duplicate movie basename: {dest.name}")
        dest.write_bytes(movie)
    result = invoke([java, "-Xmx1800m", "-jar", str(jar), "-export", "script,text", str(target), str(source)],
                    root / (name+".log"))
    if not result.rstrip().endswith("OK") or re.search(r"failed to (?:decompile|export)|SEVERE:", result, re.I):
        raise ValueError(f"inspect JPEXS diagnostics in {name}.log")
    # JPEXS omits an enclosing movie directory for a single input file.
    if len(movies) > 1 and any(f"Export finished: {Path(p.decode()).name} " not in result for p in movies):
        raise ValueError(f"incomplete {name} JPEXS export")
    return target


def unpack(binary, folder, archive, expected):
    with tempfile.TemporaryDirectory(prefix=folder.name, dir=folder.parent) as temporary:
        dest = Path(temporary)
        invoke([str(binary), "unpack", str(archive), str(dest)], folder.with_suffix(".log"))
        actual = {f.relative_to(dest).as_posix().lower().encode():f.read_bytes() for f in dest.rglob("*") if f.is_file()}
        if actual != expected:
            raise ValueError("BSArch extraction differs from independent GNRL reader")


def report_text(raw):
    # A few installed English entries use Windows punctuation bytes. Decode
    # them only for the private report; the source tables stay byte-identical.
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("cp1252", "backslashreplace")


def record_audit(stock_tables, current, font, coverage, *, baseline=BASE, map_sha=MAP_SHA, captions=CAPTIONS):
    if file_sha(baseline / "base-mapping.csv") != map_sha:
        raise ValueError("unexpected Phase 5.1 record mapping")
    tables = {kind: dict(entries(current[name], "." + kind)) for name,kind in (
        (b"strings/fallout4_en.strings","strings"), (b"strings/fallout4_en.dlstrings","dlstrings"),
        (b"strings/fallout4_en.ilstrings","ilstrings"))}
    counts, corpus = Counter(), Counter()
    # English and Ukrainian record text is private. Retain stable record/field/ID references.
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n", quoting=csv.QUOTE_ALL)
    writer.writerow(("context","owner","form","type","field","occurrence","table","id","delivery","status","english","ukrainian"))
    with (baseline/"base-mapping.csv").open(encoding="utf-8", newline="") as source:
        for r in csv.DictReader(source):
            sig,kind,key = r["signature"],r["table"],int(r["string_id"],16)
            if sig not in RECORD_SCREEN or not key:
                continue
            original = report_text(stock_tables[kind][key])
            target = report_text(tables[kind][key])
            status = "Already localized through game records" if original != target else "Retail verification pending"
            form = int(r["form_id"], 16)
            reviewed = captions.get((sig, r["field"], kind), {})
            if (form, key) in reviewed:
                if target != reviewed[form, key]:
                    raise ValueError(f"archive readback mismatch for {sig} {form:08X}")
                status = "Translated"
                resource = f"strings/fallout4_en.{kind}"
                coverage.append((resource, f'{sig} {form:08X}.{r["field"]}', f'StringID {key:08X}',
                                 "archive-only game record", RECORD_SCREEN[sig], status,
                                 "Pinned base master; checked archive readback.", original, target))
            writer.writerow((RECORD_SCREEN[sig],r["owner"],r["form_id"],sig,r["field"],r["field_occurrence"],kind,
                             r["string_id"],r["delivery"],status,original,target))
            counts[sig] += 1
            if sig == "TERM":
                corpus.update(target)
    absent = {c:n for c,n in corpus.items() if c.isprintable() and (c not in font or
              (not c.isspace() and len(font[c][0]) <= 2))}
    if absent:
        raise ValueError(f"missing glyphs used in terminal records: {absent}")
    return stream.getvalue().encode(),counts,corpus


def combined_punctuation(corpus):
    printable = {c for c in corpus if c.isprintable()}
    added = {"–", "’"}
    if not added <= printable or sha("".join(sorted(printable - added)).encode()) != (
            "d4f3c428b9259fb135b803fc5609d660ff3d0a95b020aea05c9f4e71612e9d5e"):
        raise ValueError("Terminal corpus differs from the 254 reviewed codepoints plus two punctuation marks")
    return {f"U+{ord(c):04X}": corpus[c] for c in sorted(added)}


def run(args):
    from tools import phase53
    combined = args.phase53
    base_dir = args.baseline or (Path(os.getenv("F4UA_PHASE511", phase53.defaults()[0])) if combined else BASE)
    output = BUILD / "phase53" if combined else OUT
    normal = output
    phase = "phase53" if combined else "phase52"
    mapping_sha = phase53.MAP if combined else MAP_SHA
    captions = CAPTIONS
    if combined:
        captions = {(sig, field, kind): {(form, key): phase53.phase511.REPLACEMENTS[form, sig, field, "." + kind, key]
                    for form, key in rows} for (sig, field, kind), rows in CAPTIONS.items()}
    env = {**os.environ, "F4UA_DATA":str(args.data), "F4UA_MASTER":str(args.data/"Fallout4.esm"),
           "F4UA_TEMPLATE":str(args.data/"F4UAProbeTemplate.esp"), "F4UA_FONT_DIR":str(args.font_dir),
           "F4UA_JAVA":str(args.java), "PYTHONIOENCODING":"utf-8"}
    if combined:
        env["F4UA_PHASE511"] = str(base_dir.resolve())
    local = args.scratch or ROOT / "local" / phase
    local.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="readback-", dir=local) as work, tempfile.TemporaryDirectory(
            prefix=phase+"-repeat-", dir=BUILD) as repeat:
        root, repeat = Path(work), Path(repeat)
        invoke([sys.executable, "-m", "tools."+phase, "build", "--baseline", str(base_dir), "--out", str(repeat)], root/"repeat.log", env=env)
        files = sorted(p.relative_to(repeat) for p in repeat.rglob("*") if p.is_file())
        for path in files:
            if file_sha(output/path) != file_sha(repeat/path):
                raise ValueError(f"independent rebuild differs at {path}")
        with (normal/ARCHIVE).open("rb") as f:
            current = phase52.members(f)
        control_movies = {}
        for mode in ("terminal-diagnostic", "terminal-delivery"):
            if combined:
                archive = root / mode / PLAYSTATION_ARCHIVE
                product = phase53.generate(args.data, base_dir, args.font_dir, args.java, mode)
                write_atomic(archive, product[PLAYSTATION_ARCHIVE])
            else:
                archive = output / mode / PLAYSTATION_ARCHIVE
            with archive.open("rb") as f:
                variant = phase52.members(f)
            if current.keys() != variant.keys() or {k for k in current if current[k]!=variant[k]} != {phase52.TERMINAL}:
                raise ValueError("diagnostic must differ in exactly one movie")
            unpack(args.bsarch, root/(mode+"-unpacked"), archive, variant)
            control_movies[mode] = {phase52.TERMINAL: variant[phase52.TERMINAL]}
        with (base_dir/ARCHIVE).open("rb") as f:
            base = phase52.members(f)
        unpack(args.bsarch,root/"candidate-unpacked",normal/PLAYSTATION_ARCHIVE,current)
        with (args.data/"Fallout4 - Interface.ba2").open("rb") as f:
            rows = list(ba2_directory(f))
            stock = {r[0]:extract(f,r) for r in rows if r[0].endswith(b".swf")}
            gfx = {r[0]:extract(f,r) for r in rows if r[0].endswith(b".gfx")}
            en = ui_lines(extract(f,next(r for r in rows if r[0]==UI)))[1]
            credits = phase52_credits.lines(extract(f,next(r for r in rows if r[0]==b"interface/credits.txt")))
            stock_tables = {}
            for r in rows:
                if r[0].startswith(b"strings/fallout4_en."):
                    kind = r[0].split(b".")[-1].decode()
                    stock_tables[kind] = dict(entries(extract(f,r), "."+kind))
        scripts = export(args.java,args.jpexs,root,"stock",stock)
        before = export(args.java,args.jpexs,root,"phase51",{k:v for k,v in base.items() if k.endswith(b".swf")})
        candidate = {k:v for k,v in current.items() if k.endswith(b".swf")}
        after = export(args.java,args.jpexs,root,"candidate",candidate)
        control = export(args.java,args.jpexs,root,"diagnostic",control_movies["terminal-diagnostic"])
        marker = export(args.java,args.jpexs,root,"delivery",control_movies["terminal-delivery"])
        for key in candidate:
            name = Path(key.decode()).name
            previous = before if key in base else scripts
            a,b = previous/name/"scripts",after/name/"scripts"
            if {p.relative_to(a) for p in a.rglob("*.as")} != {p.relative_to(b) for p in b.rglob("*.as")}:
                # Phase 5.1 qualified its GlobalFunc in the supplemental-font experiment.
                if key != phase52.TERMINAL:
                    raise ValueError(f"changed script inventory in {name}")
        terminal_as = next((after/"terminalmenu.swf").rglob("Terminal.as"))
        if terminal_as.read_bytes() != next((scripts/"terminalmenu.swf").rglob("Terminal.as")).read_bytes():
            raise ValueError("production terminal no longer uses stock script")
        if "F4UA 52 / LAMP CHECK" not in next(control.rglob("Terminal.as")).read_text("utf-8-sig"):
            raise ValueError("missing diagnostic marker after readback")
        if "F4UA 52 / MOVIE PRESENT" not in next(marker.rglob("Terminal.as")).read_text("utf-8-sig"):
            raise ValueError("missing stock-font delivery marker after readback")
        vals = ui_lines(current[UI])[1]
        (_name,_,font), = faces(current[phase52.TERMINAL])
        coverage = phase52_coverage.inventory(stock, current, en, vals, scripts, credits, gfx, terminal_face=_name)
        stock_glyphs = next(g for n,_,g in faces(stock[b"interface/fonts_en.swf"]) if n=="Share-TechMono Regular")
        record_csv, record_counts, corpus = record_audit(stock_tables, current, font, coverage,
            baseline=base_dir, map_sha=mapping_sha, captions=captions)
        details = {f"U+{ord(c):04X}": {"text":c,"stock_advance":stock_glyphs.get(c,("",None))[1],
                   "candidate_advance":font[c][1],"outline_sha256":sha(font[c][0]),"terminal_occurrences":corpus[c]}
                   for c in REQUIRED+"№"}
        report = {"stock_face":"Share-TechMono Regular", "candidate_face":_name, "embedded_codepoints":len(font),
                  "source_font_sha256":phase52.phase52_terminal.FONT_SHA, "font_tag":"DefineFont3",
                  "layout":{"ascent":17510,"descent":4096,"leading":1024,"normal_cell":11059},
                  "tested":details, "corpus_printable_characters":sum(c.isprintable() for c in corpus),
                  "stock_config_and_F4UA_libraries":json.loads((base_dir/"base-summary.json").read_bytes())["interface"]["fonts"],
                  "retail_movie_delivery":"unverified", "retail_glyphs":"unverified"}
        if combined:
            report["additional_printable_characters"] = combined_punctuation(corpus)
            from tools import phase53_fonts
            report.update(source_font_sha256=phase53_fonts.LIB_SHA, source_notice_sha256=phase53_fonts.NOTICE_SHA,
                          layout=dict(ascent=17520, descent=4100, leading=1140,
                                      capital_A_advance=font["A"][1]))
            report["production_text_field_ids"] = sorted(phase52.phase52_terminal.FIELDS)
            report["markers_read_back"] = [phase52.phase52_terminal.DELIVERY_MARKER, phase52.phase52_terminal.MARKER]
        if combined:
            with (ROOT / "reports/phase52-ui-coverage.csv").open(encoding="utf-8", newline="") as stream:
                previous_rows = list(csv.reader(stream))[1:]
            library, = (row for row in previous_rows if row[:2] == ["interface/fonts_en.swf", "movie"])
            if library[3] != "installed movie":
                raise ValueError("Unexpected original font library delivery")
            library[3] = "BA2 movie"
            public = phase52_coverage.csv_bytes(coverage, private=False)
            observed_rows = list(csv.reader(io.StringIO(public.decode(), newline="")))[1:]
            if Counter(map(tuple, previous_rows)) != Counter(map(tuple, observed_rows)):
                write_atomic(output / "ui-coverage-metadata.csv", public)
                raise ValueError("UI coverage metadata differs from the reviewed Phase 5.2 inventory")
        log = invoke([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"], root/"tests.log", env=env)
        tests = re.findall(r"^(test_\S+) \(([^)]+)\) \.\.\. ok$", log, re.M)
        if not re.search(r"^OK\s*\Z", log, re.M) or len(tests) != int(re.search(r"Ran (\d+) tests",log)[1]):
            raise ValueError("test failures or skipped installed-data checks")
        summary = {"tests_passed":len(tests),"tests":sorted(t+" ("+cl+")" for t,cl in tests),
                   "stock_movies":len(stock), "candidate_movies":len(candidate), "phase51_movies":len(list(before.glob("*.swf"))),
                   "jpexs_classes":len(list(after.rglob("*.as"))), "bsarch_members_per_variant":len(current),
                   "deterministic_files":[p.as_posix() for p in files],
                   "record_fields_by_type":dict(record_counts), "coverage_by_status":dict(Counter(r[5] for r in set(coverage))),
                   "sha256":{p.as_posix():file_sha(output/p) for p in files},
                   "retail":"pending"}
        full_csv = phase52_coverage.csv_bytes(coverage, private=True)
        public_csv = phase52_coverage.csv_bytes(coverage, private=False)
        for csv_data, expected, width in ((full_csv, sum(summary["coverage_by_status"].values()), 9),
                                          (public_csv, sum(summary["coverage_by_status"].values()), 7),
                                          (record_csv, sum(record_counts.values()), 12)):
            reader = csv.reader(io.StringIO(csv_data.decode(), newline=""), strict=True)
            count = 0
            for fields in reader:
                if len(fields) != width:
                    raise ValueError("CSV readback split a record field")
                count += 1
            if count != expected + 1:
                raise ValueError("incorrect number of CSV records")
        for name, value in (("ui-coverage.csv",full_csv),
                            ("ui-coverage-metadata.csv",public_csv),
                            ("ui-record-fields.csv",record_csv), ("terminal-font-report.json",json_bytes(report)),
                            ("regression-report.json",json_bytes(summary))):
            write_atomic(output/name,value)
        print(json.dumps({k:summary[k] for k in ("tests_passed","stock_movies","candidate_movies","bsarch_members_per_variant",
                                                "jpexs_classes","coverage_by_status")},indent=2))


def json_bytes(value):
    return (json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True)+"\n").encode()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--phase53", action="store_true", help="inspect the unified Phase 5.3 package and its terminal controls")
    p.add_argument("--scratch", type=Path, help="directory for temporary independent tool exports")
    p.add_argument("--baseline", type=Path)
    p.add_argument("--data", type=Path, default=Path(os.environ.get("F4UA_DATA",DEFAULT_DATA)))
    p.add_argument("--font-dir", type=Path, default=Path(os.environ.get("F4UA_FONT_DIR",ROOT/"local/phase52")))
    p.add_argument("--java", default=os.environ.get("F4UA_JAVA","java"))
    p.add_argument("--jpexs", type=Path, default=ROOT/"local/menu-check/ffdec/ffdec.jar")
    p.add_argument("--bsarch", type=Path, default=ROOT/"local/xedit-tool/BSArch64.exe")
    run(p.parse_args())

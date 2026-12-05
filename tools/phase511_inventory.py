"""Expand raw CK and FO4Dump logs into private per-occurrence evidence. No log lines are removed."""
import argparse
from collections import Counter
import json
import mmap
from pathlib import Path
import re

from tools.base_plugin import form_id
from tools.base_records import fields, payload, records
from tools.base_xedit import diagnostic_rows
from tools.phase12 import MASTER_SHA
from tools.phase12_inputs import file_sha

# Message patterns are classification only. Unknown messages remain in the inventory.
# Category, affected field or operation, risk, outstanding evidence.
CK = (
    ("is too long", "interior name", "FULL", "display", "Review a complete idiomatic label within 33 UTF-8 bytes, then verify the door prompt."),
    ("InitItem for interior cell", "interior initialization", "InitItem", "display", "Check the preceding diagnostic for this CELL."),
    ("invalid cover data", "navmesh cover", "NVNM / cover", "high", "Cover regeneration requires original mesh adjacency, combat cover and pathing tests."),
    ("HoldPackageNextScene set", "scene load trace", "HoldPackageNextScene", "none", "Load-time state announcement."),
    ("multiple actions that share ID", "scene duplicate action", "action ID", "high", "Identify every scene/script consumer and play both branches before renumbering."),
    ("max dialogue distance", "scene dialogue distance", "SCEN / ACTV", "high", "Verify dialogue type, range and speaker selection in the named scene."),
    ("no packages in its list", "scene package list", "package action", "high", "No intended actor package established. Exercise action entry and exit."),
    ("unnamed start phase", "scene phase link", "start phase", "high", "Resolve inbound links and prove the destination phase runs."),
    ("Unable to find scene", "missing scene", "scene collection", "high", "Verify collection membership and its quest consumers before restoring the scene."),
    ("InitItem for reference", "reference initialization", "InitItem", "summary", "Correlate with the placed reference and preceding primary message."),
    ("reference group", "reference group", "reference group", "high", "Establish the intended grouping and references in the cell before changing membership."),
    ("linked reference", "linked reference", "XLKR", "high", "Verify the specific target against the master and inspect template/script consumers."),
    ("does not have a leveled list", "dummy leveled list", "placed dummy", "high", "The editor predicts an invisible ref. No intended leveled list is identified."),
    ("material swap", "material swap", "material swap", "visual", "Verify material assignment and appearance against the placed object."),
    ("default template item", "object template", "object template", "high", "Determine which template the spawned instance should inherit."),
    ("CreateInstanceDataForReference", "instance initialization", "CreateInstanceDataForReference", "summary", "Trace the related object-template warning."),
    ("teleport marker", "door marker", "XTEL", "high", "Verify both directions, arrival position and companion traversal."),
    ("persistence location", "persistence location", "location", "high", "Validate streaming and persistence before moving this reference."),
    ("encounter zone applied location", "location precedence", "location / encounter zone", "high", "Verify effective encounter zone, location ownership and quest selection."),
    ("Unable to find location", "missing location", "location", "high", "Reconstruct intended location membership and test streaming."),
    ("Invalid Z value", "coordinate", "DATA / Z", "high", "Confirm intended placement, enable state and bounds in game."),
    ("occlusion", "occlusion primitive", "occlusion", "visual", "Compare occlusion from both sides and at cell boundaries."),
    ("GameSetting", "unrecognized setting", "EDID", "engine", "Compare consumers across engine versions before changing the identifier."),
    ("DefaultObject|init for default object", "default object", "default object binding", "high", "Check executable registry and required target type. Existing target alone is insufficient."),
    ("not unique", "duplicate Editor ID", "EDID", "high", "Audit engine registrations and name-based lookups of both objects."),
    ("face customization texture", "tint resource", "tint mask path", "visual", "Check stock and DLC resource membership and compare the affected face."),
    ("tinting entry", "NPC tint", "tint index", "visual", "Verify race/sex/template index and appearance before choosing an entry."),
    ("animation", "weapon animation", "animation lookup", "high", "Test weapon, actor, race and animation graph together."),
    ("marked as deleted", "script attachment", "VMAD", "high", "Trace parent inheritance and script lifecycle on an existing save."),
    ("quest completion XP global", "quest reward", "quest XP global", "high", "Establish whether the quest is reachable and awards XP."),
    ("cannot set quest stage", "dialogue quest stage", "INFO / ending stage", "high", "Find the intended quest transition and validate subsequent objectives."),
    ("no effects defined", "empty effect list", "effects", "high", "Test whether this is a marker spell before assigning an effect."),
    ("file .* contains forms|={8,}", "log summary", "", "none", "Editor summary or separator."),
    ("lost some logs", "logger notice", "", "evidence", "CK reported log reinjection. Retain the raw line."),
)
XEDIT = (
    ("NAM7 - Unused", "NPC NAM7", "schema", "The schema marks this unused float required. Compare the full stock NPC population and independent CK diagnostics."),
    ("Quest Alias not found", "quest alias", "high", "Check script property or linked alias ordinal against the referenced quest and fragment."),
    ("Quest Stage not found", "quest stage", "high", "Match stage value to its owning quest and trace the caller's condition."),
    ("Could not be resolved", "unresolved FormID", "high", "Look up the target in the master. Restoration needs authoritative target identity."),
    ("Face morph index", "face morph", "visual", "Inspect the NPC race, morph group and template before changing an index."),
    ("Tint layer index", "tint layer index", "visual", "Compare the indexed layer to the actor's race and template."),
    ("Expected 1 bytes of data, found 0", "short wind field", "visual", "Inspect Wind - Detached End in the stock rope schema and verify wind simulation before adding a byte."),
    ("<Unknown:", "unknown enum", "schema", "The decoder has no name for the stored value. Identify its engine meaning before changing flags."),
    ("Could not resolve Parameter", "condition parameter", "high", "Resolve the function and its first parameter before interpreting the second parameter."),
    ("Could not resolve alias", "package alias", "high", "Trace package location data to the owning quest alias."),
    ("NULL reference", "null reference", "high", "Establish whether the caller expects an optional value and identify its target."),
    ("reference, expected:", "reference type", "high", "The FormID resolves to a different signature. The intended object is unknown."),
    ("Missing required members", "required member", "high", "Inspect cardinality and the actual consumer before adding a field."),
)


def decode(raw):
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("cp1251", errors="backslashreplace")


def ck_rows(path):
    data = path.read_bytes()
    starts = list(re.finditer(rb"(?m)^([A-Z][A-Z0-9_]+):", data))
    if data[:starts[0].start() if starts else len(data)].strip():
        raise ValueError("unexpected CK log preamble")
    for i, start in enumerate(starts):
        stop = starts[i + 1].start() if i + 1 < len(starts) else len(data)
        raw = data[start.start():stop]
        header = raw.splitlines()[0]
        form = re.search(rb"\b([A-Z0-9_]{4}) '([^'\t]*)' \(([0-9A-Fa-f]{8})\)\t", header)
        message = decode(header.split(b"\t")[-1])
        category, field, risk, note = next((r[1:] for r in CK if re.search(r[0], message, re.I)),
                                            ("unclassified", "", "unknown", "Inspect this original message."))
        comparison = re.sub(r"(NavMesh ID [0-9A-F]+ in cell )'.*?' (?=\()", r"\1", message)
        yield dict(raw_offset=start.start(), tagged=b":\t" in header, current=b"\t<CURRENT>" in header,
                   severity="warning" if category not in ("scene load trace", "log summary") else "info",
                   subsystem=start[1].decode(), comparison_message=comparison,
                   form_id=form[3].decode().upper() if form else "",
                   signature=form[1].decode() if form else "", field=field, category=category, risk=risk,
                   diagnostic=decode(raw.rstrip(b"\r\n")), correction_or_blocker=note)


def dump_rows(path):
    for line, (sig, fid), field, message, normalized in diagnostic_rows(path):
        text = decode(message)
        category, risk, note = next((r[1:] for r in XEDIT if r[0].lower() in text.lower()),
                                    ("other schema diagnostic", "unknown", "Inspect this path and the record schema."))
        yield dict(raw_line=line, form_id=fid.decode(), signature=sig.decode(), field="/".join(map(decode, field)),
                   severity="warning" if "<Warning:" in text else "error" if "<Error:" in text else "unlabeled",
                   category=category, risk=risk,
                   diagnostic=text, comparison_message=decode(normalized), correction_or_blocker=note)


def index_forms(master, wanted, named=()):
    result = {}
    with master.open("rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
        for _, sig, detail, start, end in records(data, 0, len(data)):
            fid = form_id(detail)
            if fid in wanted or sig in (b"DFOB", b"GMST"):
                body = payload(data, detail, start, end)
                edid = next((decode(body[v:e].rstrip(b"\0")) for tag, _, v, e in fields(body) if tag == b"EDID"), "")
                if fid in wanted or edid in named:
                    result[f"{fid:08X}"] = (sig.decode(), edid)
    return result


def resource_rows(report_path):
    report = json.loads(report_path.read_text(encoding="utf8"))
    for run in ("phase51", "phase511"):
        log = report_path.parent / run / "jpexs.log"
        report_warnings = []
        seen = Counter()
        for line, message in enumerate(log.read_text(encoding="utf8", errors="replace").splitlines(), 1):
            if not any(tag in message for tag in ("WARNING", "ERROR")):
                continue
            report_warnings.append(message)
            seen[message] += 1
            external = "tried to import assets from external SWF" in message
            yield dict(tool="JPEXS", run=run, log=str(log), raw_line=line, form_id="", editor_id="",
                       signature="", master="", field="SWF imports" if external else "", severity="warning"
                       if "WARNING" in message else "error", category="external SWF import" if external else "resource diagnostic",
                       diagnostic=message, comparison_message=message, occurrence=seen[message],
                       origin="validation tool" if external else "undetermined", risk="display",
                       root_cause="External import skipped by the default export mode" if external else message,
                       correction_or_blocker="Resolve the original font library beside each movie and repeat export",
                       verification="BSArch member hashes, SWF import tags and JPEXS export log",
                       status="tool limitation" if external else "unresolved")
        if report_warnings != report[run]["warnings"]:
            raise ValueError(f"JPEXS log differs from resource report for {run}")


def strict_table_rows(report_path):
    for key, result in sorted(json.loads(report_path.read_text(encoding="utf8")).items()):
        if result["code"] == 0:
            continue
        run, table = key.split("/")
        log = Path(result["log"])
        lines = log.read_bytes().splitlines()
        message = lines[-1].decode("utf8")
        if message != result["message"]:
            raise ValueError(f"strict validator log differs from report for {key}")
        origin, status = "validation tool", "tool limitation"
        if message.startswith("UnicodeDecodeError") and result["target_utf8"][1] == 0:
            cause = "The strict source reader treats the pinned mixed-encoding English slot as UTF-8"
        elif table == ".dlstrings" and message == "ValueError: changed token sequence at 0x5f":
            cause = "A literal percentage followed by English prose matches the validator's printf pattern"
        elif "ID sets differ" in message:
            cause = "The source and F4UA tables have different StringID sets"
            origin, status = "F4UA", "source discrepancy"
        else:
            cause = "Inspect the original failure"
            origin, status = "undetermined", "unresolved"
        yield dict(tool="Python tables", run=run, log=str(log), raw_line=len(lines), form_id="", editor_id="",
                   signature="", master="", field=table, severity="error", category="strict table check",
                   diagnostic=message, comparison_message=message, occurrence=1, origin=origin, risk="display",
                   root_cause=cause, correction_or_blocker="See per-ID stock encoding, source gap and token results",
                   verification="Original strict CLI exit status and complete per-key comparison",
                   status=status)


def write_inventory(master, output, runs, resources=None, strict_tables=None):
    if file_sha(master) != MASTER_SHA:
        raise ValueError("unrecognized master")
    rows = []
    for run, tool, log in runs:
        parser = {"CK": ck_rows, "FO4Dump": dump_rows}[tool]
        for item in parser(Path(log)):
            rows.append(dict(tool=tool, run=run, log=str(log), **item))
    def identity(r):
        return r["tool"], r["form_id"], r["field"], r["comparison_message"]

    named = set()
    for r in rows:
        if r["tool"] == "CK" and not r["form_id"]:
            match = re.search(r"(GameSetting|DefaultObject) '([^']+)'", r["diagnostic"])
            weapon = re.search(r"for weapon [^ ]+ \(([0-9A-F]{8})\)", r["diagnostic"])
            if match:
                r["named_object"] = match[2]
                named.add(match[2])
            if weapon:
                r.update(form_id=weapon[1], signature="WEAP")
    wanted = {int(r["form_id"], 16) for r in rows if r["form_id"]}
    for r in rows:
        target = re.search(r"\[([0-9A-F]{8})\] <Error: Could not be resolved>", r["diagnostic"])
        if target:
            r["target_form_id"] = target[1]
            wanted.add(int(target[1], 16))
    forms = index_forms(master, wanted, named)
    for r in rows:
        if "named_object" in r:
            ids = [key for key, (_, name) in forms.items() if name == r["named_object"]]
            if len(ids) == 1:
                r.update(form_id=ids[0], signature=forms[ids[0]][0])
    controls = Counter(identity(r) for r in rows if r["run"] == "master")
    after = Counter(identity(r) for r in rows if r["run"] == "phase511")
    seen = Counter()
    for r in rows:
        sig, edid = forms.get(r["form_id"], ("", ""))
        if r["tool"] == "CK" and (r["signature"], sig) == ("REFR", "ACHR"):
            r.update(reported_signature="REFR", signature=sig)
        elif sig and sig != r["signature"]:
            raise ValueError(f"incorrect owner at {r['form_id']}")
        r.update(editor_id=edid, master="Fallout4.esm" if sig else "", verification="raw log and pinned master")
        key = r["tool"], r["run"], r["form_id"], r["field"], r["diagnostic"]
        seen[key] += 1
        r["occurrence"] = seen[key]
        category = r["category"]
        if "target_form_id" in r:
            r["target_in_master"] = r["target_form_id"] in forms
        r["origin"] = ("F4UA" if category in ("interior name", "interior initialization") and r["run"] not in ("master", "control")
                       else "validation tool" if category in ("log summary", "logger notice", "scene load trace", "NPC NAM7")
                       else "Bethesda" if identity(r) in controls else "undetermined")
        if r["tool"] == "CK":
            r["root_cause"] = r["comparison_message"]
        else:
            r["root_cause"] = f"{category} at {r['field'] or r['signature']}: {r['comparison_message']}"
        r["status"] = ("summary" if r["risk"] == "summary" or category in ("interior initialization", "log summary")
                       else "informational" if category in ("logger notice", "scene load trace")
                       else "unresolved")
        if r.get("target_in_master") is False:
            r["root_cause"] += " (target absent from the pinned master)"
        if category == "NPC NAM7":
            r.update(status="schema discrepancy", root_cause="xEdit requires NAM7, labeled Unused. No stock NPC has this member.")
        if r["run"] == "phase51" and r["occurrence"] > after[identity(r)] and category in ("interior name", "interior initialization"):
            r["status"] = "cleared in corrected load"
    if resources:
        rows.extend(resource_rows(resources))
    if strict_tables:
        rows.extend(strict_table_rows(strict_tables))
    with output.open("w", encoding="utf-8") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--master", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--resources", type=Path, help="resource-report.json beside the per-build JPEXS logs")
    p.add_argument("--strict-tables", type=Path, help="private report of the original strict table CLI runs")
    p.add_argument("--run", action="append", nargs=3, metavar=("LABEL", "TOOL", "LOG"), required=True)
    args = p.parse_args()
    write_inventory(args.master, args.output, args.run, args.resources, args.strict_tables)

"""Offline scenario selection for one verified Unified package and one test context."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import struct
import zlib

from tools import phase54 as pkg, run_profile as rp, unified_archive as ua
from tools.phase12_inputs import sha, file_sha
from tools.run_profile import child, directory, regular, require

REGISTRY = "verification-registry.json"
VERSION = 1
PLATFORM = {"steam": pkg.ARCHIVE, "ps4": pkg.PLAYSTATION_ARCHIVE,
            "ps4-on-ps5": pkg.PLAYSTATION_ARCHIVE, "ps5": pkg.PLAYSTATION_ARCHIVE,
            "xbox-x": pkg.XBOX_ARCHIVE, "xbox-s": pkg.XBOX_ARCHIVE}
ALWAYS = ("preflight", "automated_tests", "package_integrity", "rollback_each_launch", "final_integrity")
COMMON = {"esp", "shared", "base"}
PERKS = {"perk_menu", "coast", "nukaworld"}
WORK = {"workshop_ui", "workshop01"}
# All entries also depend on COMMON. Keep partial and end-to-end routes distinct.
BASE = {
    "boot_mount": {"archive"},
    "upgrade_066": set(),
    "vault111_checkpoint": {"loading", "hud"},
    "vault111_new_game": {"loading", "hud"},
    "dialogue_readability": {"hud"},
    "subtitles_flash": {"hud"},
    "subtitles_day_night": {"hud"},
    "pipboy_acquire_reload": {"pipboy", "hud"},
    "dialogue_branch": {"hud"},
    "books": {"book"},
    "terminals": {"terminal"},
    "workbenches": {"workshop_ui", "perk_menu"},
    "glyphs": {"hud", "pipboy"},
    "base_rank_navigation": {"perk_menu"},
    "ck_xedit_fo4dump": {"archive"},
    "disable_relaunch": {"archive"},
}
FULL = {
    "perk_text_112": PERKS,
    "rank_navigation": PERKS,
    "scrapper_purchase": PERKS,
    "action_boy_purchase": PERKS,
    "action_girl_purchase": PERKS,
    "spell_effects": PERKS | {"hud", "pipboy"},
    "emitter_requirements": WORK | PERKS,
    "workshop_37": WORK,
    "workshop071_names": WORK,
    "workshop071_descriptions": WORK | {"terminal"},
    "workshop071_cues": WORK | {"hud"},
    "workshop_terminal": WORK | {"workshop03", "terminal"},
    "cages_neon_containers": WORK,
    "emitter_capture_release_reload": WORK,
    "cell081_doors": {"base", "hud"},
    "contraptions_names": {"workshop_ui", "workshop02"},
    "contraptions_coexistence": WORK | {"workshop02"},
    "production_conveyor": {"workshop_ui", "workshop02"},
    "vault_menu": {"workshop_ui", "workshop03"},
    "codsworth_dialogue": {"robot", "hud"},
}
SMOKE = {"boot_mount", "vault111_checkpoint", "subtitles_flash", "pipboy_acquire_reload",
         "rank_navigation", "emitter_requirements", "cages_neon_containers", "disable_relaunch"}
MOVIES = {"hudmenu": "hud", "loadingmenu": "loading", "levelupmenu": "perk_menu",
          "workshop": "workshop_ui", "examinemenu": "workshop_ui", "book": "book",
          "terminalmenu": "terminal", "pipboymenu": "pipboy"}
HEX = re.compile("[a-f0-9]{64}")


def group(name):
    match = re.fullmatch(r"strings/(dlc(coast|nukaworld|workshop0[123]|robot))_en\.(dlstrings|strings|ilstrings)", name)
    if match:
        return match[2]
    if name.startswith("strings/fallout4_en."):
        return "base"
    if name.startswith("interface/") and name.endswith(".swf"):
        return MOVIES.get(name[10:-4], "shared")
    return "shared"  # Fonts, configuration and any unclassified resource.


def read(path):
    return json.loads(regular(path).read_text(encoding="utf-8-sig"))


def context(value):
    fields = {"platform", "game_version", "runtime", "language", "device", "resolution", "setup_sha256"}
    require(isinstance(value, dict) and fields <= value.keys() and
            all(isinstance(v, str) and v.strip() for v in value.values()), "incomplete test context")
    require(value["platform"] in PLATFORM and value["runtime"] in ("vanilla", "full")
            and HEX.fullmatch(value["setup_sha256"]), "invalid test context")
    return value


def snapshot(build, run, env):
    require(re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", run), "invalid package name")
    storage = "artifacts" if run in ("baseline", rp.WORKSHOP_PATCH) else "phase4"
    root = directory(directory(build, storage), run)
    data = directory(directory(root, "ck"), "Data")
    report = read(child(root, "manifest.json"))
    declared = report["sha256"]
    archive = PLATFORM[env["platform"]]
    require({p.name for p in data.iterdir()} <= {pkg.PLUGIN, pkg.ARCHIVE, pkg.PLAYSTATION_ARCHIVE,
                                                 pkg.XBOX_ARCHIVE}, "unexpected CK file")
    result = {}
    for name, label in ((pkg.PLUGIN, "esp"), (archive, "archive")):
        raw = regular(child(data, name)).read_bytes()
        result[label] = sha(raw)
        require(result[label] == declared["ck/Data/" + name], f"manifest mismatch {name}")
    if run == rp.WORKSHOP_PATCH and report.get("version") == "0.8.1":
        result["cell081_review"] = report["review_sha256"]
    members = ua.decode(raw)[1]
    require(members, "empty archive")
    require(all(b"/" in name and b".." not in name for name in members), "invalid resource path")
    result.update({name.decode("ascii"): sha(value) for name, value in members.items()})
    return result


def dependencies(snapshot, scenario, groups):
    return {name: digest for name, digest in snapshot.items()
            if (name if name in ("esp", "archive") else group(name)) in COMMON | groups[scenario]}


def proof(root, files):
    require(isinstance(files, list) and files, "missing evidence")
    hashes = {}
    for name in files:
        require(isinstance(name, str) and not any(c in name for c in "\\:\0")
                and all(part not in ("", ".", "..") for part in name.split("/"))
                and name.casefold() not in (REGISTRY, "runner.lock"), "invalid evidence path")
        path = root
        for part in name.split("/"):
            path = child(path, part)
        require(regular(path).stat().st_size, "empty evidence")
        hashes[name] = file_sha(path)
    return hashes


def history(path):
    if not os.path.lexists(path):
        return []
    obj = read(path)
    require(obj["version"] == VERSION and isinstance(obj["runs"], list), "invalid registry")
    for run in obj["runs"]:
        context(run["context"])
        require(isinstance(run["results"], dict) and isinstance(run["snapshot"], dict) and
                {"esp", "archive"} <= run["snapshot"].keys() and
                all(HEX.fullmatch(v) for v in run["snapshot"].values()), "bad registry entry")
        for key, item in run["results"].items():
            require(key in {**BASE, **FULL} and item["status"] in ("PASS", "FAIL", "NOT VERIFIED", "PARTIAL")
                    and isinstance(item["proof"], dict) and item["proof"] and isinstance(item["dependencies"], dict)
                    and all(run["snapshot"].get(k) == v for k, v in item["dependencies"].items()),
                    "invalid recorded result")
    return obj["runs"]


def record(path, runs, run, env, current, groups, commit, results):
    require(commit and re.fullmatch("[0-9a-f]{40}", commit), "full lowercase commit required")
    require(isinstance(results, dict) and results and results.keys() <= groups.keys(), "unknown or empty results")
    entries = {}
    for key, item in results.items():
        require(item["status"] in ("PASS", "FAIL", "NOT VERIFIED", "PARTIAL"), "invalid status")
        entries[key] = {"status": item["status"], "proof": proof(path.parent, item["evidence"]),
                        "dependencies": dependencies(current, key, groups)}
    row = dict(package=run, context=env, snapshot=current, commit=commit, results=entries,
               recorded_utc=datetime.now(timezone.utc).isoformat())
    rp.write(path, (json.dumps(dict(version=VERSION, runs=runs + [row]), indent=2,
                               sort_keys=True, ensure_ascii=False) + "\n").encode())
    return {"recorded": sorted(entries), "path": str(path)}


def focused070(env):
    """Select only the reported PS4 defects and Wasteland Workshop localization."""
    ps4 = env["platform"] in ("ps4", "ps4-on-ps5")
    if env["runtime"] == "vanilla":
        require("dlcs" not in env, "vanilla must have no DLC")
        return {"vault111_new_game"} if ps4 else set()
    dlcs = {name.strip().lower() for name in env.get("dlcs", "").split(",")}
    require(all(re.fullmatch(r"[a-z0-9_-]+\.esm", name) for name in dlcs),
            "full requires dlcs listing the installed DLC masters")
    selected = set()
    if ps4 and "dlccoast.esm" in dlcs:
        selected.update(("rank_navigation", "scrapper_purchase", "action_boy_purchase",
                         "action_girl_purchase"))
    if "dlcworkshop01.esm" in dlcs:
        selected.update(("workshop_37", "emitter_requirements"))
    return selected


def decide(root, runs, env, current, groups, mode, baseline=None, *, package=None, dialogue_only=False):
    require(not dialogue_only or (mode == "focused" and package == rp.WORKSHOP_PATCH
                                  and "dialogue_readability" in groups),
            "dialogue-only requires focused candidate verification")
    contexts = [env]
    if mode == "focused" and "dlcs" in env:
        # Legacy contexts already pin the ordered DLC list via setup_sha256.
        contexts.append({k: v for k, v in env.items() if k != "dlcs"})
    scoped = [r for r in reversed(runs) if r["context"] in contexts]
    if mode == "focused":
        if package == rp.WORKSHOP_PATCH and "cell081_review" in current:
            require(not dialogue_only and env["runtime"] == "full" and "cell081_doors" in groups,
                    "0.8.1 requires a full candidate profile")
            selected = {"cell081_doors"}
        elif package == rp.WORKSHOP_PATCH:
            require("workshop_37" in focused070(env), "candidate requires Wasteland Workshop")
            selected = {"workshop071_descriptions", "dialogue_readability", "workshop071_names", "workshop071_cues", "emitter_requirements"}
            tables = {k for k in current if group(k) == "workshop02"}
            if tables:
                expected = {"strings/dlcworkshop02_en." + k for k in ("strings", "dlstrings", "ilstrings")}
                require(tables == expected and not dialogue_only, "expected full Contraptions scope")
                require("dlcworkshop02.esm" in {d.strip().lower() for d in env["dlcs"].split(",")},
                        "missing Contraptions Workshop")
                selected = {"contraptions_names", "production_conveyor", "contraptions_coexistence"}
        else:
            selected = focused070(env)
        if dialogue_only:
            selected = {"dialogue_readability"}
        groups = {k: v for k, v in groups.items() if k in selected}
    actions = [{"scenario": k, "action": "RUN", "reason": "mandatory"} for k in ALWAYS]
    for key in groups:
        deps = dependencies(current, key, groups)
        row = {"scenario": key, "action": "RUN"}
        actions.append(row)
        prior = next((r for r in scoped if key in r["results"]), None)
        if mode == "release" or (mode == "regression" and key in SMOKE):
            row["reason"] = mode
        elif prior is None:
            if any(key in r["results"] for r in runs):
                row["reason"] = "different environment"
            elif mode != "focused" and baseline is not None and deps == dependencies(baseline, key, groups):
                row.update(action="PENDING", reason="unchanged, no result in this context")
            else:
                row["reason"] = "no matching result"
        else:
            item = prior["results"][key]
            row.update(commit=prior["commit"], package=prior["package"], evidence=list(item["proof"]))
            old = item["dependencies"]
            if item["status"] != "PASS":
                row["reason"] = "last result " + item["status"]
            elif old != deps:
                row.update(reason="dependencies changed", changed=sorted(
                    k for k in old.keys() | deps.keys() if old.get(k) != deps.get(k)))
            else:
                try:
                    valid = proof(root, list(item["proof"])) == item["proof"]
                except (OSError, ValueError):
                    valid = False
                if valid:
                    row.update(action="INHERIT", reason="matching PASS and verified evidence")
                else:
                    row["reason"] = "evidence missing or changed"
    if mode == "focused":
        # Safety checks belong to actual launches, never schedule a launch for them.
        if not any(row["action"] == "RUN" for row in actions[len(ALWAYS):]):
            return actions[len(ALWAYS):]
        actions = [row for row in actions if row["scenario"] != "automated_tests"]
    return actions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("plan", "record"))
    parser.add_argument("--package", required=True)
    parser.add_argument("--context", required=True, type=Path)
    parser.add_argument("--mode", default="focused", choices=("focused", "delta", "regression", "release"))
    parser.add_argument("--dialogue-only", action="store_true", help="focused candidate plan only")
    parser.add_argument("--baseline", help="prior package for unchanged, untested scenarios")
    parser.add_argument("--commit")
    parser.add_argument("--results", type=Path)
    args = parser.parse_args()
    try:
        build = directory(pkg.ROOT, "build")
        evidence = directory(build, "evidence", create=True)
        registry = child(evidence, REGISTRY)
        env = context(read(args.context))
        groups = BASE if env["runtime"] == "vanilla" else {**BASE, **FULL}
        current = snapshot(build, args.package, env)
        with rp.lock(directory(build, "profile-state", create=True)):
            runs = history(registry)
            if args.action == "record":
                require(args.results and not args.baseline and not args.dialogue_only, "record requires --results and no baseline")
                output = record(registry, runs, args.package, env, current, groups, args.commit, read(args.results))
            else:
                require(not args.results and not args.commit, "results and commit are for record only")
                baseline = snapshot(build, args.baseline, env) if args.baseline else None
                output = decide(evidence, runs, env, current, groups, args.mode, baseline, package=args.package,
                                dialogue_only=args.dialogue_only)
        print(json.dumps(output, indent=2, ensure_ascii=True))
    except (ValueError, OSError, KeyError, TypeError, struct.error, zlib.error) as exc:
        parser.exit(1, f"Verification stopped: {exc}\n")


if __name__ == "__main__":
    main()

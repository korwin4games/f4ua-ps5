"""Resolve the weapon paint against the localized records in its own Creation."""
from tools import phase53_fonts
from tools.base_assets import directory_headers, extract
from tools.base_records import SCHEMA, localized, payload, records
from tools.phase12_inputs import ba2_directory, sha
from tools.tables import entries


OWNER = "ccBGSFO4110-WS_Enclave"
TABLES = {
    # Installed English and supplied Ukrainian members, respectively.
    ".strings": ("737c17bc8a2905076c08e3c2f405e2e6b3e342abe814ada1e343adb9b3be257f",
                 "1da13b5c8056d05005cb4cc681e65259f30a7b3dceb6df77cb31bce3086a24de"),
    ".dlstrings": ("083854b1ab3aab6dd517c45dbcda8c9e22c1f7a1e7fe18415bd7e60e7787f0bb",
                   "7d04447a4ded0a56537b1eabc1ec1da9fb02ad252599648008f4e38f1d390bf6"),
}
FIELDS = {
    (0x01000F9A, b"MISC", b"FULL", ".strings", 2),
    (0x01000F9C, b"OMOD", b"FULL", ".strings", 3),
    (0x01000F9C, b"OMOD", b"DESC", ".dlstrings", 1),
}


def localized_tables(data):
    master = (data / (OWNER + ".esl")).read_bytes()
    if sha(master) != "fb96295ac76b65feb8e18305ae969e0e38687d33b4984691ebaf8ea3f735e443":
        raise ValueError("Unrecognized Enclave weapon-skin master")
    bindings = []
    for _, sig, header, start, end in records(master, 0, len(master)):
        if sig in SCHEMA:
            form = int.from_bytes(header[4:8], "little")
            for field, _, _, _, kind, key in localized(sig, payload(master, header, start, end)):
                if key:
                    bindings.append((form, sig, field, kind, key))
    if len(bindings) != len(FIELDS) or set(bindings) != FIELDS:
        raise ValueError("Unexpected Enclave weapon paint field bindings")

    members = {}
    with (data / (OWNER + " - Main.ba2")).open("rb") as stream:
        directory = list(enumerate(ba2_directory(stream)))
        selected = []
        for kind, (stock_sha, target_sha) in TABLES.items():
            name = ("strings/" + OWNER.lower() + "_en" + kind).encode()
            (index, row), = (entry for entry in directory if entry[1][0] == name)
            stock = extract(stream, row)
            if sha(stock) != stock_sha:
                raise ValueError(f"Unrecognized stock Enclave weapon paint table {kind}")
            translated = phase53_fonts.source(name.decode(), target_sha)
            keys = {key for _, _, _, table, key in bindings if table == kind}
            if dict(entries(stock, kind)).keys() != keys or dict(entries(translated, kind)).keys() != keys:
                raise ValueError(f"Unexpected Enclave weapon paint IDs in {kind}")
            selected.append((index, row))
            members[name] = translated
        return members, list(directory_headers(stream, selected))

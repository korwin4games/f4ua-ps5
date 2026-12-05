"""Check the runtime substitutions and display markup in a single localized field."""
from collections import Counter
import hashlib
import json
import re

PRINTF = re.compile(r"%(?:%|(?:[1-9]\d*\$)?[-+#0 ]*(?:\d+|\*)?(?:\.(?:\d+|\*))?(?:hh|ll|[hlLzjt])?[diuoxXfFeEgGaAcsp])")
NAMED = re.compile(r"<(?:alias(?:\.(?:CurrentName|Pronoun(?:PosObj|Cap|Obj|Pos)?))?|global|token\.(?:Name|Title|ValueInt|Value))=[\w]+(?:\.[\w]+)*>|<(?:mag|dur|area)>", re.I)
RESERVED = re.compile(r"<\s*/?\s*(?:alias|global|token|mag|dur|area|font|img|p|br|i|b)\b", re.I)
RICH = re.compile(r"<(/?)(font|p|i|b|br|img)\b([^<>]*)>", re.I)
ATTR = re.compile(r"""\s+([a-z]+)\s*=\s*(['"])(.*?)\2""", re.I)
ANGLE = re.compile(r"<[^<>\r\n]+>")
BRACED = re.compile(r"\{[^{}\r\n]+\}")
PAGE = re.compile(r"\[pagebreak\]", re.I)
ESCAPE = re.compile(r"\\(?:[nrt]|\\|\"|')")
ATTRIBUTES = {"p": {"align"}, "font": {"size", "face", "color"}, "img": {"src", "height", "width"}}


# These pinned STRINGS fields contain a percentage label, simulated terminal command,
# or deliberate data corruption. Only the listed lexical spans have a literal meaning.
LITERAL_FORMATS = {
    0x4D: ("%AP",), 0x7D: ("%AP",),
    0x25160: ("%Damage",), 0x35776: ("%Damage",), 0x35794: ("%Damage",),
    0x22087: ("%Detected", "%*"), 0x33A95: ("%Detected", "%*"),
    0x2C5BB: ("%EPARATORY",), 0x2C740: ("%J",),
    0x2C777: ("%0vNpMx", "%y"), 0x2CA6E: ("%CE", "%l"),
}
for key in (0x28847, 0x289EF, 0x28A82, 0x28B02, 0x28C3C, 0x3268F,
            0x32908, 0x32DE8, 0x32EAA, 0x32FE8, 0x33017, 0x330A2):
    LITERAL_FORMATS[key] = ("%rootSecurity",)


def printf_tokens(text, literals=()):
    tokens = []
    pos = 0
    while (start := text.find("%", pos)) != -1:
        pos = start + 1
        literal = next((s for s in literals if text.startswith(s, start)), None)
        if literal:
            pos = start + len(literal)
            # The mock security command header is part of the terminal protocol text.
            if literal == "%rootSecurity":
                tokens.append(literal)
            continue
        match = PRINTF.match(text, start)
        if match:
            if match[0].startswith("% ") and (text[start-1:start].isdigit()
                                              or text[match.end():match.end()+1].isalpha()):
                continue
            tokens.append(match[0])
            pos = match.end()
        elif re.match(r"(?:[A-Za-z0-9*+#]|\.\d|-\d)", text[pos:]):
            # A range such as 5%-8% contains two ordinary percent signs.
            if text[start-1:start].isdigit() and re.match(r"-\d+%", text[pos:]):
                continue
            raise ValueError("malformed printf substitution")
    return tokens


def projection(text, *, delivered, literals=()):
    names = Counter()
    display = []
    stack = []
    pos = 0
    for match in ANGLE.finditer(text):
        token = match[0]
        if delivered and RESERVED.search(text, pos, match.start()):
            raise ValueError("incomplete markup or substitution")
        pos = match.end()
        if NAMED.fullmatch(token):
            names[token.casefold()] += 1
            continue
        rich = RICH.fullmatch(token)
        if not rich:
            if RESERVED.match(token):
                raise ValueError("malformed markup or named substitution")
            display.append(token)
            continue
        closing, tag, rest = rich.groups()
        tag = tag.lower()
        attrs = {}
        rest = rest.rstrip()
        if not closing and tag in ("br", "img"):
            rest = rest.removesuffix("/").rstrip()
        while rest:
            attr = ATTR.match(rest)
            if not attr or attr[1].lower() not in ATTRIBUTES.get(tag, ()) or attr[1].lower() in attrs:
                raise ValueError("invalid markup attribute")
            attrs[attr[1].lower()] = attr[3]
            rest = rest[attr.end():].rstrip()
        if closing and attrs:
            raise ValueError("attributes on closing tag")
        if delivered:
            if tag == "p" and "align" in attrs and attrs["align"].lower() not in ("left", "center", "right", "justify"):
                raise ValueError("invalid paragraph alignment")
            if tag == "font" and "size" in attrs and not re.fullmatch(r"[1-9]\d*", attrs["size"]):
                raise ValueError("invalid font size")
            if closing:
                if not stack or stack.pop() != tag:
                    raise ValueError("unmatched closing tag")
            elif tag not in ("br", "img"):
                stack.append(tag)
        display.append((closing + tag, sorted(attrs.items())))
    if delivered and (stack or RESERVED.search(text, pos)):
        raise ValueError("unclosed markup or substitution")
    if delivered and re.search(r"\{[\w.$:]+[^{}\r\n]*(?:$|[\r\n])", BRACED.sub("", text)):
        raise ValueError("incomplete braced placeholder")
    display.extend(m[0] for m in BRACED.finditer(text))
    return names, printf_tokens(text, literals), ESCAPE.findall(text), PAGE.findall(text.lower()), display


def fingerprint(tokens):
    return hashlib.sha256(json.dumps(tokens, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def check_field(source, translation, display_contract=None, *, pair=None):
    if source.strip() and not translation.strip():
        raise ValueError("empty translation")
    if "\ufffd" in translation or "\0" in translation:
        raise ValueError("damaged translation")
    literals = LITERAL_FORMATS.get(pair[1], ()) if pair and pair[0] == ".strings" else ()
    before = projection(source, delivered=False, literals=literals)
    after = projection(translation, delivered=True, literals=literals)
    if before[:4] != after[:4]:
        raise ValueError("changed substitution, escape or page break")
    if before[4] != after[4]:
        if display_contract != (fingerprint(before[4]), fingerprint(after[4])):
            raise ValueError("unreviewed markup, literal or dialogue cue")

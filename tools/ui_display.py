"""Small, source-built AVM2 edits at the reviewed UI rendering boundaries."""
from tools.base_menus import uint30
from tools.terminal_glyphs import EXTRA, FACE


class Code:
    def __init__(self):
        self.data = bytearray()
        self.labels = {}
        self.branches = []

    def op(self, opcode, *operands):
        self.data.append(opcode)
        for value in operands:
            self.data.extend(uint30(value))

    def label(self, name):
        self.labels[name] = len(self.data)

    def branch(self, opcode, target):
        self.op(opcode)
        self.branches.append((len(self.data), target))
        self.data.extend(bytes(3))

    def finish(self):
        for pos, target in self.branches:
            self.data[pos:pos+3] = (self.labels[target] - pos - 3).to_bytes(3, "little", signed=True)
        return bytes(self.data)


def terminal_ranges(abc, field, limits):
    # for each match of the nine supplemental characters, set only the face.
    # Use the displayed string so HTML markup and stock truncation stay intact.
    reg, fmt, match, content = range(limits[1], limits[1] + 4)
    limits[1] += 4
    limits[0] = max(limits[0], 4)
    c = Code()
    q = abc.qname
    c.data.extend(field)
    c.op(0x66, q("text"))
    c.op(0x63, content)
    c.op(0x5d, q("RegExp"))  # findpropstrict, constructprop
    c.op(0x2c, abc.string_id("[" + EXTRA + "]+"))
    c.op(0x2c, abc.string_id("g"))
    c.op(0x4a, q("RegExp"), 2)
    c.op(0x63, reg)
    c.op(0x5d, q("TextFormat", "flash.text"))
    c.op(0x4a, q("TextFormat", "flash.text"), 0)
    c.op(0x63, fmt)
    c.op(0x62, fmt)
    c.op(0x2c, abc.string_id(FACE))
    c.op(0x61, q("font"))
    c.label("next")
    c.op(0x62, reg)
    c.op(0x62, content)
    c.op(0x46, q("exec", "http://adobe.com/AS3/2006/builtin", 8), 1)
    c.op(0x2a)  # dup
    c.op(0x63, match)
    c.branch(0x12, "end")  # iffalse
    c.data.extend(field)
    c.op(0x62, fmt)
    c.op(0x62, match)
    c.op(0x66, q("index"))
    c.op(0x62, reg)
    c.op(0x66, q("lastIndex"))
    c.op(0x4f, q("setTextFormat"), 3)
    c.branch(0x10, "next")
    c.label("end")
    return c.finish()


def patch_terminal(abc):
    # Qualify this movie's copy so another open menu cannot supply its unmodified
    # Shared.GlobalFunc to the terminal or inherit the terminal's formatter.
    abc.strings[abc.strings.index("GlobalFunc")] = "F4UATerminalGlobalFunc"
    def after_set_text(code, limits):
        # All original exit branches land on the beginning of this addition.
        return code[:-1] + terminal_ranges(abc, b"\xd1", limits) + code[-1:]

    def before_log_measurement(code, limits):
        # All paths that assign ResponseLog_tf.text converge before line measurement.
        field = b"\xd0\x66" + uint30(abc.qname("ResponseLog_tf"))
        offset = code.index(b"\xd0\x66" + uint30(abc.qname("DisplayText_tf")) + b"\x24\x00")
        return code[:offset] + terminal_ranges(abc, field, limits) + code[offset:]

    abc.edit_method(13, "196e4783eddc04993b554f0b2f9cb8cf842140db2fd70ad886f0e6bdaae23d0d", after_set_text)
    abc.edit_method(332, "7412d0f802f51b7a11000044d0d03b47713d91d6db8b3c4361418828e90048d8",
                    before_log_measurement)
    field = b"\xd0\x66" + uint30(abc.qname("textField"))
    abc.row_override("MenuItemListEntry", lambda limits: terminal_ranges(abc, field, limits))


def display_lookup(abc, mapping, field, limits):
    """Translate the rendered label on exact match, never the backing entry."""
    c = Code()
    c.data.extend(field)
    c.branch(0x12, "end")  # some item-card rows contain only a value
    local = limits[1]
    limits[1] += 1
    limits[0] = max(limits[0], 2)
    c.data.extend(field)
    c.op(0x66, abc.qname("text"))
    c.op(0x63, local)
    for original, translated in sorted(mapping.items()):
        c.op(0x62, local)
        c.op(0x2c, abc.string_id(original))
        c.branch(0x1a, original)  # ifstrictne
        c.data.extend(field)
        c.op(0x2c, abc.string_id(translated))
        c.op(0x61, abc.qname("text"))
        c.branch(0x10, "end")
        c.label(original)
    c.label("end")
    return c.finish()

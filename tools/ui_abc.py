"""Edit the constant pools and guarded method bodies in pinned AVM2 display movies."""
from tools.base_menus import abc_string, uint30, varint
from tools.phase12_inputs import sha


class Reader:
    def __init__(self, data):
        self.data = data
        self.pos = 0

    def take(self, n):
        start = self.pos
        self.pos += n
        if self.pos > len(self.data):
            raise ValueError("truncated ABC")
        return self.data[start:self.pos]

    def u(self):
        value, self.pos = varint(self.data, self.pos)
        return value

    def byte(self):
        return self.take(1)[0]

    def ints(self, n):
        return [self.u() for _ in range(n)]

    def traits(self):
        for _ in range(self.u()):
            self.u()
            flags = self.byte()
            kind = flags & 15
            if kind in (0, 6):
                self.ints(2)
                if self.u():
                    self.byte()
            elif 1 <= kind <= 5:
                self.ints(2)
            else:
                raise ValueError("unknown ABC trait")
            if flags & 64:
                self.ints(self.u())


class MovieABC:
    def __init__(self, data):
        r = Reader(data)
        if r.take(4) != b"\x10\0\x2e\0":
            raise ValueError("unexpected ABC version")
        for _ in range(2):
            r.ints(max(0, r.u() - 1))
        r.take(8 * max(0, r.u() - 1))
        self.prefix = data[:r.pos]
        self.strings = [""] + [r.take(r.u()).decode() for _ in range(1, r.u())]
        ns_start = r.pos
        self.ns = [None] + [(r.byte(), r.u()) for _ in range(1, r.u())]
        for _ in range(1, r.u()):
            r.ints(r.u())
        self.namespaces = data[ns_start:r.pos]
        self.names = [None]
        self.raw_names = []
        for _ in range(1, r.u()):
            start = r.pos
            kind = r.byte()
            if kind in (7, 13, 9, 14):
                args = r.ints(2)
            elif kind in (15, 16, 27, 28):
                args = r.ints(1)
            elif kind in (17, 18):
                args = []
            elif kind == 29:
                args = [r.u()] + r.ints(r.u())
            else:
                raise ValueError("unknown multiname")
            self.names.append((kind, args))
            self.raw_names.append(data[start:r.pos])
        self.rest = data[r.pos:]

    def string_id(self, s):
        if s not in self.strings:
            self.strings.append(s)
        return self.strings.index(s)

    def qname(self, name, package="", kind=22):
        ns = next(i for i, value in enumerate(self.ns) if value and
                  value[0] == kind and self.strings[value[1]] == package)
        sid = self.string_id(name)
        item = (7, [ns, sid])
        if item not in self.names:
            self.names.append(item)
            self.raw_names.append(b"\x07" + uint30(ns) + uint30(sid))
        return self.names.index(item)

    def data(self):
        return (self.prefix + uint30(len(self.strings)) +
                b"".join(abc_string(s.encode()) for s in self.strings[1:]) +
                self.namespaces + uint30(len(self.names)) + b"".join(self.raw_names) + self.rest)

    def layout(self):
        r = Reader(self.rest)
        method_count = r.u()
        methods_start = r.pos
        for _ in range(method_count):
            params = r.u()
            r.ints(2 + params)
            flags = r.byte()
            if flags & 8:
                for _ in range(r.u()):
                    r.u()
                    r.byte()
            if flags & 128:
                r.ints(params)
        methods_end = r.pos
        for _ in range(r.u()):
            r.u()
            r.ints(2 * r.u())
        classes = r.u()
        instances = {}
        for _ in range(classes):
            name, _ = r.ints(2)
            if r.byte() & 8:
                r.u()
            r.ints(r.u())
            initializer = r.u()
            start = r.pos
            r.traits()
            instances[name] = (initializer, start, r.pos)
        for _ in range(classes):
            r.u()
            r.traits()
        for _ in range(r.u()):
            r.u()
            r.traits()
        return r.pos, (method_count, methods_start, methods_end), instances

    def bodies(self):
        r = Reader(self.rest)
        r.pos = self.layout()[0]
        for _ in range(r.u()):
            index = r.u()
            start = r.pos
            limits = r.ints(4)
            code = r.take(r.u())
            end = r.pos
            exceptions = r.u()
            r.ints(5 * exceptions)
            r.traits()
            yield index, start, end, limits, code, exceptions
        if r.pos != len(r.data):
            raise ValueError("trailing ABC data")

    def edit_method(self, index, digest, rewrite):
        for i, start, end, limits, code, exceptions in self.bodies():
            if i == index:
                if exceptions or sha(code) != digest:
                    raise ValueError("unrecognized display method")
                updated = rewrite(code, limits)
                self.rest = (self.rest[:start] + b"".join(map(uint30, limits)) +
                             uint30(len(updated)) + updated + self.rest[end:])
                return
        raise ValueError("missing display method")

    def row_override(self, classname, build):
        # Only page-specific rows get the override. PipboyMenu loads pages into
        # its own ApplicationDomain, which may already own BSScrollingListEntry.
        body_count_pos, (index, methods_start, methods_end), classes = self.layout()
        init, traits_pos, traits_end = classes[self.qname(classname)]
        scope = next(l[2] for i, _, _, l, _, _ in self.bodies() if i == init)
        method = self.qname("SetEntryText")
        signature = b"\x02\x00" + uint30(self.qname("Object")) + uint30(self.qname("String")) + b"\0\0"
        # Match the stock override signature (Object, String):*, and call its
        # base implementation before applying the character/label formatting.
        code = b"\xd0\x30\xd0\xd1\xd2\x4e" + uint30(method) + b"\x02"
        limits = [3, 3, scope, scope+1]
        code += build(limits) + b"\x47"
        body = uint30(index) + b"".join(map(uint30, limits)) + uint30(len(code)) + code + b"\0\0"
        count, end = varint(self.rest, body_count_pos)
        traits, start = varint(self.rest, traits_pos)
        trait = uint30(method) + b"\x21\x00" + uint30(index)
        self.rest = (uint30(index+1) + self.rest[methods_start:methods_end] + signature +
                     self.rest[methods_end:traits_pos] + uint30(traits+1) + self.rest[start:traits_end] +
                     trait + self.rest[traits_end:body_count_pos] + uint30(count+1) + self.rest[end:] + body)

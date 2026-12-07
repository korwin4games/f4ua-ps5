"""Localize engine-fed workshop captions at the fields that render them."""
from tools.base_menus import uint30, varint
from tools.phase51_ui import ITEM_KEYS, lookup_labels, patch_list_labels
from tools.phase52_ui import display_argument
from tools.ui_abc import MovieABC
from tools.ui_display import Code, display_lookup
from tools.ui_swf import transform


# PopulateEntry and PopulateMultiEntry in the three copies of the item card.
ITEM_CARDS = {
    "containermenu": (
        (290, "7ffc118c8da200627813f6bef442f5ec350245e36653bc518e9baffe4694f26f"),
        (544, "3ca1846055497b75a85078e72a5607bc30cc7c8fe0c0355c420d10b7671207dd")),
    "examinemenu": (
        (331, "6aa3cee6659bad7ca9adaccd4aa3c77eede3bf214047d14155db4b403e7d64a3"),
        (641, "b9638f4e0f56033d0b085c03656e58e22d9505dcc360b79c49d1777288304369")),
    "bartermenu": (
        (294, "f70c9aac29633d79b24176deece7d451491fec16dfb546777af10e6943b61a07"),
        (548, "ec9ac3c80bc34f945bb88f2c4b19a394091f3342191b4ce8c0f289f20d82375b")),
}
# ListHeader.headerText and ContainerMenu.sortButtonLabel setters.
TRANSFER = {
    "containermenu": ((194, "a1dd05c5fb3d8435eccd0799d41e350a2ac51b23bf3b0547d2d0c4795bde9e1f"),
                      (611, "a1c710676dc3f34978cfda81b3fc4b9044ce50a43c72b1a5d3585220fe33d400")),
    "bartermenu": ((198, "e3aa9639a8e28b2e17267ecd709ab244a7d20a0d04168d8dd2f4854cbf97be0d"),
                   (615, "5d715843d4f85cba463e732a0fd2fb556c92c3aa0daea7ede428020a21275b13")),
}


def native_field(abc, constructor, digest, field, captions):
    # The engine writes directly to these HUD TextFields. Read only
    # this widget's field at frame end, after native assignments. Other values
    # (including numbers) pass through the exact-match lookup untouched.
    body_pos, (method, method_start, method_end), _ = abc.layout()
    limits = next(l for i, _, _, l, _, _ in abc.bodies() if i == constructor)
    scope = limits[3]  # Both constructors push this as their sole local scope.
    listener_limits = [2, 2, scope, scope]
    path = b"\xd1\x66" + uint30(abc.qname("currentTarget")) + b"\x66" + uint30(abc.qname(field))
    listener = display_lookup(abc, captions, path, listener_limits) + b"\x47"
    signature = b"\x01" + uint30(abc.qname("void")) + uint30(abc.qname("Event", "flash.events")) + b"\0\0"
    body = (uint30(method) + b"".join(map(uint30, listener_limits)) + uint30(len(listener)) +
            listener + b"\0\0")
    count, start = varint(abc.rest, body_pos)
    abc.rest = (uint30(method + 1) + abc.rest[method_start:method_end] + signature +
                abc.rest[method_end:body_pos] + uint30(count + 1) + abc.rest[start:] + body)

    def subscribe(code, limits):
        tail = Code()
        callback = abc.qname("f4uaRefreshCaption")
        # Retain the callback on this dynamic widget for its lifetime. A weak
        # broadcast listener lets removed compass markers be collected.
        tail.op(0xd0)
        tail.op(0x40, method)
        tail.op(0x61, callback)
        tail.op(0xd0)
        tail.op(0x2c, abc.string_id("exitFrame"))
        tail.op(0xd0)
        tail.op(0x66, callback)
        tail.op(0x27)  # useCapture = false
        tail.op(0x24, 0)  # priority
        tail.op(0x26)  # useWeakReference = true
        tail.op(0x4f, abc.qname("addEventListener"), 5)
        limits[0] = max(limits[0], 6)
        return code[:-1] + tail.finish() + code[-1:]
    abc.edit_method(constructor, digest, subscribe)


def localize(stem, movie, en, ua, location):
    def edit(kind, body, parent):
        if stem == "examinemenu" and kind == 37 and int.from_bytes(body[:2], "little") == 154:
            if body.count(b">MODS<") != 1:
                raise ValueError("Unrecognized workbench modifications heading")
            return body.replace(b">MODS<", b">" + ua["$MOD SLOTS"].encode() + b"<")
        if kind != 82:
            return body
        start = body.index(0, 4) + 1
        abc = MovieABC(body[start:])
        if stem in ITEM_CARDS:
            labels = lookup_labels(ITEM_KEYS, en, ua)
            for index, digest in ITEM_CARDS[stem]:
                patch_list_labels(abc, labels, index, digest, "Label_tf")
        if stem in TRANSFER:
            header, sort = TRANSFER[stem]
            mine = {ua[k[:-4]] + "Mine": ua[k] for k in ua if k.endswith("Mine")
                    and (k.startswith("$InventoryCategory") or k == "$INVENTORYMine")}
            display_argument(abc, mine, *header, instance_name="PlayerListHeader")
            sort_keys = [k for k in ua if k.startswith("$SORT")]
            display_argument(abc, lookup_labels(sort_keys + ["$Sort"], en, ua), *sort)
        if stem == "examinemenu":
            mods = {s: ua["$MOD SLOTS"] for s in ("MODS", "Mods", "$MODS", "$InventoryCategoryMods")}
            display_argument(abc, mods, 731, "36e58a8ba1bfe673ddebaf8cb819251100aae2931bc8adf2a0a2ce94a3c78a27")
            display_argument(abc, lookup_labels(("$EXIT", "$Exit"), en, ua), 191,
                             "27cd20c88e3f0c9712eb9656156dcbdc70d4e97f25c54ddac15e9b9df5eba33d")
        if stem == "hudmenu":
            actions = lookup_labels(("$WORKSHOP", "$CRAFT", "$Craft", "$TAKE"), en, ua)
            actions.update({en[k].title(): ua[k] for k in ("$WORKSHOP", "$CRAFT", "$TAKE")})
            display_argument(abc, actions, 91, "0e44c46409e5dbb0b460cd9c17806f9f75af1ef73e68a1c70da2dc9ce7d27356")
            native_field(abc, 343, "4dbf237b124081ea8a58fd54e29fc8628cee6fc052e2d175b9b9deb04c9d5cdc",
                         "DisplayText_tf", lookup_labels(("$HP",), en, ua))
            compass = {}
            for direction, short in (("North", "Пн"), ("South", "Пд"), ("East", "Сх"), ("West", "Зх")):
                key = "$Compass_" + direction
                compass.update(dict.fromkeys((key, en[key], ua[key]), short))
            native_field(abc, 970, "8ff32749a852a1d83829c6a3fac8ec00822f06b5c7177f9ebb43a09287b2101a",
                         "Direction_tf", compass)
            source, target = location
            native_field(abc, 1063, "d4bc5f6e5459bc89377039992e3ebe26b39927b51faad0b5f620e00341ba362d",
                         "RolloverName_tf", {source: target, source.upper(): target.upper()})
        return body[:start] + abc.data()

    return transform(movie, edit)

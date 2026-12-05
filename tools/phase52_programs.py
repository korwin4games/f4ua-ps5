"""Localize holotape interface constants without touching program instructions."""
import re
import struct

from tools.base_menus import uint30
from tools.phase52_terminal import FACE, tag
from tools.ui_abc import MovieABC, Reader
from tools.ui_swf import movie_data, rect_end, tags, transform

# These are keys on bhvr.data.LocalizationStrings, not a search over the pool.
KEYS = {
    "CONFIRM_QUIT_YES":"$Yes", "YES_ACTION_LABEL":"$Yes", "CONFIRM_QUIT_NO":"$No",
    "NO_ACTION_LABEL":"$No", "CONTINUE_GAME":"$CONTINUE", "PRESS_CONTINUE_DESCRIPTION":"$CONTINUE",
    "END_OF_STRANGER_INTERACTION_ACTION_LABEL":"$CONTINUE", "CONTINUE_ACTION_LABEL":"$CONTINUE",
    "TUTORIAL_JUMP":"$JUMP", "HP_LABEL":"$HP", "HP_BOOST_NAME":"$HP",
}
LABELS = {
    "PRESS_START_DESCRIPTION":"ПОЧАТИ ГРУ", "START_PROMPT":"ПОЧАТИ ГРУ", "PRESS_START":"ПОЧАТИ ГРУ",
    "NEW_GAME":"НОВА ГРА", "RESULT_SCREEN_TITLE":"БОНУСНІ ОЧКИ", "GAME_OVER_SCREEN_TITLE":"КІНЕЦЬ",
    "LVL_LABEL":"РІВ", "NUKE_LABEL":"РАКЕТИ", "SCORE_LABEL":"ОЧКИ", "HIGH_SCORE_LABEL":"РЕКОРД",
    "NEW_HIGH_SCORE_LABEL":"НОВИЙ РЕКОРД", "BONUS_INSTRUCTIONS":"ДОДАТКОВА ПАМ’ЯТКА КОЖНІ {0} ОЧОК",
    "COUNTER_GO":"РУШ", "CONFIRM_QUIT_TEXT":"Вийти з гри?", "TUTORIAL_TITLE":"ЯК ГРАТИ",
    "TUTORIAL_TAP":"ТОРКНІТЬСЯ, ЩОБ ПРИЦІЛИТИСЯ І ВИСТРІЛИТИ", "CONTINUE_PROMPT":"ЗІГРАТИ ЗНОВУ?",
    "TOTAL_SCORE":"Усього очок", "HIGH_SCORE":"Рекорд", "NEW_HIGH_SCORE":"Новий рекорд",
    "WIN_STATUS":"Перемога!", "LOSE_STATUS":"Гру завершено", "GAME_INSTRUCTIONS_1":"Зберіть усі п’ять пупсів, поки є час!",
    "GAME_INSTRUCTIONS_2":"Тунелі дають змогу переміститися одразу на три екрани.",
    "TUTORIAL_JOYSTICK":"ВІРТУАЛЬНИЙ ДЖОЙСТИК", "PLAY_PROMPT":"ГОТОВІ", "TRANSITION_TITLE":"Як високо дістанетеся?",
    "DISTANCE_UNIT":"м", "BONUS_TIMER":"Бонусний час", "LIVES_LABEL":"ЖИТТЯ", "PRESS_REPLAY":"ЩЕ РАЗ?",
    "GAME_OVER_LABEL":"ГРУ ЗАВЕРШЕНО", "TUTORIAL_ZONE_LEFT":"ЛІВОРУЧ", "TUTORIAL_ZONE_RIGHT":"ПРАВОРУЧ",
    "TUTORIAL_ZONE_FIRE":"ВОГОНЬ", "TUTORIAL_ZONE_UP":"УГОРУ", "TUTORIAL_ZONE_DOWN":"УНИЗ",
    "TUTORIAL_ZONE_SELECT":"ТОРКНІТЬСЯ ДЛЯ ВИБОРУ", "PLAY_AGAIN_PROMPT":"ЗІГРАТИ ЗНОВУ?",
    "SELECT_HERO_TO_SPEAK":"З ким поговорити?", "NO_HERO_SELECTION":"Ні з ким",
    "INVITE_STRANGER_TO_PARTY":"Запросити до загону: {0}?", "BEGIN_ACTION_LABEL":"Гаразд!",
    "NAME_LABEL":"ІМ’Я", "MAX_HP_LABEL":"МАКС. ЗДОРОВ’Я", "FOCUS_LABEL":"ЗОСЕРЕДЖЕНІСТЬ",
    "LEAVE_ACTION_LABEL":"Піти", "GOLD_LABEL":"Золото", "ENEMY_NAME_HP":"{0} ({1} ОЗ)",
    "COMBAT_ROUND_START":"Раунд {0}", "ATTACK_ACTION_LABEL":"Атакувати", "RECOVER_ACTION_LABEL":"Перев’язатися",
    "FLEE_ACTION_LABEL":"Утекти", "MEDITATE_ACTION_LABEL":"Медитувати", "SPECIAL_ATTACK_ACTION_LABEL":"Особлива атака",
    "SEARCH_ACTION_LABEL":"Шукати", "TALK_ACTION_LABEL":"Поговорити", "REWARD_GOLD":"Золото: {0}",
    "DEFAULT_REWARD_NAME":"Скарб", "SHOP_ITEM_DESCRIPTION":"{0} за {1} золота", "ITEM_GIVE":"Кому дати {0}?",
    "MAX_HP_BOOST_NAME":"Макс. здоров’я", "FOCUS_BOOST_NAME":"Зосередженість",
    "MAX_FOCUS_BOOST_NAME":"Макс. зосередженість", "INITIATIVE_BOOST_NAME":"Ініціатива",
    "ATTACK_POWER_BOOST_NAME":"Шкода", "COMBAT_RETRY":"Повернутися до початку бою?",
}
TUTORIAL = {"HOW TO PLAY": "TUTORIAL_TITLE", "TAP TO SELECT": "TUTORIAL_ZONE_SELECT",
            "VIRTUAL JOYSTICK": "TUTORIAL_JOYSTICK", "TAP TO AIM AND FIRE": "TUTORIAL_TAP"}


def constants(abc, values, sites):
    classes = abc.layout()[2]
    if not classes:
        return
    r = Reader(abc.rest)
    r.pos = list(classes.values())[-1][2]
    edits = []
    for name in classes:
        r.u()  # class initializer
        if abc.strings[abc.names[name][1][1]] != "LocalizationStrings":
            r.traits()
            continue
        for _ in range(r.u()):
            name, flags = r.u(), r.byte()
            if flags & 15 != 6:
                raise ValueError("unexpected localization trait")
            r.ints(2)
            pos = r.pos
            original = abc.strings[r.u()]
            end = r.pos
            if r.byte() != 1:
                raise ValueError("expected a string constant")
            key = abc.strings[abc.names[name][1][1]]
            target = values[KEYS[key]] if key in KEYS else LABELS.get(key)
            if target:
                if re.findall(r"\{\d+\}", original) != re.findall(r"\{\d+\}", target):
                    raise ValueError(f"holotape substitution mismatch: {key}")
                edits.append((pos, end, uint30(abc.string_id(target))))
                sites.append(("LocalizationStrings." + key, original))
            if flags & 64:
                r.ints(r.u())
    for start, end, replacement in reversed(edits):
        abc.rest = abc.rest[:start] + replacement + abc.rest[end:]


def movie(stem, stock, font_tags, values, sites):
    if stem in ("fonts_programs", "gj_defrag", "turrethack"):
        return stock
    # Use the same licensed outline face inside the asset that owns the text
    # fields. Existing font symbol IDs stay valid even for exported Font classes.
    # A new local ID is reserved for fields authored with an external alias.
    local_id = 65534
    font_body, notice = [b for _,b,_ in tags(font_tags)]
    embedded = set()
    has_fields = False
    changed = False
    def edit(kind, body, parent):
        nonlocal has_fields, changed
        if kind in (11,33,48,10,91):
            raise ValueError(f"unreviewed indexed text or font type in {stem}")
        if kind in (75, 88):
            ident = int.from_bytes(body[:2],"little")
            embedded.add(ident)
            # Retain existing font IDs and their AS3 symbol linkage. Give
            # separate face names to multiple private definitions in one movie.
            name = FACE + b" " + str(ident).encode()
            changed = True
            if kind == 75:
                return body[:2] + font_body[2:4] + bytes([len(name)]) + name + font_body[5+len(FACE):]
            return body[:2] + name + notice[2+len(FACE):]
        if kind == 73:  # glyph-indexed alignment hints for the old outlines
            changed = True
            return None
        if kind == 82:
            start = body.index(0,4)+1
            abc = MovieABC(body[start:])
            constants(abc,values,sites)
            result = body[:start]+abc.data()
            changed |= result != body
            return result
        if kind != 37:
            return body
        pos = rect_end(body,2)
        flags = body[pos:pos+2]
        field = int.from_bytes(body[:2], "little")
        start = pos+2
        if flags[0]&1:
            ident = int.from_bytes(body[start:start+2],"little")
            if ident not in embedded:
                raise ValueError("unexpected imported font ID")
            face = FACE + b" " + str(ident).encode()
        elif flags[1]&128:
            end = body.index(0,start)+1
            if body[start:end] not in (b"$Terminal_Font\0", b"$Grognak\0"):
                raise ValueError(f"unexpected program font alias in {stem}")
            has_fields = True
            ident, face = local_id, FACE
            body = body[:pos]+bytes((flags[0]|1,(flags[1]&127)|1))+struct.pack("<H",ident)+body[end:]
        else:
            raise ValueError(f"unbound text field in {stem}")
        if flags[0]&128:
            head, _, raw = body[:-1].rpartition(b"\0")
            raw = re.sub(rb'(?i)(<font\b[^>]*?\bface=")[^"]*(")',rb'\g<1>'+face+rb'\2',raw)
            # Localize designer-authored tutorial prompts too. Runtime fields
            # are subsequently populated by the scoped class constants.
            labels = {k: LABELS[v] for k,v in TUTORIAL.items()}
            for key, target in {**labels, "JUMP": values["$JUMP"]}.items():
                raw, count = re.subn(rb"(^|>)\$?"+key.encode()+rb"($|<)",rb"\g<1>"+target.encode()+rb"\2",raw)
                if count:
                    sites.append((f"field {field}", key))
            body = head+b"\0"+raw+b"\0"
        changed = True
        return body
    result = transform(stock,edit)
    if has_fields:
        definitions = tag(75, struct.pack("<H",local_id)+font_body[2:]) + tag(88,struct.pack("<H",local_id)+notice[2:])
        # Imported aliases occur after the movie header, before any text definition.
        result = transform(result, lambda k,b,p: b, definitions=definitions,before_tag=9)
        if definitions not in movie_data(result):
            raise ValueError("missing program font")
    return result if changed else stock

"""Localize holotape interface constants without touching program instructions."""
import re
import struct

from tools.base_menus import uint30
from tools.phase52_terminal import tag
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
    "WIN_END_STORY":"Тінь Грелока більше ніколи не впаде на ці землі. Дякуємо тобі, Грогнаку! Хай вороги завжди тремтять перед тобою!",
    "LOSE_END_STORY":"Вам не вдалося зупинити Грелока. Злий чаклун огортає світ темрявою. Попереду тисяча років страху. І все через вас.",
    "INTRODUCTION":"Ви заходите до старої, але охайної таверни. Тут зібралася найрізноманітніша публіка. Пора знайти супутників, щоб разом зупинити Грелока.",
    "INCOMPLETE_PARTY":"У загоні ще є місце. Усе одно вирушити проти Грелока?",
    "FULL_PARTY":"Загін у зборі. Вирушайте в дорогу й зупиніть Грелока!",
    "COMBAT_DESC_SINGLE_ENEMY_TYPE":"Вам протистоїть {0}!",
    "COMBAT_DESC_MULTIPLE_ENEMY_TYPES":"Вам протистоять {0} і {1}!",
    "MAIN_ATTACK":"{0} завдає удару по цілі {1}. Шкода: {2}.",
    "ENEMY_AREA_ATTACK_START":"{0} атакує загін. Прийом: {1}.",
    "ENEMY_AREA_ATTACK_HIT":"{0} зазнає шкоди: {1}.",
    "MEDITATE":"{0} медитує.",
    "MEDITATE_WITH_FOCUS_GAIN":"{0} медитує й відновлює зосередженість: {1}.",
    "RECOVERY_MALE":"{0} перев’язує свої рани й відновлює {1} ОЗ.",
    "RECOVERY_FEMALE":"{0} перев’язує свої рани й відновлює {1} ОЗ.",
    "CANT_RECOVER":"{0} не потребує перев’язки.",
    "CANT_USE_SPECIAL_ATTACK":"{0} потребує {1} очок зосередженості для цього прийому.",
    "RAGE_SPECIAL_ATTACK_START":"{0} кидається вперед і завдає шалених ударів!",
    "DARE_SPECIAL_ATTACK_START":"{0} стає в захисну стійку й атакує, привертаючи до себе удари!",
    "SALVE_SPECIAL_ATTACK_START":"{0} наносить на весь загін захисну мазь «Залізна шкіра».",
    "SALVE_ALTERED_HIT":"{0} під захистом мазі «Залізна шкіра». Шкоду зменшено до {1}.",
    "MEDITATE_ALTERED_HIT":"{0} медитує. Шкоду зменшено до {1}.",
    "DARE_ALTERED_HIT":"{0} у захисній стійці. Шкоду зменшено до {1}.",
    "SLEEP_SPECIAL_ATTACK_START":"{0} креслить знак Сазіра, володаря пісків, і промовляє могутнє закляття!",
    "SLEEP_ALTERED_HIT":"{0} спить і зазнає додаткової шкоди: {1}.",
    "DAZE_SPECIAL_ATTACK_START":"{0} обходить ворога з флангу й завдає нищівного удару!",
    "DAZE_ALTERED_HIT":"{0} у стані оглушення й зазнає додаткової шкоди: {1}.",
    "HERO_END_OF_DARE":"Ворог атакує рідше. {0} виходить із захисної стійки.",
    "HERO_END_OF_SALVE":"{0} втрачає захист мазі «Залізна шкіра».",
    "HERO_FLEE_MISS":"{0} намагається втекти, але не може відірватися від ворога!",
    "HERO_FLEE":"{0} успішно виходить із бою!",
    "PARTY_FLEE":"Ви відступаєте з поля бою.",
    "HERO_DEATH":"{0} гине в бою.",
    "ENEMY_NOW_SLEEPING":"{0} засинає.",
    "ENEMY_SLEEPING":"{0} досі спить.",
    "ENEMY_WAKING_UP":"{0} прокидається.",
    "ENEMY_END_OF_DAZE":"{0} оговтується від оглушення.",
    "ENEMY_DEATH":"{0} гине.",
    "ENEMY_DOWN":"{0} падає.",
    "COMBAT_WON":"Ви перемогли в бою!",
    "COMBAT_LOST":"Ви зазнали поразки!",
    "NO_REWARD_FOUND":"Ви не знаходите нічого цінного.",
    "REWARD_FOUND_SINGLE_DESCRIPTION":"Ваша знахідка: {0}!",
    "REWARD_FOUND_MULTIPLE_DESCRIPTION":"Ваші знахідки: {0} і {1}!",
    "INTERACTION_NOT_ENOUGH_GOLD":"У вас бракує золота.",
    "INTERACTION_PARTY_AT_FULL_FOCUS":"Зосередженість усіх учасників загону повністю відновлено.",
    "INTERACTION_PARTY_AT_FULL_HP":"У загоні немає поранених.",
    "INTERACTION_GOLD_SPENT":"Ви віддаєте {0} золота. Одержувач: {1}.",
    "ITEM_BOUGHT_DESCRIPTION":"Ви отримуєте: {0}!",
    "HERO_REVIVAL":"{0} повертається до життя!",
    "ITEM_DESCRIPTION_WITH_MULTIPLE_BOOSTS":"{0} ({1} і {2})",
    "ITEM_DESCRIPTION_WITH_SINGLE_BOOST_WHOLE_PARTY":"{0} (весь загін: {1})",
    "ITEM_DESCRIPTION_WITH_MULTIPLE_BOOSTS_WHOLE_PARTY":"{0} (весь загін: {1} і {2})",
    "ITEM_GIVEN":"{0} отримує предмет: {1}.",
}
TUTORIAL = {"HOW TO PLAY": "TUTORIAL_TITLE", "TAP TO SELECT": "TUTORIAL_ZONE_SELECT",
            "VIRTUAL JOYSTICK": "TUTORIAL_JOYSTICK", "TAP TO AIM AND FIRE": "TUTORIAL_TAP"}
INITIAL = {
    "Writing...": "Запис…", "Reading...": "Читання…", "(Full Optimization)": "(Повна оптимізація)",
    "Cluster 256": "Кластер 256",
    "VAULT DOOR  REMOTE ACCESS": "ДВЕРІ СХОВИЩА · ВІДДАЛЕНИЙ ДОСТУП", "READY": "ГОТОВО",
    "High score": "Рекорд", "HI-SCORE": "РЕКОРД", "HIGH SCORE": "РЕКОРД", "Score": "Очки",
    "bonus instruction": "Умови бонусу", "Total score": "Усього очок", "*GAME STATUS*": "*СТАН ГРИ*",
    "Press Fire to Start": "Натисніть кнопку вогню, щоб почати",
    "*Press Jump to Start*": "*Натисніть кнопку стрибка, щоб почати*",
    "*Press Fire Button to Restart*": "*Натисніть кнопку вогню, щоб почати знову*",
    "*QUIT GAME?*": "*ВИЙТИ З ГРИ?*", "*Quit Game?*": "*Вийти з гри?*", "*Victory!*": "*Перемога!*",
    "GAME OVER": "ГРУ ЗАВЕРШЕНО", "*GAME OVER*": "*ГРУ ЗАВЕРШЕНО*",
    "Press Confirm to Play Again": "Підтвердьте, щоб зіграти знову", "Press Confirm to Play": "Підтвердьте, щоб почати",
    "HOW HIGH CAN YOU GET?": "ЯК ВИСОКО ДІСТАНЕТЕСЯ?", "*NEW RECORD!*": "*НОВИЙ РЕКОРД!*",
    "BONUS TIMER": "БОНУСНИЙ ЧАС", "Lives": "Життя", "Left": "Ліворуч", "Right": "Праворуч",
    "Fire": "Вогонь", "instructions": "Правила", "Gold": "Золото", "Hero": "Герой",
    "Name": "Ім’я", "FOCUS": "ЗОСЕРЕДЖЕНІСТЬ", "Action": "Дія", "Description": "Опис",
}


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
            if not target and key != "TITLE_SCREEN_TITLE" and re.search(r"[A-Za-z]", original):
                raise ValueError(f"unreviewed holotape caption: {key}")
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
    if stem == "fonts_programs":
        return stock
    # Use the same licensed outline face inside the asset that owns the text
    # fields. Existing font symbol IDs stay valid even for exported Font classes.
    # A new local ID is reserved for fields authored with an external alias.
    local_id = 65534
    font_body, notice = [b for _,b,_ in tags(font_tags)]
    face_name = font_body[5:5+font_body[4]].rstrip(b"\0")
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
            name = face_name + b" " + str(ident).encode()
            changed = True
            if kind == 75:
                return body[:2] + font_body[2:4] + bytes([len(name)]) + name + font_body[5+font_body[4]:]
            return body[:2] + name + notice[notice.index(0, 2):]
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
            face = face_name + b" " + str(ident).encode()
        elif flags[1]&128:
            end = body.index(0,start)+1
            if body[start:end] not in (b"$Terminal_Font\0", b"$Grognak\0"):
                raise ValueError(f"unexpected program font alias in {stem}")
            has_fields = True
            ident, face = local_id, face_name
            body = body[:pos]+bytes((flags[0]|1,(flags[1]&127)|1))+struct.pack("<H",ident)+body[end:]
        else:
            raise ValueError(f"unbound text field in {stem}")
        if flags[0]&128:
            head, _, raw = body[:-1].rpartition(b"\0")
            raw = re.sub(rb'(?i)(<font\b[^>]*?\bface=")[^"]*(")',rb'\g<1>'+face+rb'\2',raw)
            # Localize designer-authored tutorial prompts too. Runtime fields
            # are subsequently populated by the scoped class constants.
            labels = {**INITIAL, **{k: LABELS[v] for k,v in TUTORIAL.items()}, "JUMP": values["$JUMP"]}
            parts = re.split(r"(<[^>]+>)", raw.decode())
            for i in range(0, len(parts), 2):
                node = parts[i]
                text = node.strip()
                key = text.removeprefix("$")
                if key in labels:
                    parts[i] = node.replace(text, labels[key])
                    sites.append((f"field {field}", key))
            raw = "".join(parts).encode()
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

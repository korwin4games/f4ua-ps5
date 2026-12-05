"""Project translations for whole credit headings, matched before HTML layout."""
from tools.phase12_inputs import sha
from tools.phase52_credit_roles import ROLES
from tools.ui_display import Code


HEADINGS = {
    "GAME DESIGN": "Ігровий дизайн", "GAME DIRECTOR": "Керівник розробки гри",
    "LEAD PROGRAMMER": "Провідний програміст", "LEAD ARTIST": "Провідний художник",
    "LEAD DESIGNER & WRITER": "Провідний дизайнер і сценарист",
    "PRODUCTION DIRECTOR": "Директор виробництва", "LEAD PRODUCER": "Провідний продюсер",
    "AUDIO DIRECTOR": "Керівник роботи зі звуком", "SENIOR PRODUCERS": "Старші продюсери",
    "PRODUCERS": "Продюсери", "LEAD GAMEPLAY PROGRAMMER": "Провідний програміст ігрової механіки",
    "GAMEPLAY PROGRAMMING": "Програмування ігрової механіки", "SYSTEMS PROGRAMMING": "Системне програмування",
    "LEAD GRAPHICS PROGRAMMER": "Провідний програміст графіки", "GRAPHICS PROGRAMMING": "Програмування графіки",
    "LEAD INTERFACE PROGRAMMER": "Провідний програміст інтерфейсу", "INTERFACE PROGRAMMING": "Програмування інтерфейсу",
    "ADDITIONAL PROGRAMMING": "Додаткове програмування", "CONCEPT ART": "Концептуальна графіка",
    "WORLD ART": "Художнє оформлення світу", "ADDITIONAL WORLD ART": "Додаткове оформлення світу",
    "SPECIAL EFFECTS": "Спецефекти", "LEAD ANIMATOR": "Провідний аніматор", "ANIMATION": "Анімація",
    "ADDITIONAL ANIMATION": "Додаткова анімація", "TECHNICAL ART": "Технічна графіка",
    "CHARACTER ART": "Художнє оформлення персонажів", "ADDITIONAL CHARACTER ART": "Додаткове оформлення персонажів",
    "GRAPHIC DESIGN & VAULT BOYS": "Графічний дизайн і Волт-Бої", "QUEST DESIGN & WRITING": "Дизайн і сценарії завдань",
    "ADDITIONAL QUEST DESIGN & WRITING": "Додаткові дизайн і сценарії завдань", "LEAD LEVEL DESIGNER": "Провідний дизайнер рівнів",
    "LEVEL DESIGN": "Дизайн рівнів", "ADDITIONAL LEVEL DESIGN": "Додатковий дизайн рівнів",
    "ADDITIONAL SYSTEMS DESIGN": "Додатковий дизайн систем", "SOUND DESIGNER": "Звукорежисер",
    "PRODUCTION ASSISTANT": "Асистент виробництва", "VOICE & MUSIC": "Озвучення й музика",
    "CAST": "Актори озвучення", "PLAYER MALE": "Голос головного героя", "PLAYER FEMALE": "Голос головної героїні",
    "SENIOR PRODUCER": "Старший продюсер", "PRODUCER": "Продюсер", "PROGRAMMING": "Програмування",
    "DESIGN": "Дизайн", "ART": "Художнє оформлення", "AUDIO": "Звук", "SPECIAL THANKS": "Особлива подяка",
    "EXECUTIVE PRODUCER": "Виконавчий продюсер", "TECHNICAL LEAD": "Технічний керівник",
    "ART DIRECTOR": "Художній керівник", "HUMAN RESOURCES": "Кадровий відділ",
    "EXTERNAL PARTNERS": "Зовнішні партнери", "COMMUNITY CREATORS": "Автори зі спільноти",
    "QUALITY ASSURANCE": "Контроль якості", "QA TESTER": "Тестувальник", "SENIOR QA TESTER": "Старший тестувальник",
    "PROGRAMMER": "Програміст", "SENIOR PROGRAMMER": "Старший програміст", "LOCALIZATION": "Локалізація",
}


def lines(blob):
    if sha(blob) != "016caa3fbe3d56c267d32da32805232536348a51ed0617130b9eef49b21c6b7a":
        raise ValueError("unreviewed credits source")
    result = []
    for raw in blob.splitlines():
        try:
            result.append(raw.decode("utf-8"))
        except UnicodeDecodeError:
            result.append(raw.decode("cp1252", "backslashreplace"))
    return result


def headings(source):
    reviewed = HEADINGS.copy()
    for exemplar, target in ROLES.items():
        key = " ".join(source[exemplar - 1].split())
        if not key.isupper() or reviewed.setdefault(key, target) != target:
            raise ValueError(f"ambiguous credit heading at line {exemplar}")
    result = {k: v.upper() for k, v in reviewed.items()}
    for line in source:
        key = " ".join(line.split())
        if key in reviewed:
            prefix = line[:len(line) - len(line.lstrip())]
            suffix = line[len(line.rstrip()):]
            result[line] = prefix + reviewed[key].upper() + suffix
            result[line.strip()] = reviewed[key].upper()
    return result


def renderer(abc, captions):
    # The engine streams over 4,000 lines. A balanced comparison tree bounds
    # the work for each actor, company, work title or legal line that falls through.
    # AVM2 compares strings by UTF-16 code units.
    keys = sorted(captions, key=lambda s: s.encode("utf-16be"))
    def rewrite(code, limits):
        prefix = Code()
        def emit(lo, hi):
            mid = (lo + hi) // 2
            key = keys[mid]
            prefix.op(0xd1)  # getlocal_1 (original string)
            prefix.op(0x2c, abc.string_id(key))
            prefix.branch(0x1a, ("miss", mid))  # ifstrictne
            prefix.op(0x2c, abc.string_id(captions[key]))
            prefix.op(0xd5)  # setlocal_1
            prefix.branch(0x10, "done")
            prefix.label(("miss", mid))
            if lo == hi:
                prefix.branch(0x10, "done")
                return
            prefix.op(0xd1)
            prefix.op(0x2c, abc.string_id(key))
            prefix.branch(0x15, ("left", mid) if lo < mid else "done")  # iflt
            if mid < hi:
                emit(mid + 1, hi)
            prefix.label(("left", mid))
            if lo < mid:
                emit(lo, mid - 1)
        prefix.op(0xd1)
        prefix.branch(0x12, "done")
        emit(0, len(keys) - 1)
        prefix.label("done")
        limits[0] = max(limits[0], 2)
        return prefix.finish() + code
    abc.edit_method(222, "566965564b0234963741f8a5b3abf7aa8b25a2ed11d9a2625596769dafe12e0d", rewrite)

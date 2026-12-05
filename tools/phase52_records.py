"""English-slot captions owned exclusively by reviewed, archive-only Fallout4.esm fields."""
import csv

from tools.base_assets import PRINTF, encode_table
from tools.phase12_inputs import file_sha
from tools.tables import entries

MAP_SHA = "14195b98aa61c44331bf87b465e1a42bc241baa4ba7bf7702cff9353f571c4ef"
PAINT = "Спробуйте нове фарбування для силової броні! Його можна нанести на станції обслуговування силової броні."
# (base FormID, StringID). These add-on descriptions are in the local base
# master. The store and MOTD can supply different content at runtime.
CAPTIONS = {
    ("GMST", "DATA", "strings"): {
        (0x24A4D1, 0x36CD5): "Доповнення залишаться встановленими. Керувати ними можна пізніше в меню «Додатки».",
        (0x24A4D0, 0x36CD4): "Перелічені встановлені доповнення застаріли. Видалити їх зараз? Оновлені версії можна завантажити з меню «Додатки» або з PlayStation^^^Store.",
        (0x247801, 0x35A31): "Розібрати %s?",
    },
    ("MESG", "DESC", "dlstrings"): {
        (0x24A4CF, 0x36CCA): "Скромний бункер, сучасний курорт Джуніпер-Коув, класичний маєток у Вілмінгдоні чи дива техніки від Волт-Тек — у цьому наборі кожен мешканець Пустки знайде дім до смаку. Понад 50 нових предметів для майстерні! Автори: Elianora, Sherri-Lyn Smith (Shezrie) і Tom Seddon (bloodmeat08). Завдання «A Home for the Family» починається в редакції «Бостон Багл».",
        (0x24A4CE, 0x36CBC): "Компанія «Посейдон Енерджі» створила для таємних замовників іонну гармату, що перетворює концентровану плазму на спопеляючий промінь. Ця експериментальна ручна гармата засмажить ваших ворогів до хрускоту. Автор зброї: Jose McCallum (Shoeburglar). Щоб розпочати завдання «Workplace Safety», завітайте до крамниці «Убий або будь убитим» у Добросусідстві.",
        (0x24A4CD, 0x36CC0): "Серед западин Сяючого моря Пусткою нечутно ступають тіні. Простежте за ними крізь опромінену пустелю й дізнайтеся долю тих, хто потрапив до їхніх рук. До набору входять спорядження з кількома варіантами модифікацій і новий 12,7-мм пістолет-кулемет. Спорядження створив Payton Quinn, завдання — Richard Edwards (unoctium). Пошукайте сліди біля станції «Оберленд», щоб почати «Lost at Sea».",
        (0x24A4CC, 0x36CC1): "Агенти Інституту ведуть справи в занедбаних квартирах, у придорожніх кафе та навіть через миски жебраків. Серед їхнього краму — експериментальна плазмова зброя для польових випробувань. У наборі три особливі види зброї та їхні легендарні варіанти. Автор: Skibadaa. Огляньте житловий комплекс «Паркв’ю», щоб розпочати завдання «Alms for the Needy».",
        (0x24A4CB, 0x36CBD): "Поселіть у себе дужого двоголового вартового, який допоможе захищати поселення. Виберіть для свого рогатого охоронця одне з понад ста імен. Завдання «Udder Madness» можна знайти на іподромі Кайф-сіті.",
        (0x24A4CA, 0x36CD2): "Другом може виявитися й незнайомець. Станьте таємним агентом і доставте пакунок «Підземці» або підтримайте Інститут і усуньте ворожих агентів. Придивляйтеся до знаків, щоб відрізнити своїх від чужих. До набору входять п’ять нових комплектів одягу «Підземки». Авторка: Nicole Else (Aarwyn). Завдання «Dead Drop» починається із записки на столі біля пристані поблизу станції «Ревір-Біч».",
        (0x24A4C9, 0x36CC5): PAINT,
        (0x24A4C8, 0x36CC7): PAINT,
        (0x24A4C7, 0x36CC6): PAINT,
        (0x24A4C6, 0x36CCC): PAINT,
        (0x24A4C5, 0x36CCF): "Напівпес, напівмашина — гавкає й працює з байтами. Кіберпес поєднує новітню техніку з відданістю справжнього добряги. Його можна запрограмувати відгукуватися на одне з понад ста імен. Щоб знайти завдання «All Byte», обстежте Нагантське океанологічне товариство.",
        (0x24A4C4, 0x36CCB): "Викинуті в Пустці шоломи силової броні дістали друге життя в імпровізованих майстернях племінних механіків. Перероблені шоломи можна носити окремо: вони надійно захищають навіть без громіздкого каркаса. Шукайте їх у Дейзі в Добросусідстві. Часом вони трапляються й в інших торговців.",
    },
}


def reviewed_owners(mapping, digest=MAP_SHA, *, corrected=False):
    if file_sha(mapping) != digest:
        raise ValueError("unreviewed base record mapping")
    owners = {(table, key): (sig, field, form) for (sig, field, table), texts in CAPTIONS.items()
              for form, key in texts}
    seen = {}
    with mapping.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            owner = (row["table"], int(row["string_id"], 16))
            if owner not in owners:
                continue
            actual = (row["signature"], row["field"], int(row["form_id"], 16))
            # The existing scrap prompt failed Phase 5.1's format-token check,
            # so that package used the English value.
            expected_source = "format-hold" if owner == ("strings", 0x35A31) else "english"
            if corrected:
                expected_source = "f4ua-phase511"
            if (owner in seen or owners[owner] != actual or row["owner"] != "Fallout4.esm" or
                    row["delivery"] != "archive" or row["text_source"] != expected_source or row["field_occurrence"] != "0"):
                raise ValueError(f"ambiguous archive-only record field: {owner}")
            seen[owner] = row
    if seen.keys() != owners.keys():
        raise ValueError("one or more archive-only owners are missing")
    return seen


def apply(mapping, archive):
    reviewed_owners(mapping)
    for (_, _, kind), texts in CAPTIONS.items():
        name = b"strings/fallout4_en." + kind.encode()
        values = dict(entries(archive[name], "." + kind))
        for (_, key), text in texts.items():
            new = text.encode()
            if PRINTF.findall(values[key]) != PRINTF.findall(new) or values[key].count(b"^^^") != new.count(b"^^^"):
                raise ValueError(f"changed formatting tokens in {kind} {key:08X}")
            values[key] = new
        archive[name] = encode_table("." + kind, values)

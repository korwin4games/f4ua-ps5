"""New Ukrainian copy for the interview variants and the corresponding terminal entries."""
import re

CITY = "Щоразу, як гуляю Даймонд-Сіті, мені нагадують, за що варто дякувати місту. Чиста вода, світло, електрика, охорона. Ще кілька десятиліть тому про таке годі було й мріяти. Та попри всі наші здобутки ми досі живемо в тіні зниклого світу. Світу, який ще не знав ані радіації, ані супермутантів, здичавілих гулів та синтів."
VISITOR = "Днями мені пощастило зустріти людину зі Сховища. Це <Alias=Player>. Співдружність — новий світ для цієї людини. Якими постають наші здобутки в <Alias.PronounPos=Player> очах? Чи справді Даймонд-Сіті — той «Великий зелений самоцвіт», яким ми його називаємо?"
ORDINARY = "Спершу варто дізнатися, хто ж <Alias=Player> і звідки <Alias.Pronoun=Player> родом. Я розпитую <Alias.PronounObj=Player> про час у Сховищі. У відповідь <Alias.Pronoun=Player> запевняє мене, що <Alias.PronounPos=Player> життя там було звичайним. Але що у Сховищі вважали звичайним? За герметичними дверима «Волт-Тек» мав вціліти уламок старого світу. Життя, яким воно було до бомб."
NEXT_2 = "Далі в частині 2."
FROZEN = "Спершу варто дізнатися, хто ж <Alias=Player> і звідки <Alias.Pronoun=Player> родом. На мій подив, <Alias.Pronoun=Player> мало що може розповісти про Сховище. Усе, що бачили <Alias.PronounPos=Player> очі, — замерзле скло. Тільки його <Alias.Pronoun=Player> й бачить у спогадах. День у день. Понад двісті років. Саме так: <alias=player> — людина зі Сховища ще з довоєнних часів. Там <Alias.Pronoun=Player> перебуває від самого початку. І поки <Alias.Pronoun=Player> спить у кріокапсулі, минають усі ці роки <Alias.PronounPos=Player> життя."
GUINEA_PIGS = "Спершу варто дізнатися, хто ж <Alias=Player> і звідки <Alias.Pronoun=Player> родом. На початку розмови <Alias.Pronoun=Player> жартує, що <Alias.PronounPos=Player> сусідками у Сховищі була тисяча морських свинок: «А потім вони стали… хижими». Звісно, я знаю, що за герметичними дверима «Волт-Тек» мав уціліти уламок старого світу. Життя, яким воно було до бомб."
PREVIOUS_1 = "Продовження частини 1."
QUESTION = "Що ж каже <Alias=Player> про свою першу зустріч із Даймонд-Сіті?"
HOPE_REPLY = "«Знаєте, коли бачиш, як усі тут виживають і наново відбудовують світ… Це дає мені надію»."
HOPE_COMMENT = "Надія. Коли востаннє про неї в нашому місті говорив хтось, окрім політиків, що сиплють порожніми обіцянками біля Стіни перед виборами? Цинізм нашого дивного світу ще не здолав <Alias.PronounObj=Player>."
HOPE_SHAUN = "Це вражає ще більше, коли знаєш, чому <Alias.Pronoun=Player> тут. <Alias=Player> має сина. Шон. Здавалося б, у Сховищі вони були в безпеці. Але хтось увірвався туди й викрав малого. І тепер заради нього людина зі Сховища ризикує всім, блукаючи нашим дивним і непривітним світом у пошуках викрадачів."
RUMORS = "У Даймонд-Сіті кожне зникнення породжує чутки й перешіптування. Ми винувато відводимо очі від рідних зниклої людини й дякуємо Стіні, що цього разу біда оминула нас. У Співдружності можна загинути з мільйона причин. То навіщо перейматися викраденнями?"
WHY = "Справді, навіщо?"
NEXT_3 = "Далі в частині 3."
JOKE_REPLY = "«Мені так весело все підривати, що ніколи про таке думати»."
JOKE_COMMENT = "Мушу зауважити: під час нашої розмови <Alias=Player> нічого не підриває. Може, <Alias.Pronoun=Player> має на увазі насильство, з яким так часто стикаєшся за Стіною, у небезпечних куточках Співдружності. Дивно, що <Alias.PronounPos=Player> перша реакція на побачені там жахи — жарт."
SHAUN = "<Alias=Player> має сина. Шон. Здавалося б, у Сховищі вони були в безпеці. Але хтось увірвався туди й викрав малого. І тепер заради нього людина зі Сховища ризикує всім, блукаючи нашим дивним і непривітним світом у пошуках викрадачів."
ANGER_REPLY = "«Живете в іржавих халупах, убиваєте одне одного, а вже як у вас смердить…»"
ANGER_COMMENT = "Боляче таке чути. Бомби знищили майже все, а ми відбудовували світ без затишку й безпеки старих Сховищ. Хоч як зверхньо говорить <Alias=Player>, згадаймо, звідки <Alias.Pronoun=Player> родом і яке враження ми справляємо. Варто вислухати <Alias.PronounObj=Player>."
ANGER_SHAUN = "А може, за цим гнівом <Alias.Pronoun=Player> ховає біль утрати. <Alias=Player> має сина. Шон. Здавалося б, у Сховищі вони були в безпеці. Але хтось увірвався туди й викрав малого. І тепер заради нього людина зі Сховища ризикує всім, блукаючи нашим дивним і непривітним світом у пошуках викрадачів."
PREVIOUS_2 = "Продовження частини 2."
MISSING = "Легко ставитися до зникнень із цинізмом. Ми так давно знаємо про Інститут і так мало про нього відаємо. Людей викрадає не лише Інститут. Але щоразу, коли за цим стоїть саме він, ми безсилі щось удіяти. От і звикли вважати, що для всіх викрадених надії немає."
NEIGHBORS = "Але близькі, друзі й сусіди, які, можливо, більше ніколи не побачать рідного обличчя, не можуть просто відвернутися. Вони живуть із цією втратою, хоч би як інші радили їм усе забути й жити далі."
STATEMENT = "На моє прохання <alias=Player> звертається до Даймонд-Сіті. Хочеться почути від людини з-поза наших стін, що означає втратити когось із близьких і як жити з такою втратою. Може, так мали б почуватися й ми. Може, ми вже забули, як по-людськи відгукнутися на чуже горе."
JUSTICE = "<Alias.PronounCap=Player> відповідає: «Знайдіть винних і змусьте їх заплатити. От і все»."
END = "КІНЕЦЬ"
ONE_DAY = "<Alias.PronounCap=Player> відповідає: «Живіть день за днем. Просто йдіть далі. Це все, що в наших силах»."
HOPE_STATEMENT = "На моє прохання <alias=Player> звертається до Даймонд-Сіті. Хочеться почути від людини з-поза наших стін, що означає втратити когось із близьких і що <Alias.Pronoun=Player> відчуває. Може, так мали б почуватися й ми. Може, ми вже забули, як по-людськи відгукнутися на чуже горе."
KEEP_HOPE = "<Alias.PronounCap=Player> відповідає: «Хоч як хочеться опустити руки, не здавайтеся. Треба сподіватися, що знову побачиш рідних. Або хоча б дізнаєшся правду»."

# The book and terminal select the same interview response.
ARTICLES = {}
paragraphs = (CITY, VISITOR, ORDINARY, NEXT_2)
ARTICLES[(0xA0784, "BOOK", "DESC", ".dlstrings", 0x2CC48)] = ("Погляд зі Сховища", "Частина 1", "Авторка", "Пайпер Райт", *paragraphs)
ARTICLES[(0x1C0E5A, "TERM", "UNAM", ".strings", 0x30E47)] = paragraphs
paragraphs = (CITY, VISITOR, FROZEN, NEXT_2)
ARTICLES[(0xA0783, "BOOK", "DESC", ".dlstrings", 0x2CC31)] = ("Погляд зі Сховища", "Частина 1", "Авторка", "Пайпер Райт", *paragraphs)
ARTICLES[(0x1C0E5A, "TERM", "UNAM", ".strings", 0x310C6)] = paragraphs
paragraphs = (CITY, VISITOR, GUINEA_PIGS, NEXT_2)
ARTICLES[(0xA0785, "BOOK", "DESC", ".dlstrings", 0x2CCB5)] = ("Погляд зі Сховища", "Частина 1", "Авторка", "Пайпер Райт", *paragraphs)
ARTICLES[(0x1C0E5A, "TERM", "UNAM", ".strings", 0x3102B)] = paragraphs
paragraphs = (PREVIOUS_1, QUESTION, HOPE_REPLY, HOPE_COMMENT, HOPE_SHAUN, RUMORS, WHY, NEXT_3)
ARTICLES[(0xA0786, "BOOK", "DESC", ".dlstrings", 0x2C61D)] = ("Погляд зі Сховища", "Частина 2", "Авторка", "Пайпер Райт", *paragraphs)
ARTICLES[(0x1C0E5A, "TERM", "UNAM", ".strings", 0x30FE2)] = paragraphs
paragraphs = (PREVIOUS_1, QUESTION, JOKE_REPLY, JOKE_COMMENT, SHAUN, RUMORS, WHY, NEXT_3)
ARTICLES[(0xA0788, "BOOK", "DESC", ".dlstrings", 0x2C692)] = ("Погляд зі Сховища", "Частина 2", "Авторка", "Пайпер Райт", *paragraphs)
ARTICLES[(0x1C0E5A, "TERM", "UNAM", ".strings", 0x30FA5)] = paragraphs
paragraphs = (PREVIOUS_1, QUESTION, ANGER_REPLY, ANGER_COMMENT, ANGER_SHAUN, RUMORS, WHY, NEXT_3)
ARTICLES[(0xA0787, "BOOK", "DESC", ".dlstrings", 0x2CA42)] = ("Погляд зі Сховища", "Частина 2", "Авторка", "Пайпер Райт", *paragraphs)
ARTICLES[(0x1C0E5A, "TERM", "UNAM", ".strings", 0x310FE)] = paragraphs
paragraphs = (PREVIOUS_2, MISSING, NEIGHBORS, STATEMENT, JUSTICE, END)
ARTICLES[(0xA4752, "BOOK", "DESC", ".dlstrings", 0x2CD3B)] = ("Погляд зі Сховища", "Частина 3", "Авторка", "Пайпер Райт", *paragraphs)
ARTICLES[(0x1C0E5A, "TERM", "UNAM", ".strings", 0x30E98)] = paragraphs
paragraphs = (PREVIOUS_2, MISSING, NEIGHBORS, STATEMENT, ONE_DAY, END)
ARTICLES[(0xA4753, "BOOK", "DESC", ".dlstrings", 0x2CCC9)] = ("Погляд зі Сховища", "Частина 3", "Авторка", "Пайпер Райт", *paragraphs)
ARTICLES[(0x1C0E5A, "TERM", "UNAM", ".strings", 0x30F57)] = paragraphs
paragraphs = (PREVIOUS_2, MISSING, NEIGHBORS, HOPE_STATEMENT, KEEP_HOPE, END)
ARTICLES[(0xA4751, "BOOK", "DESC", ".dlstrings", 0x2C7DC)] = ("Погляд зі Сховища", "Частина 3", "Авторка", "Пайпер Райт", *paragraphs)
ARTICLES[(0x1C0E5A, "TERM", "UNAM", ".strings", 0x30F69)] = paragraphs

def render_article(source, paragraphs):
    # Preserve each stock line ending, page break and style boundary. Alias tokens
    # belong to the prose and are independently checked against the source.
    parts = re.split(r'(<(?!alias)[^<>\r\n]+>|\[pagebreak\]|\r\n|\r|\n)', source, flags=re.I)
    prose = [i for i in range(0, len(parts), 2) if parts[i].strip()]
    for i, translation in zip(prose, paragraphs, strict=True):
        parts[i] = translation
    return ''.join(parts)

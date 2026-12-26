# Фаза 4.3.2 · Vault-Tec Workshop, приватний кандидат Steam

[English](phase432.md) · [Перевірка Contraptions](phase43.uk.md)

Нова ціль workshop03 створює F4UAVaultTec.esp і F4UAVaultTec - Main.ba2.
Інвентар охоплює 1332 ID STRINGS, 72 DLSTRINGS та 915 ILSTRINGS.
У разі відсутньої прив'язки, проблеми формату чи відкладеного CELL архів
зберігає оригінал англійською. INFO, DIAL, QUST, вкладені форми та VMAD
залишаються поза ESP. Озвучка, скрипти, інтерфейс і шрифти не додаються.
Показ перекладу залежить від переможного запису. Автоматичний патч сумісності
не створюється.

## Перевірка FLST 0024A046

За локальним звітом для 3f50e89 пройшли 135 тестів, 16 негативних сценаріїв
і 8 запусків CK. Звірено 2319 ID та 915 реплік. xEdit виявив успадковане
перекриття меню. Fallout4.esm і F4UABase.esp мають нуль LNAM, Vault-Tec має
десять. Ігровий вплив ще не перевірено. Перехід до Automatron відкладено.

Збережіть контроль без патча. Для нових SOLO та COMBINED перед обчисленням
$path додайте до параметрів збірки наведені нижче рядки. Для плану і збірки
використовуйте однакові параметри та новий plan_sha256.

```powershell
$opts += @('--vault-compat')
$tag += '-compat'
```

F4UAVaultTecCompat.esp має йти одразу після F4UAVaultTec.esp і перед
F4UAWastelandCompat.esp за його наявності. Єдиний запис отримує FULL
з перевіреного базового ESP. Порядок MAST зберігає індекси оригінального
DLC, а vault_compat.ordered_links містить власника й ID кожної цілі.
Звірте назву, усі десять посилань за порядком і фактичного переможця
в xEdit. Обидва старі артефакти мають зберегти хеші. Порівняйте меню
з патчем і без нього на окремих копіях того самого сейву з відкритим
будівництвом у Сховищі 88. Окремо перевірте два LCTN і 49 реплік без
прямого збігу з файлами озвучення. Звітуйте про фактичну вибірку.

## Команди


Використовуйте повний перевірений аудит, F4UA.7z, Steam Data, базовий ESP
0.6.6 та спостережений JSON-масив офіційних master із F4UABase.esp останнім.
Для двох планів використовуйте той самий базовий профіль. Задайте шляхи
в змінних нижче. Для COMBINED розкоментуйте обидва рядки. Каталог Wasteland
містить три перевірені артефакти D, каталог Contraptions — два файли з
6c3865f. Їхні хеші перевіряються. Для повторів обирайте нові назви.

```powershell
$opts = @('--module','workshop03','--data',$data,'--archive',$archive,
          '--audit',$audit,'--base-esp',$baseEsp,'--profile',$profile)
$tag = 'vt-solo'
# $opts += @('--wasteland',$verifiedD,'--contraptions',$verifiedContraptions)
# $tag = 'vt-combined'
New-Item -ItemType Directory -Force build/phase4 | Out-Null
$path = "build/phase4/$tag.json"
if (Test-Path $path) { throw 'Choose a fresh tag' }
python -m tools.phase43 plan @opts | Set-Content -Encoding utf8 $path
if ($LASTEXITCODE) { throw 'plan failed' }
$plan = Get-Content -Raw $path | ConvertFrom-Json
$plan.table_sizes
$plan.dialogue_counts
$plan.overlaps
$plan.candidate_order
```

**Review before approval / Перегляньте перед погодженням**

```powershell
foreach ($suffix in @('one','two')) {
    python -m tools.phase43 build @opts --approve-plan $plan.plan_sha256 --run "$tag-$suffix"
    if ($LASTEXITCODE) { throw 'build failed' }
    Get-ChildItem "build/phase4/workshop03-$tag-$suffix" -File | Get-FileHash -Algorithm SHA256
}
```

Перевірте dialogue_review (рядок на кожен ID ILSTRINGS із нулем чи кількома
прив'язками INFO.NAM1), quest_and_topic_fields (зокрема INFO.RNAM, DIAL,
QUST), record_review та overlaps. source_form задано відносно файлу.
Зіставляйте form_owner і object_id з фактичним порядком у грі. Прогноз
winner звірте в xEdit. Рахуйте повторні репліки окремо від унікальних ID.
Зіставте дві збірки кожного плану. Перевірте відмову з хешем іншого плану.
Дослідіть відмінності між профілями.

Двічі порівняйте CK з відповідним контролем, перевірте нові InitItem та
невирішені посилання в xEdit і FO4Dump. Звірте фактичний порядок після CK
та часові мітки ізольованих копій. Порівняйте базу, ESP окремо, ESP з BA2.
Далі порівняйте перевірену E та E з Vault-Tec перед Compat. Для кожного
варіанта повністю перезапускайте гру з комплектом CSG/CDX та одноразовими
сейвами. Перевірте архівні рядки, англійську озвучку з українськими
субтитрами, різні відповіді з одного сейву, оновлення журналу, будівництво
у Сховищі 88, виробництво, клітки й неон. Зазначте недоступні приклади.
Виходьте через головне меню й перевірте хеші після відновлення. Без релізу,
висновків про консолі чи встановлення в робочий профіль.

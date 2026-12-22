# TwaiKs

Один мод для **RimWorld 1.7 (Hardcore SK)**: несколько мелких правок под одной
крышей. Каждая правка - отдельная функция со своим переключателем в
**Options → Mod options → TwaiKs**. Функция, чья зависимость не установлена,
остаётся недоступной и не делает ничего: никаких красных ошибок и сломанного
списка модов.

`packageId`: `twai.tweaks`. **Harmony обязателен.**

## Установка

1. На странице репозитория нажать **Code → Download ZIP**.
2. Распаковать архив: внутри лежит одна папка вида `TwaiKs-main`.
3. Переименовать её в `TwaiKs` и положить в папку `Mods` игры
   (`…\steamapps\common\RimWorld\Mods`).
4. Включить в списке модов. Мод должен стоять **после** HSK и после модов, от
   которых зависят его функции (Odyssey, Vile's Wood You Please,
   HMC Nobility Expanded).

Отключать мод или отдельные функции можно в любой момент: сейв не ломается,
дефы задним числом не удаляются.

## Функции

| Функция | Требует | Что делает |
|---|---|---|
| `nobility` | HMC Nobility Expanded + Royalty | двенадцать карт одежды сведены в три набора, двадцать случайных оружейных карт - в четыре с выбором конкретного оружия, десять семенных карт - в одну; плюс сбалансированная пара брони и (с Biotech) три сангвофагские привилегии за шкалой одобрения |
| `nightgrass` | Odyssey | ночная трава Светолесья режется на сено, как обычная трава: 3 сена с выросшего растения |
| `massgrave` | Core SK / Hardcore SK | тела в братской могиле перестают гнить, а их одежда - портиться |
| `willowgill` | Odyssey + Vile's Wood You Please | светолесный гриб режется на ивовые брёвна - ровно столько, сколько даёт ива |
| `rivenplywood` | Vile's Wood You Please | рецепт фанеры из колотых досок 1:1, та же работа и те же количества, что у рецепта «фанера из плашек», на всех верстаках, где он есть |

### Подробнее

**nobility.** Одежда: `basic` (Acolyte), `advanced` (Knight), `elite` (Legatus).
Оружие: развлечение (Acolyte), охота и самооборона (Knight), война (Baron),
футуристическое (Count) - в каждой карте список конкретных стволов, выбор при
использовании. Семена - одна карта на все 53 вида (SeedsPlease; с HMC Biomes и
Ideology добавляются их семена). С Biotech: привилегии «сделать сангвофага»,
«пара порабощённых бойцов» и «боевой гипноз на три дня», все - за собственной
шкалой одобрения сангвофагов на отдельной вкладке **Sanguophages**, плюс
жертвенный ритуал (Ideology). Балансная пара брони и её улучшенная версия
ложатся в Armor-наборы. Подробные таблицы (титулы, очки, интервалы) - в
[About/About.xml](About/About.xml) и в истории коммитов.

**massgrave.** Братская могила Core SK продолжает тикать содержимым, поэтому
трупы в ней гниют. Два Harmony-префикса выключают это: гниение останавливается,
а одежда на трупе не портится. Мод распознаёт могилу по имени дефа и
`thingClass`, поэтому не зависит от сборки `MassGraves.dll`.

**willowgill.** У гриба в Odyssey нет полей сбора, поэтому срез не даёт ничего.
Функция выдаёт ему ровно те поля, что несёт `Plant_TreeWillow` (ивовое бревно,
20 штук, сбор с роста 0.40, без шанса неудачи) и тег `Wood` - именно этот тег
делает гриб доступным для приказа **Рубить дерево**.

**rivenplywood.** В Vile's Wood You Please ванильное «бревно» называется
колотыми досками, а «доски» - фанерой. Рецепты `SawPlanks_Plywood_Planks` и
`MillPlanks_Plywood_Planks` клонируются на колотые доски (500 работы, 15→15 и
30→30, Crafting 3) и дописываются в список рецептов тех верстаков, где есть
исходный рецепт (`TableSawmillHand`, `TableSawmillElectric`). При выключении
функции уже поставленные биллы могут ссылаться на исчезнувший рецепт - об этом
предупреждает окно настроек.

## Требования

- RimWorld 1.7 (мод собран и проверен на Hardcore SK 1.7 Alpha).
- Harmony (обязателен).
- Для отдельных функций: HMC Nobility Expanded, Royalty, Odyssey, Core SK,
  Vile's Wood You Please, SeedsPlease, Biotech, Ideology, HMC Biomes,
  VFE Empire (чем богаче список, тем больше функций доступно).

## Английский

TwaiKs is one RimWorld 1.7 mod that keeps several small tweaks under one roof.
Every tweak is a feature with its own switch in **Options → Mod options → TwaiKs**;
a feature whose required mods are missing stays unavailable and does nothing.
Download the ZIP, rename `TwaiKs-main` to `TwaiKs`, drop it into `Mods`, enable it
after HSK. Harmony is required. Disabling the mod or a single feature is save-safe.

## Сборка из исходников

- `Source/` - C# (`core`, `nobility`, `massgrave`), компилируется `Tools/build.ps1`
  (Roslyn из .NET SDK, ссылки берутся из установленной игры). Для сборки нужен
  HMC Nobility Expanded как compile-time ссылка: по умолчанию скрипт ищет его в
  `..\mod\1.6\Assemblies\`, путь можно задать через `-BaseModPath`.
- `Tools/gen_patch.py` перегенерирует `Features/`, `LoadFolders.xml` и
  `About/About.xml`.
- `Tools/verify_patch.py` прогоняет 700+ проверок сгенерированных патчей (сценарии
  «включено / выключено / без базового мода»).
- `Tools/deploy.ps1` копирует игровые папки в `Mods\TwaiKs` установленной игры.

## Лицензия

MIT для кода и документации, CC BY-SA 4.0 для оригинального контента (тексты,
изображения). Полные тексты - в [LICENSE](LICENSE).

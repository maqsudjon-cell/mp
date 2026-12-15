"""Write the page data for maqsudjon.com/dub (script, cast, line timings) from scenes.json.

Usage: python3 -I make_data.py <project> <scenes.json> <out.js>
  gump  -> dub/data.js        (scenes.json from web_export.py, videos S1..S4)
  robot -> dub/data-robot.js  (scenes.json from DUB_PROJECT=robot web_export.py, videos R1..R3)
  panda -> dub/data-panda.js  (scenes.json from DUB_PROJECT=panda web_export.py, videos P1..P4)
  rick  -> dub/data-rick.js   (scenes.json from DUB_PROJECT=rick web_export.py, videos M1..M3)
Times are seconds in the scene videos. Change a project's CAST here to move lines between people;
recorded takes stay attached to their line ids. Takes of a project with a "prefix" are stored as prefix + id
(robot "1.01" is "R1.01", panda "1.01" is "P1.01", rick "1.01" is "M1.01" in the API), so line ids of the
projects never meet.
"""
import json, sys

API = "https://aifu-dub.maqsudjon-polatov.workers.dev"
MAQSUDJON, MUBINA, JASMINA, JAVOHIR, OMINA = "#8ab8ff", "#62d3a6", "#ff8ab8", "#f2b862", "#c7a4ff"
JAMSHID = "#b6e35c"

PROJECTS = {
    "gump": dict(
        version=1, option=1, kind="film", title="Forrest Gump", edition="AIFU Edition", icon="feather.svg", prefix="",
        roles={
            "F": "Forrest", "Y": "Young Forrest", "J": "Jenny", "D": "Bus driver",
            "B1": "Boy 1", "B2": "Boy 2", "B3": "Boy 3",
            "K1": "Bully 1", "K2": "Bully 2", "K3": "Bully 3", "U": "Bubba",
        },
        cast=[
            {"name": "Maqsudjon", "color": MAQSUDJON, "roles": ["F"], "about": "Forrest: hikoyachi (katta Forrest)"},
            {"name": "Mubina", "color": MUBINA, "roles": ["Y"], "about": "Yosh Forrest"},
            {"name": "Jasmina", "color": JASMINA, "roles": ["J", "D"], "about": "Jenny + avtobus haydovchisi"},
            {"name": "Javohir", "color": JAVOHIR, "roles": ["U", "B1", "B2", "B3", "K1", "K2", "K3"],
             "about": "Bubba + yomon bolalar"},
        ],
        about="Forrest AIFUga o‘qishga kiradi: ingliz tili, do‘stlik va qochib qutulish haqida.",
        tips=[],
        final=[
            "Mashq videosidagi kartochkalar (“1/4 Skameyka”, “Bonus: Bubba”) va rangli yozuvlar faqat mashq uchun edi. Yakuniy videoda ular bo‘lmaydi.",
            "To‘rt sahna bitta film bo‘lib ketadi: orada silliq o‘tish, filmning musiqasi va shovqinlari qoladi, gapirgan ovozlar faqat bizniki.",
            "Bubba qismi skameykadagi hikoyaning davomi bo‘lib, alohida “bonus” yozuvisiz keladi.",
            "Boshida qisqa nom, oxirida titrlar (rollar va ismlarimiz).",
            "1080p, ikki xil: subtitrsiz va inglizcha subtitr bilan.",
        ],
    ),
    "robot": dict(
        version=1, option=2, kind="multfilm", title="The Wild Robot", edition="AIFU Edition", icon="leaf.svg", prefix="R",
        roles={
            "R": "Roz", "P": "Pinktail", "F": "Fink", "B": "Brightbill",
            "K1": "Possum kid 1", "K2": "Possum kid 2",
            "W1": "Weasel 1", "W2": "Weasel 2", "W3": "Weasel 3",
            "V": "Beaver", "S": "Squirrel", "A1": "Animal 1", "A2": "Animal 2",
        },
        cast=[
            {"name": "Maqsudjon", "color": MAQSUDJON, "roles": ["F", "K2", "W2", "A2"],
             "about": "Fink (tulki) + possum bolasi va o‘rmon hayvonlari"},
            {"name": "Mubina", "color": MUBINA, "roles": ["P", "W3"], "about": "Pinktail (ona possum) + bitta o‘rmon hayvoni"},
            {"name": "Jasmina", "color": JASMINA, "roles": ["R"], "about": "Roz: robot ustoz (bosh rol)"},
            {"name": "Javohir", "color": JAVOHIR, "roles": ["B", "K1", "W1", "V", "S", "A1"],
             "about": "Brightbill (g‘ozcha) + possum bolasi va o‘rmon hayvonlari"},
        ],
        about="Roz orolga ingliz tili o‘qituvchisi bo‘lib keladi: hayvonlar undan qochadi, possum bolalari “kasal” bo‘lib oladi, birinchi o‘quvchisiga ism qo‘yiladi.",
        tips=["Rozning og‘zi yo‘q: uning hamma gaplari “ovoz ortda”. Robotdek tekis, aniq va sal sekin gapiring."],
        final=[
            "Mashq videosidagi kartochkalar (“1/3 Til to‘sig‘i”) va rangli yozuvlar faqat mashq uchun edi. Yakuniy videoda ular bo‘lmaydi.",
            "Uch sahna bitta multfilm bo‘lib ketadi: orada silliq o‘tish, multfilmning musiqasi va shovqinlari qoladi, gapirgan ovozlar faqat bizniki.",
            "Boshida qisqa nom, oxirida titrlar (rollar va ismlarimiz).",
            "1080p, ikki xil: subtitrsiz va inglizcha subtitr bilan.",
        ],
    ),
    "panda": dict(
        version=1, option=3, kind="multfilm", title="Kung Fu Panda", edition="AIFU Edition", icon="peach.svg", prefix="P",
        roles={
            "P": "Po", "S": "Shifu", "L": "Tai Lung", "T": "Tigress", "V": "Viper", "MA": "Mantis", "C": "Crane",
            "D": "Mr. Ping", "O": "Oogway", "MO": "Monkey",
        },
        cast=[
            {"name": "Maqsudjon", "color": MAQSUDJON, "roles": ["P"], "about": "Po: panda (bosh rol)"},
            {"name": "Mubina", "color": MUBINA, "roles": ["V", "MA", "C"], "about": "Viper (ilon) + Mantis va Crane"},
            {"name": "Jasmina", "color": JASMINA, "roles": ["T"], "about": "Tigress (yo‘lbars): beshlikning boshlig‘i"},
            {"name": "Javohir", "color": JAVOHIR, "roles": ["S", "L"], "about": "Shifu (qattiqqo‘l ustoz) + Tai Lung"},
            {"name": "Omina", "color": OMINA, "roles": ["O", "D", "MO"],
             "about": "Oogway (dono rektor) + Mr. Ping (Poning dadasi) va Monkey"},
        ],
        about="Po lag‘mon pishirishni emas, ingliz tilini orzu qiladi. Oogway uni “Dragon Warrior” qilib tanlaydi, Shifu esa rozi emas. Oxirida “javoblar kaliti” bo‘sh chiqadi: butun sir mashqda.",
        tips=[
            "Tai Lung afsonasini beshlik navbatma-navbat aytib beradi (Tigress, Monkey, Viper). Bu gaplar “ovoz ortda”: shoshilmay, ertak aytgandek gapiring.",
            "Poning qichqiriqlari (“Aaah!”, “Nope!”) ham rol: ularni baland va quvnoq yozing.",
        ],
        final=[
            "Mashq videosidagi kartochkalar (“1/4 Tanlov”) va rangli yozuvlar faqat mashq uchun edi. Yakuniy videoda ular bo‘lmaydi.",
            "To‘rt sahna bitta multfilm bo‘lib ketadi: orada silliq o‘tish, multfilmning musiqasi va shovqinlari qoladi, gapirgan ovozlar faqat bizniki.",
            "Boshida qisqa nom, oxirida titrlar (rollar va ismlarimiz).",
            "1080p, ikki xil: subtitrsiz va inglizcha subtitr bilan.",
        ],
    ),
    "rick": dict(
        version=1, option=4, kind="multserial", title="Rick and Morty", edition="AIFU Edition", icon="portal.svg", prefix="M",
        roles={
            "R": "Rick", "MO": "Morty", "J": "Jerry", "B": "Beth", "S": "Summer",
            "X1": "Mr. Meeseeks", "X2": "Mr. Meeseeks", "X3": "Mr. Meeseeks", "PR": "Principal", "W": "Waiter",
        },
        cast=[
            {"name": "Maqsudjon", "color": MAQSUDJON, "roles": ["R"], "about": "Rick: daho bobo (bosh rol)"},
            {"name": "Mubina", "color": MUBINA, "roles": ["S", "X3"], "about": "Summer + Beth va Jerryning Meeseekslari"},
            {"name": "Jasmina", "color": JASMINA, "roles": ["B", "X2"], "about": "Beth (ona) + Summerning Meeseeksi va uydagi bir Meeseeks"},
            {"name": "Javohir", "color": JAVOHIR, "roles": ["MO", "X1"],
             "about": "Morty + Rickning Meeseeksi va yordamga kelgan Meeseeks"},
            {"name": "Jamshid", "color": JAMSHID, "roles": ["J", "PR", "W"], "about": "Jerry (ota) + direktor va ofitsiant"},
        ],
        about="Ertaga oilaviy speaking imtihoni. Rick oilaga “Meeseeks qutisi”ni beradi: bitta ishni bajarib, g‘oyib "
              "bo‘ladigan ingliz tili ustozi. Imtihon kuni esa Rick undan qochish uchun tuzlangan bodringga aylanib oladi.",
        tips=[
            "Meeseekslar doim juda quvnoq va baland ovozda gapiradi. Jerry bilan dars cho‘zilgan sari ular charchab, "
            "asabiylashadi: shu o‘zgarishni ovozda ko‘rsating.",
            "Bitta odam bir nechta Meeseeksni gapiradi: subtitr va ssenariydagi rang kimning gapi ekanini ko‘rsatadi.",
            "Jerry “thirty-three”ni to‘g‘ri, “tirty-tree” va “Tree!”ni esa ataylab xato aytadi: u “th”ni ayta olmaydi.",
            "Rick bodring bo‘lganda ham tez, o‘ziga ishongan holda va sal masxara bilan gapiradi.",
        ],
        final=[
            "Mashq videosidagi kartochkalar (“1/3 Kechki ovqat”) va rangli yozuvlar faqat mashq uchun edi. Yakuniy videoda ular bo‘lmaydi.",
            "Uch sahna bitta multfilm bo‘lib ketadi: orada silliq o‘tish, multserialning musiqasi va shovqinlari qoladi, gapirgan ovozlar faqat bizniki.",
            "Boshida qisqa nom, oxirida titrlar (rollar va ismlarimiz).",
            "1080p, ikki xil: subtitrsiz va inglizcha subtitr bilan.",
        ],
    ),
}

pid, src_path, out_path = sys.argv[1], sys.argv[2], sys.argv[3]
P = PROJECTS[pid]
src = json.load(open(src_path, encoding="utf-8"))
owner = {r: c["name"] for c in P["cast"] for r in c["roles"]}
for sc in src["scenes"]:
    for ln in sc["lines"]:
        assert ln["role"] in owner, ln
        assert ln["role"] in P["roles"], ln
data = dict(id=pid, api=API, **P, scenes=src["scenes"])
with open(out_path, "w", encoding="utf-8") as f:
    f.write("/* generated by _dub/tools/make_data.py, do not edit by hand */\n")
    f.write("window.DUB_PROJECTS = window.DUB_PROJECTS || {};\n")
    f.write(f"window.DUB_PROJECTS.{pid} = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n")
print(pid, "lines:", sum(len(s["lines"]) for s in src["scenes"]),
      {c["name"]: sum(1 for s in src["scenes"] for l in s["lines"] if owner[l["role"]] == c["name"]) for c in P["cast"]})

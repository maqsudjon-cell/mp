"""The Wild Robot: AIFU Edition. Project data for build.py and web_export.py (DUB_PROJECT=robot).

An original parody script fitted to three official clips (sources and in/out points: _dub/HANDOFF.md).
Roz is a robot English teacher on the island, the possum kids fake being sick to skip a test,
and Fink helps her name her first student.
Line: (cue, role, vo, text, [(src_start, src_end, chunk_text or None[, vo]), ...]); times are seconds in the source clip.
vo=1: no lips to match (off screen or far away; Roz has no mouth, so all her lines are vo=1).
Lines and their spans run in time order, except where a line is cut by another (2.26 inside 2.25).
"""
import math
from PIL import Image, ImageDraw

# role: (name on the rehearsal video, colour of the person who voices it; the cast is in make_data.py)
JASMINA, MUBINA, MAQSUDJON, JAVOHIR = "#ff8ab8", "#62d3a6", "#8ab8ff", "#f2b862"
ROLE = {
    "R": ("ROZ", JASMINA), "P": ("PINKTAIL", MUBINA), "F": ("FINK", MAQSUDJON), "B": ("BRIGHTBILL", JAVOHIR),
    "K1": ("POSSUM KID 1", JAVOHIR), "K2": ("POSSUM KID 2", MAQSUDJON),
    "W1": ("WEASEL 1", JAVOHIR), "W2": ("WEASEL 2", MAQSUDJON), "W3": ("WEASEL 3", MUBINA),
    "V": ("BEAVER", JAVOHIR), "S": ("SQUIRREL", JAVOHIR),
    "A1": ("ANIMAL 1", JAVOHIR), "A2": ("ANIMAL 2", MAQSUDJON),
}

SCENES = [
 dict(key="r1", n="1", title="Til to‘sig‘i", en="Language barrier", tag="1 / 3 · TIL TO‘SIG‘I",
      src="EJHR3fDhHJ8.mp4", crop="1892:804:14:138",
      segs=[(40.5, 71.0), (139.5, 251.2)], xfade=[0.0, 0.5], fin=0.6, fout=1.0,
      roles=["R", "W1", "S"],
      lines=[
  ("1.01", "R", 1, "Excuse me! Free English lessons! Pronunciation... Grammar... IELTS essays?",
     [(41.06, 44.16, "Excuse me! Free English lessons!"), (44.16, 45.12, "Pronunciation..."),
      (45.72, 46.30, "Grammar..."), (48.44, 49.90, "IELTS essays?")]),
  ("1.02", "R", 1, "Good morning, class! Who wants a free English lesson? ...Absent, then.",
     [(55.12, 58.86, "Good morning, class! Who wants a free English lesson?"), (59.90, 60.84, "...Absent, then.")]),
  ("1.03", "R", 1, "Here's a sticker: “Good job!” Scan it for a free mock test, and—",
     [(61.84, 63.38, "Here's a sticker: “Good job!”"), (64.14, 66.30, "Scan it for a free mock test, and—")]),
  ("1.04", "R", 1, "Error. Your language is not in my textbook. Do not panic, little student. ROZZUM 7134 will learn it before your next exam.",
     [(141.08, 144.46, "Error. Your language is not in my textbook."), (145.40, 147.48, "Do not panic, little student."),
      (147.48, 151.74, "ROZZUM 7134 will learn it before your next exam.")]),
  ("1.05", "R", 1, "Activating slang-learning mode.", [(157.76, 159.60, None)]),
  ("1.06", "R", 1, "Collecting student English... Slang... memes... Uzbek accent... Ninety-nine percent... Done.",
     [(164.80, 168.30, "Collecting student English..."), (169.40, 173.20, "Slang... memes... Uzbek accent..."),
      (175.20, 178.60, "Ninety-nine percent... Done.")]),
  ("1.07", "W1", 0, "Hey, look at this! Guys! The teacher is broken!",
     [(179.28, 180.70, "Hey, look at this!"), (182.40, 184.24, "Guys! The teacher is broken!")]),
  ("1.08", "W2", 0, "Move, move! Oh! Which teacher? The grammar one?", [(184.26, 187.08, None)]),
  ("1.09", "W3", 0, "Strict or not strict?", [(187.26, 188.16, None)]),
  ("1.10", "W1", 0, "Smells like coffee.", [(188.80, 189.58, None)]),
  ("1.11", "W2", 0, "Tastes like grammar!", [(190.50, 191.46, None)]),
  ("1.12", "W3", 0, "Run! Attendance check! Go, go, go!",
     [(191.92, 193.24, "Run! Attendance check!"), (194.38, 195.44, "Go, go, go!")]),
  ("1.13", "V", 1, "Look! That thing failed my brother!",
     [(197.26, 197.76, "Look!"), (198.68, 200.42, "That thing failed my brother!")]),
  ("1.14", "A1", 1, "Oh no. It's gonna teach!", [(202.08, 203.50, None)]),
  ("1.15", "R", 1, "Thank you for waiting while I learned your slang. No cap. I am ROZZUM 7134, AIFU's new English teacher, here to fix your grammar, your spelling and your attitude.",
     [(203.60, 207.44, "Thank you for waiting while I learned your slang. No cap."),
      (208.26, 215.50, "I am ROZZUM 7134, AIFU's new English teacher, here to fix your grammar, your spelling and your attitude.")]),
  ("1.16", "S", 0, "Are you here to test us?", [(219.56, 222.46, None)]),
  ("1.17", "R", 1, "Negative. I am only here to give you homework, and—", [(222.94, 225.50, None)]),
  ("1.18", "S", 0, "Homework?!", [(225.56, 226.40, None)]),
  ("1.19", "A2", 1, "Is it... dead?", [(230.36, 231.16, None)]),
  ("1.20", "A1", 1, "Yes! No homework today!", [(231.16, 232.74, None)]),
  ("1.21", "A1", 1, "The teacher!", [(242.86, 243.76, None)]),
  ("1.22", "R", 1, "Lesson one: complete. Students: zero.", [(246.34, 250.02, None)]),
 ]),
 dict(key="r2", n="2", title="Yangi ustoz", en="The new teacher", tag="2 / 3 · YANGI USTOZ",
      src="_oyST-hoZNE.mp4", crop="1892:804:14:138",
      segs=[(22.3, 166.85)], fin=0.5, fout=0.4,
      roles=["P", "R", "K1"],
      lines=[
  ("2.01", "P", 0, "Great. I just wanted a quiet walk. Hey, little guy, where's your teacher?",
     [(22.90, 24.76, "Great. I just wanted a quiet walk."), (25.36, 26.98, "Hey, little guy, where's your teacher?")]),
  ("2.02", "K1", 1, "The teacher!", [(27.74, 28.22, None)]),
  ("2.03", "P", 0, "You've got to look sicker!", [(32.76, 34.40, None)]),
  ("2.04", "K2", 1, "My flu is still loading.", [(34.80, 36.50, None)]),
  ("2.05", "K1", 1, "What did you pick?", [(36.78, 37.18, None)]),
  ("2.06", "K2", 1, "Fever.", [(37.38, 37.92, None)]),
  ("2.07", "K1", 1, "Grandma's wedding.", [(38.22, 39.28, None)]),
  ("2.08", "K2", 1, "Bad Wi-Fi.", [(39.74, 40.50, None)]),
  ("2.09", "K1", 1, "Headache.", [(40.72, 41.00, None)]),
  ("2.10", "K2", 1, "Hey! I picked headache!", [(41.32, 41.72, "Hey!"), (42.12, 43.20, "I picked headache!")]),
  ("2.11", "P", 0, "You're all doing it wrong! What did I teach you? Sick students never explain why they're sick!",
     [(43.36, 44.74, "You're all doing it wrong!"), (45.22, 46.30, "What did I teach you?"),
      (46.66, 48.90, "Sick students never explain why they're sick!")]),
  ("2.12", "K1", 1, "Now she'll test us for real.", [(49.34, 50.58, None)]),
  ("2.13", "K2", 1, "Sorry, Mom.", [(51.12, 51.90, None)]),
  ("2.14", "K1", 1, "Sorry.", [(52.20, 52.48, None)]),
  ("2.15", "K2", 1, "Uh... why isn't she testing us?", [(53.72, 55.48, None)]),
  ("2.16", "P", 0, "Good question.", [(55.96, 56.52, None)]),
  ("2.17", "P", 0, "Okay, okay. Nobody panic. Uh... knock, knock? Anybody home? I'm Pinktail! Nice. Great. Hi. So... this little student belongs to you.",
     [(64.74, 68.22, "Okay, okay. Nobody panic."), (68.72, 72.96, "Uh... knock, knock? Anybody home? I'm Pinktail!"),
      (73.48, 77.98, "Nice. Great. Hi. So... this little student belongs to you.")]),
  ("2.18", "R", 1, "Negative. That student follows me everywhere, asks “why?” every five seconds, and ate my lesson plan.",
     [(78.66, 85.54, None)]),
  ("2.19", "P", 0, "Yep, that's freshmen. They follow the first teacher they see. That's you. Congrats! Looks like you're his English teacher now.",
     [(85.54, 87.12, "Yep, that's freshmen."), (87.64, 91.16, "They follow the first teacher they see. That's you."),
      (91.40, 95.28, "Congrats! Looks like you're his English teacher now.")]),
  ("2.20", "R", 1, "Error. “Teacher” is not in my settings.", [(95.82, 98.20, None)]),
  ("2.21", "P", 0, "Honey, nobody has that setting. We just wing it.", [(98.62, 101.28, None)]),
  ("2.22", "R", 1, "No contract, no class. I am returning to the factory.", [(101.64, 105.54, None)]),
  ("2.23", "P", 0, "Teaching him English? That's your contract now.", [(106.28, 109.26, None)]),
  ("2.24", "R", 1, "Contract accepted. Factory: postponed. A ROZZUM never skips a class.",
     [(110.94, 111.82, "Contract accepted."), (112.66, 113.68, "Factory: postponed."),
      (113.68, 116.68, "A ROZZUM never skips a class.")]),
  ("2.25", "P", 0, "Just one? Lucky you. I've got seven— Six. One just transferred. Full-time job. But teaching is fun. ...Mostly not.",
     [(117.08, 119.82, "Just one? Lucky you. I've got seven—"), (121.86, 124.52, "Six. One just transferred. Full-time job."),
      (125.08, 126.64, "But teaching is fun."), (128.58, 129.98, "...Mostly not.")]),
  ("2.26", "K1", 1, "Aaah! ... Aaah!", [(120.50, 120.90, "Aaah!"), (127.10, 127.60, "Aaah!")]),
  ("2.27", "R", 1, "Do you have a user manual for this... student?", [(130.38, 134.34, None)]),
  ("2.28", "P", 0, "Every student needs grammar. But yours has to speak and write. Oh, by June. He needs his IELTS before summer, or... how do I say this nicely?",
     [(134.54, 138.76, "Every student needs grammar. But yours has to speak and write."), (139.26, 140.20, "Oh, by June."),
      (140.60, 142.60, "He needs his IELTS before summer,"), (142.60, 145.66, "or... how do I say this nicely?")]),
  ("2.29", "P", 0, "Yep. That.", [(147.84, 148.56, None)]),
  ("2.30", "R", 1, "Speak. Write. IELTS by June.", [(149.00, 150.52, None)]),
  ("2.31", "P", 0, "And patience. Lots of patience.", [(151.06, 153.94, None)]),
  ("2.32", "K1", 1, "Relax, Mom! It was just a mock test!", [(155.04, 157.28, None)]),
  ("2.33", "P", 0, "Oh. Yay. Anyway, good luck!", [(158.16, 159.48, "Oh. Yay."), (160.42, 161.42, "Anyway, good luck!")]),
  ("2.34", "K2", 1, "Cute new student! Hope he doesn't fail!",
     [(163.16, 164.66, "Cute new student!"), (165.32, 166.52, "Hope he doesn't fail!")]),
 ]),
 dict(key="r3", n="3", title="Ism", en="The name", tag="3 / 3 · ISM",
      src="ZWL5uCJSgWA.mp4", crop="1920:816:0:132",
      segs=[(0.0, 68.85)], freeze=[(64.064, 65.607)], fin=0.3, fout=0.8,   # freeze hides the film's title card
      roles=["F", "R", "B"],
      lines=[
  ("3.01", "F", 1, "So? What's the little nerd called?", [(0.40, 1.84, None)]),
  ("3.02", "R", 1, "Your name is: Student ID zero-zero-zero-one.", [(2.10, 5.96, None)]),
  ("3.03", "F", 0, "Wow. That's so boring.", [(6.00, 7.34, None)]),
  ("3.04", "F", 1, "You gotta be creative. Come on. Find the... poet... inside you.",
     [(12.60, 15.10, "You gotta be creative."), (15.10, 19.90, "Come on. Find the... poet... inside you.")]),
  ("3.05", "R", 1, "Searching: “creative”... Roses are red... violets are... error.",
     [(20.02, 21.04, "Searching: “creative”..."), (21.44, 24.80, "Roses are red... violets are... error.")]),
  ("3.06", "F", 0, "Anything yet?", [(25.02, 25.60, None)]),
  ("3.07", "R", 1, "No.", [(26.04, 26.40, None)]),
  ("3.08", "F", 0, "Come on! Use your imagination for once!", [(26.82, 29.68, None)]),
  ("3.09", "R", 1, "Student. Zero. One. Eight. Six. There. Very creative. I mixed odd and even numbers.",
     [(31.14, 33.28, "Student. Zero. One. Eight. Six."), (33.78, 37.76, "There. Very creative. I mixed odd and even numbers.")]),
  ("3.10", "F", 0, "Ha... ha-ha-ha-ha!", [(38.82, 44.20, None)]),
  ("3.11", "F", 0, "Names don't have numbers! Sounds like a Wi-Fi password!",
     [(44.26, 46.12, "Names don't have numbers!"), (46.68, 48.22, "Sounds like a Wi-Fi password!")]),
  ("3.12", "R", 1, "My name is mostly numbers.", [(48.40, 50.06, None)]),
  ("3.13", "F", 1, "Something with feeling!", [(50.54, 51.68, None)]),
  ("3.14", "R", 1, "Processing: feelings... Bright... Bill... Brightbill. Your band score?",
     [(53.62, 54.94, "Processing: feelings..."), (56.40, 59.68, "Bright... Bill... Brightbill."),
      (60.24, 61.16, "Your band score?")]),
  ("3.15", "B", 0, "Brightbill. Processing... Beep, beep, boop, boop. Band nine!",
     [(62.16, 63.62, "Brightbill. Processing..."), (65.10, 66.48, "Beep, beep, boop, boop."), (67.12, 68.02, "Band nine!")]),
 ]),
]


def leaf(size_w, angle_deg=-18, color=(246, 236, 222)):
    """The project's card icon: a leaf whose middle is a robot eye. Drawn at 4x, then downsampled."""
    k = 4
    size_w = int(size_w * 0.86)          # a leaf is taller than the feather it stands in for
    w, h = size_w * k, int(size_w * 0.62) * k
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    base, tip = (0.05 * w, 0.62 * h), (0.97 * w, 0.40 * h)
    top, bot = [], []
    for i in range(81):
        t = i / 80
        x = base[0] + (tip[0] - base[0]) * t
        y = base[1] + (tip[1] - base[1]) * t
        bulge = math.sin(math.pi * t ** 0.85) ** 0.9 * 0.40 * h
        top.append((x, y - bulge))
        bot.append((x, y + bulge * 0.92))
    d.polygon(top + bot[::-1], fill=color + (46,))
    d.line(top + bot[::-1] + [top[0]], fill=color + (255,), width=int(2.6 * k), joint="curve")
    d.line([(base[0] - 0.05 * w, base[1] + 0.06 * h), tip], fill=color + (225,), width=int(2.2 * k))   # stem + midrib
    for t in (0.20, 0.36, 0.72, 0.86):                                                                  # veins
        x = base[0] + (tip[0] - base[0]) * t
        y = base[1] + (tip[1] - base[1]) * t
        L = math.sin(math.pi * t ** 0.85) ** 0.9 * 0.30 * h
        d.line([(x, y), (x + 0.75 * L, y - L)], fill=color + (150,), width=int(1.5 * k))
        d.line([(x, y), (x + 0.75 * L, y + 0.9 * L)], fill=color + (130,), width=int(1.5 * k))
    cx, cy = base[0] + (tip[0] - base[0]) * 0.54, base[1] + (tip[1] - base[1]) * 0.54
    r = 0.25 * h                                                                                        # the eye
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(14, 30, 26, 255), outline=color + (255,), width=int(2.4 * k))
    r2 = r * 0.56
    d.ellipse([cx - r2, cy - r2, cx + r2, cy + r2], outline=(112, 232, 214, 255), width=int(2.6 * k))
    r3 = r * 0.24
    d.ellipse([cx - r3, cy - r3, cx + r3, cy + r3], fill=(170, 248, 236, 255))
    im = im.rotate(angle_deg + 22, resample=Image.BICUBIC, expand=True)
    return im.resize((im.width // k, im.height // k), Image.LANCZOS)


NEUTRAL = "#d6c6ba"
TEXT = dict(bar="THE WILD ROBOT: AIFU EDITION", title="The Wild Robot",
            chips=[["R", "P", "F", "B"], ["K1", "W1", "S"]],
            group={"K1": ("POSSUM KIDS", NEUTRAL), "W1": ("WEASELS", NEUTRAL), "S": ("FOREST ANIMALS", NEUTRAL)},
            vid="R", icon=leaf, bg=((7, 19, 16), (26, 62, 50)))

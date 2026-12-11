"""Kung Fu Panda: AIFU Edition. Project data for build.py and web_export.py (DUB_PROJECT=panda).

An original parody script fitted to four official clips (sources and in/out points: _dub/HANDOFF.md).
Po would rather study English than cook noodles; Oogway, the old rector, names him the Dragon Warrior; the Five tell
him about Tai Lung, the star student who wanted the answer key; Shifu brings bad news at dinner; and in the end the
answer key turns out to be blank, because the answers come from practice.
All the words are ours: only the timing follows the film (the lip movements), so a line may be about as long as the
one on screen but never says the same thing.
Line: (cue, role, vo, text, [(src_start, src_end, chunk_text or None[, vo]), ...]); times are seconds in the source clip.
vo=1: no lips to match (off screen, seen from behind or far away). A span's own vo overrides the line's.
Lines and their spans run in time order.
"""
import math

from PIL import Image, ImageDraw

# role: (name on the rehearsal video, colour of the person who voices it; the cast is in make_data.py)
MAQSUDJON, JAVOHIR, JASMINA, MUBINA, OMINA = "#8ab8ff", "#f2b862", "#ff8ab8", "#62d3a6", "#c7a4ff"
ROLE = {
    "P": ("PO", MAQSUDJON),
    "S": ("SHIFU", JAVOHIR), "L": ("TAI LUNG", JAVOHIR),
    "T": ("TIGRESS", JASMINA),
    "V": ("VIPER", MUBINA), "MA": ("MANTIS", MUBINA), "C": ("CRANE", MUBINA),
    "D": ("MR. PING", OMINA), "O": ("OOGWAY", OMINA), "MO": ("MONKEY", OMINA),
}

SCENES = [
 dict(key="p1", n="1", title="Tanlov", en="The choice", tag="1 / 4 · TANLOV",
      src="-AU9Qov6-JI.mp4", crop="1900:808:10:136",
      segs=[(0.0, 56.56), (62.73, 130.34), (136.76, 152.11), (164.50, 176.20)], xfade=[0.0, 0.5, 0.3, 0.3],
      fin=0.5, fout=1.2,
      roles=["P", "D", "O", "S", "V", "MO"],
      lines=[
  ("1.01", "D", 1, "Po! Where are you going with my chair?", [(0.10, 3.58, None)]),
  ("1.02", "P", 1, "It's the big day, Dad!", [(3.96, 5.08, None)]),
  ("1.03", "D", 1, "Po, no!", [(5.80, 6.44, None)]),
  ("1.04", "P", 0, "They're picking the Dragon Warrior!", [(6.68, 8.32, None)]),
  ("1.05", "D", 0, "Po, the shop needs you! Who's going to cook all the noodles?",
     [(11.84, 13.02, "Po, the shop needs you!"), (13.64, 15.74, "Who's going to cook all the noodles?")]),
  ("1.06", "P", 1, "Dad... I'm not a noodle guy. I'm an English guy!",
     [(16.84, 17.66, "Dad..."), (18.06, 19.86, "I'm not a noodle guy."), (22.42, 24.42, "I'm an English guy!", 0)]),
  ("1.07", "D", 1, "Po, come back! English won't pay the rent! Noodles pay the rent!", [(38.04, 42.48, None)]),
  ("1.08", "P", 1, "Fine... Whoa! Mmm-mm-mm! Aaah!",
     [(45.48, 46.24, "Fine..."), (49.26, 49.90, "Whoa!"), (51.82, 53.04, "Mmm-mm-mm!"), (53.50, 54.22, "Aaah!")]),
  ("1.09", "D", 0, "My chair!", [(55.72, 56.40, None)]),
  ("1.10", "P", 1, "Aaah! Uh-oh. Aaaah!", [(62.80, 63.46, "Aaah!"), (65.66, 66.10, "Uh-oh."), (66.68, 67.48, "Aaaah!")]),
  ("1.11", "P", 1, "Ohh... Did I miss the first lesson? Um... why is everybody staring?",
     [(76.28, 80.46, "Ohh... Did I miss the first lesson?"), (83.94, 86.66, "Um... why is everybody staring?")]),
  ("1.12", "P", 0, "Oh! Sorry, wrong room. I was looking for the English class.",
     [(89.54, 91.78, "Oh! Sorry, wrong room."), (92.40, 94.56, "I was looking for the English class.")]),
  ("1.13", "O", 0, "Hmm. A new student.", [(95.14, 96.48, None)]),
  ("1.14", "P", 0, "Psst. Is he pointing at you or me?", [(97.42, 99.40, None)]),
  ("1.15", "V", 1, "No way!", [(100.48, 100.80, None)]),
  ("1.16", "P", 0, "Who?", [(101.42, 101.60, None)]),
  ("1.17", "O", 0, "You.", [(104.26, 104.72, None)]),
  ("1.18", "P", 0, "Me?", [(105.50, 105.80, None)]),
  ("1.19", "O", 1, "Dear students, dear teachers... please welcome our new Dragon Warrior!",
     [(105.86, 108.60, "Dear students, dear teachers..."), (108.68, 111.68, "...please welcome our new Dragon Warrior!")]),
  ("1.20", "P", 0, "What?", [(111.92, 112.70, None)]),
  ("1.21", "MO", 0, "What?!", [(113.36, 113.70, None)]),
  ("1.22", "S", 0, "What?!", [(114.20, 114.50, None)]),
  ("1.23", "D", 0, "Po?!", [(114.90, 115.30, None)]),
  ("1.24", "S", 1, "Stop! ... Wait! Who let him in?!", [(121.24, 121.80, "Stop!"), (126.22, 127.80, "Wait! Who let him in?!")]),
  ("1.25", "S", 1, "Master, wait! This panda can't even spell “Wednesday”! He fell out of the sky, on a chair, full of fireworks! Let's vote again!",
     [(137.56, 138.76, "Master, wait!"), (139.22, 143.08, "This panda can't even spell “Wednesday”!"),
      (143.50, 147.06, "He fell out of the sky, on a chair, full of fireworks!"), (147.36, 148.34, "Let's vote again!")]),
  ("1.26", "O", 1, "Fireworks don't lie, Shifu.", [(148.88, 150.80, None)]),
  ("1.27", "MO", 1, "Master... we studied all year for this.", [(166.44, 169.16, None)]),
  ("1.28", "S", 0, "Don't worry. One week of my grammar classes... and he'll run home crying.",
     [(169.42, 172.56, "Don't worry. One week of my grammar classes..."), (172.62, 174.42, "...and he'll run home crying.")]),
 ]),
 dict(key="p2", n="2", title="Afsona", en="The legend", tag="2 / 4 · AFSONA",
      src="_7DVsN761n0.mp4", crop="1900:808:10:136",
      segs=[(42.71, 135.47), (170.40, 194.60)], xfade=[0.0, 0.6], fin=0.4, fout=0.8,
      roles=["V", "P", "MA", "T", "MO"],
      lines=[
  ("2.01", "V", 0, "Don't take it personally. Shifu is strict with everyone.",
     [(44.94, 47.00, "Don't take it personally."), (47.64, 49.72, "Shifu is strict with everyone.")]),
  ("2.02", "V", 1, "Back then he baked cookies for every class and laughed at all our jokes.", [(50.30, 55.66, None)]),
  ("2.03", "P", 1, "Cookies?!", [(55.94, 56.50, None)]),
  ("2.04", "V", 1, "Fresh ones!", [(56.80, 57.30, None)]),
  ("2.05", "V", 1, "Then everything changed.", [(57.84, 58.92, None)]),
  ("2.06", "P", 1, "Changed how?", [(59.00, 60.30, None)]),
  ("2.07", "V", 1, "Because of... Tai Lung.", [(60.40, 62.30, None)]),
  ("2.08", "MA", 1, "Shh! That name gives Shifu a headache!", [(62.40, 65.20, None)]),
  ("2.09", "T", 0, "Let him hear it. He should know what he's walking into.", [(65.24, 68.40, None)]),
  ("2.10", "P", 0, "Relax, I've heard the stories! Top of the class, never late, perfect pronunciation, a thousand new words a day... then he got greedy, and—",
     [(68.50, 70.30, "Relax, I've heard the stories!", 1),
      (70.36, 77.06, "Top of the class, never late, perfect pronunciation, a thousand new words a day..."),
      (77.10, 78.60, "...then he got greedy, and—")]),
  ("2.11", "T", 0, "You don't know the half of it.", [(79.40, 82.64, None)]),
  ("2.12", "MO", 1, "He came to Shifu as a shy little first-year who couldn't say a single sentence.", [(86.72, 93.40, None)]),
  ("2.13", "T", 1, "Shifu gave him extra lessons, free books, and the best seat in the classroom.", [(96.26, 101.90, None)]),
  ("2.14", "MO", 1, "He was so proud.", [(102.92, 104.14, None)]),
  ("2.15", "MO", 1, "He said, “One day you'll speak like a native.”", [(104.80, 106.82, None)]),
  ("2.16", "T", 1, "But Tai Lung wanted a shortcut.", [(108.04, 110.76, None)]),
  ("2.17", "T", 1, "He wanted the answer key. Oogway looked at him and said: “Earn it.”",
     [(113.02, 114.90, "He wanted the answer key."), (115.64, 118.84, "Oogway looked at him and said: “Earn it.”")]),
  ("2.18", "V", 1, "So Tai Lung gave the whole valley one star.", [(120.34, 123.04, None)]),
  ("2.19", "V", 1, "He sneaked into the exam office at midnight. Shifu caught him with the answers in his paws.",
     [(125.42, 127.92, "He sneaked into the exam office at midnight."), (128.28, 132.02, "Shifu caught him with the answers in his paws.")]),
  ("2.20", "T", 1, "It broke his heart.", [(134.06, 135.30, None)]),
  ("2.21", "T", 0, "Since then, Shifu has waited for a new star.", [(172.04, 175.20, None)]),
  ("2.22", "T", 1, "Someone to make him proud.", [(175.68, 177.36, None)]),
  ("2.23", "T", 0, "And who walks in? You.", [(177.96, 179.84, None)]),
  ("2.24", "T", 1, "A panda who thinks a verb is a kind of soup.", [(180.58, 184.48, None)]),
  ("2.25", "T", 1, "Hey! Are you laughing at me?!", [(184.66, 186.62, None)]),
  ("2.26", "MA", 0, "Oops! That was me! I pressed his “smile” point. Don't worry, he'll wake up... probably.",
     [(186.78, 187.74, "Oops! That was me!"), (188.04, 189.62, "I pressed his “smile” point."),
      (192.24, 193.94, "Don't worry, he'll wake up... probably.")]),
 ]),
 dict(key="p3", n="3", title="Kechki ovqat", en="Dinner", tag="3 / 4 · KECHKI OVQAT",
      src="0_1NU60qHWs.mp4", crop="1900:808:10:136",
      segs=[(0.0, 150.70)], fin=0.3, fout=1.2,
      roles=["P", "MO", "MA", "V", "C", "T", "S"],
      lines=[
  ("3.01", "P", 0, "So I told my teacher: “Sir, with respect... your handwriting is a crime!”",
     [(0.06, 2.46, "So I told my teacher: “Sir, with respect...”"), (3.06, 5.02, "“...your handwriting is a crime!”")]),
  ("3.02", "MO", 0, "No way! And he didn't fail you?", [(5.30, 5.70, "No way!"), (5.94, 7.98, "And he didn't fail you?")]),
  ("3.03", "P", 1, "Okay, I only thought it. But I thought it loudly! In perfect English! My inner voice has a British accent. Soup's up! Enjoy!",
     [(9.08, 11.02, "Okay, I only thought it."), (11.48, 14.62, "But I thought it loudly! In perfect English!", 0),
      (15.36, 17.56, "My inner voice has a British accent."), (18.74, 19.30, "Soup's up!"), (19.88, 20.76, "Enjoy!")]),
  ("3.04", "MA", 0, "Mmm! This soup has perfect grammar!", [(22.68, 24.72, None)]),
  ("3.05", "P", 0, "Nah... My dad makes it way better. He's got a secret recipe he won't tell anyone!",
     [(25.20, 25.84, "Nah..."), (25.92, 27.80, "My dad makes it way better."), (27.80, 30.06, "He's got a secret recipe he won't tell anyone!")]),
  ("3.06", "V", 0, "Are you kidding? This soup is band nine!", [(30.46, 32.58, None)]),
  ("3.07", "C", 1, "Wow, you're a great cook!", [(33.02, 34.26, None)]),
  ("3.08", "MA", 1, "I need a bigger spoon!", [(34.34, 35.50, None)]),
  ("3.09", "V", 1, "Tigress, come on, just one sip!", [(35.82, 37.42, None)]),
  ("3.10", "T", 0, "Real Dragon Warriors don't eat soup at midnight. They live on cold coffee, flashcards... and total silence.",
     [(38.00, 41.40, "Real Dragon Warriors don't eat soup at midnight."),
      (41.40, 44.00, "They live on cold coffee, flashcards..."), (44.00, 45.52, "...and total silence.")]),
  ("3.11", "P", 0, "Flashcards? I tried eating one once. Not bad... but it really needed some ketchup.",
     [(47.38, 50.36, "Flashcards? I tried eating one once."), (51.62, 55.98, "Not bad... but it really needed some ketchup.")]),
  ("3.12", "P", 0, "Panda! No phones, no snacks, and stop breathing so loud!",
     [(64.48, 65.20, "Panda!"), (67.55, 70.86, "No phones, no snacks, and stop breathing so loud!")]),
  ("3.13", "P", 0, "Who is smiling?! Smiling is not in the syllabus! Ten more essays, panda, and one day you'll be as wise and as tall as me!",
     [(72.08, 73.18, "Who is smiling?!"), (73.74, 75.34, "Smiling is not in the syllabus!"),
      (75.76, 80.12, "Ten more essays, panda, and one day you'll be as wise and as tall as me!")]),
  ("3.14", "MO", 0, "Ha! So true!", [(82.02, 82.66, None)]),
  ("3.15", "P", 0, "What? Not funny? I practiced! It's Shifu! Who else talks like a textbook? Come on!",
     [(84.20, 84.64, "What?"), (85.38, 86.30, "Not funny?"), (86.70, 87.52, "I practiced!"),
      (87.60, 89.90, "It's Shifu! Who else talks like a textbook?", 1), (90.00, 90.90, "Come on!", 1)]),
  ("3.16", "P", 0, "Oh... hello, Master Shifu.", [(93.30, 94.78, None)]),
  ("3.17", "S", 1, "Having fun, are we? Enjoy it while it lasts. Tai Lung broke out tonight.",
     [(97.94, 99.72, "Having fun, are we?"), (99.80, 102.90, "Enjoy it while it lasts. Tai Lung broke out tonight.")]),
  ("3.18", "P", 1, "What?", [(103.00, 103.40, None)]),
  ("3.19", "S", 1, "He wants the answer key. And guess who has to stop him? You.", [(103.50, 108.02, None)]),
  ("3.20", "P", 0, "Ha-ha! Nice try, Master! Oh. That's your serious face.",
     [(111.36, 113.50, "Ha-ha! Nice try, Master!"), (113.70, 116.44, "Oh. That's your serious face.", 1)]),
  ("3.21", "P", 0, "Wait, me? I have to fight him? Nope. Call Master Oogway, he's super old! He knows every tense!",
     [(117.06, 117.82, "Wait, me?"), (118.32, 119.86, "I have to fight him?"),
      (119.90, 122.64, "Nope. Call Master Oogway, he's super old!"), (122.82, 124.16, "He knows every tense!")]),
  ("3.22", "S", 0, "Vacation. In Bali.", [(124.44, 125.10, "Vacation."), (126.54, 127.10, "In Bali.")]),
  ("3.23", "MO", 0, "Huh?!", [(128.10, 128.50, None)]),
  ("3.24", "S", 0, "So now it's all up to the Dragon Warrior.", [(129.22, 131.80, None)]),
  ("3.25", "T", 0, "Him?!", [(132.12, 132.72, None)]),
  ("3.26", "S", 0, "Sadly... yes.", [(132.96, 133.68, None)]),
  ("3.27", "T", 0, "Master, send us instead! We can handle him! We did all the homework!",
     [(133.80, 135.94, "Master, send us instead! We can handle him!"), (136.10, 137.48, "We did all the homework!")]),
  ("3.28", "S", 0, "No. Oogway picked the panda. Not you... HIM!",
     [(137.58, 140.54, "No. Oogway picked the panda. Not you..."), (140.76, 141.50, "...HIM!")]),
  ("3.29", "S", 1, "Where is he?!", [(142.86, 143.54, None)]),
  ("3.30", "P", 1, "Aaah! Nope! Nope! Nope! Byeee!", [(143.54, 144.88, "Aaah!"), (146.22, 147.92, "Nope! Nope! Nope!"), (149.12, 150.16, "Byeee!")]),
 ]),
 dict(key="p4", n="4", title="Sir", en="The secret", tag="4 / 4 · SIR",
      src="rHvCQEr_ETk.mp4", crop="1900:808:10:136",
      segs=[(3.67, 38.66), (120.41, 166.00)], xfade=[0.0, 0.8], fin=0.5, fout=1.5,
      roles=["L", "P"],
      lines=[
  ("4.01", "L", 0, "At last... Come to me... Every answer to every exam... belongs to me!",
     [(6.52, 7.40, "At last...", 1), (8.10, 9.20, "Come to me..."), (11.10, 15.08, "Every answer to every exam... belongs to me!")]),
  ("4.02", "L", 0, "Blank?! It's blank!", [(20.60, 21.80, None)]),
  ("4.03", "P", 1, "Relax. I freaked out too when I saw it.", [(24.20, 26.66, None)]),
  ("4.04", "L", 0, "What?", [(26.70, 27.30, None)]),
  ("4.05", "P", 0, "It's blank because the answers are in your head. Practice!",
     [(28.00, 32.20, "It's blank because the answers are in your head."), (35.40, 36.30, "Practice!", 1)]),
  ("4.06", "L", 1, "You can't beat me... I memorized the whole dictionary!", [(120.86, 125.14, None)]),
  ("4.07", "L", 0, "You?! You're just a first-year who can't even spell “necessary”!",
     [(130.12, 131.40, "You?!"), (131.50, 136.66, "You're just a first-year who can't even spell “necessary”!")]),
  ("4.08", "P", 0, "Hey! I can spell it! N-E-C-C... Okay, maybe not. But I can do THIS!",
     [(137.16, 139.34, "Hey! I can spell it! N-E-C-C..."), (141.02, 143.02, "Okay, maybe not. But I can do THIS!")]),
  ("4.09", "L", 0, "The Irregular Verb grip?!", [(145.30, 146.30, None)]),
  ("4.10", "P", 1, "Yep. Chapter twelve.", [(146.70, 148.00, None)]),
  ("4.11", "L", 0, "Liar! Nobody survives chapter twelve!",
     [(148.86, 149.38, "Liar!"), (150.02, 152.14, "Nobody survives chapter twelve!")]),
  ("4.12", "P", 1, "I did. I practiced every day. Class dismissed!",
     [(152.80, 155.20, "I did. I practiced every day."), (156.00, 156.80, "Class dismissed!")]),
 ]),
]


def peach(size_w, angle_deg=-18, color=(246, 236, 222)):
    """The project's card icon: a peach with a leaf, in the same cream line style as the feather and the leaf.
    The canvas is as wide and short as theirs and the drawing sits low in it, so the cards keep their spacing.
    Drawn at 4x, then downsampled."""
    k = 4
    w, h = size_w * k, int(size_w * 0.62) * k
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    r = 0.24 * h                                       # fruit radius
    cx, cy = 0.5 * w - 0.25 * r, 0.53 * h
    pts = []                                           # the fruit: a circle pinched at the top, with a soft tip
    for i in range(181):
        a = 2 * math.pi * i / 180
        rr = r * (1 - 0.12 * math.exp(-((a - math.pi * 1.5) / 0.32) ** 2))   # the dip where the stem sits
        rr *= 1 + 0.07 * math.exp(-((a - math.pi * 0.25) / 0.35) ** 2)      # the soft tip, lower right
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=color + (46,))
    d.line(pts + [pts[0]], fill=color + (255,), width=int(2.6 * k), joint="curve")
    crease = [(cx - 0.02 * r + 0.27 * r * math.sin(math.pi * t), cy - 0.86 * r + 1.55 * r * t)
              for t in [i / 40 for i in range(41)]]   # the seam down the middle
    d.line(crease, fill=color + (150,), width=int(1.6 * k), joint="curve")
    sx, sy = cx, cy - 0.88 * r                          # stem
    d.line([(sx, sy), (sx + 0.10 * r, sy - 0.28 * r)], fill=color + (255,), width=int(2.4 * k))
    lx, ly = sx + 0.10 * r, sy - 0.26 * r               # leaf, pointing right and a little up
    tip = (lx + 1.10 * r, ly - 0.32 * r)
    top, bot = [], []
    for i in range(41):
        t = i / 40
        x, y = lx + (tip[0] - lx) * t, ly + (tip[1] - ly) * t
        b = math.sin(math.pi * t) ** 0.9 * 0.24 * r
        top.append((x - 0.25 * b, y - b))
        bot.append((x + 0.25 * b, y + b))
    d.polygon(top + bot[::-1], fill=color + (46,))
    d.line(top + bot[::-1] + [top[0]], fill=color + (255,), width=int(2.4 * k), joint="curve")
    d.line([(lx, ly), tip], fill=color + (170,), width=int(1.4 * k))
    im = im.rotate(angle_deg + 18, resample=Image.BICUBIC, expand=True)
    return im.resize((im.width // k, im.height // k), Image.LANCZOS)


TEXT = dict(bar="KUNG FU PANDA: AIFU EDITION", title="Kung Fu Panda",
            chips=[["P", "S", "T", "V", "L"], ["D", "O", "MO", "MA", "C"]],
            vid="P", icon=peach, bg=((22, 9, 8), (88, 30, 22)))

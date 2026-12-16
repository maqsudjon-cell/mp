"""Rick and Morty: AIFU Edition. Project data for build.py and web_export.py (DUB_PROJECT=rick).

An original parody script fitted to three official clips (sources and in/out points: _dub/HANDOFF.md).
Tomorrow is the family's English speaking exam: at dinner everybody tries to speak only English and the fortune
cookies give English proverbs; Rick hands the family a Meeseeks box, a tutor who does one English job and is gone
(Summer wants top marks, Beth wants to think in English, Jerry cannot say "three"); and on exam day Rick turns
himself into a pickle, because pickles do not take exams, until Beth takes his antidote along with her.
All the words are ours: only the timing follows the cartoon (the lip movements), so a line may be about as long as
the one on screen but never says the same thing.
The clips are full 16:9 frames (no "crop"): build.pic_filter fits them whole.
Line: (cue, role, vo, text, [(src_start, src_end, chunk_text or None[, vo]), ...]); times are seconds in the source clip.
vo=1: no lips to match (off screen, seen from behind or far away). A span's own vo overrides the line's.
Lines and their spans run in time order.
"""
import math

from PIL import Image, ImageDraw

# role: (name on the rehearsal video, colour of the person who voices it; the cast is in make_data.py)
MAQSUDJON, JAVOHIR, JASMINA, MUBINA, JAMSHID = "#8ab8ff", "#f2b862", "#ff8ab8", "#62d3a6", "#b6e35c"
ROLE = {
    "R": ("RICK", MAQSUDJON),
    "MO": ("MORTY", JAVOHIR), "X1": ("MR. MEESEEKS", JAVOHIR),
    "B": ("BETH", JASMINA), "X2": ("MR. MEESEEKS", JASMINA),
    "S": ("SUMMER", MUBINA), "X3": ("MR. MEESEEKS", MUBINA),
    "J": ("JERRY", JAMSHID), "PR": ("PRINCIPAL", JAMSHID), "W": ("WAITER", JAMSHID),
}

SCENES = [
 dict(key="m1", n="1", title="Kechki ovqat", en="Dinner", tag="1 / 3 · KECHKI OVQAT",
      src="L3q36R0eS00.mp4", segs=[(0.0, 66.45)], fin=0.8, fout=1.2,
      roles=["R", "MO", "J", "B", "S"],
      lines=[
  ("1.01", "J", 0, "Ahh! Best noodles in Tashkent, I'm telling you. And kids, the exam is tomorrow, "
                   "so tonight we speak only English!",
     [(0.05, 2.54, "Ahh! Best noodles in Tashkent, I'm telling you.", 1),
      (2.84, 4.38, "And kids, the exam is tomorrow,"), (4.58, 6.20, "so tonight we speak only English!")]),
  ("1.02", "B", 0, "Honey, \"noodles\" is the only English word you know.", [(6.34, 8.52, None)]),
  ("1.03", "R", 0, "Okay, who changed my ringtone to a grammar lesson?", [(9.06, 11.60, None)]),
  ("1.04", "MO", 0, "It's a new trend on TikTok, Rick. Kids learn ten new English words a day, just from their ringtones.",
     [(12.72, 14.16, "It's a new trend on TikTok, Rick."),
      (14.38, 17.72, "Kids learn ten new English words a day, just from their ringtones.")]),
  ("1.05", "S", 0, "And now you have to repeat all ten words while I film you.", [(17.86, 20.48, None)]),
  ("1.06", "R", 0, "No way. I'm not a parrot.", [(20.58, 21.94, None)]),
  ("1.07", "S", 0, "It's for my English homework!", [(23.16, 24.90, None)]),
  ("1.08", "J", 0, "Who else is excited for the exam tomorrow? Exams... are my favorite kind of game show. "
                   "Shame I never win a prize, though.",
     [(25.44, 28.14, "Who else is excited for the exam tomorrow?"),
      (28.14, 30.98, "Exams... are my favorite kind of game show."), (31.24, 33.06, "Shame I never win a prize, though.")]),
  ("1.09", "B", 0, "Jerry, you only lose if you answer in Russian when the teacher asks in English.",
     [(33.48, 36.16, "Jerry, you only lose if you answer in Russian"), (36.16, 37.72, "when the teacher asks in English.")]),
  ("1.10", "S", 0, "Two years in a row.", [(37.86, 39.14, None)]),
  ("1.11", "J", 0, "The question sounded Russian, though!", [(39.48, 40.90, None)]),
  ("1.12", "S", 0, "Okay, fortune cookies! Let's see who passes tomorrow. ... \"Practice makes perfect.\" Duh.",
     [(41.60, 44.54, "Okay, fortune cookies! Let's see who passes tomorrow."),
      (45.48, 48.04, "\"Practice makes perfect.\""), (48.62, 49.10, "Duh.")]),
  ("1.13", "B", 0, "\"Speak, and the world will listen.\" Well, nobody in this family listens.",
     [(49.84, 51.80, "\"Speak, and the world will listen.\""), (52.24, 54.20, "Well, nobody in this family listens.")]),
  ("1.14", "MO", 0, "Okay, mine says... \"Speak, and the world will...\" Aw, man, mine's cut in half! "
                    "Okay, Dad, your turn. What does your fortune cookie say about the exam?",
     [(54.36, 56.64, "Okay, mine says... \"Speak, and the world will...\""), (56.64, 58.20, "Aw, man, mine's cut in half!"),
      (59.18, 62.30, "Okay, Dad, your turn. What does your fortune cookie say about the exam?")]),
  ("1.15", "J", 0, "\"You will pass the exam...\" next year.", [(62.76, 65.00, None)]),
 ]),
 dict(key="m2", n="2", title="Meeseeks qutisi", en="The Meeseeks box", tag="2 / 3 · MEESEEKS QUTISI",
      src="l5wvqKcqL7c.mp4", segs=[(0.0, 19.95), (34.33, 55.19), (66.33, 176.78)], xfade=[0.0, 0.0, 0.0],
      fin=0.25, fout=0.4,
      roles=["R", "J", "B", "S", "X1", "X2", "X3"],
      lines=[
  # the garage: Rick shows how the box works
  ("2.01", "R", 0, "For your exam, I made you a tutor in a box. Watch. Just push it.",
     [(0.10, 2.74, "For your exam, I made you a tutor in a box. Watch."), (3.04, 3.82, "Just push it.")]),
  ("2.02", "X1", 0, "I'm Mr. Meeseeks! Ask me!", [(4.46, 6.80, None)]),
  ("2.03", "R", 0, "You ask for one thing. Mr. Meeseeks, read Jerry's jar out loud for us.",
     [(7.06, 7.88, "You ask for one thing."), (8.24, 10.42, "Mr. Meeseeks, read Jerry's jar out loud for us.")]),
  ("2.04", "X1", 0, "You got it!", [(10.54, 11.48, None)]),
  ("2.05", "R", 0, "He does one job for you.", [(11.74, 13.22, None)]),
  ("2.06", "X1", 0, "Mayonnaise!", [(13.80, 14.62, None)]),
  ("2.07", "J", 0, "Whoa!", [(14.92, 15.22, None)]),
  ("2.08", "R", 0, "And then... pop! He's gone.", [(15.46, 16.64, None)]),
  ("2.09", "B", 0, "Oh no, where did he go?!", [(17.20, 18.70, None)]),
  ("2.10", "R", 0, "Relax, he's fine.", [(19.00, 19.90, None)]),
  # Summer's Meeseeks: top marks in speaking
  ("2.11", "X2", 0, "Mr. Meeseeks here!", [(34.42, 35.64, None)]),
  ("2.12", "S", 0, "Top marks in speaking!", [(35.76, 36.78, None)]),
  ("2.13", "X2", 0, "Ooh, easy!", [(36.94, 38.04, None)]),
  ("2.14", "X2", 1, "So, students: Summer Smith is our star! She speaks the most beautiful English this school "
                    "has ever heard!",
     [(38.28, 39.10, "So, students:"), (39.70, 41.30, "Summer Smith is our star!"),
      (41.30, 45.52, "She speaks the most beautiful English this school has ever heard!", 0)]),
  ("2.15", "X2", 0, "Thank you, thank you! Woo-hoo! Love you all!",
     [(46.26, 47.38, "Thank you, thank you!"), (47.78, 48.48, "Woo-hoo!"), (49.02, 49.74, "Love you all!")]),
  ("2.16", "PR", 0, "Uh, Mr. Meeseeks? Hello. Listen, I have a speech in London next week. Could you...",
     [(50.64, 51.64, "Uh, Mr. Meeseeks?", 1), (51.76, 52.24, "Hello."),
      (52.56, 54.48, "Listen, I have a speech in London next week."), (54.58, 55.15, "Could you...")]),
  # Beth's Meeseeks: thinking in English
  ("2.17", "X3", 0, "Mr. Meeseeks! What's your wish?", [(67.22, 68.74, None)]),
  ("2.18", "B", 0, "I want to think in English!", [(68.80, 70.32, None)]),
  ("2.19", "X3", 0, "Here's my secret, Beth: forget about grammar for a minute. Just talk to yourself in English, "
                    "all day long, even in the shower.",
     [(70.50, 73.58, "Here's my secret, Beth: forget about grammar for a minute."),
      (73.92, 77.68, "Just talk to yourself in English, all day long, even in the shower.")]),
  ("2.20", "B", 0, "You mean I should talk to myself? Twenty years of grammar books, and nobody told me that!",
     [(78.50, 80.52, "You mean I should talk to myself?"),
      (81.58, 84.80, "Twenty years of grammar books, and nobody told me that!")]),
  ("2.21", "W", 0, "More wine?", [(91.34, 92.12, None)]),
  ("2.22", "B", 0, "Shh. I'm thinking in English.", [(93.06, 94.40, None)]),
  # Jerry's Meeseeks: "three", not "tree"
  ("2.23", "X3", 0, "Hi, Jerry! Mr. Meeseeks here!", [(95.52, 97.38, None)]),
  ("2.24", "J", 0, "Hi, Mr. Meeseeks, I want to say \"thirty-three\", not \"tirty-tree\".",
     [(98.00, 99.30, "Hi, Mr. Meeseeks,"), (99.50, 102.20, "I want to say \"thirty-three\", not \"tirty-tree\".")]),
  ("2.25", "X3", 0, "Ooh, tricky! No problem!", [(102.84, 103.40, "Ooh, tricky!"), (104.40, 105.30, "No problem!")]),
  ("2.26", "X3", 0, "Remember: tongue between your teeth, Jerry.", [(106.14, 108.44, None)]),
  ("2.27", "J", 0, "Yeah, yeah, I know, I know.", [(108.88, 110.10, None)]),
  ("2.28", "J", 1, "Tree!", [(111.50, 111.85, None)]),
  ("2.29", "X3", 1, "Almost! Mr. Meeseeks believes in you! Again, and this time, blow the air out.",
     [(112.62, 113.10, "Almost!"), (113.80, 115.36, "Mr. Meeseeks believes in you!"),
      (115.72, 117.54, "Again, and this time, blow the air out.", 0)]),
  ("2.30", "J", 1, "Okay, so which is it? Tongue between my teeth, or blow my air out?",
     [(117.70, 118.56, "Okay, so which is it?"), (118.56, 120.62, "Tongue between my teeth, or blow my air out?")]),
  ("2.31", "X3", 0, "Well, you need both. And the real secret? Smile when you speak!",
     [(120.66, 121.84, "Well, you need both."), (121.86, 124.46, "And the real secret? Smile when you speak!")]),
  ("2.32", "J", 0, "Honestly, Mr. Meeseeks, English just isn't for me. I quit.",
     [(124.80, 127.20, "Honestly, Mr. Meeseeks, English just isn't for me."), (127.46, 127.94, "I quit.")]),
  ("2.33", "X3", 0, "Sorry, Jerry, but you can't quit on a Meeseeks. I'm your teacher! I can't disappear until you say "
                    "\"three\"! Pleeease!",
     [(128.30, 130.62, "Sorry, Jerry, but you can't quit on a Meeseeks."), (130.92, 131.98, "I'm your teacher!", 1),
      (132.22, 134.92, "I can't disappear until you say \"three\"!", 1), (135.20, 135.82, "Pleeease!", 1)]),
  ("2.34", "J", 0, "Wow, make yourself comfortable, because I'm stuck!", [(135.92, 138.08, None)]),
  ("2.35", "X3", 0, "No, Jerry, it's my fault. I'm a bad teacher. Let me call a friend.",
     [(138.30, 140.66, "No, Jerry, it's my fault. I'm a bad teacher."), (141.14, 142.10, "Let me call a friend.")]),
  ("2.36", "X1", 0, "Mr. Meeseeks, reporting! Hi-hi!",
     [(143.06, 144.24, "Mr. Meeseeks, reporting!"), (144.50, 145.00, "Hi-hi!")]),
  ("2.37", "X3", 0, "Hey, partner!", [(145.12, 145.92, None)]),
  ("2.38", "X1", 0, "Nice to meet me! Ha-ha! Hi!", [(146.02, 146.98, "Nice to meet me!"), (147.10, 147.92, "Ha-ha! Hi!")]),
  ("2.39", "X3", 1, "Can you please help me teach Jerry how to say \"thirty-three\"?", [(148.08, 151.26, None)]),
  ("2.40", "X1", 0, "Sure thing! Teamwork, baby! Is his tongue between his teeth?",
     [(151.74, 152.32, "Sure thing!"), (152.64, 153.78, "Teamwork, baby!"),
      (154.00, 155.74, "Is his tongue between his teeth?")]),
  ("2.41", "X3", 1, "Ooh... well... sort of.", [(155.90, 157.50, None)]),
  # back home: more Meeseeks, more "th"
  ("2.42", "X2", 0, "Okay, Jerry, now slowly: th-th-th-three.", [(157.84, 160.42, None)]),
  ("2.43", "J", 0, "Okay, so which is it? Slowly, or loudly?",
     [(160.72, 161.28, "Okay, so which is it?"), (161.44, 162.44, "Slowly, or loudly?")]),
  ("2.44", "X1", 0, "Jerry, please! Not again! Slowly AND loudly!",
     [(162.58, 163.68, "Jerry, please!"), (163.80, 164.72, "Not again!", 1), (164.96, 166.40, "Slowly AND loudly!", 1)]),
  ("2.45", "X2", 0, "We're tired too, Jerry! We all want to go home!", [(166.62, 169.18, None)]),
  ("2.46", "J", 0, "Don't tell me that! I'm just feeling more pressure on me!",
     [(169.30, 170.08, "Don't tell me that!"), (170.14, 171.48, "I'm just feeling more pressure on me!")]),
  ("2.47", "X1", 1, "Just breathe, Jerry.", [(171.52, 172.44, None)]),
  ("2.48", "J", 0, "You try to relax! Have you ever tried to say \"three\"? So hard!",
     [(172.56, 173.64, "You try to relax!"), (173.88, 175.36, "Have you ever tried to say \"three\"?"),
      (175.52, 176.30, "So hard!")]),
 ]),
 dict(key="m3", n="3", title="Imtihon kuni", en="Exam day", tag="3 / 3 · IMTIHON KUNI",
      src="_gRnvDRFYN4.mp4", segs=[(3.55, 190.17)], fin=0.5, fout=0.5,
      roles=["R", "MO", "B", "S"],
      lines=[
  ("3.01", "R", 1, "Morty!", [(4.05, 4.40, None)]),
  ("3.02", "MO", 0, "Rick?", [(4.55, 4.85, None)]),
  ("3.03", "R", 1, "Yoo-hoo, Morty!", [(5.96, 6.84, None)]),
  ("3.04", "MO", 0, "Rick? Where are you, Rick? Are you hiding in the mirror? Is this a trick? Am I still asleep?",
     [(7.26, 7.48, "Rick?"), (7.94, 10.36, "Where are you, Rick? Are you hiding in the mirror?"),
      (10.84, 11.58, "Is this a trick?"), (12.24, 13.56, "Am I still asleep?")]),
  ("3.05", "R", 1, "Morty! Downstairs, Morty! Come on, hurry! Here!",
     [(13.82, 16.32, "Morty! Downstairs, Morty! Come on, hurry!"), (17.70, 18.05, "Here!")]),
  ("3.06", "MO", 1, "Rick? I can't see you!", [(18.36, 18.68, "Rick?"), (19.12, 20.14, "I can't see you!")]),
  ("3.07", "R", 1, "On the table, Morty!", [(20.26, 21.32, None)]),
  ("3.08", "MO", 1, "Are you invisible now? Is this a new gadget?", [(21.54, 23.56, None)]),
  ("3.09", "R", 1, "Pick up the pickle.", [(23.66, 24.50, None)]),
  ("3.10", "MO", 0, "What? No way. Last time I touched your stuff, it bit my finger.", [(24.66, 27.76, None)]),
  ("3.11", "R", 0, "Come on, pick it up, Morty. Trust me, it's the coolest thing you'll ever see.",
     [(27.88, 29.02, "Come on, pick it up, Morty."), (29.02, 31.26, "Trust me, it's the coolest thing you'll ever see.")]),
  ("3.12", "R", 0, "Surprise! Grandpa's a pickle, Morty! Boom! That's right: a pickle! Isn't that amazing? "
                   "A real, live, talking pickle!",
     [(32.56, 34.02, "Surprise! Grandpa's a pickle, Morty!"), (34.50, 34.78, "Boom!", 1),
      (35.16, 37.70, "That's right: a pickle! Isn't that amazing?", 1), (37.94, 39.50, "A real, live, talking pickle!", 1)]),
  ("3.13", "R", 1, "Hello? Morty? Say something! A pickle, Morty! A pickle!",
     [(40.00, 41.68, "Hello? Morty? Say something!"), (41.76, 43.52, "A pickle, Morty! A pickle!")]),
  ("3.14", "MO", 0, "So?", [(43.76, 44.08, None)]),
  ("3.15", "R", 1, "So?! What else do you want from me? A pickle that also does your homework?",
     [(44.28, 44.70, "So?!"), (44.94, 46.34, "What else do you want from me?"),
      (46.56, 49.14, "A pickle that also does your homework?")]),
  ("3.16", "MO", 0, "Could you?", [(49.28, 49.68, None)]),
  ("3.17", "R", 1, "Forget it! Anybody can do homework. But a talking pickle? That's brand new! A pickle, baby! "
                   "Pickle power!",
     [(49.74, 50.48, "Forget it!"), (50.68, 52.34, "Anybody can do homework."),
      (52.62, 54.14, "But a talking pickle? That's brand new!"), (54.56, 55.60, "A pickle, baby!"),
      (55.98, 56.82, "Pickle power!")]),
  ("3.18", "MO", 0, "Rick, did something go wrong in the lab?", [(57.78, 59.84, None)]),
  ("3.19", "R", 1, "Nothing's wrong, Morty. It's on purpose. Pickles have no stress, no problems, no plans.",
     [(60.06, 61.72, "Nothing's wrong, Morty. It's on purpose."),
      (62.20, 64.08, "Pickles have no stress, no problems, no plans.")]),
  ("3.20", "MO", 0, "Wait, so how do you walk?", [(64.28, 65.92, None)]),
  ("3.21", "R", 1, "I don't. I'm a pickle, not a frog.", [(66.10, 67.66, None)]),
  ("3.22", "MO", 0, "Okay... so how long will you stay a pickle, or...?", [(67.84, 71.10, None)]),
  ("3.23", "R", 1, "Morty, stop asking questions and just say \"wow\". Pickle!",
     [(71.16, 73.76, "Morty, stop asking questions and just say \"wow\"."), (74.06, 74.68, "Pickle!")]),
  ("3.24", "MO", 0, "I don't get it, Rick. What's the point of all this, and why today, of all days?",
     [(74.82, 77.10, "I don't get it, Rick. What's the point of all this,"), (77.22, 78.62, "and why today, of all days?")]),
  ("3.25", "R", 1, "Why today? Why not today, Morty? Today is a day like any other day, more or less.",
     [(78.74, 80.96, "Why today? Why not today, Morty?"), (81.22, 83.20, "Today is a day like any other day,"),
      (83.38, 84.32, "more or less.")]),
  ("3.26", "B", 1, "Morty, hurry, the exam's at ten! Have you seen Grandpa?",
     [(84.54, 86.00, "Morty, hurry, the exam's at ten!"), (86.00, 87.32, "Have you seen Grandpa?")]),
  ("3.27", "R", 1, "Hello, sweetie! Guess who's a pickle?", [(87.56, 89.14, None)]),
  ("3.28", "B", 0, "Dad? Seriously? Today? We don't have time for this. Let's go.",
     [(89.54, 90.82, "Dad? Seriously? Today?"), (91.38, 92.92, "We don't have time for this. Let's go.")]),
  ("3.29", "S", 1, "Wait, what exam?", [(93.06, 94.02, None)]),
  ("3.30", "B", 0, "The family speaking exam. We booked it a month ago, and everybody agreed. Even you, Dad.",
     [(94.38, 97.78, "The family speaking exam. We booked it a month ago,"),
      (97.78, 100.48, "and everybody agreed. Even you, Dad.")]),
  ("3.31", "R", 0, "Oh no, Beth! The exam! I completely forgot! Oh dear, oh my, what a pity. "
                   "And pickles can't take exams... Oh, well.",
     [(100.56, 103.68, "Oh no, Beth! The exam! I completely forgot!", 1), (104.10, 105.94, "Oh dear, oh my, what a pity."),
      (106.10, 107.98, "And pickles can't take exams... Oh, well.")]),
  ("3.32", "MO", 0, "Rick, did you do this just to skip the exam?", [(108.14, 110.60, None)]),
  ("3.33", "B", 0, "Morty!", [(110.85, 111.25, None)]),
  ("3.34", "R", 1, "No, no, Beth, the boy has a right to ask. He's a smart boy. Morty, come closer, "
                   "so you can hear me clearly.",
     [(111.32, 113.54, "No, no, Beth, the boy has a right to ask."), (113.94, 115.06, "He's a smart boy."),
      (115.06, 117.42, "Morty, come closer, so you can hear me clearly.")]),
  ("3.35", "R", 0, "Morty, I promise you, I would never, ever try to skip a speaking exam. I hope you can hear the "
                   "sarcasm, because I can't wink anymore.",
     [(118.56, 121.54, "Morty, I promise you, I would never, ever"), (121.54, 123.64, "try to skip a speaking exam."),
      (123.92, 125.44, "I hope you can hear the sarcasm,"), (125.44, 126.92, "because I can't wink anymore.")]),
  ("3.36", "S", 0, "Grandpa, can't you just un-pickle yourself?", [(127.28, 128.80, None)]),
  ("3.37", "R", 0, "Nice try, Summer. Sadly, my un-pickle machine is broken, and the repair could take a week, or a "
                   "month, before I'm a normal grandpa with legs again.",
     [(129.00, 129.82, "Nice try, Summer."), (130.12, 132.84, "Sadly, my un-pickle machine is broken,"),
      (132.84, 134.90, "and the repair could take a week, or a month,"),
      (134.90, 137.06, "before I'm a normal grandpa with legs again.")]),
  ("3.38", "R", 1, "But hey, you could take me to the exam in a jar, and I'll answer in pickle language.",
     [(137.38, 139.52, "But hey, you could take me to the exam in a jar,"),
      (139.52, 141.74, "and I'll answer in pickle language.")]),
  ("3.39", "B", 0, "No pickles at the exam, Dad, okay? Fine. Just stay here and be a good little vegetable, okay?",
     [(141.82, 143.52, "No pickles at the exam, Dad, okay?"), (143.62, 143.94, "Fine."),
      (143.94, 147.08, "Just stay here and be a good little vegetable, okay?")]),
  ("3.40", "MO", 0, "Hey, Rick, what's that needle with the green stuff, hanging right above you? And why is its string "
                    "tied to scissors, and the scissors to a timer? And why is the timer set to ten o'clock, the exact "
                    "minute our exam starts?",
     [(147.24, 151.40, "Hey, Rick, what's that needle with the green stuff, hanging right above you?"),
      (151.68, 155.78, "And why is its string tied to scissors, and the scissors to a timer?", 1),
      (156.02, 160.00, "And why is the timer set to ten o'clock, the exact minute our exam starts?", 1)]),
  ("3.41", "R", 0, "Well, Morty, if you really want to know, that needle has nothing to do with any exam, so I don't "
                   "have to explain it. Next question!",
     [(161.78, 163.80, "Well, Morty, if you really want to know,"),
      (164.10, 167.00, "that needle has nothing to do with any exam,"),
      (167.00, 168.68, "so I don't have to explain it. Next question!")]),
  ("3.42", "B", 0, "That's it. Kids, in the car, the exam won't wait.", [(169.06, 171.20, None)]),
  ("3.43", "R", 1, "Uh, Beth? Honey? Why are you holding my needle, sweetie?", [(171.30, 174.10, None)]),
  ("3.44", "B", 0, "Well, you said this needle has nothing to do with the exam, so you won't need it today, right?",
     [(174.16, 177.52, "Well, you said this needle has nothing to do with the exam,"),
      (177.52, 178.98, "so you won't need it today, right?")]),
  ("3.45", "R", 1, "Well... fair point.", [(179.62, 180.52, None)]),
  ("3.46", "B", 0, "Good. See you tonight!", [(180.62, 181.94, None)]),
  ("3.47", "R", 1, "Hey, hey, careful with that! I need it for... science! Beth! Sweetie! Bring it back, please!",
     [(182.10, 184.30, "Hey, hey, careful with that! I need it for... science!"),
      (184.50, 186.40, "Beth! Sweetie! Bring it back, please!")]),
  ("3.48", "R", 1, "Hmm. I did not think this through.", [(187.98, 189.60, None)]),
 ]),
]


def portal(size_w, angle_deg=-18, color=(246, 236, 222)):
    """The project's card icon: a green portal, a wobbly ring with a swirl inside, in the same cream line style as the
    feather, the leaf and the peach. The canvas is as wide and short as theirs, so the cards keep their spacing.
    Drawn at 4x, then downsampled."""
    k = 4
    w, h = size_w * k, int(size_w * 0.62) * k
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx, cy, r = 0.5 * w, 0.52 * h, 0.40 * h
    ring = []
    for i in range(241):                               # the rim: a circle with a soft wobble, like the portal's edge
        a = 2 * math.pi * i / 240
        rr = r * (1 + 0.045 * math.sin(5 * a + 0.6) + 0.03 * math.sin(9 * a + 2.1))
        ring.append((cx + rr * math.cos(a), cy + rr * 0.92 * math.sin(a)))
    d.polygon(ring, fill=(110, 196, 64, 120))
    glow = [(cx + (x - cx) * 0.62, cy + (y - cy) * 0.62) for x, y in ring]
    d.polygon(glow, fill=(180, 238, 112, 90))
    spiral = []                                        # the swirl: two and a half turns from the middle outwards
    for i in range(301):
        t = i / 300
        a = -t * 5 * math.pi
        rr = r * 0.80 * t ** 0.9
        spiral.append((cx + rr * math.cos(a), cy + rr * 0.92 * math.sin(a)))
    d.line(spiral, fill=(214, 246, 168, 235), width=int(2.2 * k), joint="curve")
    d.line(ring + [ring[0]], fill=color + (255,), width=int(2.6 * k), joint="curve")
    rd = 0.07 * r
    d.ellipse([cx - rd, cy - rd, cx + rd, cy + rd], fill=(236, 252, 214, 255))
    im = im.rotate(angle_deg + 18, resample=Image.BICUBIC, expand=True)
    return im.resize((im.width // k, im.height // k), Image.LANCZOS)


TEXT = dict(bar="RICK AND MORTY: AIFU EDITION", title="Rick and Morty",
            chips=[["R", "MO", "J", "B", "S"], ["X1", "X2", "X3", "PR", "W"]],
            vid="M", icon=portal, bg=((6, 12, 14), (26, 60, 40)), web_size=(960, 540))

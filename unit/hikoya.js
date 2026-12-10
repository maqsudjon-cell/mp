(function () {
  const data = window.HIKOYA_DATA;
  const openButton = document.getElementById("open-hikoya");
  if (!data || !openButton) return;

  const TOKEN = /\[\[([^\[\]|]+)(?:\|([^\]]+))?\]\]/g;
  function replaceTokens(sentence, fn) {
    TOKEN.lastIndex = 0;
    return sentence.replace(TOKEN, fn);
  }
  const UNITS = [1, 2, 3, 4, 5];
  const SCENE_IMG = "/unit/hikoya-img/";
  const SCENES = {
    1: [
      { from: 1, alt: "A director in a beret points at a science-fiction wedding set at dawn.", uz: "Rejissyor ertalabki suratga olishni rejalashtiradi" },
      { from: 2, alt: "The shy, well-built male star with fair hair helps a crew member pick up papers.", uz: "Bosh qahramon: tortinchoq, mehribon aktyor" },
      { from: 4, alt: "The slim actress with golden wavy hair frowns at a lazy, disorganised assistant.", uz: "Aktrisa va dangasa yordamchi" },
      { from: 6, alt: "The two actors laugh at mismatched clothes in a costume room above a gym.", uz: "Kiyimlarni kiyib ko‘rish" },
      { from: 8, alt: "The actress shares her feelings with the actor, now in a formal suit.", uz: "His-tuyg‘ularni bo‘lishish va ishonch" },
      { from: 9, alt: "A fortune teller with a crystal ball, a raider near a treasure chest, and a cheering director.", uz: "Folbin, talonchi va xazina" }
    ],
    2: [
      { from: 1, alt: "A reporter types an article under a framed photo of a handsome actor.", uz: "Jurnalist maqola yozmoqda" },
      { from: 3, alt: "The actor makes pottery in his country garden beside his Alsatian dog.", uz: "Tabiatga yaqin oddiy hayot" },
      { from: 5, alt: "The actor steers a boat on a film set with a mermaid, a vampire and a huge machine below.", uz: "Suv parisi va vampir haqidagi film" },
      { from: 6, alt: "The actor and a lawyer in love at a café; she points at a suitcase full of snacks.", uz: "Advokat bilan muhabbat" },
      { from: 7, alt: "At a fashion show the actor looks uncomfortable while the lawyer looks outstanding.", uz: "Moda ko‘rgazmasida" },
      { from: 8, alt: "The reporter interviews the actor in his pottery studio.", uz: "Intervyu va xulosa" }
    ],
    3: [
      { from: 1, alt: "Two travellers arrive at a cheerful guest-house; a local man gives directions.", uz: "Mehmonxonaga kelish" },
      { from: 2, alt: "A stormy night at a muddy camp-site with lightning and pouring rain.", uz: "Bo‘ronli, yomon boshlanish" },
      { from: 3, alt: "On a sunny beach the narrator holds his twisted ankle while a big snail crawls near.", uz: "Quyoshli plyaj va burilgan to‘piq" },
      { from: 4, alt: "Two friends look out of a mossy cave at a palace, a temple and a cathedral.", uz: "Diqqatga sazovor joylar" },
      { from: 5, alt: "Friends eat paella, curry and fruit at a crowded square with an open-air concert.", uz: "Mazali taomlar va konsert" },
      { from: 7, alt: "The two friends scuba-dive in clear water among colourful fish.", uz: "Suv ostida sho‘ng‘ish" },
      { from: 9, alt: "Children build a snowman on a snowy slope as the friends wave on the way to the ferry.", uz: "Qor, qorbobo va parom" }
    ],
    4: [
      { from: 1, alt: "A local woman gives two friends directions on a colourful coastal street.", uz: "Yo‘l so‘rash: “You can’t miss it”" },
      { from: 3, alt: "The friends shake hands with a local musician; a tiny old chalet stands on the hill.", uz: "Musiqachi bilan tasodifiy uchrashuv" },
      { from: 4, alt: "A misty coastal path with a cable car, a statue, a bridge, waves and a stale roll.", uz: "Yo‘l bo‘ylab: tovushlar va taom" },
      { from: 6, alt: "A Pacific sunset with windsurfers, a theme park, a skyscraper and a souvenir stall.", uz: "Suv sporti va quyosh botishi" },
      { from: 7, alt: "Their car has run out of petrol on a quiet forest road; a squirrel chases a bird.", uz: "Benzin tugab qoldi" },
      { from: 9, alt: "The friends relax by a peaceful lake near the old chalet at sunset.", uz: "Ko‘l bo‘yida tinchlik" }
    ],
    5: [
      { from: 1, alt: "A professor and his student sail a small boat into a dark rocky bay at night.", uz: "Oysiz tun, qo‘ltiqqa suzib kirish" },
      { from: 2, alt: "The two men, soaked and shivering, in a thunderstorm by their boat.", uz: "Yarim tunda bo‘ron" },
      { from: 3, alt: "A silver spaceship in a hole on the cliff; the student screams, the professor whispers.", uz: "Kosmik kema topiladi" },
      { from: 5, alt: "A grey-furred alien aims a strange tool; the student has fallen on the rocks.", uz: "Kulrang mo‘ynali maxluq" },
      { from: 7, alt: "At dawn they open the cage; the alien’s pet jumps into a pool as the spaceship flies off.", uz: "Qafas ochiladi, kema uchib ketadi" },
      { from: 9, alt: "Back home under a street lamp, and the professor writing the story at his desk.", uz: "Uyga qaytish va hikoya yozish" }
    ]
  };

  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const narrowQuery = window.matchMedia("(max-width: 700px)");
  const lookup = {};
  UNITS.forEach(unit => {
    lookup[unit] = new Map((data.words[unit] || []).map(word => [word.en, word]));
  });

  let unit = readUnit();
  let highlights = true;
  let testMode = false;
  let open = false;
  let activeButton = null;
  let speakingId = null;
  let keepAlive = null;

  const root = document.createElement("div");
  root.id = "hikoya";
  root.className = "hikoya";
  root.hidden = true;

  const bar = document.createElement("div");
  bar.className = "hikoya-bar";
  const tabs = document.createElement("div");
  tabs.className = "hikoya-units";
  tabs.setAttribute("role", "tablist");
  tabs.setAttribute("aria-label", "Unitni tanlang");
  const tabButtons = UNITS.map(n => {
    const button = document.createElement("button");
    button.type = "button";
    button.id = "hikoya-tab-" + n;
    button.setAttribute("role", "tab");
    button.setAttribute("aria-controls", "hikoya-panel");
    button.textContent = String(n);
    button.addEventListener("click", () => selectUnit(n));
    button.addEventListener("keydown", event => onTabKey(event, n));
    tabs.appendChild(button);
    return button;
  });

  const tools = document.createElement("div");
  tools.className = "hikoya-tools";
  const highlightButton = toolButton("Belgilar", "Belgilarni ko‘rsatish yoki yashirish");
  const testButton = toolButton("Sinov", "So‘zlarni yashirib, eslab ko‘ring");
  const speakButton = toolButton("O‘qish", "Hikoyani ovoz chiqarib o‘qish");
  tools.append(highlightButton, testButton, speakButton);
  bar.append(tabs, tools);

  const card = document.createElement("article");
  card.className = "hikoya-card";
  card.id = "hikoya-panel";
  card.setAttribute("role", "tabpanel");

  const kicker = document.createElement("p");
  kicker.className = "hikoya-kicker";
  const title = document.createElement("h2");
  title.className = "hikoya-title";
  title.lang = "en";
  title.tabIndex = -1;
  const coverage = document.createElement("div");
  coverage.className = "hikoya-coverage";
  const meter = document.createElement("div");
  meter.className = "hikoya-meter";
  meter.setAttribute("aria-hidden", "true");
  const meterFill = document.createElement("span");
  meter.appendChild(meterFill);
  const coverageText = document.createElement("p");
  coverage.append(meter, coverageText);

  const plot = document.createElement("section");
  plot.className = "hikoya-plot";
  const plotLabel = document.createElement("h3");
  plotLabel.id = "hikoya-plot-label";
  plotLabel.textContent = "Mazmun";
  const plotEn = document.createElement("p");
  plotEn.className = "hikoya-plot-en";
  plotEn.lang = "en";
  const plotUz = document.createElement("p");
  plotUz.className = "hikoya-plot-uz";
  plotUz.lang = "uz";
  plot.setAttribute("aria-labelledby", "hikoya-plot-label");
  plot.append(plotLabel, plotEn, plotUz);

  const story = document.createElement("div");
  story.className = "hikoya-story";
  story.lang = "en";

  const unused = document.createElement("details");
  unused.className = "hikoya-unused";
  const unusedSummary = document.createElement("summary");
  const unusedNote = document.createElement("p");
  const chips = document.createElement("div");
  chips.className = "hikoya-chips";
  unused.append(unusedSummary, unusedNote, chips);

  const closeButton = document.createElement("button");
  closeButton.type = "button";
  closeButton.className = "hikoya-close";
  closeButton.textContent = "Yopish";

  card.append(kicker, title, coverage, plot, story, unused, closeButton);
  root.append(bar, card);

  const pop = document.createElement("div");
  pop.className = "hikoya-pop";
  pop.hidden = true;
  pop.setAttribute("role", "dialog");
  pop.setAttribute("aria-modal", "false");
  pop.tabIndex = -1;
  document.body.append(root, pop);

  highlightButton.addEventListener("click", () => {
    highlights = !highlights;
    root.classList.toggle("is-plain", !highlights);
    highlightButton.setAttribute("aria-pressed", highlights ? "true" : "false");
  });
  testButton.addEventListener("click", () => {
    testMode = !testMode;
    root.classList.toggle("is-test", testMode);
    testButton.setAttribute("aria-pressed", testMode ? "true" : "false");
    story.querySelectorAll(".hikoya-word").forEach(button => {
      button.classList.toggle("is-hidden-answer", testMode);
      setWordAccess(button);
    });
    closePop();
  });
  speakButton.addEventListener("click", () => {
    if (speakingId === "all") stopSpeech();
    else speak(storyText(), "all", speakButton);
  });
  closeButton.addEventListener("click", closePanel);
  openButton.addEventListener("click", () => open ? closePanel() : openPanel());

  document.addEventListener("click", event => {
    if (pop.hidden) return;
    if (pop.contains(event.target)) return;
    if (activeButton && activeButton.contains(event.target)) return;
    closePop();
  });
  document.addEventListener("keydown", event => {
    if (event.key !== "Escape" || !open) return;
    if (!pop.hidden) {
      event.preventDefault();
      const back = activeButton;
      closePop();
      if (back) back.focus();
      return;
    }
    closePanel();
  });
  function syncChromeOffset() {
    const topbar = document.querySelector(".app-topbar");
    const bar = root.querySelector(".hikoya-bar");
    if (!topbar || !bar) return;
    const top = parseFloat(getComputedStyle(topbar).top) || 0;
    const height = topbar.getBoundingClientRect().height;
    const stick = Math.ceil(top + height + 12) + "px";
    const barHeight = Math.ceil(bar.getBoundingClientRect().height) + "px";
    document.body.style.setProperty("--hikoya-stick", stick);
    document.body.style.setProperty("--hikoya-bar", barHeight);
  }
  window.addEventListener("resize", () => {
    syncChromeOffset();
    if (!pop.hidden && activeButton) placePop(activeButton);
  });
  if (window.visualViewport) window.visualViewport.addEventListener("resize", syncChromeOffset);
  window.addEventListener("scroll", () => {
    if (!pop.hidden && activeButton && !narrowQuery.matches) placePop(activeButton);
  }, { passive: true });

  const dialogHikoya = document.getElementById("dialog-hikoya");
  if (dialogHikoya) {
    dialogHikoya.addEventListener("click", () => {
      const dialog = document.getElementById("app-dialog");
      if (dialog && dialog.close && (dialog.open || dialog.hasAttribute("open"))) dialog.close();
      else if (dialog) dialog.removeAttribute("open");
      if (!open) openPanel();
    });
  }

  function toolButton(label, description) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = label;
    button.setAttribute("aria-pressed", "false");
    button.setAttribute("aria-description", description);
    return button;
  }

  function readUnit() {
    try {
      const saved = Number(localStorage.getItem("yodla-hikoya-unit"));
      if (UNITS.includes(saved)) return saved;
    } catch (error) {}
    return 1;
  }

  function selectUnit(next) {
    unit = next;
    try { localStorage.setItem("yodla-hikoya-unit", String(unit)); } catch (error) {}
    stopSpeech();
    closePop();
    render();
    window.scrollTo({ top: 0, behavior: reduced ? "auto" : "smooth" });
  }

  function onTabKey(event, current) {
    const index = UNITS.indexOf(current);
    let next = null;
    if (event.key === "ArrowRight") next = UNITS[(index + 1) % UNITS.length];
    if (event.key === "ArrowLeft") next = UNITS[(index - 1 + UNITS.length) % UNITS.length];
    if (event.key === "Home") next = UNITS[0];
    if (event.key === "End") next = UNITS[UNITS.length - 1];
    if (next == null) return;
    event.preventDefault();
    selectUnit(next);
    document.getElementById("hikoya-tab-" + next).focus();
  }

  function openPanel() {
    open = true;
    root.hidden = false;
    document.body.classList.add("hikoya-open");
    openButton.setAttribute("aria-expanded", "true");
    render();
    syncChromeOffset();
    title.focus({ preventScroll: true });
    window.scrollTo({ top: 0, behavior: reduced ? "auto" : "smooth" });
  }

  function closePanel() {
    open = false;
    root.hidden = true;
    document.body.classList.remove("hikoya-open");
    openButton.setAttribute("aria-expanded", "false");
    stopSpeech();
    closePop();
    openButton.focus();
  }

  function usedKeys(story) {
    const used = new Set();
    story.sentences.forEach(sentence => {
      replaceTokens(sentence, (_, key) => {
        if (lookup[unit].has(key)) used.add(key);
        return "";
      });
    });
    return used;
  }

  function render() {
    const storyData = data.stories[unit];
    const words = data.words[unit] || [];
    const used = usedKeys(storyData);
    tabButtons.forEach((button, index) => {
      const selected = UNITS[index] === unit;
      button.setAttribute("aria-selected", selected ? "true" : "false");
      button.tabIndex = selected ? 0 : -1;
    });
    card.setAttribute("aria-labelledby", "hikoya-tab-" + unit);
    kicker.textContent = "Unit " + unit + " · Hikoya";
    title.textContent = storyData.title;
    const percent = words.length ? Math.round((used.size / words.length) * 100) : 0;
    meterFill.style.setProperty("--p", String(percent));
    coverageText.textContent = used.size + " / " + words.length + " so‘z ishlatildi";
    plotEn.textContent = storyData.plotEn;
    plotUz.textContent = storyData.plotUz;
    story.replaceChildren();
    const scenes = SCENES[unit] || [];
    storyData.sentences.forEach((sentence, index) => {
      const sceneIndex = scenes.findIndex(scene => scene.from === index + 1);
      if (sceneIndex !== -1) story.appendChild(renderScene(scenes, sceneIndex, storyData.sentences.length));
      story.appendChild(renderSentence(sentence, index));
    });
    const missed = words.filter(word => !used.has(word.en))
      .slice()
      .sort((a, b) => a.en.localeCompare(b.en));
    unusedSummary.textContent = "Ishlatilmagan so‘zlar (" + missed.length + ")";
    chips.replaceChildren();
    if (!missed.length) {
      unusedNote.hidden = false;
      unusedNote.textContent = "Bu hikoyada unitdagi barcha so‘zlar ishlatilgan.";
    } else {
      unusedNote.hidden = true;
      missed.forEach(word => chips.appendChild(wordButton(word.en, word.en, "hikoya-chip")));
    }
    root.classList.toggle("is-plain", !highlights);
    root.classList.toggle("is-test", testMode);
    highlightButton.setAttribute("aria-pressed", highlights ? "true" : "false");
    testButton.setAttribute("aria-pressed", testMode ? "true" : "false");
    syncSpeechLabels();
    if (!window.speechSynthesis) {
      speakButton.hidden = true;
      story.querySelectorAll(".hikoya-speak-one").forEach(button => { button.hidden = true; });
    }
  }

  function renderScene(scenes, sceneIndex, total) {
    const scene = scenes[sceneIndex];
    const next = scenes[sceneIndex + 1];
    const last = next ? next.from - 1 : total;
    const range = last > scene.from ? scene.from + "–" + last + "-gaplar" : scene.from + "-gap";
    const figure = document.createElement("figure");
    figure.className = "hikoya-scene";
    const frame = document.createElement("div");
    frame.className = "hikoya-scene-frame";
    const img = document.createElement("img");
    img.src = SCENE_IMG + "u" + unit + "-" + (sceneIndex + 1) + ".svg";
    img.alt = scene.alt;
    img.width = 1280;
    img.height = 720;
    img.loading = sceneIndex === 0 ? "eager" : "lazy";
    img.decoding = "async";
    img.addEventListener("load", () => frame.classList.add("is-loaded"));
    img.addEventListener("error", () => { figure.hidden = true; });
    frame.appendChild(img);
    const caption = document.createElement("figcaption");
    caption.lang = "uz";
    const tag = document.createElement("span");
    tag.className = "hikoya-scene-tag";
    tag.textContent = range;
    caption.append(tag, document.createTextNode(scene.uz));
    figure.append(frame, caption);
    return figure;
  }

  function renderSentence(sentence, index) {
    const row = document.createElement("div");
    row.className = "hikoya-sentence";
    const number = document.createElement("span");
    number.className = "hikoya-num";
    number.textContent = String(index + 1);
    const line = document.createElement("div");
    line.className = "hikoya-line";
    let last = 0;
    replaceTokens(sentence, (match, key, surface, offset) => {
      if (offset > last) line.appendChild(document.createTextNode(sentence.slice(last, offset)));
      const shown = surface || key;
      if (lookup[unit].has(key)) line.appendChild(wordButton(key, shown, "hikoya-word"));
      else line.appendChild(document.createTextNode(shown));
      last = offset + match.length;
      return match;
    });
    if (last < sentence.length) line.appendChild(document.createTextNode(sentence.slice(last)));
    const speakOne = document.createElement("button");
    speakOne.type = "button";
    speakOne.className = "hikoya-speak-one";
    speakOne.setAttribute("aria-label", (index + 1) + "-gapni o‘qish");
    speakOne.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 10v4h3l5 4V6L7 10H4zM16 9.5a3.5 3.5 0 0 1 0 5"/></svg>';
    const id = "s" + index;
    speakOne.addEventListener("click", () => {
      if (speakingId === id) stopSpeech();
      else speak(plain(sentence), id, speakOne);
    });
    row.append(number, line, speakOne);
    return row;
  }

  function wordButton(key, surface, className) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = className;
    button.dataset.key = key;
    button.dataset.surface = surface;
    const text = document.createElement("span");
    text.textContent = surface;
    button.appendChild(text);
    if (className === "hikoya-word" && testMode) button.classList.add("is-hidden-answer");
    setWordAccess(button);
    button.addEventListener("click", event => {
      event.stopPropagation();
      if (testMode && button.classList.contains("is-hidden-answer")) {
        button.classList.remove("is-hidden-answer");
        setWordAccess(button);
      }
      if (activeButton === button && !pop.hidden) closePop();
      else showPop(button, key, surface);
    });
    return button;
  }

  function setWordAccess(button) {
    const hidden = button.classList.contains("is-hidden-answer");
    const text = button.querySelector("span");
    if (text) text.setAttribute("aria-hidden", hidden ? "true" : "false");
    if (hidden) button.setAttribute("aria-label", "Yashirin so‘z. Ochish uchun bosing.");
    else button.removeAttribute("aria-label");
  }

  function showPop(button, key, surface) {
    const word = lookup[unit].get(key);
    if (!word) return;
    if (activeButton) activeButton.setAttribute("aria-expanded", "false");
    activeButton = button;
    button.setAttribute("aria-expanded", "true");
    const lemma = lemmaLine(key, surface);
    const alts = word.alts && word.alts.length ? "Yana: " + word.alts.join(", ") : "";
    pop.replaceChildren();
    const head = document.createElement("div");
    head.className = "hikoya-pop-head";
    const titles = document.createElement("div");
    const en = document.createElement("p");
    en.className = "hikoya-pop-en";
    en.id = "hikoya-pop-en";
    en.textContent = surface;
    titles.appendChild(en);
    if (lemma) {
      const small = document.createElement("p");
      small.className = "hikoya-pop-lemma";
      small.textContent = lemma;
      titles.appendChild(small);
    }
    const close = document.createElement("button");
    close.type = "button";
    close.className = "hikoya-pop-close";
    close.setAttribute("aria-label", "Yopish");
    close.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 6 12 12M18 6 6 18"/></svg>';
    close.addEventListener("click", () => {
      const back = activeButton;
      closePop();
      if (back) back.focus();
    });
    head.append(titles, close);
    const pos = document.createElement("p");
    pos.className = "hikoya-pop-pos";
    pos.textContent = word.pos || "";
    const def = document.createElement("p");
    def.className = "hikoya-pop-def";
    def.lang = "en";
    def.textContent = word.def;
    const uz = document.createElement("p");
    uz.className = "hikoya-pop-uz";
    uz.lang = "uz";
    uz.textContent = word.uz;
    pop.append(head, pos, def, uz);
    if (alts) {
      const extra = document.createElement("p");
      extra.className = "hikoya-pop-alts";
      extra.lang = "uz";
      extra.textContent = alts;
      pop.appendChild(extra);
    }
    if (word.note) {
      const note = document.createElement("p");
      note.className = "hikoya-pop-note";
      note.textContent = word.note;
      pop.appendChild(note);
    }
    pop.setAttribute("aria-labelledby", "hikoya-pop-en");
    pop.hidden = false;
    placePop(button);
    pop.focus({ preventScroll: true });
  }

  function lemmaLine(key, surface) {
    if (key.toLowerCase() === surface.toLowerCase()) return "";
    return key;
  }

  function placePop(anchor) {
    const sheet = narrowQuery.matches;
    pop.classList.toggle("is-sheet", sheet);
    if (sheet) {
      pop.style.top = "auto";
      pop.style.left = "";
      anchor.scrollIntoView({ block: "center", behavior: reduced ? "auto" : "smooth" });
      return;
    }
    pop.style.top = "0px";
    pop.style.left = "0px";
    const rect = anchor.getBoundingClientRect();
    const width = pop.offsetWidth;
    const height = pop.offsetHeight;
    const card = root.querySelector(".hikoya-card").getBoundingClientRect();
    let top = Math.min(Math.max(12, rect.top), window.innerHeight - height - 12);
    let left = card.right + 16;
    if (left + width > window.innerWidth - 12) left = card.left - width - 16;
    if (left < 12) {
      top = rect.bottom + 8;
      left = rect.left;
      if (top + height > window.innerHeight - 12) top = Math.max(12, rect.top - height - 8);
      left = Math.max(12, Math.min(left, window.innerWidth - width - 12));
    }
    pop.style.top = top + "px";
    pop.style.left = left + "px";
  }

  function closePop() {
    pop.hidden = true;
    if (activeButton) activeButton.setAttribute("aria-expanded", "false");
    activeButton = null;
  }

  function plain(sentence) {
    return replaceTokens(sentence, (_, key, surface) => surface || key);
  }

  function storyText() {
    return data.stories[unit].sentences.map(plain).join(" ");
  }

  function speak(text, id, button) {
    if (!window.speechSynthesis) return;
    stopSpeech();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = "en-GB";
    utterance.rate = 0.92;
    const voice = pickVoice();
    if (voice) utterance.voice = voice;
    speakingId = id;
    utterance.onend = () => { if (speakingId === id) finishSpeech(); };
    utterance.onerror = () => { if (speakingId === id) finishSpeech(); };
    syncSpeechLabels(button);
    window.speechSynthesis.speak(utterance);
    keepAlive = window.setInterval(() => {
      if (!window.speechSynthesis.speaking) {
        window.clearInterval(keepAlive);
        keepAlive = null;
        return;
      }
      window.speechSynthesis.pause();
      window.speechSynthesis.resume();
    }, 10000);
  }

  function pickVoice() {
    const voices = window.speechSynthesis.getVoices();
    return voices.find(voice => voice.lang === "en-GB")
      || voices.find(voice => /^en[-_]/i.test(voice.lang || ""))
      || null;
  }

  function stopSpeech() {
    if (window.speechSynthesis) window.speechSynthesis.cancel();
    finishSpeech();
  }

  function finishSpeech() {
    speakingId = null;
    if (keepAlive) {
      window.clearInterval(keepAlive);
      keepAlive = null;
    }
    syncSpeechLabels();
  }

  function syncSpeechLabels(active) {
    speakButton.textContent = speakingId === "all" ? "To‘xtat" : "O‘qish";
    speakButton.setAttribute("aria-pressed", speakingId === "all" ? "true" : "false");
    story.querySelectorAll(".hikoya-speak-one").forEach(button => {
      const pressed = active === button && speakingId && speakingId !== "all";
      button.setAttribute("aria-pressed", pressed ? "true" : "false");
    });
  }

  if (window.speechSynthesis) {
    window.speechSynthesis.onvoiceschanged = () => {};
  }
  render();
})();

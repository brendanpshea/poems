(() => {
  const DATA = window.ANTHOLOGY_DATA;
  if (!DATA) return;

  const poems = DATA.poems;
  const escapeHtml = (window.AnthologyUI && window.AnthologyUI.escapeHtml) || ((s) => String(s));

  const STORAGE_KEY = "anthology_remixes_v1";
  const STOPWORDS = new Set([
    "a", "an", "and", "are", "as", "at", "be", "but", "by", "for", "from", "had",
    "has", "have", "he", "her", "his", "i", "if", "in", "into", "is", "it", "its",
    "me", "my", "no", "nor", "not", "of", "on", "or", "our", "she", "so", "that",
    "the", "thee", "their", "them", "then", "there", "they", "thine", "this", "thou",
    "thy", "to", "us", "was", "we", "were", "what", "when", "where", "which", "who",
    "will", "with", "would", "ye", "you", "your"
  ]);

  const VERSION_KEY = "anthologyGameVersion";

  // The games play either the older ("classic") text or, where one exists,
  // the modern translation. A poem with only a modern text always uses it.
  function hasVersionChoice(poem) {
    return !!poem.modern && !poem.modern_only;
  }

  function versionView(poem, version) {
    if (!poem.modern || (version !== "modern" && !poem.modern_only)) return poem;
    const m = poem.modern;
    return Object.assign({}, poem, {
      title: m.title || poem.title,
      verse: m.verse,
      verse_lines: m.verse_lines || m.verse.split("\n").filter((l) => l.trim()).length,
      playingModern: true,
    });
  }

  const gameState = {
    version: localStorage.getItem(VERSION_KEY) === "classic" ? "classic" : "modern",
    source: null, // the anthology entry; `poem` is the version of it being played
    poem: poems.find((p) => p.verse_lines <= 12) || poems[0],
    mode: "cloze",
    clozeRate: 0.3,
    clozeSeed: 1,
    clozeShowHints: false,
    clozeRevealOriginal: false,
    clozeEntries: {}, // tokenKey -> user typed string
    clozeTokens: [],  // parsed line tokens for current poem
    scrambleLines: [],
    scrambleCompare: false,
    scrambleShowHints: false,
    ghostLevel: "first", // "50", "75", "first", "blank"
    ghostEntries: {}, // lineIdx -> typed line
    ghostReveal: {},  // lineIdx -> bool
    ghostCompare: false,
  };

  const playSearchInput = document.getElementById("playSearchInput");
  const playPoemSelect = document.getElementById("playPoemSelect");
  const playRandomBtn = document.getElementById("playRandomBtn");
  const playShortBtn = document.getElementById("playShortBtn");
  const gameStage = document.getElementById("gameStage");
  const remixCountBadge = document.getElementById("remixCountBadge");

  function getRemixes() {
    try {
      return JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]");
    } catch {
      return [];
    }
  }

  function saveRemix(entry) {
    const list = getRemixes();
    list.unshift({
      id: Date.now(),
      createdAt: new Date().toLocaleDateString(),
      ...entry,
    });
    localStorage.setItem(STORAGE_KEY, JSON.stringify(list));
    updateRemixBadge();
  }

  function deleteRemix(id) {
    const list = getRemixes().filter((r) => r.id !== id);
    localStorage.setItem(STORAGE_KEY, JSON.stringify(list));
    updateRemixBadge();
    renderGame();
  }

  function updateRemixBadge() {
    if (remixCountBadge) remixCountBadge.textContent = String(getRemixes().length);
  }

  function populatePlaySelect(query = "") {
    const q = query.trim().toLowerCase();
    const list = poems.filter((p) => {
      if (!q) return true;
      return `${p.title} ${p.author} ${p.origin}`.toLowerCase().includes(q);
    });
    playPoemSelect.innerHTML = "";
    for (const p of list.slice(0, 300)) {
      const opt = document.createElement("option");
      opt.value = String(p.id);
      opt.textContent = `${p.title} — ${p.author} (${p.verse_lines}L)`;
      if (gameState.poem && p.id === gameState.poem.id) opt.selected = true;
      playPoemSelect.appendChild(opt);
    }
    if (!list.length) {
      const opt = document.createElement("option");
      opt.textContent = "No matching poems";
      playPoemSelect.appendChild(opt);
    }
  }

  function seededRandom(seed) {
    let x = Math.sin(seed) * 10000;
    return () => {
      x = Math.sin(x + 1.2345) * 10000;
      return x - Math.floor(x);
    };
  }

  function normWord(w) {
    return w.toLowerCase().replace(/^[^a-z0-9]+|[^a-z0-9]+$/g, "");
  }

  function splitPoemUnits(verse) {
    const rawLines = verse.split("\n").map((l) => l.trim()).filter(Boolean);
    const hasProseBlock = rawLines.some((l) => l.length > 110);
    if (!hasProseBlock && rawLines.length > 2) {
      return { units: rawLines, segmented: false };
    }

    const splitSentences = (text) =>
      text
        .split(/(?<=[.!?]["”’'»)]?)\s+/)
        .map((s) => s.trim())
        .filter(Boolean);

    let units = [];
    for (const line of rawLines) {
      if (line.length > 90) {
        const parts = splitSentences(line);
        units.push(...parts);
      } else {
        units.push(line);
      }
    }

    // If a single-paragraph prose translation has only 1-2 sentences, split further on ; or :
    if (units.length <= 2 && rawLines.some((l) => l.length > 110)) {
      const deeper = [];
      for (const u of units) {
        if (u.length > 80) {
          deeper.push(
            ...u
              .split(/(?<=[;:])\s+/)
              .map((s) => s.trim())
              .filter(Boolean)
          );
        } else {
          deeper.push(u);
        }
      }
      units = deeper;
    }

    // Final fallback on comma boundaries if still <= 2 units for a long prose block
    if (units.length <= 2 && rawLines.some((l) => l.length > 140)) {
      const clauses = [];
      for (const u of units) {
        if (u.length > 90) {
          clauses.push(
            ...u
              .split(/(?<=,)\s+(?=[A-Za-z“"'])/)
              .map((s) => s.trim())
              .filter(Boolean)
          );
        } else {
          clauses.push(u);
        }
      }
      if (clauses.length > units.length) units = clauses;
    }

    const segmented =
      units.length !== rawLines.length ||
      units.some((u, idx) => u !== rawLines[idx]);
    return { units, segmented };
  }

  function preparePoem(source) {
    source = poems.find((x) => x.id === source.id) || source;
    const poem = versionView(source, gameState.version);
    gameState.source = source;
    gameState.poem = poem;
    gameState.clozeSeed = (gameState.clozeSeed % 997) + 1;
    gameState.clozeEntries = {};
    gameState.clozeRevealOriginal = false;
    buildClozeTokens();

    const { units, segmented } = splitPoemUnits(poem.verse);
    gameState.scrambleSegmented = segmented;
    gameState.scrambleLines = units.map((text, idx) => ({ origIdx: idx, text }));
    shuffleArray(gameState.scrambleLines, gameState.clozeSeed + poem.id);
    gameState.scrambleCompare = false;

    gameState.ghostEntries = {};
    gameState.ghostReveal = {};
    gameState.ghostCompare = false;

    if (playPoemSelect) playPoemSelect.value = String(poem.id);
    renderGame();
  }

  function shuffleArray(arr, seed) {
    const rnd = seededRandom(seed);
    for (let i = arr.length - 1; i > 0; i--) {
      const j = Math.floor(rnd() * (i + 1));
      [arr[i], arr[j]] = [arr[j], arr[i]];
    }
    // Avoid trivial identical order when >= 2 lines
    if (arr.length >= 2 && arr.every((item, idx) => item.origIdx === idx)) {
      [arr[0], arr[1]] = [arr[1], arr[0]];
    }
  }

  function buildClozeTokens() {
    const lines = gameState.poem.verse.split("\n");
    const rnd = seededRandom(gameState.clozeSeed * 31 + gameState.poem.id);
    const parsed = [];
    const candidates = [];

    lines.forEach((line, lIdx) => {
      if (!line.trim()) {
        parsed.push({ blankLine: true, parts: [] });
        return;
      }
      // Split preserving whitespace and punctuation cleanly
      const rawParts = line.split(/(\s+)/);
      const parts = rawParts.map((tok, tIdx) => {
        if (/^\s+$/.test(tok) || !tok) {
          return { space: true, raw: tok };
        }
        const m = tok.match(/^([^A-Za-z0-9']*)([A-Za-z0-9'’-]+)([^A-Za-z0-9']*)$/);
        if (!m) return { space: false, raw: tok, word: tok, prefix: "", suffix: "", hidden: false };
        const [, prefix, core, suffix] = m;
        const clean = normWord(core);
        const key = `${lIdx}-${tIdx}`;
        const eligible = clean.length >= 3 && !STOPWORDS.has(clean);
        const item = { space: false, key, raw: tok, prefix, word: core, suffix, clean, eligible, hidden: false };
        if (eligible) candidates.push(item);
        return item;
      });
      parsed.push({ blankLine: false, parts });
    });

    // Pick target fraction of eligible content words
    const targetCount = Math.max(1, Math.round(candidates.length * gameState.clozeRate));
    const shuffledCandidates = candidates.slice();
    for (let i = shuffledCandidates.length - 1; i > 0; i--) {
      const j = Math.floor(rnd() * (i + 1));
      [shuffledCandidates[i], shuffledCandidates[j]] = [shuffledCandidates[j], shuffledCandidates[i]];
    }
    shuffledCandidates.slice(0, targetCount).forEach((c) => {
      c.hidden = true;
    });

    gameState.clozeTokens = parsed;
  }

  function versionToggleHtml() {
    const src = gameState.source;
    if (!src || !src.modern) return "";
    if (!hasVersionChoice(src)) return `<span class="game-version-note">Modern translation</span>`;
    const btn = (v, label) =>
      `<button type="button" class="version-tab${gameState.version === v ? " active" : ""}" data-game-version="${v}">${label}</button>`;
    return `<div class="version-tabs game-version-tabs" role="group" aria-label="Text to practice">${btn("modern", "Modern")}${btn("classic", "Classic")}</div>`;
  }

  function renderGameHeader(p) {
    return `
      <div class="game-header">
        <div>
          <h2>${escapeHtml(p.title)}</h2>
          <div class="game-subtitle">${escapeHtml(p.author)} (${escapeHtml(p.author_dates)}) · ${escapeHtml(p.origin)} · ${p.verse_lines} lines${p.playingModern ? " · modern translation" : ""}</div>
        </div>
        <div class="game-header-actions">
          ${versionToggleHtml()}
          <button id="openInReaderBtn" class="btn btn-ghost btn-sm">Read Full Bio &amp; Notes</button>
        </div>
      </div>
    `;
  }

  function renderGame() {
    const p = gameState.poem;
    if (gameState.mode === "notebook") {
      renderNotebook();
      return;
    }
    if (gameState.mode === "cloze") {
      renderCloze(p);
    } else if (gameState.mode === "scramble") {
      renderScramble(p);
    } else if (gameState.mode === "ghost") {
      renderGhost(p);
    }

    gameStage.querySelectorAll("[data-game-version]").forEach((btn) => {
      btn.addEventListener("click", () => {
        if (btn.dataset.gameVersion === gameState.version) return;
        gameState.version = btn.dataset.gameVersion;
        localStorage.setItem(VERSION_KEY, gameState.version);
        preparePoem(gameState.source);
      });
    });

    const openReaderBtn = document.getElementById("openInReaderBtn");
    if (openReaderBtn) {
      openReaderBtn.addEventListener("click", () => {
        if (window.AnthologyUI && window.AnthologyUI.openPoemById) {
          window.AnthologyUI.openPoemById(p.id);
        }
      });
    }
  }

  function renderCloze(p) {
    let totalHidden = 0;
    let exactCount = 0;
    let variantCount = 0;

    const linesHtml = gameState.clozeTokens
      .map((lineObj) => {
        if (lineObj.blankLine) return `<div class="cloze-stanza-break"></div>`;
        const inner = lineObj.parts
          .map((tok) => {
            if (tok.space) return tok.raw;
            if (!tok.hidden) return escapeHtml(tok.raw);
            totalHidden++;
            const val = gameState.clozeEntries[tok.key] || "";
            const normVal = normWord(val);
            let cls = "cloze-input";
            if (normVal) {
              if (normVal === tok.clean) {
                cls += " is-exact";
                exactCount++;
              } else {
                cls += " is-variant";
                variantCount++;
              }
            }
            const widthCh = Math.max(tok.word.length + 2, 6);
            const placeholder = gameState.clozeShowHints
              ? `${tok.word[0]}${"·".repeat(Math.max(1, tok.word.length - 1))}`
              : "";
            const revealHtml = gameState.clozeRevealOriginal
              ? `<span class="word-reveal-pill">(${escapeHtml(tok.word)})</span>`
              : "";
            return `${escapeHtml(tok.prefix)}<input class="${cls}" data-cloze-key="${tok.key}" style="width:${widthCh}ch" value="${escapeHtml(val)}" placeholder="${escapeHtml(placeholder)}" aria-label="Word blank" />${revealHtml}${escapeHtml(tok.suffix)}`;
          })
          .join("");
        return `<div class="cloze-line">${inner}</div>`;
      })
      .join("");

    const filled = exactCount + variantCount;
    const compareHtml =
      filled > 0 || gameState.clozeRevealOriginal
        ? buildClozeCompare(p)
        : "";

    gameStage.innerHTML = `
      ${renderGameHeader(p)}
      <div class="game-controls">
        <label style="font-size:0.85rem;color:var(--muted)">Blank density:
          <select id="clozeDensity">
            <option value="0.2" ${gameState.clozeRate === 0.2 ? "selected" : ""}>Gentle (20%)</option>
            <option value="0.3" ${gameState.clozeRate === 0.3 ? "selected" : ""}>Balanced (30%)</option>
            <option value="0.5" ${gameState.clozeRate === 0.5 ? "selected" : ""}>Deep (50%)</option>
          </select>
        </label>
        <button id="clozeReseedBtn" class="btn btn-ghost btn-sm">Pick Different Words</button>
        <button id="clozeHintBtn" class="btn btn-ghost btn-sm">${gameState.clozeShowHints ? "Hide First-Letter Hints" : "Show First-Letter Hints"}</button>
        <button id="clozeRevealBtn" class="btn btn-ghost btn-sm">${gameState.clozeRevealOriginal ? "Hide Poet's Words" : "Peek Poet's Words"}</button>
        <button id="clozeSaveRemixBtn" class="btn btn-primary btn-sm">Save My Remix</button>
      </div>
      <div class="status-banner">
        <span><strong>${filled} / ${totalHidden}</strong> blanks filled · <span style="color:#4c8c5b">${exactCount} matched</span> · <span style="color:#c88a2b">${variantCount} creative variants</span></span>
        <span style="color:var(--muted)">Type from memory or invent your own words!</span>
      </div>
      <div class="cloze-verse">${linesHtml}</div>
      ${compareHtml}
    `;

    gameStage.querySelectorAll(".cloze-input").forEach((inp) => {
      inp.addEventListener("input", (e) => {
        const key = e.target.dataset.clozeKey;
        gameState.clozeEntries[key] = e.target.value;
        // Update styling live without losing focus
        const tok = findClozeToken(key);
        const nv = normWord(e.target.value);
        e.target.classList.remove("is-exact", "is-variant");
        if (nv && tok) {
          e.target.classList.add(nv === tok.clean ? "is-exact" : "is-variant");
        }
        updateClozeStatusAndCompare(p);
      });
    });

    document.getElementById("clozeDensity").addEventListener("change", (e) => {
      gameState.clozeRate = parseFloat(e.target.value);
      gameState.clozeEntries = {};
      buildClozeTokens();
      renderGame();
    });
    document.getElementById("clozeReseedBtn").addEventListener("click", () => {
      gameState.clozeSeed++;
      gameState.clozeEntries = {};
      buildClozeTokens();
      renderGame();
    });
    document.getElementById("clozeHintBtn").addEventListener("click", () => {
      gameState.clozeShowHints = !gameState.clozeShowHints;
      renderGame();
    });
    document.getElementById("clozeRevealBtn").addEventListener("click", () => {
      gameState.clozeRevealOriginal = !gameState.clozeRevealOriginal;
      renderGame();
    });
    document.getElementById("clozeSaveRemixBtn").addEventListener("click", () => {
      const userText = assembleClozeVerse(false);
      saveRemix({
        mode: "Gentle Cloze",
        baseTitle: p.title,
        baseAuthor: p.author,
        text: userText,
      });
      alert("Saved your poem remix to the Remix Notebook!");
    });
  }

  function findClozeToken(key) {
    for (const lineObj of gameState.clozeTokens) {
      for (const tok of lineObj.parts) {
        if (tok.key === key) return tok;
      }
    }
    return null;
  }

  function assembleClozeVerse(highlightHtml = false) {
    return gameState.clozeTokens
      .map((lineObj) => {
        if (lineObj.blankLine) return "";
        return lineObj.parts
          .map((tok) => {
            if (tok.space) return tok.raw;
            if (!tok.hidden) return highlightHtml ? escapeHtml(tok.raw) : tok.raw;
            const typed = (gameState.clozeEntries[tok.key] || "").trim();
            if (!typed) {
              return highlightHtml ? `<span class="hl-variant">____</span>` : "____";
            }
            const isVariant = normWord(typed) !== tok.clean;
            const textOut = `${tok.prefix}${typed}${tok.suffix}`;
            if (highlightHtml && isVariant) {
              return `<span class="hl-variant">${escapeHtml(textOut)}</span>`;
            }
            return highlightHtml ? escapeHtml(textOut) : textOut;
          })
          .join("");
      })
      .join("\n");
  }

  function buildClozeCompare(p) {
    return `
      <div id="clozeCompareGrid" class="compare-grid">
        <div class="compare-box">
          <h3>Your Version</h3>
          <div class="compare-verse">${assembleClozeVerse(true)}</div>
        </div>
        <div class="compare-box">
          <h3>${escapeHtml(p.author)}'s Original</h3>
          <div class="compare-verse">${escapeHtml(p.verse)}</div>
        </div>
      </div>
    `;
  }

  function updateClozeStatusAndCompare(p) {
    const grid = document.getElementById("clozeCompareGrid");
    if (grid) {
      grid.outerHTML = buildClozeCompare(p);
    } else {
      const container = document.createElement("div");
      container.innerHTML = buildClozeCompare(p);
      gameStage.appendChild(container.firstElementChild);
    }
  }

  function renderScramble(p) {
    const inOrderCount = gameState.scrambleLines.filter((l, i) => l.origIdx === i).length;
    const total = gameState.scrambleLines.length;

    const listHtml = gameState.scrambleLines
      .map((item, idx) => {
        const isRight = gameState.scrambleShowHints && item.origIdx === idx;
        return `
          <div class="scramble-item ${isRight ? "in-place" : ""}" draggable="true" data-idx="${idx}">
            <span class="badge">${idx + 1}</span>
            <span class="scramble-text">${escapeHtml(item.text)}</span>
            <div class="scramble-actions">
              <button class="btn btn-ghost btn-sm move-up" data-idx="${idx}" ${idx === 0 ? "disabled" : ""} title="Move Up">↑</button>
              <button class="btn btn-ghost btn-sm move-down" data-idx="${idx}" ${idx === total - 1 ? "disabled" : ""} title="Move Down">↓</button>
            </div>
          </div>
        `;
      })
      .join("");

    const userArrangement = gameState.scrambleLines.map((x) => x.text).join("\n");
    const compareHtml = gameState.scrambleCompare
      ? `
        <div class="compare-grid">
          <div class="compare-box">
            <h3>Your Arrangement</h3>
            <div class="compare-verse">${escapeHtml(userArrangement)}</div>
          </div>
          <div class="compare-box">
            <h3>Original Order</h3>
            <div class="compare-verse">${escapeHtml(p.verse)}</div>
          </div>
        </div>
      `
      : "";

    gameStage.innerHTML = `
      ${renderGameHeader(p)}
      <div class="game-controls">
        <button id="scrambleShuffleBtn" class="btn btn-ghost btn-sm">Reshuffle Lines</button>
        <button id="scrambleHintBtn" class="btn btn-ghost btn-sm">${gameState.scrambleShowHints ? "Hide Position Hints" : "Show Position Hints"}</button>
        <button id="scrambleCompareBtn" class="btn btn-ghost btn-sm">${gameState.scrambleCompare ? "Hide Original" : "Compare with Original"}</button>
        <button id="scrambleSaveBtn" class="btn btn-primary btn-sm">Save My Arrangement</button>
      </div>
      <div class="status-banner">
        <span><strong>${inOrderCount} / ${total}</strong> ${gameState.scrambleSegmented ? "sentences/clauses" : "lines"} in original position</span>
        <span style="color:var(--muted)">${gameState.scrambleSegmented ? "Prose poem segmented by sentence/clause · " : ""}Drag or use ↑ / ↓ arrows to reorder</span>
      </div>
      <div id="scrambleList" class="scramble-list">${listHtml}</div>
      ${compareHtml}
    `;

    let dragSrcIdx = null;
    gameStage.querySelectorAll(".scramble-item").forEach((el) => {
      el.addEventListener("dragstart", (e) => {
        dragSrcIdx = Number(el.dataset.idx);
        el.classList.add("dragging");
        e.dataTransfer.effectAllowed = "move";
      });
      el.addEventListener("dragend", () => el.classList.remove("dragging"));
      el.addEventListener("dragover", (e) => e.preventDefault());
      el.addEventListener("drop", (e) => {
        e.preventDefault();
        const targetIdx = Number(el.dataset.idx);
        if (dragSrcIdx === null || dragSrcIdx === targetIdx) return;
        const [moved] = gameState.scrambleLines.splice(dragSrcIdx, 1);
        gameState.scrambleLines.splice(targetIdx, 0, moved);
        renderGame();
      });
    });

    gameStage.querySelectorAll(".move-up").forEach((btn) => {
      btn.addEventListener("click", () => {
        const i = Number(btn.dataset.idx);
        if (i > 0) {
          [gameState.scrambleLines[i - 1], gameState.scrambleLines[i]] = [
            gameState.scrambleLines[i],
            gameState.scrambleLines[i - 1],
          ];
          renderGame();
        }
      });
    });
    gameStage.querySelectorAll(".move-down").forEach((btn) => {
      btn.addEventListener("click", () => {
        const i = Number(btn.dataset.idx);
        if (i < gameState.scrambleLines.length - 1) {
          [gameState.scrambleLines[i + 1], gameState.scrambleLines[i]] = [
            gameState.scrambleLines[i],
            gameState.scrambleLines[i + 1],
          ];
          renderGame();
        }
      });
    });

    document.getElementById("scrambleShuffleBtn").addEventListener("click", () => {
      gameState.clozeSeed++;
      shuffleArray(gameState.scrambleLines, gameState.clozeSeed * 17 + p.id);
      renderGame();
    });
    document.getElementById("scrambleHintBtn").addEventListener("click", () => {
      gameState.scrambleShowHints = !gameState.scrambleShowHints;
      renderGame();
    });
    document.getElementById("scrambleCompareBtn").addEventListener("click", () => {
      gameState.scrambleCompare = !gameState.scrambleCompare;
      renderGame();
    });
    document.getElementById("scrambleSaveBtn").addEventListener("click", () => {
      saveRemix({
        mode: "Line Scramble",
        baseTitle: p.title,
        baseAuthor: p.author,
        text: userArrangement,
      });
      alert("Saved your arrangement to the Remix Notebook!");
    });
  }

  function makeGhostPrompt(line, level, seed) {
    if (level === "blank") return "Write this line from memory…";
    const isShort = (w) => w.replace(/['’-]/g, "").length <= 3;
    if (level === "first") {
      return line.replace(/[A-Za-z0-9'’-]+/g, (w) => {
        if (isShort(w)) return w;
        return w[0] + "_".repeat(Math.min(w.length - 1, 6));
      });
    }
    const hideFrac = level === "75" ? 0.75 : 0.5;
    const rnd = seededRandom(seed);
    return line.replace(/[A-Za-z0-9'’-]+/g, (w) => {
      if (isShort(w)) return w;
      if (rnd() < hideFrac) return "_".repeat(Math.min(w.length, 6));
      return w;
    });
  }

  function renderGhost(p) {
    const { units: lines, segmented } = splitPoemUnits(p.verse);
    let matchedLines = 0;

    const rowsHtml = lines
      .map((line, idx) => {
        const prompt = gameState.ghostReveal[idx]
          ? line
          : makeGhostPrompt(line, gameState.ghostLevel, idx * 19 + p.id);
        const val = gameState.ghostEntries[idx] || "";
        const normOrig = normWord(line.replace(/\s+/g, " "));
        const normUser = normWord(val.replace(/\s+/g, " "));
        let cls = "ghost-input";
        if (val.trim()) {
          if (normUser === normOrig) {
            cls += " is-exact";
            matchedLines++;
          } else {
            cls += " is-variant";
          }
        }
        return `
          <div class="ghost-line-row">
            <div class="ghost-prompt">
              <span>${escapeHtml(prompt)}</span>
              <button class="btn btn-ghost btn-sm ghost-peek-btn" data-line-idx="${idx}" style="float:right;padding:0.1rem 0.4rem;font-size:0.72rem">${gameState.ghostReveal[idx] ? "Hide" : "Peek"}</button>
            </div>
            <input class="${cls}" data-ghost-idx="${idx}" value="${escapeHtml(val)}" placeholder="Type or improvise line ${idx + 1}..." />
          </div>
        `;
      })
      .join("");

    const userText = lines
      .map((l, idx) => (gameState.ghostEntries[idx] || "").trim() || "…")
      .join("\n");

    const compareHtml = gameState.ghostCompare
      ? `
        <div class="compare-grid">
          <div class="compare-box">
            <h3>Your Recitation / Remix</h3>
            <div class="compare-verse">${escapeHtml(userText)}</div>
          </div>
          <div class="compare-box">
            <h3>${escapeHtml(p.author)}'s Original</h3>
            <div class="compare-verse">${escapeHtml(p.verse)}</div>
          </div>
        </div>
      `
      : "";

    gameStage.innerHTML = `
      ${renderGameHeader(p)}
      <div class="game-controls">
        <label style="font-size:0.85rem;color:var(--muted)">Scaffolding:
          <select id="ghostLevelSelect">
            <option value="50" ${gameState.ghostLevel === "50" ? "selected" : ""}>Easy (50% Words Shown)</option>
            <option value="75" ${gameState.ghostLevel === "75" ? "selected" : ""}>Medium (25% Words Shown)</option>
            <option value="first" ${gameState.ghostLevel === "first" ? "selected" : ""}>Ghost Letters (First Letters Only)</option>
            <option value="blank" ${gameState.ghostLevel === "blank" ? "selected" : ""}>Blank Page Recall</option>
          </select>
        </label>
        <button id="ghostCompareBtn" class="btn btn-ghost btn-sm">${gameState.ghostCompare ? "Hide Compare" : "Compare with Original"}</button>
        <button id="ghostSaveBtn" class="btn btn-primary btn-sm">Save My Remix</button>
      </div>
      <div class="status-banner">
        <span><strong>${matchedLines} / ${lines.length}</strong> lines recalled verbatim</span>
        <span style="color:var(--muted)">Step down scaffolding gradually as the cadence sticks.</span>
      </div>
      <div>${rowsHtml}</div>
      ${compareHtml}
    `;

    gameStage.querySelectorAll(".ghost-input").forEach((inp) => {
      inp.addEventListener("input", (e) => {
        const idx = Number(e.target.dataset.ghostIdx);
        gameState.ghostEntries[idx] = e.target.value;
        const normOrig = normWord(lines[idx].replace(/\s+/g, " "));
        const normUser = normWord(e.target.value.replace(/\s+/g, " "));
        e.target.classList.remove("is-exact", "is-variant");
        if (e.target.value.trim()) {
          e.target.classList.add(normUser === normOrig ? "is-exact" : "is-variant");
        }
      });
    });

    gameStage.querySelectorAll(".ghost-peek-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.dataset.lineIdx);
        gameState.ghostReveal[idx] = !gameState.ghostReveal[idx];
        renderGame();
      });
    });

    document.getElementById("ghostLevelSelect").addEventListener("change", (e) => {
      gameState.ghostLevel = e.target.value;
      renderGame();
    });
    document.getElementById("ghostCompareBtn").addEventListener("click", () => {
      gameState.ghostCompare = !gameState.ghostCompare;
      renderGame();
    });
    document.getElementById("ghostSaveBtn").addEventListener("click", () => {
      saveRemix({
        mode: "Ghost Letters",
        baseTitle: p.title,
        baseAuthor: p.author,
        text: userText,
      });
      alert("Saved your version to the Remix Notebook!");
    });
  }

  function renderNotebook() {
    const list = getRemixes();
    const cardsHtml = list.length
      ? list
          .map(
            (r) => `
          <article class="notebook-card">
            <div class="notebook-card-top">
              <div>
                <strong>After "${escapeHtml(r.baseTitle)}"</strong> by ${escapeHtml(r.baseAuthor)}
                <span class="badge badge-accent" style="margin-left:0.4rem">${escapeHtml(r.mode)}</span>
                <span class="badge" style="margin-left:0.25rem">${escapeHtml(r.createdAt)}</span>
              </div>
              <div style="display:flex;gap:0.4rem">
                <button class="btn btn-ghost btn-sm copy-remix" data-id="${r.id}">Copy</button>
                <button class="btn btn-ghost btn-sm del-remix" data-id="${r.id}">Delete</button>
              </div>
            </div>
            <div class="compare-verse">${escapeHtml(r.text)}</div>
          </article>
        `
          )
          .join("")
      : `<p style="color:var(--muted)">No saved remixes yet. Play Gentle Cloze, Line Scramble, or Ghost Letters and click <strong>Save My Remix</strong> to collect your co-created poems here.</p>`;

    gameStage.innerHTML = `
      <div class="game-header">
        <div>
          <h2>My Remix Notebook</h2>
          <div class="game-subtitle">Every alternate word, reordered stanza, or personal version saved locally in your browser.</div>
        </div>
      </div>
      <div>${cardsHtml}</div>
    `;

    gameStage.querySelectorAll(".copy-remix").forEach((btn) => {
      btn.addEventListener("click", () => {
        const item = list.find((x) => x.id === Number(btn.dataset.id));
        if (item && navigator.clipboard) {
          navigator.clipboard.writeText(item.text);
          btn.textContent = "Copied!";
          setTimeout(() => (btn.textContent = "Copy"), 1200);
        }
      });
    });
    gameStage.querySelectorAll(".del-remix").forEach((btn) => {
      btn.addEventListener("click", () => deleteRemix(Number(btn.dataset.id)));
    });
  }

  // Wire controls
  document.querySelectorAll(".mode-pill").forEach((pill) => {
    pill.addEventListener("click", () => {
      document.querySelectorAll(".mode-pill").forEach((x) => x.classList.remove("active"));
      pill.classList.add("active");
      gameState.mode = pill.dataset.mode;
      renderGame();
    });
  });

  playSearchInput.addEventListener("input", (e) => populatePlaySelect(e.target.value));
  playPoemSelect.addEventListener("change", (e) => {
    const p = poems.find((x) => x.id === Number(e.target.value));
    if (p) preparePoem(p);
  });
  playRandomBtn.addEventListener("click", () => {
    const p = poems[Math.floor(Math.random() * poems.length)];
    if (p) preparePoem(p);
  });
  playShortBtn.addEventListener("click", () => {
    const shorts = poems.filter((p) => p.verse_lines <= 10);
    const p = shorts[Math.floor(Math.random() * shorts.length)] || poems[0];
    if (p) preparePoem(p);
  });

  window.AnthologyGames = {
    loadPoem(poemId) {
      const p = poems.find((x) => x.id === poemId);
      if (p) {
        if (gameState.mode === "notebook") {
          gameState.mode = "cloze";
          document.querySelectorAll(".mode-pill").forEach((x) => {
            x.classList.toggle("active", x.dataset.mode === "cloze");
          });
        }
        preparePoem(p);
      }
    },
  };

  updateRemixBadge();
  populatePlaySelect();
  preparePoem(gameState.poem);
})();

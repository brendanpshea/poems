export const meta = {
  name: 'modern-translations-lean',
  description: 'Per poet: source originals, then brief + translate, then one independent review, then one revision pass',
  phases: [
    { title: 'Source', detail: 'fetch original-language texts', model: 'sonnet' },
    { title: 'Translate', detail: 'brief first, then each poem', model: 'opus' },
    { title: 'Review', detail: 'independent check; reviewer fixes what it finds', model: 'opus' },
  ],
}

const COMMON = `You are working in the repository c:\\Github\\poems, a poetry anthology. Each poem is a Markdown file under poems/<era>/<author-slug>/<poem-slug>.md ("classic" files). Non-English poems currently appear only in old, often archaic English translations, and the repo does not contain the original-language text. We are adding NEW modern English translations that live alongside the old ones as sibling files named <poem-slug>.modern.md. Never modify or delete a classic file. Do not run git commands. Write files as UTF-8 with the Write/Edit tools. Use repo-relative paths with forward slashes in anything you return. Be economical: do not re-read files unnecessarily and keep your final answer short.`

const TEMPLATE = `---
translation_of: "<classic filename, e.g. the-panther.md>"
title: "<English title>"
original_title: "<title in the original language and script>"
author: "<exactly as in the classic file>"
original_language: "<exactly as in the classic file>"
translator: "Claude (Anthropic), AI translation, 2026"
original_source: "<URL you fetched the text from> (<edition/site name>)"
is_excerpt: <true|false>
verse_lines: 0
status: "sourced"
---

# <English title>

TRANSLATION PENDING

**Translator's Note:** PENDING

---

## Original

<the original-language text, one verse line per line, blank line between stanzas or between separate short poems>
`

const SOURCE_SCHEMA = {
  type: 'object',
  properties: {
    poems: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          classic_file: { type: 'string' },
          modern_file: { type: 'string', description: 'path of the .modern.md skeleton written; empty if not sourced' },
          sourced: { type: 'boolean' },
          note: { type: 'string', description: 'one line: which original poem, scope chosen, or why not sourced' },
        },
        required: ['classic_file', 'modern_file', 'sourced', 'note'],
      },
    },
  },
  required: ['poems'],
}

const REVIEW_SCHEMA = {
  type: 'object',
  properties: {
    poems: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          modern_file: { type: 'string' },
          verdict: { type: 'string', enum: ['approve', 'fixed', 'bad_source'] },
          issues: { type: 'array', items: { type: 'string' }, description: 'for fixed: one short line per change you made; empty if approved' },
        },
        required: ['modern_file', 'verdict', 'issues'],
      },
    },
  },
  required: ['poems'],
}

const HOUSE = `House policy:
- Goal: translations a modern general reader can enjoy and memorise, faithful to what the poem says and does. Plain contemporary English: no thee/thou/o'er/'tis, no inverted syntax, no poeticisms, and no slang or idiom that will date.
- Form: same number of lines as the Original section and the same stanza shape (each haiku becomes three lines; a set of short poems stays in order, separated by blank lines). Never more than 20 verse lines (22 to complete a poem; more only if the file's front matter already has line_limit_exception). Find a living English equivalent for the metre (it may be loosened). Rhymed originals default to metre with slant rhyme or no rhyme; full rhyme only where it comes without padding or distortion. Never pad to count syllables in haiku/tanka.
- Fixed forms stay recognisable as the form. A sonnet must read as a sonnet: 14 lines of iambic pentameter (natural, not metronomic), the original's octave/sestet or quatrain division with the turn in the same place, and a real rhyme scheme modelled on the original's (e.g. ABBA ABBA CDE CDE for Petrarch), using slant rhyme freely to avoid padding or distorted sense. The same goes for other strict forms (terza rima, ballade, villanelle, ghazal refrain): keep the defining pattern, with slant rhyme where needed.
- Nothing added, dropped, softened or explained inside the verse.
- The wording must be the translator's own: no phrasing reused from the old translation or from any published modern translation.`

function sourcePrompt(a) {
  return `${COMMON}

YOUR JOB: source the original-language text for every poem by ${a.author} in ${a.dir} (this may be several directories, one per poet).

1. Read every classic file in the director(y/ies) above (files ending .md but NOT .modern.md).
2. For each, work out exactly which original poem (or passage, or set of short poems) the old English translation renders.
3. FETCH the original text from a reliable online source: the relevant-language Wikisource, Perseus, The Latin Library, ctext.org, zh.wikisource, Aozora Bunko, ja.wikisource, ganjoor.net (Persian), ar.wikisource or aldiwan.net (Arabic), Project Gutenberg, Zeno.org, or similar. Many old translations are free adaptations: if you cannot confidently identify the exact original lines an entry renders, mark it not sourced rather than guess. Use WebFetch/WebSearch if you have them; otherwise curl via Bash (e.g. the MediaWiki API: https://<lang>.wikisource.org/w/api.php?action=query&prop=revisions&rvprop=content&rvslots=main&format=json&titles=...). Use a generic User-Agent; put no personal or project details in requests. NEVER write the original from memory: every text must be copied from a page you actually fetched this session. You may use your knowledge to recognise the poem and to sanity-check the fetched text (and should strip markup debris), but if you cannot fetch a source that contains it, mark the poem as not sourced.
4. Scope:
   - If the whole original poem is 20 verse lines or fewer, source the WHOLE poem (is_excerpt: false), even if the classic file gives only an excerpt.
   - If it is longer, source only the lines corresponding to the classic file's excerpt (is_excerpt: true), at most 20 lines.
   - If the classic file is a set of several short poems (e.g. three haiku), source each of them in the same order, separated by blank lines. If the classic file gives several old translations of the SAME short poem, source that poem once only.
   - Keep the original script (Chinese characters, Japanese kana/kanji, etc.) and the original lineation. For haiku/tanka give each poem on one line as in Japanese sources.
5. For each sourced poem write a skeleton file next to the classic file, named <same-slug>.modern.md, following this template EXACTLY (keep the literal placeholders "TRANSLATION PENDING", "PENDING", verse_lines: 0 and status "sourced"; the title can provisionally be the classic file's title):

${TEMPLATE}
6. Return one entry per classic file.`
}

function translatePrompt(a, sourced) {
  return `${COMMON}

YOUR JOB: make new modern English translations of these poems by ${a.author}, working from the ORIGINAL text in each skeleton's "## Original" section:
${sourced.map(p => `- ${p.modern_file}  ${p.classic_file ? '(old translation: ' + p.classic_file + ')' : '(new entry: no old translation exists; do not change any front matter keys other than title, verse_lines and status)'}`).join('\n')}

${HOUSE}

STEP 1. Before translating anything, read all the originals and the old translations, then write a translation brief to translations/briefs/${a.slug}.md (250-400 words, no padding): (1) the poet's voice and the English register that matches it; (2) the poet's metre, rhyme and structure, and the specific English form you will use, with reasons; (3) recurring images and key words, with a short glossary of fixed renderings so the poems stay consistent; (4) what the old translations here get wrong, with concrete examples checked against the originals; (5) what to keep and what to give up when you cannot keep everything; (6) specific pitfalls (false friends, allusions, famous cruxes).

STEP 2. Then, for each poem in turn, think before you translate. Write brief working notes (aim for under 150 words a poem: gloss only the lines whose wording is not obvious, the real cruxes, the form decision) to translations/notes/${a.slug}/<poem-slug>.md: a literal line-by-line gloss; the cruxes (ambiguities, puns, allusions, key words, tone) with the option you choose and why; and the form decision for this poem. Then draft, read the draft by ear, and revise anything stiff, padded, archaic or translationese, re-checking each line against the gloss for added or lost meaning. Use the old translation only to confirm which poem this is and as a second opinion on meaning.

STEP 3. Edit the poem's .modern.md skeleton:
- replace the line TRANSLATION PENDING with your final verse (plain lines, blank line between stanzas);
- replace PENDING after **Translator's Note:** with one to three sentences for general readers about the most important choice you made (one paragraph on that same line);
- set title (front matter and the # heading) to your English title, verse_lines to the number of non-blank verse lines in your translation, and status to "translated";
- leave everything else, including the Original section, untouched. If an Original looks corrupt or is the wrong poem, do not fix it from memory: leave that skeleton untranslated and say so.

Return a short summary: the form decision, and any poem you skipped and why.`
}

function reviewPrompt(a, sourced) {
  return `${COMMON}

YOUR JOB: independently review new modern translations of poems by ${a.author}. You did not write them. Be exacting but fair: the aim is translations that are accurate and read as real contemporary English poems, not ones that match your own preferences.

Files (each holds the new translation, a Translator's Note, and the "## Original" source text):
${sourced.map(p => `- ${p.modern_file}  ${p.classic_file ? '(old translation: ' + p.classic_file + ')' : '(new entry: no old translation exists; do not change any front matter keys other than title, verse_lines and status)'}`).join('\n')}
Also read the brief translations/briefs/${a.slug}.md. Do NOT read anything under translations/notes/.

${HOUSE}

For each poem do two separate passes:
A. Fidelity: go through the original line by line against the new translation. Note every mistranslation, omission, addition, softening, or shift of tone or image. Check the Original section itself: right poem, complete for its scope, uncorrupted?
B. Readability: read the English alone, by ear. Note anything archaic, stiff, padded, inverted, translationese or tone-deaf; forced rhyme; rhythm that stumbles; lines that would be hard to memorise; lines that read as flat prose chopped into verse or run much longer than their neighbours; phrasing lifted from the old translation or closely echoing a well-known published modern translation.
Also check mechanics: line count and stanza shape match the original, at most 20 verse lines (22 to complete a poem; up to 28 if the front matter has line_limit_exception), verse_lines correct, Translator's Note present and accurate.

Verdict per poem:
- "approve" if there are no meaning errors and at most trivial quibbles: set the status line to "approved" and change nothing else.
- "fixed" if you found real problems: repair them yourself with the smallest edits that solve them (verse, and the Translator's Note or verse_lines if affected), keeping the house policy and the translator's voice; set status to "revised"; report one short line per change.
- "bad_source" if the Original section is the wrong poem or corrupt: set status to "needs_human" and change nothing else.`
}

function revisePrompt(a, flagged) {
  return `${COMMON}

YOUR JOB: revise modern English translations of poems by ${a.author} in response to an independent review. Read the brief translations/briefs/${a.slug}.md first; the working notes for each poem are under translations/notes/${a.slug}/.

${HOUSE}

Poems to revise and the reviewer's issues:
${flagged.map(p => `### ${p.modern_file}\n${p.issues.map(s => '- ' + s).join('\n')}`).join('\n\n')}

For each poem, check every issue against the original yourself. Fix the ones that are right; where you are confident the reviewer is wrong, keep your reading. Update the verse, the Translator's Note if needed, and verse_lines, and set status to "revised". Append a brief "Response to review" section to the poem's notes file saying what you changed and what you declined and why.

Return, per poem, one line on what you changed or declined.`
}

const results = await pipeline(
  args,
  a => a.files ? { poems: a.files.map(f => ({ classic_file: a.noClassic ? '' : f + '.md', modern_file: f + '.modern.md', sourced: true, note: '' })) } : agent(sourcePrompt(a), { label: `source:${a.slug}`, phase: 'Source', schema: SOURCE_SCHEMA, model: 'sonnet', agentType: 'general-purpose' }),
  async (src, a) => {
    const sourced = src.poems.filter(p => p.sourced && p.modern_file)
    const unsourced = src.poems.filter(p => !(p.sourced && p.modern_file))
    if (unsourced.length) log(`${a.author}: ${unsourced.length} poem(s) not sourced and skipped`)
    if (!sourced.length) return { author: a.author, unsourced, sourced: [] }
    const summary = await agent(translatePrompt(a, sourced), { label: `translate:${a.slug}`, phase: 'Translate', model: 'opus', agentType: 'general-purpose' })
    return { author: a.author, unsourced, sourced, translate_summary: summary }
  },
  async (st, a) => {
    if (!st.sourced.length) return st
    const review = await agent(reviewPrompt(a, st.sourced), { label: `review:${a.slug}`, phase: 'Review', schema: REVIEW_SCHEMA, model: 'opus', agentType: 'general-purpose' })
    if (!review) return { ...st, review: null }
    const revise_summary = ''
    return { author: a.author, unsourced: st.unsourced, translate_summary: st.translate_summary, review: review.poems, revise_summary }
  }
)

return results
---
name: ingest
description: Turn new class material in inbox/ (photos or screenshots of Minna no Nihongo pages, teacher's slides and notes, 15-minute kanji book pages, vocab pages) or an Anki deck CSV into site content, validate it, commit and push. Use when the user drops files into inbox/ or says "ingest", "process the inbox", or gives an ank CSV.
---

# Ingest

Input is `inbox/` (gitignored), plus an optional note from the user ("today: で for place").
Images are never committed. Once their content is pushed and live, delete them from `inbox/`.

## 1. Look at everything first

Read every image in `inbox/` before editing anything. Sort each one into:

| Kind | Looks like | Goes to |
|---|---|---|
| Teacher's slides / notes | typed or handwritten drills, substitution tables, underlines | `content/lessons/NN.toml` `[[note]]`, plus rules/exercises it teaches |
| MnN lesson page | 文型, 例文, 練習A/B/C, 会話 | `content/lessons/NN.toml` rules, examples, exercises (our own wording) |
| MnN vocab page | 語彙 list, page tab number | `content/lessons/NN.vocab.csv` |
| MnN reference words | "Reference Words & Information", a themed picture list | `content/words/<id>.toml` (title, lesson) + `<id>.csv` (vocab columns) |
| 15-minute kanji book | numbered card `043 ⑤`, stroke boxes, word table | `content/kanji/book.toml` |

The lesson is the **MnN chapter**, from the page tab, page number or content, never the file name. If a slide's lesson is unclear, it belongs to the most recent lesson unless its grammar says otherwise. Say which lesson you chose and why.

## 2. Write content (formats are enforced by the loaders)

- Japanese is always furigana notation: `会[かい]社[しゃ]`. The ruby base is the kanji run right before `[`.
- In a lesson, every kanji carries a reading, in rule titles and explanations too (Japanese inside an English or Russian sentence included): the loader fails on a bare kanji. Only teacher's notes stay verbatim.
- Learner-facing text always has `en`, `ru`, `uk`, `es`. Write RU/UK/ES yourself as finished text, not drafts: before shipping, reread each line against the Japanese for meaning, tense, register, gender and natural word order (楽しかった is "it was fun", not a calque).
- **Teacher's notes**: verbatim, no names, `date = YYYY-MM-DD` set to today. Keep the layout with full-width spaces.
- **Rules**: state the rule explicitly (what the slides only show by example). Add a `pattern` when there is a slot structure, a `table` for paradigms and verb pairs (cells are Japanese; head cells may be symbols like `Ⓐ → Ⓑ`). Add 1–2 `[[exercise]]`s (`choice` with `＿`, or `reorder`) per new point.
- **Cover the whole lesson, not just the slides.** Before shipping a lesson, list what MnN teaches in it (文型, 例文, and the vocab's verbs and set phrases) and check each has a rule: a verb pair that works like one already covered still gets its own rule, table and drills (L7: あげます/もらいます was there, but 貸します/借ります and 教えます/習います were only named in passing until the user noticed). Keep `grammar` (the lesson's one-line list) in step with the rules.
- **Kanji book pages**: one `[[kanji]]` per card, with `number`, `level` (the circled N-level), `readings` exactly as printed (hiragana = kun, katakana = on, `-` before okurigana, `(…)` secondary, `…*` special), `meaning` in 4 languages, and every word row as `[[kanji.word]]` with its example sentence translated. Transcribe handwritten additions too, as extra words. If the kanji already has a card in `content/kanji/lessons.toml`, move it (delete it there).
- **Vocab from an Anki CSV**: write the TSV of `uk, es, note_ru, note_uk, note_es, example_ru, example_uk, example_es` per row (`-` in note_ru drops a scan-only note), then `uv run ank-import ANK.csv N TSV`.
- **Vocab examples**: give a new word an `example` sentence (with translations) whenever you can. It is the first sentence on the word's page (`words/<word>/`) and the sentence on its Anki card; a word without one shows only kanji-card and reading-text lines.
- **Word identity** is the furigana with its reading, ignoring `～`/`~` and an expression's final `。`/`？` (`lessons.word_key`). The same word in two lists (パソコン in L2 and L7, 肉 in L6 and the food list) shares one word page; homographs need different readings (人[じん], 人[ひと]). The build fails if two words would share a page (`words/時計-とけい/`): fix the content, not the check.
- **Kinds of word** (the word book's NOUNS / VERBS / い-ADJ … filter) are derived by `ho.pos`, never written in content. After adding words, run `uv run python _probes/pos_list.py` if present and check the new words' kinds; when one is wrong (MeCab misreads kana-only words), add it to `OVERRIDES` in `src/ho/pos.py`, whose test checks each override is still needed. A word MeCab cannot class at all fails the build and names itself.
- New lesson? `content/lessons/NN.toml` needs `number`, `title` (the topic, 4 languages) and `grammar` (a short Japanese list of the points).
- A new kanji anywhere in content that is not jōyō needs `uv run refdata <kanjivg-main.zip> <kanjidic2.xml.gz>` (download from the KanjiVG releases and EDRDG).

## 3. Reading texts (three per new lesson)

`content/reading/NN-name.toml`: a story told as `[[prose]]` paragraphs and as `[[dialog]]` lines: either the same scene twice, or two halves of one story (09-tegami: the letters, then the party they plan), each form standing on its own (each with a `speaker`, which must be a word: a name under `[[new]]`, or 先生, 店員…). Write three per lesson, on the lesson's topic and grammar. Each lesson's texts are longer and more involved than the last: every story and every dialog must be longer (in spoken characters) than the previous lesson's longest, and `tests/test_reading.py::test_texts_grow_with_each_lesson` fails otherwise (`uv run python _probes/rt_len.py` prints the lengths, if present). Aim for about 40 characters more per lesson in each form (L9 stories run 345–380, dialogs 385–410), and spend them on story, not padding: a second scene, a small problem and how it is solved, a plan made for later, a reason. Keep the story and the dialog telling the same facts (who owns what, when, past or future), whichever form you choose: a question's source lines must agree. Reuse the recurring cast (マリア, 田中, ワン, カリナ, 山田 先生, 木村, 由紀, アンナ), declared under `[[new]]` in each text that uses them.

Tokens joined by `|`, `surface=word` for inflected forms (`借[か]りました=借[か]ります`); words outside lessons 1–N go under `[[new]]`. Use only grammar of lessons 1–N too: the loader checks words, not grammar, so check it yourself (e.g. no を before L6, no ～ませんか before its lesson). Link tokens accurately: a linked line also shows on that word's page, with the word marked. The lesson tags are derived from the words.

**Comprehension questions.** Each lesson text ends with at least 3 `[[question]]`s (5–6 for longer texts), in Japanese, tokenized like the text, with `choices` (2–4, written in the order shown; vary where the right one sits), `answer` (one of the choices, exactly), `source = { prose = [N], dialog = [M] }` (the paragraphs and lines, from 1, that hold the answer; a wrong answer marks them), and `en`/`ru`/`uk`/`es`. Ask what a reader of the lesson can follow: だれ・どこ・いつ・何・何時 questions, はい／いいえ, ～ですか、～ですか choices, and the lesson's own grammar (もう／まだ from L7, どうですか・どんな from L8, どうして…から from L9). Same words and grammar limits as the text. Check every source with `uv run python _probes/rt_qcheck.py` if present: it prints each question, its answer and the lines it points at.

**Link the phrase book.** When a line says a phrase-book phrase, add `uses = ["<the phrase's ja, exactly>"]` to that block; the loader checks the phrase exists and that the line says its `ja` (〇〇 matches any words; casual forms do not count). Link situational phrases (いらっしゃいませ, これをください, 何番線ですか); leave the everyday ones (すみません, お願いします, ありがとうございます, はい、そうです) unlinked, or their cards list half the site. `uv run python _probes/phrase_hits.py content/reading` lists candidates if the probe is there.

Then draw the picture: `uv run --env-file .env --group tools illustrate content/reading/NN-name.toml` (the key is `OPENROUTER_FLUENT` in `.env`; never print it). It rejects pictures with any text in them. If the key is missing, ship without a picture and tell the user.

## 3a. Scenes (phrase-book level, not tied to a lesson)

`content/scenes/<name>.toml` (lowercase name, no `lesson`): the same story + dialog format, in natural Japanese for a place, drawing on every lesson's words; everything else under `[[new]]` with 4 languages (the recurring cast too). Lines name the phrase-book phrases they say with `uses`; a scene is how a phrase-book section shows its phrases in context, so write one when a section has none, and add the phrases a scene needs to the phrase book when they are missing (the clinic scene brought the Health topic). Pitfalls the loader catches: a speaker is one token (女[おんな]の人[ひと], not three); jukujikun take whole-word furigana (今日[きょう], 大人[おとな], 風邪[かぜ]); a phrase fixed to a number (5階, 7時) needs exactly that number in the line. Write prices in digits (２８００|円[えん]). Keep signs, lettering and post boxes out of the picture prompt: `illustrate` rejects any text in the picture.

## 3a'. Snowball drills (the bank, plus a few written drills)

The snowball page (`/snowball/`) shows one drill at a time, mostly put together on the spot from `content/snowball-bank.toml` (format in `src/ho/snowball_bank.py`): **pools** (a question such as いつ？ どこで？ 誰と？ with its answers, the pieces) and **frames** (a start sentence and the pools that fit it, in sentence order). For a new lesson, add its parts: pieces with the lesson's new words to existing pools, new pools for its question words and particles (L5 へ・で・と, L6 を・で, L7 で for tools・に for people, L8 どんな, L9 どうして…から), and a few frames with its verbs. Every piece of a pool must make a correct sentence with every frame naming the pool and with any pieces of its other pools: make pools as specific as the frames need (`meal-place`, `study-place`, not `place`), keep times of day out of `when`, let no piece change the tense (past frames use `past-when`), and put an adjective pool (L8: 白い) last, before the noun the start begins with. Each part has a `lesson`; its words are held to lessons 1–lesson plus the bank's `[[new]]`. The lesson filter N builds drills from parts ≤ N with at least one part of lesson N. Made-up drills have no full translation and play in the device voice, except the frame's start, which is recorded.

Written drills, `content/snowball/NN-name.toml` (format in `src/ho/snowball.py`), are hand-made combinations with a full translation and a clip for every version (2^steps). Keep a couple per lesson at most; they turn up about as often as any one frame.

## 3b. Record the new lines (VOICEVOX)

Every new Japanese line (vocab, examples, rules, reading texts) needs a clip, or it plays in the device voice:

    open -a Docker                      # wait until `docker info` works
    docker run -d --rm --name voicevox -p 127.0.0.1:50021:50021 voicevox/voicevox_engine:cpu-0.26.1
    curl -s 127.0.0.1:50021/version     # wait until it answers
    uv run voice --prune                # records what is missing, deletes clips no line uses
    docker stop voicevox

`voice` skips a line when neither the kanji text nor our kana (sent in katakana) makes the engine say our reading. Expect no skips; 〇〇 is said まるまる. A skip means our notation is wrong or the matcher has a gap: fix the content (a reading must cover its whole base: 七日[なのか], not ７日[なのか]) or the matcher in `audio.py`, with a test, and record again. Commit `audio/` with the content.

## 4. Validate, look, ship

1. `uv run pytest -q` and `uv run build`. Fix every content error; never weaken a check to pass.
2. Open the changed pages in Chromium (Playwright, `executable_path=/Applications/Chromium.app/Contents/MacOS/Chromium`), phone (390 px) and desktop width, and check that they render without JS errors or horizontal scroll. Serve `_site` over HTTP (`http.server` with `directory="_site"`): from `file://` the module scripts do not run, so search, popups and drills look dead. Check a new word's page (`words/<word>/`) and a reading popup's "word page" link too.
3. Commit per lesson / per kind (lesson notes, kanji, vocab, reading, audio), say what came from which photos, `git push origin master` (the branch has no upstream), and wait for the Pages workflow of that commit: `gh` is not installed, so poll `https://api.github.com/repos/little-arhat/ho/actions/runs?head_sha=<sha>` until it is completed, then check its jobs (`_probes/ci.sh` does this, if present).

## 5. Report

List what changed (by lesson), what you guessed (unclear handwriting, chosen lesson), which lines have no recorded clip, and anything you skipped and why.

Search (kanji list, words list) and word pages need no work: they are built from the content.

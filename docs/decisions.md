# Decisions

## Made
- 2026-12-08: brand-new English translation. delacannon's PC-98 English patch exists but its author did not
  answer the request to reuse it, so nothing is copied from it (kept in `ref/` for comparison only).
- 2026-12-08, later: Alammo (delacannon) agreed to the reuse of his PC-98 English script. This replaces the
  ruling above: dialogue that matches a PC-98 row takes his English (`tools/pc98.py apply`, 2,281 speaker
  turns), the rest stays ours. Names follow his most common spelling (`NAMES` in `tools/pc98.py`: Rauel,
  Rando, Farleyn, Cruz, Ranura...), which also replaces the name ruling below; kept from ours: Wonleek,
  Fargesta, Priestess Barbara, Captain Naresa, full place names where he only cut them to fit PC-98.
  He must be credited in the README and the release notes.
- Publish under the second-save organisation when the time comes (user's standing preference); never push or
  release without the user's say-so.

- 2026-12-08, names: Falcom's own official spellings where they exist, plain Hepburn otherwise. (Other options
  offered: the 1992 US TurboGrafx-CD spellings of the first game; Hepburn for everything.)
- 2026-12-08, honorifics: none; natural English forms of address (Prince, Sir, Master). (Other option: keep them.)
- 2026-12-08, approval: straight through, plans pre-approved, report at the end. (Other option: a checkpoint per
  phase.) Pushing or publishing still needs the user's say-so.

## Defaults taken without the user (confirm at the end; each is one file to change)
- 2026-12-08, staff roll (`text/en/ending.txt`): English, names romanised given name first. The user was not
  asked (straight-through run); the other option is to leave the roll Japanese (delete the file).
  Readings I could not confirm: Koji Hisatomi (久富 公志), Masaaki Kokubu (国分 政昭), Kenji Umeda (梅田 健志),
  Kimimasa Yokonuma (横沼 公理), Tomoya Iida (飯田 倫也), Tomoaki Urita (瓜田 智昭), Taisuke Sato (佐藤 太亮),
  Hisao Egawa (江川 史生), Toshimasa Ebina (蝦名 寿昌), Toshinari Miyauchi (宮内 敏成), Norihito Miyamoto
  (宮本 徳人), Shun Kimoto (木本 旬), Hiroshi Okada (岡田 寛), Hiroshi Hasegawa (長谷川 浩), Kyosuke Onoe
  (尾上 恭輔). Three surnames start with a glyph drawn by the program, read off the screen as 嶽本 (Takemoto),
  桒原 (Kuwahara) and 澤口 (Sawaguchi). ㈲ before two company names is dropped.

- 2026-12-08, name spellings: two web searches found no official English spelling for this game (it never
  had an English release; fan pages disagree: Rowell / Lowel, Farlane / Farlalyne, Iseruhasa). So the "?"
  names in `glossary.md` stay as written there, under the user's ruling "Hepburn where nothing official
  exists", read as natural English forms (Rowel, Cindy, Lando). Falcom's Japanese manuals and soundtrack
  booklets were not checked.

## To ask (once, when reached)
- Which text-as-graphics, if any, stays Japanese (default: all in scope).

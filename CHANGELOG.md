# GreenLoop — Changelog

## Student to-do list (before paper submission)

- [ ] **References:** resolve every NOT-VERIFIED and PARTLY-VERIFIED entry in `paper/refs.bib`. E3's yield is now sourced to the MNRE FAQ (a clear-day figure). If possible, add a reproducible NREL PVWatts run for Hyderabad. Then compile the paper once.
- [ ] **Tables:** compile `paper/main.tex` in the conference's IEEEtran template and confirm there are no overfull boxes.
- [ ] **Related work:** read Dietz et al. 2009 and Starke et al. 2017 and state clearly how this work differs.
- [ ] **AI disclosure:** edit `paper/acknowledgement_draft.txt` to match what you actually did, and have the supervisor approve it.

- [ ] Open Green et al. 2018, *Sci. Total Environ.* 643:1411–1418 (doi:10.1016/j.scitotenv.2018.06.258), **Table 1**. Personally confirm **2.30** (Wheat & pulses), **2.42** (All) and **3.31** (Rice & meat) kg CO₂e per person per day. Record the page number here.
- [ ] Open Green et al. 2018 Appendix A, Table A4. Confirm the "Cooking" column, e.g. wheat 0.044, rice 0.042 and pulses 0.242 kg CO₂e/kg, and find which source each column cites. Claude's text extraction lost the source markers.
- [ ] Confirm the **mutton** total in Green et al. 2018 Appendix A Table A4. Claude's extraction read **85.57 kg CO₂e/kg**, while global averages are about 40. Until it is confirmed, quiz question QC1 gives no number.
- [ ] Check every quiz `source` marked "(verify)" in `config/quiz.yaml`. These cover the BEE 6%-per-°C figure and the 24 °C default, UJALA 9 W = 60 W, PCRA tips, SWM Rules 2016's hazardous list, E-Waste Rules 2022, the USGS drip size, NGT 2019 on RO water, UNEP textiles 2020, and IAI aluminium at 5%.
- [ ] Check every `(verify)` parameter and every cost in `config/actions.yaml`, especially:
  - the PM Surya Ghar ₹78,000 subsidy and the ₹1.8 lakh gross price assumed for 3 kW (pmsuryaghar.gov.in)
  - CSE's 1,600 kWh per kWp per year
  - the fridge's 150 kWh/yr (BEE label tables)
  - the 15% cap on water-heating's share of electricity and the 120 geyser days (CLASP/BEE 2024 survey, water-heater section)
  - Hyderabad's 800 mm rainfall (IMD normals)
- [ ] Optional: read the original Hot or Cool 2022 report. If its India clothing figure holds up, C5 could become a CO₂ action again.
- [ ] In Green et al. Table A4 the printed TOTAL is about 3–10% lower than the sum of the stage columns for most food groups. Check whether this comes from our text extraction or from the table itself.
- [ ] Replace every remaining `verify: true` entry in `config/factors.yaml` with a checked primary source, or say in the paper that it is unverified.

## Delete my data (2026-12-03)

- Participants can delete all their data on `/account`. The About page says so. See SPEC §15. 11 new test cases.

## Password reset on the command line (2026-12-03)

- `python -m app --reset-password USERNAME`. See SPEC §15. 6 new test cases.

## Change password (2026-12-03)

- New `/account` page, linked in the menu when logged in. See SPEC §15. 8 new test cases.

## Idle timeout (2026-12-03)

- Logged out after 30 minutes without activity, with a message on the login page. See SPEC §15. 6 new tests.

## Security headers (2026-12-03)

- Four security headers are sent with every answer. See SPEC §15. 3 new test cases.
- README: the quiz has 5 questions by default, and 15 with `--quiz-per-topic 3`.

## One sky background on every page, photos removed (2026-12-02)

- Every page has the sky. It is included once, in `base.html`. Headers are clear and cards are light, with no blur.
- Removed: photo code, `bg.js`, the crossfade, the photo credits, the `.webp` files and `tools/optimise_photos.py`.
- Text is #1B2333 and #5B6678. Options, tiles and fields have a soft grey fill, because white-on-white could not be seen.
- Tests about photos were replaced by tests about the sky; 211 pass. Screenshots: `docs/screens/sky/`.

## Short consent line, sky on the welcome page (2026-12-02)

- The long consent lists moved to `/about#privacy`. Sign-up keeps its tick box with one short line and a link. The field and its check are unchanged.
- The welcome page uses the same sky as log in, with no photo.
- Cards on these pages are no longer see-through, so a passing bird cannot show behind text.
- 3 new tests; 212 pass.

## Log-in and sign-up pages: sky, clouds, birds and wind (2026-12-02)

- A new look for `/login` and `/signup` only. Fields, names, checks, messages and routes are unchanged.
- New: `_sky.html`, `static/js/auth.js` (show password) and six icons. See SPEC §15.
- Grey text is darker than asked (#5B6678, not #8A94A6) to reach 4.5:1.
- 3 new tests; 209 pass. Screenshots in `docs/screens/auth/` retaken.

## User accounts replace the return code (2026-12-02)

- **Accounts:** sign up, log in and log out. Two roles: participant and researcher. See SPEC §15.
- **Pages:** new sign-up, log-in, admin and 403 pages. The resume page is gone (`/resume` goes to log in). The menu depends on the role.
- **CSRF token** in every POST form.
- **Researcher accounts** come only from `python -m app --create-researcher USERNAME`.
- **Bugs found by the tests and fixed:**
  - after login, an address with a hidden tab could lead to another site (`auth.safe_next`);
  - a token with non-English letters crashed the page (500) instead of being refused (400).
- **Tests:** new `tests/test_auth.py`; `tests/test_app.py` uses accounts. 206 pass.
- **Screenshots:** `docs/screens/auth/`.

## Background photos replace the drawn landscape (2026-12-01)

**Scope.** Only the background changed; the living house, meter, charts, hex map and icons are untouched. All 170 tests pass, and `results/` is byte-identical.

**Photos.**
- `tools/optimise_photos.py` makes `NAME.webp` (at most 1920 px wide, quality 75, lowered step by step until it is under 250 KB) and `NAME-900.webp` for phones.
- The original JPGs are git-ignored.
- Final sizes:

  | Photo | Desktop | Phone (900 px) |
  |---|---|---|
  | home | 127.2 KB | 36.2 KB |
  | energy | 238.0 KB (quality 55) | 63.5 KB |
  | water | 133.3 KB | 38.6 KB |
  | waste | 228.9 KB | 73.0 KB |
  | transport | 192.4 KB | 51.7 KB |
  | food | 164.7 KB | 42.6 KB |

**Background.**
- The photo is fixed and full-screen (`object-fit: cover`, a `<picture>` element), with a cream overlay at 0.35. Under 600 px it uses the phone file.
- If the files are missing, there is no `<img>` and the sky gradient shows.
- Which photo where:

  | Photo | Pages |
  |---|---|
  | home | welcome, quiz intro, resume, about |
  | energy | wizard |
  | the question's topic | quiz (consumption uses food) |
  | food | results, actions, community |

- `static/js/bg.js` crossfades over 400 ms when the quiz photo changes. There is no fade with reduced motion.

**Readability.**
- Glass is now 0.62 opaque, and small text uses `--ink`.
- `--leaf-deep` is now #1B4F3B and `--turmeric-deep` is #664200.
- The nav bar and footer are glass. Page titles on results, actions, community and about now sit in a glass header.
- Worst-case contrast, computed over the darkest blurred spot of every photo (the water photo):

  | Text | Contrast |
  |---|---|
  | ink | 7.5:1 |
  | leaf-deep | 4.6:1 |
  | turmeric-deep | 4.8:1 |

**Photo credits** on /about come from `app/static/img/photos/CREDITS.txt`. That file does not exist yet, so the section is not shown.

**Tests:** 4 new tests check:
- each page's photo, and the quiz photo following the topic;
- the fallback when photos are missing;
- WebP sizes under 250 KB;
- the credits section appearing only when the file exists.

**Screenshots:** `docs/screens/glass/`, 33 files, overwritten.

## App restyle: "glass over scene" (2026-12-01)

**Scope.** CSS and templates only. Routes, logic, data, tests and quiz content are unchanged. All 166 tests pass, and `results/` is byte-identical.

**Look.**
- The page sits on a sky gradient with a fixed decorative landscape (`.scene` in `base.html`). The landscape is `aria-hidden` and can't be clicked:
  - hills along the bottom;
  - a sun at the top right (hidden under 600 px);
  - a cloud at the top left (hidden under 600 px);
  - a house at the bottom left and trees at the bottom right (only on screens of 1280 px and wider, where they fit in the margins).
- Each main section is one frosted-glass panel (`.card`/`.glass`), with an opaque fallback for browsers without `backdrop-filter`.
- Cards inside panels are flattened, and sections inside a panel are separated by space or one hairline.
- Chip rows became plain `.meta` text with 17 px icons, and the middle dots are gone.
- New tokens:

  | Token | Value |
  |---|---|
  | `--ink2` | #44506F |
  | `--muted` | `var(--ink2)` |
  | `--turmeric-deep` | #7A4F00 |

  The darker text colours keep contrast at 4.5:1 or better on glass, including where the hills show through.

**Quiz.**
- Meta line: topic, Easier/Medium/Harder one, About your home.
- Leaf progress plus "Question N of 5".
- Soft option rows; the selected row is white with an ink ring.
- Footer: "Not graded. It helps us pick your actions." and a dark pill "Check my answer".
- Answered screen:
  - a green or red wash at the top, a 46 px mark, and "Right." / "Not quite.";
  - the question repeated small, then only the correct option, plus the person's own choice if it was wrong;
  - a hairline, "Why:", and the linked-action line;
  - "Next question", or "See my results" on the last one.
- The flip animation was replaced by a short settle-in, which is off with reduced motion.

**Other pages.**
- One glass panel for each main section: welcome, wizard, intro, results (bill, knowledge, plan, comparison, awareness, side panel), My actions (code, list, badges, progress), community (map, ward, leaderboard), about (pipeline, figures, notes) and resume.
- Plan cards and commitment items are rows separated by hairlines.
- Badges have no outlines.
- The "Done" label and "Your ward" are plain text.

**Fixes found in screenshots.**
- Glass panels lost `position: sticky`; restored for the side panels and the ward panel.
- On phones, the results side panel uses the opaque fallback, because `backdrop-filter` trapped the fixed what-if bar inside it.
- The scene's hide rules needed higher specificity.
- The resume panel needed re-centring.
- The linked-action line wrapped into a narrow column.

**Screenshots:** `docs/screens/glass/`, 33 files at 1280 and 390, with the quiz in the question, selected, right and wrong states.

## App quiz shortened to 5 questions (2026-12-01)

**Scope.** This change is to the app only. `greenloop/`, `experiments/` and `config/` are unchanged. Every existing file in `results/` is byte-identical (sha256-checked).

**Added on request:**
- `results/quiz_reliability_1pt.json` (new file);
- item 30 in `paper/limitations.md`;
- the script `tools/quiz_reliability_1pt.py`, which made the new results file.

**Quiz length and selection.**
- `QUIZ_PER_TOPIC = 1` (in `app/logic.py`) gives 5 questions: one per topic, any difficulty, in a random topic order.
- Questions linked to the household's eligible actions are preferred, with a random fallback.
- Each new participant gets a new draw, seeded by their random id.
- `3` gives the original 15 questions, one easy, medium and hard per topic. Use it with `python -m app --quiz-per-topic 3`.

**Intro screen.** `/quiz/start` ("Quick knowledge check", "Start the check") always comes before question 1. The quiz shows "Question N of 5".

**Copy.** The welcome promise and the wizard's last step now use the quiz length.

**Scoring** is unchanged (`quiz.score_quiz`). The results page explains that with one question per topic the score is 33% or 67%.

**Reliability (descriptive only).**
- With 1 random question per topic, r = 0.472–0.523:

  | Topic | r |
  |---|---|
  | energy | 0.503 |
  | transport | 0.518 |
  | waste | 0.472 |
  | water | 0.523 |
  | consumption | 0.502 |

- With 3 per topic, r = 0.723–0.750.
- The "no luck" reference with 1 per topic gives r = 0.718–0.733.
- The script reproduces the existing 3-per-topic r exactly before writing.

**Tests:** 166 pass. New tests cover:
- 5 questions, one per topic, preferring linked questions, with the topic order shuffled;
- different visits can get different questions, and the same seed gives the same quiz;
- the intro screen comes before question 1;
- setting 3 gives 15 questions with the 20/40/60/80% text, and setting 2 is rejected;
- the results page works with the short quiz.

## App redesign — phase 2 (2026-11-30) — awaiting user review

**Scope.** `greenloop/`, `config/`, `results/` and `paper/` are unchanged, and `results/` is byte-identical (sha256-checked). In `experiments/`, only `make_figures.py` changed, as the user asked: its PDFs are now written with `metadata={"CreationDate": None}`. Regenerated figures are byte-identical from run to run.

**Phase-1 polish.**
- People now stand beside the house: between the bins and the wall, and between the wall and the vehicle. People 7 and 8 are drawn as children.
- The compost bin sits next to the bins.
- On phones, the house runs full width and is cropped from the top only. The meter lies on its side underneath, so the two cards are balanced.

**New pages.**
- **Quiz:** flip cards with big lettered options. The back shows right/missed, the correct answer, why, and the linked action. A gentle "N right in a row" appears only after a right answer.
- **Personalised selection:** linked questions are preferred, with a random fallback. See SPEC §14.
- **Results:**
  - "Your carbon bill", itemised with quantity × rate = kg, plus per person and the city average;
  - knowledge bars;
  - plan cards with the paper-vs-likely bar, cost, effort, why, and the quiz link;
  - a Rs 10,000 / No limit segmented control;
  - "Try it on my house", where the house, meter and bill total change with a per-domain cap;
  - Commit;
  - the "biggest saving on paper" comparison with the same bars.
- **My actions:**
  - Mark as done, Undo and Remove;
  - CO₂ saved so far;
  - levels: Seedling, Sapling, Tree, Grove;
  - badges: first step, each topic, 3-day streak with a grace day;
  - the house grows trees with the level;
  - one celebration, on the first done-mark;
  - the return code is shown once.
- **`/resume`:** continue with the return code.
- **Community:** a keyboard-accessible hex map with ward links, a ward panel, and a ward leaderboard. The leaderboard is aggregate only and hides wards with fewer than 3 participants.
- **`/about`:** a 4-step pipeline and the two paper figures, with lines that read their numbers from `results/exp2_summary.json`.

**Data.**
- A new `commitments` table stores dates only.
- `/export` adds `committed_actions` and `done_actions` (`ID@date`). The return code is never exported.
- The consent text now says that commitments and done-marks are recorded anonymously.

**Other.**
- `python -m app --db PATH`. The preview now uses `app/data/demo.db`, so demo runs stay out of `pilot.db`.
- SPEC §14 phase-2 notes, including the ethics note for the students.

**Tests:** 161 pass. New tests cover:
- quiz personalisation and its fallback;
- the bill adding up to footprint.py;
- return-code resume;
- commit rules;
- done-marks in the export with dates;
- the celebration showing once;
- levels;
- the streak grace day and badges;
- leaderboard privacy;
- community and about pages, with the figure whitelist;
- results what-if and budget switch;
- the My actions house following done-marks.

**Screenshots:** `docs/design/phase2/`, 31 files at 1280 and 390.

## App redesign — phase 1 review fixes (2026-11-30) — awaiting user approval

Protected folders and every file in `results/` were sha256-checked after this round: there were no changes (23 + 43 files). **149 tests pass.**

- **Meter freeze fixed (AC = Yes, hours left at 0).**
  - The AC-hours slider now appears at a typical 4 h.
  - `footprint_preview` uses the typical value and returns a hint instead of a 422. The strict check still runs on submit.
  - The JS recounts the choices on every change.
  - A server error greys the number, highlights the field and shows "Finish the highlighted answer to update." Tests cover this in Python and in Node.
- **Living house redrawn:**
  - one ground line;
  - people at human scale beside the door;
  - an AC indoor unit in the window and an outdoor unit under the eave;
  - a black tank on a stand (house) or on the flat roof (apartment);
  - a pot in the kitchen window;
  - a slate roof;
  - consistent 3/2 px strokes.
  - The panels are now blue with a light grid so they read against the roof.
- **Welcome hero:**
  - Starts mostly grey, with CO₂ clouds and amber bulbs. It then plays one short sequence: LED, panels, plant, clouds fade (`static/js/welcome.js`).
  - The sequence plays once per session. With reduced motion, or without JS, the page shows the final state.
  - The page is served in that final state.
  - The house is larger (cropped viewBox, wider column) and its top lines up with the headline.
- **The wizard house never shows panels.**
- **Meter:**
  - "2,000" label moved off the arc;
  - explanation line added;
  - +/− change chip on each update;
  - needle eases over 0.6 s.
- **Wizard house crop and side panel:** the house is cropped tighter and the side panel widened to 420 px.
- **Phones:**
  - the stepper shows the current step's name;
  - the meter text is compacted;
  - the hero no longer overflows.
- **Screenshots:** `docs/design/phase1b/` (welcome before/after at 1280, welcome at 390, and all 5 wizard steps at 1280 and 390).

## App redesign — phase 1 (2026-11-30) — awaiting user approval of the look

**Scope rule kept:** `greenloop/`, `experiments/`, `config/`, `results/` and `paper/` are unchanged (sha256-checked). All existing routes still work.

**Built**
- **SPEC §14:** the design plan, covering palette (with WCAG contrast; turmeric is fill-only, failing as text at 2.2:1), type scale, radii, motion rules, the living-house spec and ASCII wireframes.
- **Fonts:** Baloo 2 (600/700) and Mukta (400/600) as woff2, Fontsource Latin builds, with both SIL OFL licence files, in `app/static/fonts/`. They load locally; the fallback is system-ui.
- **`app/static/style.css`:** rewritten as the design system (tokens, tiles, sliders, chips, wizard, meter, focus ring, reduced motion, layouts down to 360 px). Classes used by the not-yet-redesigned pages are kept.
- **`_house.html`:** the living house, an inline SVG with an apartment and an independent-house version. Layers are driven by data-* attributes: AC, light colour, vehicle (car, scooter, auto-rickshaw, bus stop, metro, cycle), bins, compost, kitchen and people. Hidden action layers (solar, fan, plants, rain barrel, bus stop) are ready for phase 2.
- **`_meter.html`:** an electricity-meter dial (kg CO₂e per person per year), with the simulated city-average tick read from results/exp0_summary.json.
- **`_icons.html`:** an inline icon sprite.
- **Welcome page:** a hero with the house, the promise, "About 5 minutes", and the same consent.
- **Profile wizard:** 5 steps with progress, tiles and sliders. Field names and server validation are unchanged; without JS every step is visible.
- **`app/static/js/wizard.js`:** step navigation, slider sync, conditional questions, house updates, and debounced meter calls.
- **`POST /api/footprint`** → `logic.footprint_preview` uses validate_profile + footprint.compute_footprint (formula only once). Unanswered fields use documented `PREVIEW_DEFAULTS`.
- **Tests:** 4 new (API matches footprint.py, including the hand-checked 6385.2 kg; half-finished profiles; fonts vendored and valid; wizard keeps field names). The offline test now covers static/ recursively and allows only local scripts. **140 pass.**

**Critique → fixes made from screenshots**
- "Next: quick quiz" was visible on every step: `button{display}` overrode `[hidden]`. Added `[hidden]{display:none!important}`.
- The meter claimed "8 of 17 answers" from pre-filled sliders. It now counts only real choices: "Based on N of 9 choices so far. Sliders start at typical values."
- "Ward 10" wrapped, so the chips are number-only (screen readers still hear "Ward 10").
- The scooter looked like a lawnmower, so it was redrawn.
- At 390 px the nav wrapped onto 2 lines and house + meter filled screen 1. The nav is now one line that scrolls, with an edge fade, and the side panel is a compact strip so the questions start on screen 1.

**Known gaps for phase 2:** unfinished wizard answers are lost on reload; the profile is not pre-filled on revisit.

**Screenshots:** `docs/design/phase1/` (welcome 1280/390, wizard 1280 ×2, wizard 390).

## refs.bib cleanup (2026-11-30, from the user's bibtex run)

- A comment line containing "@misc" was reworded. bibtex reads any "@" outside an entry as an entry start.
- 3 stray "}" lines were removed (after pmsuryaghar, the withdrawn CSE entry, and mnre_faq). They were left behind by my stage-12 edit script, which cut each old entry at its last field instead of its closing brace.
- ashrae55: no edition was chosen, so the year is "n.d." with a marked comment. Students must pick the edition they actually consult.
- New test `test_refs_bib_parses_cleanly` checks:
  - no "@" outside an entry start;
  - balanced braces, every entry closed before the next one starts;
  - a year on every article/inproceedings/incollection/techreport/manual/book entry.
- The test was checked against copies with each reported error put back: it catches all three. **136 tests pass.**

## Stage 12 follow-ups (2026-11-30)

- **refs.bib:**
  - green2018diets now has the full Crossref author list (user-confirmed).
  - The CSE entry is withdrawn.
  - mnre_faq is now PARTLY-VERIFIED, with the Q1.6 quote extracted from the PDF.
  - pmsuryaghar is now PARTLY-VERIFIED, citing the PIB-hosted annexure (Rs 30,000 + 30,000 + 18,000 = Rs 78,000 for 3 kWp).
  - 37 entries in total.
- **E3 solar yield:** `config/actions.yaml` now cites the MNRE FAQ, with the clear-day caveat. The value stays at 1,600 so the main results do not change.
- **New `experiments/exp2c_solar_yield_check.py`** → `results/exp2c_solar_yield_check.json` (descriptive).
  - Yields 1,200 / 1,460 / 1,600 / 2,000 kWh/kWp/yr give H3 +8.3% / +8.9% / +9.2% / +9.4% (δ 0.110–0.117, negligible) and H3b +3.8% (δ 0.067) at every yield. **Conclusions unchanged.**
  - The 1,600 run reproduces exp2b exactly.
  - E3 is in 34.2% of max-saving no-budget plans at every yield (its saving is capped at the electricity footprint).
- `numbers.md` now has 221 numbers (adds the solar check).
- `limitations.md` item 20 is rewritten.
- `outline.md` has explicit novelty bullets (Dietz 2009, Starke 2017 vs this work).
- **135 tests pass.** All earlier results files are unchanged (sha256).

## Stage 12 — paper kit (2026-11-30) — gate PASSED (with student actions listed)

**Stage 11 review fixes**
- The 7 single-column tables now fit (\scriptsize, tabcolsep 3 pt, short headers, abbreviations in the notes). Estimated widths are 149–222 pt against a 252 pt column, from a width estimator calibrated on the user's pdflatex measurement (84 vs 83 pt over for the old tab_validation).
- Tests cover the estimator's calibration and require every table to fit. A final IEEEtran compile is still needed.
- fig_gain_vs_budget: "(%)" on the gain axis; "axis does not start at 0" on the realised axis.
- `make_tables.py` / `make_figures.py` now close their files (ResourceWarning fixed).

**Kit built**
- `paper/main.tex`, `outline.md`, `numbers.md` (197 numbers, generated), `refs.bib` (38 entries), `acknowledgement_draft.txt`, `limitations.md` (29 items), `titles.md` (4 titles).
- `report/outline.md`.
- `docs/ACADEMIC.md` Parts A and D updated.
- New scripts: `experiments/make_numbers.py`, `experiments/exp6_worked_example.py` (→ `results/worked_example.json`) and `experiments/table_width.py`.
- New tests: `tests/test_paper_kit.py` (11). **135 tests pass.** The 20 earlier results files are unchanged (sha256).

**Worked example (real, replaces the illustrative one):**
- The household is an independent house (4 people, 350 kWh, AC 6 h, car 800 km, quiz 0.6).
- At Rs 10,000 the plan is T1, E7, T2, E2, T7: paper 1777.0 kg, expected 542.9 kg.
- With no limit the plan is E3, T1, T2, T5: paper 4000.3 kg, expected 447.4 kg.
- Max-saving picks the same sets, so this is an honest example of the null result.

**Reference checking:**
- 18 entries are confirmed or partly confirmed: Crossref for 8 DOIs, plus official pages.
- 20 are NOT-VERIFIED, because Indian government sites refused automated access.
- Found while checking:
  - the CSE brochure does NOT contain the 1,600 kWh/kWp/yr figure used for E3;
  - IAI confirms "recycling saves 95% of the energy" (quiz QC6 is consistent);
  - Romano et al. 2006 is confirmed only via secondary citations;
  - Green et al. 2018 is cited with "and others" until the full author list is checked.
- Prior work found that **limits the novelty claim**: Dietz et al. 2009 (potential × plasticity) and Starke et al. 2017 (Rasch-based energy recommender). Both are written into the outline and the viva answers.

## Stage 11 — publication figures + LaTeX tables (2026-11-30) — gate PASSED

**Built**
- `experiments/make_figures.py` writes 6 figures (PDF + PNG) to `figures/paper/`:
  - `fig_strategy_comparison`
  - `fig_theoretical_vs_realised` (₹10,000 and no budget)
  - `fig_gain_vs_budget` (from exp4)
  - `fig_ablation`
  - `fig_adoption_model` (ROC + calibration, with both ceilings)
  - `fig_ward_map`

  Each is saved at 3.5 or 7.16 in, with all text ≥ 8 pt (checked before saving) and Type 42 fonts. They are greyscale-safe and were checked as greyscale images. That check found and fixed three layout problems: overlapping x labels, a clipped footnote, and an overlapping axis note.
- `experiments/make_tables.py` writes 9 booktabs tables to `paper/tables/`. Two problems were found and fixed: p-value rounding (9.7e-255 printed as "10×10⁻²⁵⁵", now 1×10⁻²⁵⁴) and a placeholder in a table note. Negative numbers use a LaTeX minus sign.
- `experiments/exp1b_auc_ceilings.py` → `results/exp1_ceilings.json`. It saves both AUC ceilings (0.6393 / 0.7144, validation), which had been quoted in SPEC but never saved. It reuses exp1's labels exactly; no existing results file changed.
- `tests/test_paper_outputs.py` (5 tests):
  - the scripts import nothing from the simulation or sklearn
  - regenerating leaves `results/` byte-identical
  - every output exists, with fonts embedded
  - table numbers match the results files, and there is no accuracy or precision in the adoption table
  - the LaTeX is structurally balanced, with correct column counts

**122 tests pass.** All 20 earlier results files are sha256-identical.

**Not done:** the tables were not compiled, because LaTeX is not installed here. Compile them once in the students' TeX setup.

**Earlier in this turn (stage 10 review fixes):** see the entry below.

## Stage 10 review fixes (2026-11-30)

- **Chart:** the footprint bars leave 150 px for the value label, so "3533 kg CO2e/yr" is no longer cut off (tested).
- **Rupees:** Indian grouping via `logic.format_inr` and a Jinja `inr` filter (Rs 1,02,000; tested on 7 values).
- **/results comparison:** a "biggest saving on paper" plan (`max_saving`, same budget and limits) beside GreenLoop. Both show the paper total (with the domain cap) and the expected total (Σ saving × P_adopt), labelled as estimates from simulated data. The GreenLoop formula, the cap rule and the experiments are unchanged.
- **SPEC:** a pilot note (several laptops, merge the CSVs) and a limitation note: the cap counts theoretical saving, so with no budget E3 can fill the electricity cap.
  - **Correction to the review's example:** for the stage-2 apartment household both plans are identical (expected 285.7 kg).
  - The effect appears for the independent demo house: expected saving 542.9 kg at ₹10,000 against 447.4 kg with no limit.
- **Tests: 117 pass.** exp1/exp2 results files are sha256-identical.

## Stage 10 — Flask app (2026-11-30) — gate PASSED

**Built** (`app/`):
- `__init__.py` (`create_app`, 6 routes), `__main__.py` (`python -m app`; 127.0.0.1, debug off), `logic.py` (profile validation, quiz state, `build_plan`), `db.py` (SQLite + CSV export), `charts.py` (inline SVG bars), 6 templates and a local `static/style.css`.
- `greenloop/adoption.py`:
  - `build_pairs` uses `.get` for the hidden traits, so it works for real users (as NaN; never a model input). Paper results are unchanged (sha256 identical).
  - New `train_full_model()` gives the app's model: logistic + Platt on the full simulated data.
- `.gitignore` now excludes `app/data/` (pilot responses), `*.db` and `app/model/`.
- SPEC §10 has the run steps, the "trained on simulated data" statement, privacy notes and the **ethics-approval reminder** for the pilot.

**Tests:** `tests/test_app.py`, 20 tests, all passing. **108 tests pass in total.** They cover:
- every route, and consent being required
- 10 validation cases with their exact messages, plus the water/waste defaults
- the full walk-through: consent → profile → 15 answers (explanation shown each time) → results (with and without a limit)
- quiz scoring equal to `quiz.score_quiz`
- the plan respecting K, budget and effort, in score order
- the test household's footprint, 6,385.24 kg
- the export having 1 row, 15 answers, both plans and no identifier columns
- no external URLs in templates, the stylesheet or rendered pages
- binding to localhost with debug off

**Checked by hand in the browser:**
- The app starts offline and trains the model on first start.
- The consent and profile pages render, and the error summary and per-field messages appear.
- One message was improved after that check: an empty ward menu now says "please choose your ward".
- The results page was checked as rendered text, not visually, because the pane could not open a static snapshot.

**Demo note:** for an apartment household the plan is the same with or without a budget. For an independent house (₹50–100k, 350 kWh, AC 6 h, car 800 km) the switch changes it. At ₹10,000 the plan is T1, E7, T2, E2, T7. With no limit it is **E3 rooftop solar (2,982 kg, 5% adoption)**, T1, T2, T5: solar fills the electricity domain cap, and the effort cap stops the plan at 4 actions.

## Stage 9 — community view + offline ward map (2026-11-30) — gate PASSED

**Built**
- `greenloop/community.py`: `ward_table` (per-capita = ward emissions ÷ ward people; mean quiz score per topic), `city_per_capita`, `domain_ratios`, `main_problem` (≥ threshold, else "no single domain stands out"), `recommendation_shares`, `weakest_topic` and `priority_line`. No K-means, because it would be circular (SPEC §8).
- `greenloop/svgmap.py`: a hand-written SVG with a stylised 3×4 hex grid, a 5-step viridis (colourblind-safe) scale, ward labels, tooltips and a legend. No external resources. It renders as a standalone file or as an embeddable snippet.
- `experiments/exp5_community.py`: reads GreenLoop's ₹10,000 recommendations from `results/exp2_per_user.csv` and checks ward totals against exp0. It writes `results/exp5_*` and `figures/ward_map.svg` + `ward_map_snippet.svg`.
- `tests/test_community.py`: 12 tests. They cover aggregation summing back to the city, a hand-checked ward value, five threshold cases, the priority line, recommendation shares, the SVG being valid XML with 12 wards and a 5-swatch legend (both variants, no external references), and colour bins. **88 tests pass.**
- The map was checked visually in the browser: it renders offline, with readable labels on light and dark cells.

**Results:**
- 6 of 12 wards have a standout domain at 1.10×: affluent → electricity 1.4–1.5×, commuter → transport 1.6–2.1×.
- 9 wards at 1.05× (the dense-market wards are flagged as waste at 1.06–1.08×); 6 at 1.20×.
- The weakest topic is mostly consumption, which reflects the generator's topic offsets. Not presented as a finding.
- Ward per-capita ranges from 1.33 to 1.83 t.
- **Gate: the ward map renders offline.**

## Stage 8 — exp4 sensitivity (2026-11-30) — gate PASSED (descriptive robustness)

**Built**
- `greenloop/evaluation.py`: `prepare()` gained optional `betas`, `noise_sd` and `param_overrides`, and `run()` gained `k`, `k_floor` and `effort_cap`. The defaults are unchanged: exp3 and exp2b rerun to byte-identical summaries, and 76 tests pass. `prepare` also returns the training adoption rate.
- `experiments/exp4_sensitivity.py` → `results/exp4_sensitivity.csv`, `exp4_sensitivity_summary.json`, `figures/exp4_sensitivity.png`. It runs 80 sweep points (77 judged, 3 intermediate budgets descriptive) in about 4 minutes.

**What was swept:** k_floor, K, budget (including none), noise σ, β1–β5 (×0.5 / ×1.5), commute_share_of_km, fan_replace_share, ac_degrees_raised, public_transport_share and water_heating_max_share. The criteria C1–C4 were fixed in the script before running.

**Result: the conclusions hold at 77/77 judged points.**
- **At ₹10,000:** GreenLoop vs max_saving ranges from −0.86% to +0.69% (δ −0.007 to +0.005, all negligible). It beats cost_effective everywhere. The sign follows k_floor (k_floor 0 gives −0.86%), consistent with H2.
- **With no budget:** GreenLoop vs max_saving ranges from +4.7% to +13.5% (δ 0.060–0.156). The two "small" points are β1 ×1.5 and β2 ×1.5, where cost and effort deter adoption more strongly. It beats cost_effective everywhere.
- **The gain grows with the budget:** +0.17% (₹10k), +0.19% (₹20k), +1.4% (₹50k), +2.7% (₹100k), +9.2% (none).
- With β0 fixed, the β multipliers move the training adoption rate between 0.24 and 0.38.
- water_heating_max_share has no effect (E6 is unaffordable or not chosen).
- The Module 4 1.10× threshold is deferred to stage 9 (exp5).

## Stage 7 review + fix (2026-11-30)

- The user reproduced exp3 and exp2b from scratch: zero differences.
- **Fix:** exp2 reproducibility checks now use `pd.read_csv(..., float_precision="round_trip")` and rtol = 1e-9, with action sets compared exactly. They live in one shared helper, `evaluation.check_matches_exp2`. Both scripts still pass and their summaries are byte-identical.
- **Agreed framing, recorded in SPEC §12:**
  - H1 not supported.
  - H2 not supported in either setting; knowledge enters through P_adopt.
  - H3 and H3b are supported by the rule, but Cliff's δ is negligible (0.116, 0.067). Report them as +9.2% / +3.8%, a small effect.
  - Descriptive: with no budget, max_saving's theoretical saving goes 823 → 1,225 kg while realised falls 256.5 → 245.5 kg.
  - Exploratory: the true probability does not beat the classifier.

## Stage 7 + Addendum B runs (2026-11-30)

**Documents (Part 1):** the authorship rule is recorded in CLAUDE.md §9, the stage-12 row now reads **paper kit**, and SPEC §13 describes the paper kit. Students write all prose. Claude may review drafts but not rewrite them, never copies text from other papers, and puts nothing public before acceptance.

**Pre-run checks:** git converted the files to CRLF line endings, so I checked that exp1 and exp2 still reproduce **bit for bit** (sha256 identical). The first pytest run after the line-ending change reported "1 error" in 25 s. Three reruns all passed, I could not reproduce it, and I did not capture the message. Probably stale compiled caches.

**Built**
- `greenloop/recommender.py`: new strategy keys `saving_x_padopt`, `saving_x_gk` (ablation) and `greenloop_true_p` (exploratory oracle). The four original strategies are unchanged.
- `greenloop/evaluation.py`: the shared exp2 protocol (`prepare`, `run`, `compare`, `decide`, `summarise`), plus `p_true` (each pair's true average adoption chance from 200 independent noise draws, own random stream). With `drop_actions`, P_adopt is not refit.
- `experiments/exp3_ablation.py` → `results/exp3_ablation_summary.json`, `exp3_per_user.csv`, `figures/exp3_ablation.png`.
- `experiments/exp2b_no_budget.py` → `results/exp2b_no_budget_summary.json`, `exp2b_per_user.csv`, `figures/exp2b_no_budget.png`.
- Both scripts assert they reproduce `results/exp2_per_user.csv` exactly at ₹10,000 (**pass**).
- 1 new test for the new keys, written before the runs. **76 tests pass.**

**Results (seed 42).** Settings unchanged: K=5, E=12, k_floor=0.3, β, σ.

| Hypothesis | Setting | GreenLoop vs | Diff kg [95% CI] | p | δ | Verdict |
|---|---|---|---|---|---|---|
| H1 primary | ₹10,000 | max_saving | +0.44 [−0.09, 0.98] | 0.337 | 0.002 negl. | NOT supported |
| H2 | ₹10,000 | saving × P_adopt | −0.83 [−1.11, −0.55] | 1e-10 | −0.003 negl. | NOT supported |
| H2 repeat | no budget | saving × P_adopt | −1.20 [−1.61, −0.78] | 2e-11 | −0.005 negl. | NOT supported |
| H3 secondary | no budget | max_saving | +22.53 [20.22, 24.84] | 6e-123 | 0.116 negl. | supported by rule |
| | | cost_effective | +45.08 [41.97, 48.18] | 7e-219 | 0.244 small | supported by rule |
| H3b secondary | no budget, no E3 | max_saving | +9.53 [8.62, 10.44] | 5e-92 | 0.067 negl. | supported by rule |
| | | cost_effective | +37.40 [35.75, 39.05] | 1e-254 | 0.244 small | supported by rule |

- Ablation, mean realised kg at ₹10,000: max_saving 256.50, saving × P_adopt 257.77, saving × g(k) 256.61, full 256.94.
- Ablation with no budget: 245.46, **269.18**, 245.42, 267.99.
- The gain comes from P_adopt. g(k) adds nothing alone and slightly lowers realised saving when combined with P_adopt.
- Without a budget, max_saving's theoretical saving rises to 1,224.97 kg but its realised saving falls to 245.46 kg (20% realised).
- **Exploratory oracle** (true probability instead of P_adopt): +0.34 kg at ₹10,000 and −1.14 kg with no budget, compared with the classifier. The weak classifier is not the bottleneck.

All results, including the failures, are recorded in SPEC §12.

## Post-checkpoint documents (2026-11-29) — documents only, nothing run

- **H1 result accepted** by the user. They reproduced exp2 from scratch (identical numbers) and reviewed `recommender.py` and `exp2` with no bug found. Recorded in the new **SPEC §12 "Results log"**. §0 and Addendum A are unchanged; this was checked byte for byte against the previous version.
- **Mechanism note** (SPEC §12, descriptive only):
  - At B = ₹10,000 the 18 affordable CO₂ actions have population adoption rates of 0.252–0.413 (at most 1.64×, from exp1), while their mean savings span about 180× (2.4 kg A4 to 434 kg T2).
  - So multiplying by P_adopt can only reorder actions whose savings are within about 1.6×, even with a perfect model. User-level traits shift all of a household's actions together.
  - GreenLoop and max_saving choose the identical set for 52.4% of households.
- **Pre-registration Addendum B** (SPEC §0, below Addendum A), registered before any no-budget, E3-removed or ablation run:
  - **H3:** with B = ∞ (K=5, E=12, caps and excludes unchanged), GreenLoop beats max_saving and cost_effective, under H1's test rule.
  - **H3b:** H3 holds with E3 removed.
  - Both are labelled **secondary, written after H1 failed**. H1 remains the primary reported result.
  - Stage 7 (H2 ablation) runs at B = ₹10,000 and is repeated with no budget.
- **Next step:** the user commits Addendum B to git before anything is run. No experiments were run, and no code or results changed.

## Stage 6 — recommender + exp2 (2026-11-29) — 🚩 CHECKPOINT: H1 NOT SUPPORTED

**Built** (after SPEC §0 Addendum A was registered):
- `greenloop/recommender.py`: `g(k)`, the four strategy keys, greedy `select` (K, B, E, excludes, domain cap; skips rather than stops), `capped_total`, `explain`.
- `greenloop/adoption.py`: `crossfit_p_adopt` (5-fold user-level, logistic + Platt).
- `experiments/exp2_strategy_comparison.py`: writes `results/exp2_per_user.csv`, `results/exp2_summary.json` and `figures/exp2_strategies.png`.
- `tests/test_recommender.py`: 8 tests, written before exp2 was run. **75 tests pass.**

**Results (seed 42, 2,000 households, R=30, K=5, B=₹10,000, E=12, k_floor=0.3).** The out-of-fold P_adopt has AUC 0.617.

| Strategy | Mean realised kg/yr [95% CI] | Mean theoretical | Realised/theoretical |
|---|---|---|---|
| random | 124.87 [119.11, 130.63] | 394.66 | 0.316 |
| max_saving | 256.50 [245.27, 267.73] | 822.77 | 0.312 |
| cost_effective | 222.90 [211.26, 234.55] | 715.58 | 0.311 |
| **greenloop** | **256.94 [245.72, 268.16]** | 815.76 | 0.315 |

| GreenLoop vs | Mean difference [95% CI] | Wilcoxon p | Cliff's δ | Households where GreenLoop is higher |
|---|---|---|---|---|
| max_saving | **+0.44 [−0.09, 0.98]** | **0.337** | 0.002 (negligible) | 23.3% |
| cost_effective | +34.04 [32.48, 35.60] | 7e-256 | 0.221 (small) | 82.6% |
| random | +132.07 [124.66, 139.48] | ≈0 | 0.486 (large) | 99.0% |

**H1 (pre-registered): NOT SUPPORTED.** GreenLoop beats cost_effective but is statistically and practically indistinguishable from max_saving.

**Descriptive context (from the saved results, no new runs):**
- GreenLoop and max_saving choose the **identical set for 52.4% of households**, and on average share 4.44 of their 5 actions.
- At B = ₹10,000 the expensive, rarely adopted actions (E3, T4, E4, E6, A3) are excluded for **every** strategy. That removes exactly the "high paper saving, low adoption" case the method targets.
- Among the remaining cheap actions, P_adopt varies little, so ranking by `saving × P_adopt × g(k)` is close to ranking by saving.

Stage 7 (ablation) was **not** run. Stopped at the checkpoint as CLAUDE.md requires. The simulation was not tuned.

## Stage 5 addendum — gate replaced (2026-11-29)

- **Reason:** the AUC ≥ 0.75 target came before the behavioural model existed, and it is unreachable under it. The true probability itself scores AUC 0.714 on validation.
- **New gate (user-approved):** test AUC reported against both ceilings, plus ECE < 0.02. Result: AUC 0.606 against ceilings of 0.633 (test, no noise) and 0.714 (validation, with noise), and ECE 0.0095. **PASS.** β1–β5 and σ are unchanged.
- **Paper reporting for exp1:** AUC, Brier, ECE, the calibration curve and the ceilings only. Accuracy, precision and recall at 0.5 are not reported, because no prediction reaches 0.5 and accuracy just equals the majority baseline.
- **Citation, confirmed from the abstract:** Armitage & Conner (2001), *Br. J. Soc. Psychol.* 40:471–499. The TPB "accounted for 27% and 39% of the variance in behaviour and intention" (185 studies), and R² = .21 for objectively measured behaviour.
- **Pre-registration Addendum A** (stage 6 protocol) was added below SPEC §0 before any stage 6 code. §0 itself is unchanged. It contains the user's constraints and the implementation details Claude fixed in advance (cross-fitted P_adopt, R=30 with common random numbers, domain cap, greedy rule, H1 decision rule).
- CLAUDE.md §6 stage-5 gate row updated.

## Stage 5 — adoption model (2026-11-29) — original gate failed, replaced by the addendum above

**Pre-registration:** SPEC §0, "Pre-registered hypotheses" (H1, H2), was written and dated 2026-11-29 *before* any adoption or strategy result existed. It must not be edited from now on.

**Built**
- `greenloop/adoption.py`:
  - `build_pairs`: eligible (household, CO₂ action) pairs. Observed features plus `latent_*` columns used only by the behavioural model.
  - `behavioural_logit` and `draw_adoption`: the SPEC §6 ground truth.
  - `solve_beta0`, `user_split`, `feature_matrix`, `make_models`, `Calibrator` (none / Platt / isotonic) and `AdoptionModel`.
- `experiments/exp1_adoption_model.py`: the full protocol, writing `results/exp1_metrics.json`, `exp1_roc.csv`, `exp1_calibration.csv`, `exp1_feature_importance.csv` and `figures/exp1_adoption.png`.
- `greenloop/actions.py`: `household_savings` can take an already-computed footprint (same numbers, faster).
- `tests/test_adoption.py`: 7 tests (CO₂-only and eligible pairs, no hidden traits in the features, a disjoint and reproducible user split, the behavioural logit checked by hand, only β0 differing from SPEC, labels reproducible with the rate in target, calibrators valid). **67 tests pass.** exp0 still passes.

**Results (seed 42)**
- Pairs: 29,211 (2,000 users, 23 CO₂ actions). Split by user: 1,400 / 300 / 300.
- **Adoption rate: 50.7% at the SPEC β0 = −0.5, so only β0 was changed, to −1.51. The rate is now 30.6%.** β1–β5 and σ are unchanged.
- Per-action adoption rates: E3 rooftop solar 4.1%, T4 e-two-wheeler 5.0%, E4 fridge 19.9%, A3 rainwater harvesting 18.1%, E6 solar water heater 19.1%. Low-effort actions are 34–41% (E1 37.7%, T5 41.3%, T6 40.1%).
- Validation AUC: majority 0.500, **logistic 0.608**, HistGB 0.602. Logistic was chosen.
- Calibration chosen by validation cross-fit Brier: none 0.20328, **Platt 0.20299**, isotonic 0.20371.
- **Test (single frozen pass):**

| Model | AUC |
|---|---|
| Majority | 0.500 |
| Logistic | 0.606 |
| HistGB | 0.600 |
| **Final (logistic + Platt)** | **0.606** |

- Final model on test: Brier 0.2039 before and 0.2036 after calibration; ECE 0.0157 before and **0.0095** after. Mean prediction 0.303 against an observed rate of 0.304.
- At a 0.5 threshold, precision and recall are 0, because no predicted probability reaches 0.5. Class decisions are not used by the recommender; only the calibrated probability is.
- Permutation importance (validation, AUC drop): effort 0.037, **quiz_score 0.027**, cost_to_income 0.021, then everything else is ≤0.003.
- **The ceilings show the gate is unreachable.** An oracle using the hidden traits without noise gets AUC 0.633 (test) and 0.639 (validation). The true probability including its noise draw gets 0.714 (validation). Any model, even one with perfect knowledge, stays below 0.75 under the SPEC behavioural model.
- Why: the noise-free logit has a standard deviation of only 0.88 across pairs (true probability from 0.08 to 0.48 between the 5th and 95th percentile). The noise is σ = 0.6, and the 0/1 coin flip comes on top of that.
- The diagnostics beyond the frozen pass (ceilings, logit spread) were computed on **validation only**. I reran exp1 once to confirm it reproduces; it gave identical numbers, with no changes to the selection.

**Status:** gate failed, reported as is. The simulation, coefficients and noise were **not** tuned. The decision is pending with the user.

## Stage 4 revision (2026-11-29)

- **C5 (fewer new clothes) is now awareness-only**, for consistency with W3, W4, C3 and C4. Its 22 kg figure came via a secondary source, and another source says 3 kg. The `clothing` domain and the two clothing parameters were removed. **Result: 23 CO₂ actions and 5 awareness-only (W3, W4, C3, C4, C5)**, 28 in total.
- C2 median share (5.1%) confirmed by the user.
- Recorded for stage 8 (SPEC §7): the exp4 sweep must include `commute_share_of_km`, `fan_replace_share`, `ac_degrees_raised`, `public_transport_share` and `water_heating_max_share`, plus the 1.10× Module 4 threshold.
- Tests: **60 pass**. C5 was removed from the test-household expectations, and a check was added that there are exactly 23 CO₂ actions.
- Bug found and fixed while removing the clothing parameters: two leftover lines became duplicate `unit`/`source` keys under `local_food_avoided_fraction`. YAML silently kept the wrong source. A new test now rejects duplicate keys in all three config files.

## Stage 4 — action catalogue (2026-11-29) — gate PASSED

**Built**
- `config/actions.yaml`: 28 actions across 5 topics, plus a `parameters` block. Every parameter has a value, unit and source (or "(verify)"). Every action has a one-line `formula`, `requires`, `domain`, `cost_inr` (with `cost_verify: true`), `effort`, `visibility` and `awareness_only`. The SPEC §5 `base_saving_kg` placeholders are retired.
- `greenloop/actions.py`: `load_actions`, `is_eligible`, one one-line saving formula per action, `domain_baseline` (the cap), `action_saving`, `household_savings` and `co2_actions`. Datagen constants (LED extra kWh, AC power, cooling season) are imported, not copied.
- `tests/test_actions.py`: 34 tests. They cover the catalogue structure, the awareness-only set and its exclusion, sources on every parameter, W1/W5 exclusivity, hand-checked test-household savings (19 actions plus 4 for the independent-house version), 24 precondition cases, the cap on 500 synthetic households, two cases where the cap binds (E3, E6), and savings scaling with profile.

**Decisions applied (user, 2026-11-29)**
- E2 and E7 use datagen's 30-day-month AC kWh: E2 = **147.2**, E7 = **291.4** for the test household.
- E3 uses one value, **1,600 kWh/kWp/yr** (CSE), and net cost **₹1,02,000** after the ₹78,000 PM Surya Ghar subsidy.
- E6 has no cited water-heating share, so it assumes a geyser only in the cooler months (120 days, verify) and is capped at 15% of the household's electricity (verify). Test house (independent): **138.7 kg** (was 422).
- C2 uses the **median** storage+transport share in Table A4, **5.1%**, times 50% avoided, giving **90.8 kg** for the test household. The simple mean (12.4%) was not used: it is dominated by fruit with tiny totals, and would have doubled C2.
- **Awareness-only: W3, W4, C3, C4** (no solid per-household figure, one search each). **C5 is quantified** from Hot or Cool 2022 at 22 kg CO₂e per person per year × 25% → 22.0 kg for the test household. It gets its own `clothing` domain because clothing is outside the footprint.
- W1 and W5 are mutually exclusive. Stage 6 notes (per-domain combined cap, a run without E3) are recorded in SPEC §7.

**Test-household savings, kg CO₂e/yr** (4 people, 250 kWh, petrol two-wheeler 400 km, mixed diet, apartment, mixed lighting, AC 4 h/day):

| Action | E1 | E2 | E4 | E5 | E7 | T1 | T3 | T4 | T5 | T6 | T7 | W2 | W5 | A1 | A2 | A4 | C1 | C2 | C5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Saving | 102.2 | 147.2 | 106.5 | 62.2 | 291.4 | 41.1 | 10.8 | 120.0 | 10.8 | 6.5 | 25.9 | 68.3 | 186.2 | 2.8 | 8.2 | 3.1 | 25.0 | 90.8 | 22.0 |

Independent-house version: E3 2,130.0 (capped), E6 138.7, W1 186.2, A3 22.4.

**Population (seed 42, n=2000), mean saving among eligible households:**

| Action | Eligible | Mean | Notes |
|---|---|---|---|
| E3 | 34% | 1,361.7 | |
| T2 | 29% | 434.2 | |
| E7 | 34% | 376.5 | |
| T1 | 58% | 284.0 | |
| E2 | 34% | 190.2 | |
| W5 | 93% | 130.5 | |
| E1 | 53% | 112.2 | |
| C1 | 46% | 45.1 | 158.0 for the 90th percentile |
| A1, A2, A3, A4 | | 2.8, 7.0, 22.1, 2.4 | |
| E4, E5, A1 | | | Same for every household (no fridge, standby or leak data in the generator) |

**Gate:** 28 actions (24 with a CO₂ saving) across all 5 topics. Savings scale with the user's profile; the exceptions are noted above. **Tests: 59 pass.** exp0: all 5 domains pass.

## Stage 3 revision — 3 per topic, shuffling, distractors (2026-11-29)

**Changes (requested by user)**
- **The quiz is now 15 questions, 3 per topic** (one easy, one medium, one hard). `QUESTIONS_PER_TOPIC = 3`. Smoothed scores are 0.2, 0.4, 0.6 and 0.8.
- **Answer positions rebalanced in quiz.yaml.** Previously A 6, B 13, C 10, D 1; now **A 8, B 8, C 7, D 7**. Nine questions whose options are numbers in ascending order kept their position so the list still reads in order. A script checked that every question's text, explanation, source and correct-answer text are unchanged.
- **Options shuffled per user** at presentation (`present_question`, `build_quiz`) with the seeded rng. Scoring uses the shuffled positions. In the simulation, a simulated wrong answer is now one of the 3 wrong options at random.
- **Distractors rewritten as plausible misconceptions** in 9 of the 20 medium/hard questions: QE6, QT4, QT5, QW6, QA3, QA4, QA5, QC4, QC5. The other 11 medium/hard questions were checked and already had plausible options (numeric scales or real items).
- **Reliability reference rows corrected.** The earlier "no noise" rows set a = 1000 but left b = 1. That made every question's threshold effectively identical, so the row understated the ceiling (0.81–0.83). They have been replaced by "no luck" rows with b scaled to a: 0.86–0.88 for 2 per topic and 0.92–0.94 for 3 per topic.
- **Tests:** 4 new (position balance, shuffle keeps scoring correct, same seed gives same order, 2-per-topic reference selection). The selection and smoothing tests were updated for 3 per topic. **25 pass.**

**Results (seed 42, n=2000, shuffled), Pearson r**

| Setting | energy | transport | waste | water | consumption |
|---|---|---|---|---|---|
| **3/topic (used)** | **0.723** | **0.750** | **0.732** | **0.748** | **0.743** |
| 2/topic (original) | 0.664 | 0.652 | 0.652 | 0.673 | 0.664 |
| 2/topic, no luck | 0.878 | 0.878 | 0.869 | 0.874 | 0.858 |
| 3/topic, no luck | 0.939 | 0.940 | 0.933 | 0.941 | 0.922 |

Slope sweep, mean r (2/topic, 3/topic): a=6 gives 0.564 and 0.653; a=8 gives 0.661 and 0.739; a=10 gives 0.726 and 0.788; a=14 gives 0.792 and 0.841.

The shuffle changes the order in which random numbers are drawn, so the 2/topic values differ slightly from the previous run (e.g. energy 0.660 → 0.664). exp0 still passes all 5 domains.

## Stage 3 — Module 2 quiz (2026-11-29) — superseded by the revision above

**Built**
- `config/quiz.yaml`: 30 questions, 6 per topic (2 easy / 2 medium / 2 hard). Fields: `id` (Q-prefixed), `kind`, `linked_actions`, `source` and `explanation`. Practical questions per topic: energy 5, transport 6, waste 5, water 4, consumption 5 (the rule is at least 3). The user approved the 5 sample questions. QC1's wording was changed to give no mutton number.
- `greenloop/quiz.py`: `load_bank` / `validate_bank` check every rule in the bank; `select_questions` picks 2 per topic with different difficulties (3/3/4 overall); `score_quiz` applies Laplace smoothing (c+1)/(n+2); `simulate_quiz_scores` simulates answers. Running `python -m greenloop.quiz` writes `results/quiz_reliability.json`.
- `tests/test_quiz.py`: 7 tests (bank structure, smoothing, balance, scoring, reproducibility, no latent leak).
- **Water anchor** moved to **150 lpcd** (CPHEEO Table 2.1, metro/mega cities; user-confirmed), range 127.5–172.5. exp0 water = 146.5 → **PASS**. Generator unchanged.
- **footprint.py:** a misspelled `secondary_mode` now raises an error; only `"none"` counts as zero. A test was added.

**Results (seed 42, n=2000), Pearson r between quiz score and true knowledge**

| Setting | energy | transport | waste | water | consumption |
|---|---|---|---|---|---|
| 2/topic, a=8 (used) | 0.660 | 0.651 | 0.663 | 0.677 | 0.650 |
| 3/topic, a=8 | 0.735 | 0.746 | 0.738 | 0.758 | 0.727 |
| 2/topic, no noise (reference) | 0.829 | 0.828 | 0.815 | 0.834 | 0.806 |

Slope sweep, mean r: a=6 gives 0.56 (2/topic) and 0.65 (3/topic); a=10 gives 0.72 and 0.79; a=14 gives 0.79 and 0.85. **The target r≈0.75 is not reached with 2/topic at realistic coefficients.** The coefficients were not tuned to reach it.

**Tests:** 21 pass. exp0: all 5 domains pass.

## Stage 2 — Module 1 footprint (2026-11-29) — gate PASSED

**Built**
- `greenloop/footprint.py`:
  - `load_factors()` and `load_validation()`.
  - `compute_footprints(df, f)` for whole tables and `compute_footprint(row, f)` for one household. The single-household version wraps the table version, so the formula exists only once.
  - `effective_waste_factor()`.
  - A loud error for unknown mode or diet names. They would otherwise silently become NaN.
- `tests/test_footprint_equivalence.py` keeps a frozen copy of exp0's stage-1 formula. footprint.py matches it **bit-for-bit** (`check_exact=True`) on seed 42 (n=2000) and on seeds 1, 7 and 2025 (n=500). A single household gives the same result as the whole-table function, and an unknown mode raises an error.
- `exp0` now uses footprint.py. Its temporary formula was removed. `results/exp0_summary.json` is identical to the stage-1 output.
- Tests: 10 pass.

**Hand-calculated gate test** (`tests/test_footprint_hand_calc.py`): the expected values were worked out by hand and approved by the user before the test was written. The household has 4 people, 250 kWh/month, a petrol two-wheeler at 400 km/month, a mixed diet, 0.5 kg waste per person per day (2.0 kg/day for the household) and 16.2 kL of water per month.

| Case | Expected | footprint.py | Diff |
|---|---|---|---|
| A: apartment, no segregation or composting | 6,385.24 | 6,385.24 | 0.00 |
| B: independent house, segregates + composts | 6,130.835 | 6,130.835 | 0.00 |

Every domain is checked separately with a 1 kg tolerance. footprint.py has no precondition checks; case B is an independent house anyway, so its composting is realistic.

**LPG: decided, deliberately excluded to avoid double counting.** Green et al. 2018 Appendix A, **Table A4** was read: the supplementary zip was fetched from Europe PMC and its text extracted. It gives a separate **Cooking** stage, in kg CO₂e/kg food, for each of the 36 food groups. Its footnote says the totals include cooking. Cooking energy is therefore already inside our diet factors. Documented in SPEC §1/§3, `factors.yaml` and `footprint.py`. Caveat: no cooking fuel is named, and the column sources were not legible in the extraction, so we have not checked whether these values match real Indian LPG use.

**Final run:** 13 tests pass. exp0 is unchanged: all 5 domains pass, headline 1.568 t.

**Recorded for Module 4 (stage 9, no code yet):** a ward's main problem needs a ratio of at least 1.10× the city average. Below that, the label is "no single domain stands out". This is written into SPEC §8.

## Stage 1 revision — per-domain validation + cited diet factors (2026-11-29)

**Requested by the user after the first stage-1 report.**

**Changes**
- **Gate replaced.** `exp0` now checks 5 domains separately, each against its own published statistic. Anchors, ranges and sources are in `factors.yaml → validation`. The national 1.9 t figure is now context only (it covers all sectors and counts CO₂ only).
- **Headline per-capita** = population-weighted (total emissions ÷ total people).
- **Diet factors corrected to cited values** from Green et al. 2018, *Sci. Total Environ.* 643:1411–1418, Table 1: vegetarian 839.5, mixed 883.3, non_veg_frequent 1208.2 kg CO₂e/person/yr. Eggetarian (861.4) has no source: it is an interpolation and stays `verify: true`. The mapping from Green's staple-based patterns to our categories is an assumption.
- **Waste** is now generated per person (0.20–0.65 kg/person/day, mean ≈0.45) × household size. New column `waste_kg_person_day`; `waste_kg_day` is now the household total.
- **Waste blend** uses MSW composition: organic 0.51, recyclable 0.17, inert remainder (NIUA / CPHEEO 2016, `verify: true`).
- **Household size** = 1 + Poisson(2.2). Single-person households dropped from ~18% to 11.0%.
- `secondary_km_month` documented in SPEC §2. The Module 4 "main problem" rule (furthest above city average) is written into SPEC §8. The CLAUDE.md §2 example is marked illustrative.
- The stage-1 and stage-2 gate rows in CLAUDE.md §6 and SPEC §1/§3 were updated to match.

**Results (seed 42, 2,000 households, 6,312 people): ALL 5 DOMAINS PASS**

| Domain | Observed | Accept |
|---|---|---|
| Electricity, kWh/household/month | 144.5 | 100–200 |
| Waste, kg/person/day | 0.445 | 0.34–0.56 |
| Water, lpcd | 146.5 | 115–155 |
| Diet, kg CO₂e/person/yr | 889.0 | 750.8–1015.8 |
| Transport, mean trip km | 9.34 | 6–10 |

- Headline per-capita: **1.568 t CO₂e/yr** (previously 1.983 t). Context: national 1.9 t, different scope.
- Domain shares: diet 56.7% (was 69.4%), electricity 24.9% (19.3%), transport 11.5% (8.5%), waste 5.8% (1.9%), water 1.2% (0.9%).
- Seeds 1, 2, 3, 7, 123, 2025: every domain passes on every seed. Per-capita 1.558–1.567 t.
- The ward "most above city average" rule picks out archetypes as intended: affluent → electricity (×1.44–1.50), commuter → transport (×1.60–2.14), dense market → waste (×1.06–1.08). Peri-urban wards have no domain clearly above average (≈×1.0).

**Notes**
- No emission factor was changed to pass a gate. Diet was corrected to a cited source because the user instructed it.
- Water (146.5 vs ≤155) and trip length (9.34 vs ≤10) sit in the upper part of their ranges.

## Stage 1 — emission factors + synthetic population (2026-11-29)

**Built**
- `requirements.txt` — pinned versions (Python 3.12.10 venv in `venv/`).
- `config/factors.yaml` — every SPEC §1 factor with `value / unit / source / verify`. All `verify: true` except `walk_cycle` (zero by definition) and the ±15% tolerance (a project rule).
- `greenloop/datagen.py` — `generate_population(n=2000, seed=42)`. 12 wards, 4 archetypes × 3 wards. All parameters in one constants block with rationale.
- `experiments/exp0_validate_population.py` — gate check. Uses a temporary copy of the SPEC §3 footprint formulas until `footprint.py` exists (stage 2).
- `tests/test_datagen.py` — reproducibility, value ranges, preconditions (4 tests pass).

**Results (seed 42, n=2000 households, 6,390 people)**
- Mean per-capita: **2.151 t CO2e/yr**, accept range [1.615, 2.185] → **PASS**
- Population-weighted per-capita (total ÷ people): 1.983 t
- Seeds 1, 2, 3, 7, 123, 2025: 2.106–2.172 t, all pass.
- Domain shares: diet 69.4%, electricity 19.3%, transport 8.5%, waste 1.9%, water 0.9%.

**Generator tuning (disclosed for the paper)**
- First run passed (2.139 t), but the commuter_belt and dense_market wards didn't stand out enough from the others. Changed: `ARCH_KM_MULT` commuter 1.5→2.0, affluent 1.0→0.9, peri_urban 1.1→1.0; `ARCH_WASTE_SHIFT` dense_market 0.12→0.22. No emission factors were changed.

**Open issues found at this stage**
- Diet is ~69% of the total, driven by the SPEC per-person diet factors (`verify: true`).
- The anchor's scope doesn't match what we measure (see the stage report).
- Added the `secondary_km_month` column. SPEC lists a secondary mode but no distance for it.
- Waste blend fractions (50% wet / 50% dry) are a placeholder. To be settled at stage 2.

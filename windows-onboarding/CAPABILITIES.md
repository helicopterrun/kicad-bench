# What this toolchain can and can't do

An honest map of the stack (KiCad 10 + `kb` + `kp` + the Cockpit + Claude) on Windows: what
works the day you install it, what needs something extra first, and what isn't there.
Checked against the code and run on Windows 10 with KiCad 10.0.3.

**Short version:** KiCad does the drawing. This toolchain **checks** your design, **finds
parts**, **shows every board on one dashboard**, and **exports fab files**. Claude can run
all of it for you. It does **not** draw schematics or route boards for you, and nothing
talks to KiCad while it's open: everything works on the saved files.

---

## Works on day one

No extra setup beyond the bootstrap.

| You want to… | Use | Notes |
|---|---|---|
| Check the whole board | `kb audit` | ERC (minus known-harmless warnings), DRC, footprints that don't exist, schematic ↔ PCB mismatches, unrouted nets, and more, with a "fix next" list. A brand-new board usually fails only on real ERC errors. |
| A go/no-go before committing | `kb commit-gate` | Footprints + ERC + net checks. `--install-hook` makes git run it on every commit. |
| Understand ERC output | `kb erc-triage` | Splits real errors from ones you've marked harmless. |
| Find a symbol | `kp search usb c receptacle` | Searches all 22,730 KiCad symbols plus our House library. |
| Find a symbol *or footprint* | `kb lib-search --footprints "sot-23"` | Full-text search over KiCad's libraries. |
| Get a part's exact symbol + footprint IDs | `kp lookup <id>` | |
| Preview a symbol or footprint | `kp preview-sym Device:R` / `kp preview-fp Lib:Name` | Writes an SVG. |
| Common parts with checked footprints | `kp standard list` | 27 everyday parts (R, C, LED, FETs, AMS1117, USB-C, ESD…). |
| See every board on one page | `kp cockpit --host 127.0.0.1` → http://127.0.0.1:8765 | Schematic, 2D/3D PCB, audit, git diff, parts, BOM, JLC Basic check, notes, docs. Re-checks on every save. |
| Know if a part avoids JLCPCB setup fees | Cockpit **JLC Basic** tab | Checks against a 351-part JLCPCB Basic list. |
| See what changed on the board between commits | `kb board-diff HEAD~1` (or the Cockpit **Diff** tab) | Parts, nets and tracks added/removed/moved since that commit. `--image diff.svg` for a picture. |
| See what changed *electrically* between two schematics | `ksir diff a.kicad_sch b.kicad_sch` | Netlist-level, ignores cosmetic moves. |
| Rough board cost | `kb price` | OSH Park / JLCPCB / Pikkolo from board size. Offline. |
| Is it ready to order? | `kb release-prep`, then `kb release-prep --export` | Gerbers, drill and position files into `output\release\`. The BOM is checked, not exported. |
| Freeze a versioned release | `kb release-freeze v1.0` | Gates every board, exports the full fab package (+ STEP, PDFs) to `releases\v1.0\`, commits and tags. Never pushes. Needs a clean git tree. |
| Build a BOM line by line | `kp bom new / import / add / export` or the Cockpit **BOM** tab | Can import KiCad's BOM CSV. No accounts needed. |
| Drop in proven circuits | Place ▸ Design Block (once registered) | 4 blocks: AP63203 12V→3.3V buck, TPS61165 LED backlight boost, TPS65150 panel bias, STM32F072 USB-I2C. Plus two plain sheets: TPS54308 5V buck, AMS1117 3.3V LDO. |
| Queue a file change until KiCad closes | `kb stage add … -- <command>`, with `kb stage daemon` running | Runs the job when you close the project; Windows notification when done. |
| Check the install | `kb doctor`, `kp doctor`, `kp verify` | `doctor` also lists which optional tools are missing and what they'd switch on. |
| Ask in plain English | Claude (with the `kicad-coach` skill) | Claude runs all of the above and explains the results. |

## Works once you add something

| Feature | What it needs | How to get it |
|---|---|---|
| **AI datasheet review** (`kb review`, Cockpit **Review** tab): Claude checks each chip against its datasheet, with page citations | Datasheet PDFs for the parts, plus the Claude CLI (uses your Claude plan) | Put PDFs in the board's `Datasheets\` folder. Takes minutes per board. |
| **Datasheet search / page previews** (`kb datasheet …`, Cockpit **Datasheets** tab) | The PDFs, and poppler | The bootstrap installs poppler. Run `kb datasheet ingest` once per new PDF. |
| **Pin-mux, capacitor-voltage and LED-current checks** (part of `kb audit`) | Data extracted from datasheets | `kb constraints extract` (uses Claude). Until then these checks say "0 checked"; that's not a pass. |
| **Live distributor data**: stock, price, alternates (`kp source <mpn>`, Cockpit BOM **search / enrich**) | A free DigiKey and/or Mouser API key | Set `DIGIKEY_CLIENT_ID` + `DIGIKEY_CLIENT_SECRET` and/or `MOUSER_API_KEY` (user environment variables). Part *search* is DigiKey-only. The LCSC lookup needs no key. |
| **Approved-parts gate** (`kb approved-parts`, `kp sync`) | An `approved_parts.csv` + `[approved_parts]` in `kicad-bench.toml`, and parts promoted to the **Library** stage | A board made with `kb scaffold` has the CSV; one made with KiCad + `kb init` doesn't. The catalog ships with **0** Library parts (53 parts are Wishlist/Workbench), so promote first: `kp promote <id>`. |
| **Fab-rule checks**: stackup, track widths, diff pairs, net classes (`kb stackup-sync`, `track-conformance`, `diffpair-audit`, `netclass-sync`, `dru-guard`) | A design-rules JSON (`[fab] config`) for your fab | Not generated for you; copy one from an existing board. Without it, these skip. KiCad's own Board Setup rules and DRC still apply. |
| **Net-merge protection** (`kb netlist-audit`) | A saved baseline | `kb netlist-audit --emit-baseline` once the schematic is right; later runs catch nets merged by mistake. |
| **Net-name and designator contracts** (`kb block-review`) | `[contracts]` in `kicad-bench.toml` | Otherwise it only checks footprints. |
| **Symbol drawing-style check** (`kb symbol-style`) | Your own `.kicad_sym` files in the project | Style guide is a v0.1 draft. |
| **New House symbol from a pin table** (`kp scaffold`) | A pin-table JSON, or a datasheet PDF in kicad-parts' `Datasheets\` | `--from-datasheet` is a text parser, not AI: it makes a **draft** to check against the pinout figure. |
| **Generate a schematic block from a sketch** (design-block-generator skill) | Claude Code | Makes a plain sheet; `extract_block.py` turns it into a Place ▸ Design Block entry. Built on Linux, so expect Claude to adapt a few commands. |
| **A new product repo** (`kb scaffold`) | Nothing for the default layout | `-t <template>` needs a separate templates repo, which isn't installed. |
| **Commits, tags, the Cockpit Git panel** | A git name + email | Setup asks for these. Otherwise: `git config --global user.name "…"` and `user.email`. |

## Not available

- **No live link to an open KiCad.** `kb sch-live`, `kb netlist-audit --live` and the
  kicad-ipc-plugin need KiCad 11 (eeschema's IPC API). On KiCad 10 everything reads the
  saved files, so **save before checking**, and **close a file in KiCad before Claude
  edits it** (KiCad would overwrite the change on its next save).
- **No auto-routing or auto-placement.** You place and route in KiCad.
- **No ordering.** Fab files are produced; uploading to JLCPCB etc. is up to you.
- **No datasheets ship with it.** House parts reference PDFs that you add yourself.
- **The BOM isn't part of the fab export.** Export it from the Cockpit BOM tab or
  `kp bom export`.
- **kicad-ipc-plugin** isn't installed by the bootstrap (it needs KiCad 11).

## Careful with these

| Thing | Why |
|---|---|
| Cockpit without `--host 127.0.0.1` | It then listens on your whole network (and Windows Firewall asks). Always pass the flag. |
| Cockpit token | Any button that changes something needs the token it prints at startup. It changes every run unless you set `KICAD_COCKPIT_TOKEN`. |
| Cockpit Git panel | Can commit and **push**. |
| Cockpit only lists boards… | …that sit directly inside `%USERPROFILE%\kicad-stack\` and have had `kb init . --in-repo`. |
| `kb review`, `kb constraints extract` | Use your Claude plan (or API credits). |
| Editing the parts catalog / House library | Those live inside the kicad-parts git clone. Your edits make the bootstrap's update skip that repo (it warns); commit them (or ask the maintainer) to keep updating. |
| `kb commit-gate --install-hook` | Every commit then runs the gate. That's the point, but it can block a commit with real ERC errors. |
| `kb init` | Use `kb init . --in-repo` from the project folder, so the config lives with the board. |
| `kb stage` | Runs whatever command you queue, unattended, when KiCad closes. |

## Every command, one line each

**kb** (checks; never changes your drawing unless noted):
`audit` everything below in one run ·
`commit-gate` pre-commit go/no-go ·
`erc-triage` real vs. allowed ERC ·
`netlist-audit` pins per net / merged nets ·
`block-review` one sheet's net names, designators, footprints ·
`eco-drift` schematic ↔ PCB mismatches ·
`approved-parts` MPNs vs. the approved list ·
`cap-derating` / `led-current` / `pin-mux` datasheet-based checks ·
`sch-readability` off-grid / overlapping / off-page symbols ·
`symbol-style` your symbol libraries vs. the house style ·
`dfm-preflight` pre-fab gate (ERC, pins vs. pads, 3D models, DRC) ·
`route-coverage` what's still unrouted ·
`netclass-coverage` which nets have a net class ·
`netclass-sync` generate net classes (`--write` edits the `.kicad_pro`, with a backup) ·
`stackup-sync` fab stackup vs. Board Setup ·
`track-conformance` / `diffpair-audit` routed geometry vs. rules ·
`dru-lint` / `dru-guard` custom rules file is valid and loaded ·
`board-diff` PCB changes between git revisions ·
`release-prep` readiness + fab export ·
`release-freeze` versioned release + commit + tag ·
`price` rough cost ·
`lib-search` symbol/footprint search ·
`datasheet` find, search, view datasheet pages ·
`constraints` datasheet-extracted data (AI) ·
`review` AI datasheet review ·
`stage` run changes when KiCad closes ·
`sidecar` one-board dashboard (the Cockpit replaces it) ·
`init` / `scaffold` set up a board / a new product repo ·
`ksir-sync` `.ksir` sources still match their sheets ·
`sch-live` needs KiCad 11 ·
`doctor` environment check.

**kp** (parts):
`search` · `lookup` · `standard` · `preview-sym` / `preview-fp` ·
`catalog` list/add · `stage` / `promote` move parts Wishlist → Workbench → Library ·
`sync` Library part → a board's `approved_parts.csv` ·
`scaffold` new House symbol · `import-board` pull a board's custom parts into House ·
`bom` per-board BOM · `source` live distributor data (keys) ·
`register-house` / `init-libs` add libraries to KiCad (setup does this) ·
`index` rebuild search · `cockpit` dashboard · `web` older parts wizard ·
`verify` self-test · `doctor` environment check.

**ksir** (text format for Claude-driven schematic edits; you'll rarely use it directly):
`diff` electrical diff of two schematics · `check` ERC + net checks on a sheet ·
`compile` / `fmt` / `decompile` / `adopt` the `.ksir` round trip.

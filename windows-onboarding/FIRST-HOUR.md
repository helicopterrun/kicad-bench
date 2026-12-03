# Your first hour with KiCad and our toolchain

For someone new to KiCad, on Windows, after the bootstrap in this folder has run. Read it
top to bottom once; later, use the [daily loop](#the-daily-loop) as a checklist.

---

## 0. Check the install (2 minutes)

Open a **new** PowerShell window (the bootstrap changed PATH, and only new windows see
that) and run:

```powershell
kb doctor
```
```powershell
kp doctor
```

Both should show `✓ kicad-cli: 10.x`. `kp doctor` should also find the house library,
the catalog, the stock symbols and stock footprints. "no config found" from `kb doctor`
is normal until you have a board (step 3). Anything with a red `✗`: see
[When something goes wrong](#when-something-goes-wrong).

Also open **KiCad** once from the Start menu, so it creates its settings folder, then
close it again. If the bootstrap told you to, now run:

```powershell
kp register-house
```

That adds our **House** parts library to KiCad (it's safe to run again).

---

## 1. KiCad in ten minutes

KiCad is several editors behind one **Project Manager** window:

| Editor | What it's for | Open it with |
|---|---|---|
| **Schematic Editor** | The circuit drawing: parts (*symbols*) and the wires between them. | double-click the `.kicad_sch` file |
| **PCB Editor** | The physical board: part shapes (*footprints*), copper tracks, board outline. | double-click the `.kicad_pcb` file |
| Symbol / Footprint Editors | Drawing *new* parts. You'll rarely need these: `kp` does most of it. | |

Words you'll see everywhere:

- **Symbol**: a part as drawn in the schematic (a resistor zig-zag, a chip box with pins).
- **Footprint**: the copper pads that part solders onto on the board. Every symbol needs one.
- **Net**: a set of pins that are electrically connected (`GND`, `+3V3`, `SDA`, ...).
- **ERC / DRC**: KiCad's built-in checks. *Electrical Rules Check* on the schematic,
  *Design Rules Check* on the board.
- **Design block**: a ready-made chunk of schematic (e.g. a 3.3 V regulator with its
  capacitors) that you drop in whole.

Shortcuts worth learning on day one (hover over any toolbar button to see the rest):

| Key | Schematic Editor | PCB Editor |
|---|---|---|
| `A` | Add a symbol | |
| `W` | Draw a wire | |
| `L` | Add a net label (connects wires by name) | |
| `M` / `G` | Move / drag (keeps wires attached) | Move / drag |
| `R` | Rotate | Rotate |
| `E` | Edit properties of what's under the cursor | Edit properties |
| `X` | | Route a track |
| `B` | | Refill copper zones |
| `F8` | Update the PCB from the schematic | (same, from the PCB side) |
| `Esc` | Stop the current tool | Stop the current tool |
| `Ctrl+S` | Save. Do it often; the dashboards re-check on every save. | Save |

The order things happen in:

```
schematic  ->  assign footprints  ->  F8 (send to PCB)  ->  place parts  ->  route  ->  checks  ->  fab files
```

You can always go back to the schematic, change it, and press `F8` again. KiCad
updates the board without losing your layout.

---

## 2. What our tools add

KiCad does the drawing. Our tools never change your drawing; they **check** it and
**help pick parts**:

| Tool | What it does for you | How you use it |
|---|---|---|
| `kb` | Checks the design: ERC with the known-harmless warnings filtered out, nets that got merged by mistake, parts without an approved part number, DRC, and fab readiness. | `kb audit` in the project folder |
| `kp` | Parts library: search all 22,000 KiCad symbols plus our House library, attach footprints and datasheets, keep the approved-parts list. | `kp search ldo 3.3`, or the Cockpit web page |
| Cockpit | One web page showing every board: audit results, parts, BOM, review notes. Updates on every save. | `kp cockpit --host 127.0.0.1`, then open http://127.0.0.1:8765 |
| Claude | Does any of the above for you in plain English, and explains what a check means. | `claude` in the project folder |

---

## 3. Your first board

### 3a. Create the project

1. KiCad Project Manager: **File ▸ New Project**. Save it inside
   `%USERPROFILE%\kicad-stack\` (for example `kicad-stack\my-first-board`). The Cockpit
   finds boards in that folder.
2. Tell `kb` about it. In PowerShell:
   ```powershell
   cd $HOME\kicad-stack\my-first-board
   ```
   ```powershell
   kb init . --in-repo
   ```
   This writes a `kicad-bench.toml` into the project. That's the only file `kb` adds.

### 3b. Add the shared design blocks (once)

**Preferences ▸ Manage Design Block Libraries ▸ Global Libraries**, click the folder icon,
and pick `%USERPROFILE%\kicad-stack\kicad-design-blocks\lvds-driver-v1.kicad_blocks`.
From then on, **Place ▸ Design Block** in the Schematic Editor lists those blocks.

### 3c. Draw the schematic

- Press `A` to add parts. To find the *right* part, search with `kp` first:
  ```powershell
  kp search usb c receptacle
  ```
  It ranks our House library and approved parts first.
- Wire pins together with `W`, or give nets names with `L`. Two labels with the same
  name are connected.
- Every part needs a footprint: **Tools ▸ Assign Footprints**.
- Save (`Ctrl+S`), then check:
  ```powershell
  kb audit
  ```
  Read the **"fix next"** list at the bottom. If a message makes no sense, paste it into
  Claude and ask what it means.

### 3d. Lay out the board

1. In the Schematic Editor press `F8`. The parts appear in the PCB Editor in a pile.
2. Draw the board outline on the **Edge.Cuts** layer (pick it in the layer list on the
   right, then use the rectangle tool).
3. Move the parts into place (`M`), then route tracks (`X`). The thin straight lines
   ("ratsnest") show what still needs connecting.
4. Keep the Cockpit open in a browser beside KiCad; it re-checks every time you save.
   Run it in a second PowerShell window and leave that window open:
   ```powershell
   kp cockpit --host 127.0.0.1
   ```
   It prints a **mutation token**. Paste it when the page asks; it lets you make
   changes from the page.

### 3e. Ready to order?

```powershell
kb release-prep
```
```powershell
kb release-prep --export
```

The first command lists what's still blocking fabrication. Once it passes, the second
writes Gerbers, drill and position files to `output\release\`. Those go to the board
house (JLCPCB etc.).

---

## The daily loop

1. Open the project in KiCad. Start `kp cockpit --host 127.0.0.1` in a PowerShell window.
2. Edit, `Ctrl+S`, glance at the Cockpit.
3. Before you commit: `kb commit-gate` in the project folder.
4. Pick new parts with `kp search` (or the Cockpit **Parts** tab), not by browsing
   KiCad's whole library.

## Asking Claude

Open Claude Desktop's **Code** tab with your board's folder selected, or run `claude` in
PowerShell inside the project folder (the first time, type `/login`). The `kicad-coach`
skill tells Claude you're new to KiCad, so it explains things and guides you through the
GUI step by step.
Things to try:

- "Run the quality gate on this board and explain anything that failed."
- "Find me a 3.3 V LDO and give me its symbol and footprint."
- "Make a design block for an AMS1117 3.3 V regulator."
- "I'm new to KiCad. How do I add a ground plane on the bottom layer?"

Not sure if something is possible? [CAPABILITIES.md](CAPABILITIES.md) lists what works
now, what needs setting up first, and what isn't there.

Claude reads files and runs the checks, but **you** make the changes in KiCad. If Claude
offers to edit a `.kicad_sch` or `.kicad_pcb` directly, close that file in KiCad first.

---

## When something goes wrong

| You see | Do this |
|---|---|
| `kb` / `kp` / `claude` *is not recognized* | Open a **new** PowerShell window. Still failing: re-run the bootstrap. |
| `UnicodeDecodeError ... 'charmap'` | New PowerShell window (the bootstrap set `PYTHONUTF8=1`). |
| `kp doctor`: *stock symbol dir not found* / *no KiCad config dir* | Open KiCad once, close it, run `kp doctor` again. |
| Windows Firewall asks about Python | You started the Cockpit without `--host 127.0.0.1`. Click *Cancel*, stop it (`Ctrl+C`), start it again with the flag. |
| Cockpit or sidecar: *address already in use* | Only one of `kp cockpit` / `kb sidecar` can run at a time. Close the other window. |
| `kb audit` exit code **2** | A setup problem, not a design problem: run it from the project folder, or run `kb init . --in-repo` first. |
| Design blocks warn about missing `0_Project_Defaults` etc. libraries | Expected. See `kicad-design-blocks\README.md`. |
| Anything else | Copy the full output and ask Claude, or send it to the maintainer. |

Updating: re-run the bootstrap any time. It pulls every repo and is safe to repeat.

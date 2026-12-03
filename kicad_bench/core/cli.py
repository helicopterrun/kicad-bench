"""cli.py — one wrapper around `kicad-cli` with consistent error handling.

All KiCad interaction in kicad-bench goes through here so the flatpak-wrapper
caveats (private /tmp, output paths) live in exactly one place, and so a missing
or wrong-version kicad-cli produces a single clear error instead of N stack traces.

Reference: the project's `kicad-cli` is a flatpak wrapper that passes
`--filesystem=/tmp`, so NamedTemporaryFile output works. See the project
toolchain-setup notes.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path


class KicadCliError(RuntimeError):
    pass


POPPLER_HINT = ("winget install oschwartz10612.Poppler (Windows) / "
                "apt-get install poppler-utils / brew install poppler")


def _prepend_path(d: Path) -> None:
    import os
    os.environ["PATH"] = str(d) + os.pathsep + os.environ.get("PATH", "")


def _windows_poppler_bin() -> Path | None:
    """Poppler's bin dir on Windows when it isn't on PATH. winget installs it as a
    portable zip under %LOCALAPPDATA%\\Microsoft\\WinGet\\Packages, which a terminal
    opened earlier (or winget's link step) may not expose."""
    import os
    roots = [Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Packages",
             Path(os.environ.get("PROGRAMFILES", r"C:\Program Files"))]
    for root in roots:
        if not root.is_dir():
            continue
        for pkg in sorted(root.glob("*oppler*"), reverse=True):
            for exe in sorted(pkg.rglob("pdftoppm.exe"), reverse=True):
                if (exe.parent / "pdftotext.exe").is_file():
                    return exe.parent
    return None


def ensure_on_path() -> None:
    """Make the external tools findable even when they aren't on PATH, by prepending
    their install folders to this process's PATH:

    * kicad-cli, from the usual KiCad install folders. Covers a terminal opened before
      KiCad was installed and GUI git clients running the commit hook with a bare PATH.
    * poppler (pdftotext/pdftoppm) on Windows, from winget's package folder.

    Every subprocess here (and in kp) then just works. No-op for anything found."""
    import sys
    if not shutil.which("kicad-cli"):
        from .footprints import kicad_share_dirs
        bins = [share.parent.parent / "bin" for share in kicad_share_dirs()]
        if sys.platform == "darwin":
            bins.append(Path("/Applications/KiCad/KiCad.app/Contents/MacOS"))
        exe = "kicad-cli.exe" if sys.platform == "win32" else "kicad-cli"
        for b in bins:
            if (b / exe).is_file():
                _prepend_path(b)
                break
    if sys.platform == "win32" and not shutil.which("pdftoppm"):
        b = _windows_poppler_bin()
        if b:
            _prepend_path(b)


def have_kicad_cli() -> bool:
    return shutil.which("kicad-cli") is not None


def version() -> str:
    _require()
    r = subprocess.run(["kicad-cli", "version"], capture_output=True, text=True)
    return (r.stdout or r.stderr).strip()


def _require() -> None:
    if not have_kicad_cli():
        raise KicadCliError(
            "kicad-cli not found on PATH. Install KiCad 10 (kicad-cli) — see the "
            "project toolchain notes."
        )


def erc_report(sch: str | Path) -> str:
    """Run severity-error ERC and return the raw report text."""
    _require()
    with tempfile.NamedTemporaryFile(suffix=".rpt", delete=False) as f:
        rpt = f.name
    subprocess.run(
        ["kicad-cli", "sch", "erc", "--severity-error", "--output", rpt, str(sch)],
        capture_output=True, text=True,
    )
    text = Path(rpt).read_text(encoding="utf-8")
    Path(rpt).unlink(missing_ok=True)
    return text


def netlist_xml(sch: str | Path) -> ET.Element:
    """Export the kicadxml netlist and return its parsed root element."""
    _require()
    with tempfile.NamedTemporaryFile(suffix=".xml", delete=False) as f:
        xml = f.name
    r = subprocess.run(
        ["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml",
         "--output", xml, str(sch)],
        capture_output=True, text=True,
    )
    if r.returncode != 0:
        Path(xml).unlink(missing_ok=True)
        raise KicadCliError(f"netlist export failed:\n{r.stderr.strip()}")
    root = ET.parse(xml).getroot()
    Path(xml).unlink(missing_ok=True)
    return root


def netlist_nets(sch: str | Path) -> tuple[dict[str, list[str]], dict[tuple[str, str], str]]:
    """Return (counts, pin_net):

      counts  : net name (leading '/' stripped) -> ["ref.pin", ...]
      pin_net : (ref, pin) -> net name

    Mirrors validate_sheet.export_netlist so the audit/triage logic is identical.
    """
    root = netlist_xml(sch)
    counts: dict[str, list[str]] = {}
    pin_net: dict[tuple[str, str], str] = {}
    for net in root.iter("net"):
        name = (net.get("name") or "").lstrip("/")
        nodes = net.findall("node")
        counts[name] = [f"{n.get('ref')}.{n.get('pin')}" for n in nodes]
        for n in nodes:
            pin_net[(n.get("ref"), n.get("pin"))] = name
    return counts, pin_net


def drc_json(pcb: str | Path) -> dict:
    """Run DRC with structured JSON output and return the parsed result.

    Custom-rule loading (verified empirically on KiCad 10.0.3): `kicad-cli pcb drc`
    DOES apply a project's custom design rules, but only from a file named
    `<board>.kicad_dru` sitting NEXT TO the board (matching base name). There is no
    CLI flag to point at an arbitrary path, and a DRU with a syntax error is
    silently dropped (rules simply don't apply). Consequence for this project: the
    rules emitted by gen_design_rules.py land in output/ (gitignored), so they are
    NOT active until copied to `<project>.kicad_dru` next to the board.
    Also note `--severity-error` filters the report to error-severity items only.
    """
    _require()
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
        out = f.name
    r = subprocess.run(
        ["kicad-cli", "pcb", "drc", "--format", "json", "--severity-all",
         "--output", out, str(pcb)],
        capture_output=True, text=True,
    )
    try:
        data = json.loads(Path(out).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        raise KicadCliError(f"DRC produced no parseable report:\n{r.stderr.strip()}")
    finally:
        Path(out).unlink(missing_ok=True)
    return data


def drc_violations(pcb: str | Path, severities=("error",)) -> list[dict]:
    """Return DRC violations at the given severities (each: type/severity/description)."""
    want = set(severities)
    return [v for v in drc_json(pcb).get("violations", []) if v.get("severity") in want]


def export_sch_pdf(sch: str | Path) -> bytes:
    """Render a (hierarchical) schematic to a single multi-page PDF and return its
    bytes. This is the sidecar Preview-tab render path — it lets you see Claude's
    latest schematic edit in the browser without reopening KiCad (there is no
    schematic IPC in KiCad 10, so file-render is the only live-view option)."""
    _require()
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        out = f.name
    r = subprocess.run(
        ["kicad-cli", "sch", "export", "pdf", "--output", out, str(sch)],
        capture_output=True, text=True,
    )
    try:
        data = Path(out).read_bytes()
    except OSError:
        raise KicadCliError(f"schematic PDF export failed:\n{r.stderr.strip()}")
    finally:
        Path(out).unlink(missing_ok=True)
    if not data:
        raise KicadCliError(f"schematic PDF export produced no output:\n{r.stderr.strip()}")
    return data


def export_pcb_svg(pcb: str | Path, side: str = "top") -> bytes:
    """Render one cropped, drawing-sheet-free SVG of the given board side (copper +
    silkscreen + edge cuts, merged) and return its bytes. The bottom side is mirrored
    so it reads as if you flipped the board over. Layer colors come from the PCB
    editor theme (tuned for a dark canvas), so the sidecar shows it on a dark bg.
    Fast (~2s) — drives the live 2D PCB-preview tab, refreshing on board save."""
    _require()
    if side == "bottom":
        layers, mirror = "B.Cu,B.Silkscreen,Edge.Cuts", True
    else:
        layers, mirror = "F.Cu,F.Silkscreen,Edge.Cuts", False
    with tempfile.NamedTemporaryFile(suffix=".svg", delete=False) as f:
        out = f.name
    cmd = ["kicad-cli", "pcb", "export", "svg",
           "--mode-single",            # -o is the exact output file (not a dir)
           "--layers", layers,
           "--page-size-mode", "2",    # crop to board area only
           "--exclude-drawing-sheet"]  # no title-block frame
    if mirror:
        cmd.append("--mirror")         # show the bottom as if flipped over
    cmd += ["--output", out, str(pcb)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    try:
        data = Path(out).read_bytes()
    except OSError:
        raise KicadCliError(f"PCB SVG export failed:\n{r.stderr.strip()}")
    finally:
        Path(out).unlink(missing_ok=True)
    if not data:
        raise KicadCliError(f"PCB SVG export produced no output:\n{r.stderr.strip()}")
    return data


def export_pcb_pdf(pcb: str | Path, side: str = "top") -> bytes:
    """Same cropped, drawing-sheet-free view as `export_pcb_svg`, but as a PDF.

    Exists because kicad-cli has no 2D PNG export for a board and nothing here can
    rasterize SVG — but the datasheet subsystem already shells to `pdftoppm`. So the
    revision-diff renderer goes board -> PDF -> PNG, reusing a converter we depend on
    anyway.

    FOOTGUN, and the reason this doesn't mirror `export_pcb_svg`'s flags: the PCB **PDF**
    plotter silently produces NO FILE when given `--page-size-mode 2` or
    `--exclude-drawing-sheet` — exit code 0, empty output, and a red-herring
    `Can't get document portal` line on stderr that is printed on every invocation and
    means nothing. Either flag alone is enough to break it; the SVG plotter accepts both
    happily, and `sch export pdf` is unaffected. So this renders at full page size with
    the drawing sheet left in.

    That costs nothing for the revision diff: both revisions render with identical flags
    and the same page setup, so they stay pixel-aligned — the crop was only ever for
    tightness. `imgdiff.overlay` still checks the two sizes match before comparing.
    """
    _require()
    if side == "bottom":
        layers, mirror = "B.Cu,B.Silkscreen,Edge.Cuts", True
    else:
        layers, mirror = "F.Cu,F.Silkscreen,Edge.Cuts", False
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        out = f.name
    cmd = ["kicad-cli", "pcb", "export", "pdf",
           "--mode-single",
           "--layers", layers]
    if mirror:
        cmd.append("--mirror")
    cmd += ["--output", out, str(pcb)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    try:
        data = Path(out).read_bytes()
    except OSError:
        raise KicadCliError(f"PCB PDF export failed:\n{r.stderr.strip()}")
    finally:
        Path(out).unlink(missing_ok=True)
    if not data:
        raise KicadCliError(f"PCB PDF export produced no output:\n{r.stderr.strip()}")
    return data


def export_pcb_layer_svg(pcb: str | Path, layer: str, color: str | None = None) -> bytes:
    """Export ONE board layer as a cropped, drawing-sheet-free SVG and return its bytes,
    optionally recolored to a single hex color. Every layer is plotted to the same
    board-area viewBox, so the sidecar can stack layers as pixel-aligned overlays that
    toggle and color independently. Each layer's plot is monochrome apart from hole
    knockouts (black/white), which are left untouched so pads still read as donuts."""
    _require()
    with tempfile.NamedTemporaryFile(suffix=".svg", delete=False) as f:
        out = f.name
    r = subprocess.run(
        ["kicad-cli", "pcb", "export", "svg",
         "--mode-single", "--layers", layer,
         "--page-size-mode", "2", "--exclude-drawing-sheet",
         "--output", out, str(pcb)],
        capture_output=True, text=True,
    )
    try:
        text = Path(out).read_text(encoding="utf-8")
    except OSError:
        raise KicadCliError(f"PCB layer SVG export failed ({layer}):\n{r.stderr.strip()}")
    finally:
        Path(out).unlink(missing_ok=True)
    if not text:
        raise KicadCliError(f"PCB layer SVG export produced no output ({layer}):\n{r.stderr.strip()}")
    if color:
        hexc = "#" + color.lstrip("#")
        text = re.sub(
            r"#[0-9A-Fa-f]{6}",
            lambda m: m.group(0) if m.group(0).upper() in ("#000000", "#FFFFFF") else hexc,
            text,
        )
    return text.encode()


def render_pcb_3d(pcb: str | Path, side: str = "top",
                  width: int = 1000, height: int = 800,
                  quality: str = "basic") -> bytes:
    """Raytrace the PCB to a 3D-view PNG and return its bytes. SLOW (~30s, dominated
    by 3D-model load) — the sidecar caches the result and re-renders in a background
    thread on board save rather than blocking each page-load."""
    _require()
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
        out = f.name
    r = subprocess.run(
        ["kicad-cli", "pcb", "render", "--side", side, "--quality", quality,
         "--width", str(width), "--height", str(height),
         "--output", out, str(pcb)],
        capture_output=True, text=True,
    )
    try:
        data = Path(out).read_bytes()
    except OSError:
        raise KicadCliError(f"PCB 3D render failed:\n{r.stderr.strip()}")
    finally:
        Path(out).unlink(missing_ok=True)
    if not data:
        raise KicadCliError(f"PCB 3D render produced no output:\n{r.stderr.strip()}")
    return data

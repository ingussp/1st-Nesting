# 1st Nesting

**A FreeCAD workbench for arranging parts on sheets and reusable offcuts, with texture matching and coloured SVG reports.**

The workbench is named **1st Nesting**. Its Python modules use the `Nesting1st` prefix
(for example, `Nesting1stGui.py`); Python's normal import syntax cannot use a module
identifier beginning with a digit. The repository is `ingussp/1st-Nesting-Freecad`; new installations use the
`1stNesting` folder inside FreeCAD’s `Mod` directory. See [rename compatibility](docs/RENAME_COMPATIBILITY.md)
for saved-document and preference compatibility.

[User guide with screenshots](docs/USER_GUIDE.md) · [Repository description](docs/REPOSITORY_DESCRIPTION.md) · [MIT licence](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.md)

1st Nesting connects FreeCAD geometry to the [CLI-nesting engine](https://github.com/ingussp/CLI-nesting). Prepare parts, quantities, rotations and stock in FreeCAD, run a nesting search, then inspect the layout as original FreeCAD geometry or export an SVG report. Texture groups keep manually arranged parts together so their relative positions and grain direction survive nesting.

The CLI-nesting engine is installed automatically as the `clinesting` Python package from PyPI through the FreeCAD Addon Manager. It supports **Windows x64, Linux x64, Linux ARM64 and macOS Universal 2**.

## Contents

- [Features](#features)
- [Requirements and installation](#requirements-and-installation)
- [Quick start](#quick-start)
- [Parts and contours](#parts-and-contours)
- [Sheets and offcuts](#sheets-and-offcuts)
- [Texture direction and matching](#texture-direction-and-matching)
- [Search and settings](#search-and-settings)
- [Results and SVG export](#results-and-svg-export)
- [Job files and saved data](#job-files-and-saved-data)
- [Languages](#languages)
- [Troubleshooting](#troubleshooting)
- [Development and validation](#development-and-validation)
- [Licensing](#licensing)

## Features

- Add selected FreeCAD parts, including solids imported from STEP.
- Import DXF and SVG contours; import several DXF files in one operation.
- [Import multiple SVG files](docs/SVG_IMPORT.md) and split independent parts into separate table rows, preserving each part's holes.
- Set quantities, allowed rotations and texture direction per part or group.
- Nest on rectangular sheets and irregular DXF offcuts, including selected holes.
- Edit sheet dimensions, contours, quantities and grain direction.
- Arrange texture groups by dragging transparent outlines, with snapping, collision detection and minimum spacing.
- Export curved and concave part perimeters instead of replacing them with bounding boxes.
- Choose Fast or Continuous search, an optional Continuous deadline and CPU settings; optionally use OpenCL.
- Reconstruct results from original geometry, preserving machining details and the displayed top/bottom orientation.
- Add [manual cutting bridges](docs/BRIDGES.md) to join nested parts into one 3D solid or 2D cutting profile, with collision checks and editable mm/inch widths.
- Export a coloured SVG report with part legends, positions, angles, areas and sheet utilisation.
- [Export a 2D DXF](docs/DXF_EXPORT.md) from placed CAD geometry, preserving circles, arcs and splines for FreeCAD, STEP, DXF and SVG inputs.
- Use an offline interface in 50 languages, including Latvian.

## Requirements and installation

| Component | Requirement |
| --- | --- |
| FreeCAD | Tested with FreeCAD 1.0 and 1.1 on Windows x64 |
| Python and Qt | FreeCAD's bundled Python, Part module and PySide; no separate pip installation is needed for normal use |
| Nesting engine | `clinesting` Python package from PyPI, installed automatically by the Addon Manager |
| GPU | Optional; OpenCL must be provided by an installed GPU driver |
| File access | The workbench folder must be writable for job files, logs and locks |

### Installing the nesting engine without the Addon Manager

The Addon Manager installs the `clinesting` engine package automatically. If you
installed the workbench manually (by copying files or cloning the repository),
install the engine in one of two ways.

**Option 1 — place the binary in the workbench folder.** Download the platform
archive from the [CLI-nesting releases](https://github.com/ingussp/CLI-nesting/releases)
page, extract the executable, and place it directly in the `1stNesting` workbench
folder under its platform name:

| Platform | Release archive | Executable |
| --- | --- | --- |
| Windows x64 | `clinesting-windows-x86_64.tar.gz` | `clinesting.exe` |
| Linux x64 | `clinesting-linux-x86_64.tar.gz` | `clinesting` |
| Linux ARM64 | `clinesting-linux-aarch64.tar.gz` | `clinesting` |
| macOS Universal 2 | `clinesting-macos-universal2.tar.gz` | `clinesting` |

On Linux and macOS, make the file executable with `chmod +x clinesting`.

Starting with workbench 1.08, **Run nesting** checks both the workbench folder
and the `clinesting` Python package. It runs `--version` on each available
engine, compares the numeric version components and uses the newest working
copy. The workbench copy wins ties. FreeCAD reports the selected version in
the console when the process starts. If neither copy reports a valid version,
the workbench keeps the previous result and shows an error.

**Option 2 — install the `clinesting` Python package** into FreeCAD's bundled
Python:

```powershell
# Windows — adjust the FreeCAD path if yours differs
& "$env:LOCALAPPDATA\Programs\FreeCAD 1.1\bin\python.exe" -m pip install clinesting
```

```bash
# Linux / macOS — use the Python executable that ships with FreeCAD
python -m pip install clinesting
```

Restart FreeCAD and select **1st Nesting** in the workbench selector.

### Windows

1. Close FreeCAD before installing or replacing workbench files.
2. Open `C:\Users\YOUR_USER_NAME\AppData\Roaming\FreeCAD\Mod` and place the downloaded workbench files in a subfolder named `1stNesting`.
3. Ensure `InitGui.py` is directly inside `1stNesting`, without an extra nested archive folder.
4. Start FreeCAD and select **1st Nesting** in the workbench selector.
5. When installed through the Addon Manager, the `clinesting` engine package is installed automatically.
6. Open **Nesting Tool** from its toolbar/menu. The gear button opens settings; settings are also available from the workbench menu.

For a new installation with Git:

```powershell
New-Item -ItemType Directory -Force -Path "$env:APPDATA\FreeCAD\Mod"
git clone https://github.com/ingussp/1st-Nesting-Freecad.git "$env:APPDATA\FreeCAD\Mod\1stNesting"
```

The clone command requires a destination that does not already contain a checkout. Preserve your local changes, job files and results before updating an existing installation. To locate FreeCAD's actual user data folder, run `App.getUserAppDataDir()` in its Python console.

### Linux and macOS

Install the workbench under the `Mod` folder in FreeCAD's user data directory. When installed through the Addon Manager, the `clinesting` Python package is installed automatically with platform-specific binaries. For a manual installation, install it into FreeCAD's bundled Python:

```bash
python -m pip install clinesting
```

Use the Python executable that ships with your FreeCAD installation so the package is visible to the workbench.

## Quick start

1. Open or create your parts in FreeCAD. For STEP, use FreeCAD's normal file import/open workflow.
2. Select the desired objects and open Nesting Tool. Selected source objects are added automatically when appropriate; use **Add selected** for further objects.
3. Alternatively, import DXF or SVG parts from the panel.
4. Add stock sheets or import offcuts. Select a sheet and use **Edit** to change it.
5. Enter part quantities, allowed rotations, **Sheet margin** and **Part spacing**.
6. Set **Texture direction** where needed. Use **Match texture** to keep an arranged set of parts together.
7. Choose a search mode and click **Run nesting**. In Continuous mode, use **Cancel** when satisfied; already published valid layouts remain available.
8. Inspect **Nesting_Result**, then click **Export nesting result to SVG** to save a report.

Dimensions can be displayed in millimetres or inches. Geometry and job data use millimetres internally.

Nesting results use ordinary tree folders so each placed `Part::Feature` can be selected
individually in CAM's **New Job** dialog. This also applies to joined bridge networks.
Multiple sheets retain their displayed positions in CAD and DXF exports; the bridge
editor continues to use sheet-local millimetre geometry. Select the manufactured parts
for machining, excluding stock borders, offcut outlines and the unplaced preview.
Restart FreeCAD and run nesting again to generate the new structure; existing saved
FCStd documents retain their original structure.

## Parts and contours

The part table contains numbered rows, quantities, rotation specifications, selection controls, texture direction and custom angles. Texture groups receive their own numbered rows and participate in the same nesting workflow.

Parts are copied to **Nesting_Preview**, where their orientation and arrangement can be inspected. Imported 2D geometry is converted to stable FreeCAD features. Each selected DXF file becomes a separate part row; failed files are reported without discarding successfully imported files.

### Rotation specifications

| Entry | Allowed angles |
| --- | --- |
| `1` | 0° |
| `4` | 0°, 90°, 180°, 270° |
| `(45)` | Every 45° |
| `[0, 180]` | 0° and 180° |

Explicit angle lists are deduplicated and include the 0° starting orientation. Enable both **Texture Direction** and **Custom angle** before using **Set custom angle** to change the displayed orientation. The nesting rotation options are applied relative to the exported orientation.

### Curves, holes and machining

The exporter uses the part's actual XY footprint, including concave boundaries. Curved edges are approximated with line segments using **Contour approximation tolerance**, initially 0.01 mm. Exported coordinates retain six decimal places; the original BREP geometry is saved separately for reconstructing results.

Use **Mark selected part holes** to choose inner contours available for nesting. Blind holes and grooves can be shown as projected machining outlines, but do not become through holes in the nesting polygon. A usable footprint must enclose the actual material: invalid, open or incompatible geometry produces a diagnostic instead of a silent bounding-box substitution.

## Sheets and offcuts

Add rectangular sheets with dimensions and quantities, or import irregular stock from DXF. Adding identical stock increases its available quantity. Use **Edit** for sheet boundaries, holes and grain direction, and **Remove** to delete stock rows.

Stock geometry is exported in its local coordinates. Moving a preview sheet changes its display position without changing its usable boundary. Grain X/Y refers to the sheet's local axes. Sheet holes can use the standard part spacing or a custom hole-to-part clearance.

**Sheet margin** reserves distance from the outer stock boundary. **Part spacing** reserves distance between parts. Their initial values are 5 mm and 6 mm respectively, and fractional values are supported.

## Texture direction and matching

### Texture direction

Enabling **Texture direction** aligns the part in the preview area and shows a direction arrow. Choosing Y rotates the displayed geometry together with the arrow so the arrow remains horizontal on screen. Bulk X/Y changes apply immediately to the selected parts. Disabling texture direction restores the saved ordinary orientation; rotations preserve the displayed top/bottom face.

For a texture group, enabling direction also sets **Rotations** to `[0, 180]`. Nesting then preserves the group's aligned texture axis.

### Creating and editing a group

1. Select at least two part rows with equal quantities.
2. Click **Match texture**, below the part-hole control.
3. Drag parts in the shared workspace. All outlines are transparent, including curved edges and projected machining details from both faces.
4. Select a part and press **Rotate** for a 90° clockwise turn about its bounding-box centre.
5. Click **Save group** when the arrangement is valid.

Use the mouse wheel to zoom and the middle mouse button to pan. Snapping uses an invisible grid and nearby edges/centres. The grid step is one tenth of the shorter bounding-box side of the part with the smallest bounding-box area, rounded to whole millimetres with a 1 mm minimum. This rounding does not round part dimensions or fractional spacing.

Collision detection checks actual outer contours and the path of a drag, prevents overlaps, stops parts at **Part spacing**, and allows sliding along neighbouring parts. A rotation that violates spacing is refused. Save group remains unavailable while the arrangement is invalid.

The saved group becomes an active table row; its member rows become inactive. Select the group or a member and open Match texture again to edit it. **Remove matching** dissolves an existing group and reactivates the members. For a new, unsaved selection it cancels matching. Cancelling the editor leaves the saved preview arrangement untouched.

### Group export and reconstruction

The group is exported as **one part in its displayed arrangement**, with ordinary part metadata. Its perimeter follows the arranged members instead of their bounding box. FreeCAD metadata is stored in the matching session file; the engine input uses the accepted `name` field for the label. Touching contours are combined; separated members are connected by local bridges to form a single enclosing proxy. Concave and curved outer boundaries remain represented, while internal gaps reserved by the group are unavailable to unrelated parts.

The session records each original member and its relative position/angle. A placed group is reconstructed as separate original FreeCAD parts and separate SVG contours. If source geometry changes, reopen and confirm the group; if the required spacing increases beyond its saved gaps, edit the arrangement before nesting.

## Filling direction (version 1.02)

The **Fill direction** dropdown is immediately above **GPU** in the main
panel. Choose:

- **Narrow to wide** (default): start near the narrow side and fill toward the
  wider area. On rectangular stock, start at a short edge and progress along
  the long dimension.
- **Wide to narrow**: prefer the wider side first. On rectangular stock, start
  at a long edge instead.

The choice is saved automatically and works with First and Continuous modes.
Irregular sheets select their start edge from the average usable material width
near each bounding-box side, with stock holes excluded. Each sheet is evaluated
separately. Parts that cannot fit at the narrow end can be placed farther along.
The direction changes search order and compaction preferences while retaining
part quantities, allowed rotations, texture direction, holes and clearances.
Placed count and used-sheet waste remain higher priorities than direction.

The workbench exports the stable value as `config.fillDirection` in
`input.json`; translated dropdown captions never enter the engine protocol.
This setting requires **CLI-Nesting 1.02 or newer**. The local Windows engine
provided with this change has been rebuilt as 1.02. Millimetres remain the
engine's canonical units even when the interface displays inches.

## Search and settings

### Search modes

| Mode | Behaviour |
| --- | --- |
| Fast (`first`) | Build and export one complete initial layout; deadline and initial-layout budget controls are disabled |
| Continuous | Improve until cancellation or the total time limit; 0 seconds means unlimited |

Only Continuous uses **Time limit (seconds)**. Its total budget includes preparation,
the initial layout and CPU/GPU search. **Continuous round (seconds)** bounds the
initial-layout search and is capped by the remaining total budget. Cancellation
and deadlines are cooperative; an active geometry/GPU call or output can add time.

Saved `timed` preferences migrate to `continuous` while retaining their time limit.
The current engine chooses its own search strategies; the retired strategy selector
and the unsupported `algorithm`/`trials` JSON fields are no longer used.

CPU choices reflect available logical cores, capped at 16. GPU use is optional. Click **Show GPUs** to discover OpenCL devices; discovery is not triggered merely by opening the panel. Select an available device or automatic selection. CPU operation remains available without OpenCL hardware.

### Settings menu

Settings are available from the gear button or the workbench menu, even without an open task panel. Preferences are saved automatically and retained when updating.

| Setting | Initial value | Purpose |
| --- | --- | --- |
| Language | English | Live interface language |
| Default rotations | 4 | Rotation count for newly added parts |
| Contour approximation tolerance | 0.01 mm | FreeCAD curve-to-polygon deviation |
| Bitmap resolution | 1 mm/px | Nesting raster pixel size |
| Search step | 1 px | Candidate search step |
| Cache rejected positions | Enabled | Reuse rejected position checks |
| Contact simplification | 0.3 mm | Simplify contours used to propose contact positions; 0 disables it |
| Batch size | 65,536 | GPU batch size, 256–262,144; located below Contact simplification |

Contour approximation, bitmap resolution and contact simplification are separate controls. Contact simplification does not replace the original contours used for occupancy, vector validation or result geometry. Geometric tolerances use millimetres even when sheet dimensions are displayed in inches. Previously saved preferences override the initial values. See [search settings](docs/SEARCH_SETTINGS.md).

## Results and SVG export

Successful snapshots are imported into **Nesting_Result**. Each sheet has a group containing its stock and placed parts. Original geometry and colours are reconstructed from the job snapshot, including machining features and the displayed top/bottom orientation. Continuous updates reuse the result document, and successful display activates the top view and **ViewFitAll**.

**Export nesting result to SVG** exports the latest successfully imported result from the current task panel. Choose a destination file; cancelling the save dialog leaves files untouched. A newly opened panel needs a successful result before export becomes available.

Open the SVG directly in a browser to use the interactive legend. Point to a row or press Tab to highlight all copies of that source on the sheet. Hover over a part for its placement coordinates, rotation and net area. Small pieces keep their color and tooltip when there is too little space for a number.

- Each sheet shows stock dimensions, selected holes and a texture arrow for grain-oriented material.
- The legend groups copies by source row and shows dimensions, available thickness and quantity. Unplaced parts are listed separately.
- The overview includes occupied area, sheet area, utilisation, waste, job identity and creation time. Green hatching marks the measured single-piece offcut.
- Dimensions and areas follow the panel's display units. The SVG retains millimetre geometry. The standalone file needs no scripts or network connection. Browser print styles fit the entire report on one A4 page.

Texture members appear individually. Utilisation uses actual net part areas and net sheet areas, rather than the area of a group's enclosing proxy. Engine-generated remaining offcuts can be conservative around groups because reserved internal gaps are not available for nesting.

SVG is a layout/report export with millimetre geometry and a scaled page presentation. It does not generate CNC toolpaths, tool compensation or G-code.

## Job files and saved data

The following files are created **in the workbench folder**:

| File | Purpose |
| --- | --- |
| `input.json` | Strict CLI part/stock polygons, names, quantities, rotations, margins, search and hardware settings |
| `nesting_session.json` | Original geometry, identities, colours, orientation and texture-member recipes |
| `result.json` | Latest complete engine snapshot |
| `results/resultN.json` | Improving snapshots from Continuous mode |
| `clinesting.log` | Engine diagnostics |
| Job ownership lock, `.clinesting-results.lock` | Exclusive job/result ownership |
| `.clinesting-cancel-*` | Job-specific cancellation marker |

Input, session and result share a job UUID; mismatched results are rejected. Original geometry is frozen at export, so results do not depend on a subsequently changed or closed preview document. Keep the session with its matching result for geometry reconstruction.

A new Continuous job clears the engine's `results/` snapshot directory under its lock. Archive results you want to retain before starting another job. Saving the FreeCAD document preserves document geometry and texture group data; preferences are saved separately, and reopening an FCStd file does not restore every task-panel control or the last in-memory SVG export state.

## Languages

The interface starts in English independently of FreeCAD's language. Choose **Language** in Settings to search by name or language code and switch immediately. All 50 JSON catalogs are bundled in `lng/`; no translation service is called during use. Right-to-left interface handling is included.

User-defined part labels and technical identifiers remain unchanged. Automated checks verify catalog coverage and placeholders; native-speaker terminology corrections are welcome. See [language documentation](docs/LANGUAGES.md).

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Workbench is missing | Correct `Mod/1stNesting` location, direct `InitGui.py`, then restart FreeCAD |
| Nesting CLI not found | Install the `clinesting` Python package or reinstall through the Addon Manager |
| Job files cannot be written | Write access to the workbench folder |
| GPU list is empty | Use Show GPUs and check the installed OpenCL driver; try CPU mode |
| DXF/SVG cannot be used | Closed contours, usable scale, correct import and valid projected geometry |
| A part fails footprint validation | Its XY contour must enclose the solid; inspect disconnected material, non-planar placement or invalid wires |
| Group cannot be saved | Equal quantities, no overlap and at least the configured part spacing |
| Existing group fails after a change | Reopen it after geometry changes or increased spacing and save a valid arrangement |
| Part remains unplaced | Stock size/quantity, margin, holes, spacing, grain and allowed rotations; consider a longer search |
| Result has a different job identity | Do not mix input/session/result files from different runs |
| SVG export is unavailable | Run nesting and successfully import a result in the current panel |

For reproducible problems, include FreeCAD version, operating system, steps, relevant settings and `clinesting.log`. Share geometry or job data only when you are comfortable publishing its contents.

## Development and validation

The workbench is Python code loaded by FreeCAD. The nesting engine is distributed as the [clinesting](https://pypi.org/project/clinesting/) Python package; its source lives in the [CLI-nesting repository](https://github.com/ingussp/CLI-nesting).

| Module or folder | Responsibility |
| --- | --- |
| `InitGui.py` | Workbench registration and commands |
| `Nesting1stGui.py`, `Nesting1stSettings.py`, `Nesting1stLanguages.py` | Main panel, preferences and translations |
| `Nesting1stPreviewDoc.py`, `Nesting1stRelayout.py`, `Nesting1stRotate.py` | Preview geometry, layout and orientation |
| `Nesting1stImport2D.py`, `Nesting1stOffcuts.py`, `Nesting1stAddSheet.py` | Part imports and stock creation |
| `Nesting1stOffcutShowDialog.py`, `Nesting1stPartHoles.py` | Stock editing and selectable holes |
| `Nesting1stGrain*.py` | Texture alignment, group model and manual editor |
| `Nesting1stExport.py`, `Nesting1stRuntime.py` | Polygon export and engine/job protocol |
| `Nesting1stResult.py`, `Nesting1stResultSVG.py` | FreeCAD reconstruction and SVG reports |
| `Nesting1stAsync.py`, `Nesting1stGpu.py`, `Nesting1stWaitDialog.py` | Job execution, device discovery and progress/cancellation |
| `lng/`, `docs/`, `tests/` | Language catalogs, focused documentation and regression checks |

Run ordinary Python tests from the repository root:

```powershell
python -m unittest discover -s tests -p "test_*.py"
```

Geometry and GUI checks need **FreeCAD's bundled Python**, including its Part and Qt modules. Example for a FreeCAD 1.1 user installation:

```powershell
& "$env:LOCALAPPDATA\Programs\FreeCAD 1.1\bin\python.exe" tests/freecad_geometry_regression.py
& "$env:LOCALAPPDATA\Programs\FreeCAD 1.1\bin\python.exe" tests/freecad_workbench_integration.py
```

Other native checks are `freecad_grain_controls.py`, `freecad_grain_matching.py`, `freecad_result_svg.py`, `freecad_progress_and_view.py`, `freecad_dxf_batch_import.py`, `freecad_search_settings.py` and `gui_language_smoke.py` in `tests/`. GUI scripts use offscreen Qt where appropriate; integration checks use disposable job folders. Adjust the Python path to your FreeCAD installation. The matching test accepts `CLINESTING_EXE` for a compatible test engine and `GRAIN_MATCH_SCREENSHOT` for a preview screenshot destination.

Report bugs or suggest improvements through [GitHub issues](https://github.com/ingussp/1st-Nesting-Freecad/issues). Include a minimal example and expected versus actual behaviour. Preserve translation placeholders, millimetre job coordinates and input/session/result identity checks when contributing.

## Licensing

Original 1st Nesting workbench code, documentation and original assets are released under the [MIT licence](LICENSE). It permits free use, modification and redistribution, including commercial use, subject to retaining its notice; see the [standard MIT licence](https://opensource.org/license/mit).

Separately sourced components retain their own terms. The `clinesting` engine package is MIT-licensed and ships its own `LICENSE.txt`. Its compiled-in dependencies — Clipper2 (Boost Software License 1.0), nlohmann/json (MIT) and OpenCL-Headers (Apache 2.0) — have their complete texts retained in the CLI-nesting source repository.

The CLI-nesting engine source is MIT-licensed and distributed as the `clinesting` package; it is a separate component from the 1st Nesting workbench. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for scope and dependency notices. FreeCAD, Qt and installed drivers have their own licences.

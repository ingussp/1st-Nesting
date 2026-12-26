# Licensing scope and third-party notices

## Original 1st Nesting work

The root [MIT licence](LICENSE) covers original 1st Nesting workbench code, documentation and original assets. Copyright (c) 2026 Inguss (ingussp) and 1st Nesting contributors.

Separately sourced software retains its own terms. The root licence does not replace dependency licences or assign a licence to a separately sourced executable.

## CLI-nesting engine (clinesting package)

| Item | Identification |
| --- | --- |
| Package | [clinesting](https://pypi.org/project/clinesting/) |
| Version | 1.0.4 |
| Licence | MIT (the wheel bundles `LICENSE.txt`) |
| Source repository | [ingussp/CLI-nesting](https://github.com/ingussp/CLI-nesting) |
| Protocol | `workbench-job-v1` |

The nesting engine is distributed as the `clinesting` Python package instead of
being bundled inside this repository. The wheel bundles the native executable and
the engine's MIT licence text. The workbench locates the executable through the
package's `binary_path()` entry point.

## Engine dependencies

The engine's third-party dependencies are compiled into the native executable.
Their complete licence texts are retained in the CLI-nesting source repository.

| Component | Licence |
| --- | --- |
| [Clipper2](https://github.com/AngusJohnson/Clipper2) | Boost Software License 1.0 |
| [nlohmann/json](https://github.com/nlohmann/json) | MIT |
| [OpenCL-Headers](https://github.com/KhronosGroup/OpenCL-Headers) | Apache License 2.0 |

Retain applicable copyright, attribution and licence notices when redistributing these components. Refer to the full texts for their terms.

## Separately installed software

FreeCAD, its Python/Qt/PySide/Open CASCADE components, and system GPU/OpenCL drivers are installed separately and retain their respective licences. This repository does not relicense them under MIT.

## User designs and generated files

The workbench licence does not claim ownership of user-provided FCStd, STEP, DXF or SVG designs, or grant rights in designs contained in generated layouts and reports. Rights in those designs remain with their respective owners.

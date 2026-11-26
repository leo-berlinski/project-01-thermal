# M1 analysis and optimization

Run from the repository root in the existing locked environment. The same command regenerates the reference results, geometry grid, sensitivities, fan comparison, literature comparison and plots.

~~~sh
export UV_CACHE_DIR="$PWD/.venv/.uv-cache"
export MPLCONFIGDIR="$PWD/.venv/.matplotlib-cache"
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
uv run --offline --no-sync python -m analysis m1
uv run --offline --no-sync python -m pytest -q -p no:cacheprovider --basetemp "$PWD/.venv/m1-test-tmp"
~~~

The explicit run equivalent is:

~~~sh
uv run --offline --no-sync python -m analysis m1 \
    --config analysis/configs/m1_v1.json --output results/m1
~~~

A variant configuration may change geometry or scenarios and specify a different output directory. Fan filenames resolve beside the configuration. The parser requires version 1 schemas, finite values, valid geometry, and monotone tabulated fan curves. After CLI argument parsing, a handled M1 stage failure exits 2 and writes one JSON object to stderr with `stage`, `status`, and `error`. Progress and incidental Python stage messages go to stdout. Configuration validation and benchmark checks finish before the renderer loads. Invalid configuration can therefore be diagnosed with an empty font cache and without creating an output directory. Individual invalid or unresolved grid cases are retained in the CSV. On success the run manifest is published last and hashes the source, inputs and outputs. Use a separate output directory for any concurrent routine variant comparisons.

## Files and interfaces

- [Frozen criteria](M1_CRITERIA.md) apply the approved requirements revision 0.2 for analytical screening.
- [Config and catalog inputs](configs/) contain explicit dimensions, material and interface estimates, fan charts in native source units, and the source experiment points. Fan input is converted to SI on load. Scope, sources and limits are in the [literature review](../reviews/m1_research.md).
- [Model](model.py) provides pure component calculations and coupled installed and thermal functions. Its input records support future CAD and solver adapters. [Config loading](config.py) validates external inputs. [Study](study.py) applies the project criteria, evaluates fixed grid and scenarios, and prepares structured outputs. [Figures](plots.py) and the report consume the results.
- The [result index](../results/README.md) links the design table, sensitivities, catalog comparison, benchmark and guard metrics, manifests, figures and technical report. The [independent record](../reviews/m1_verification.md) includes an exact-series replay requiring only the standard library.

## Report reproduction

The Markdown and PDF derive from the same narrative template and from the archived numerical outputs. Run the script against the canonical M1 campaign. The PDF uses ReportLab 4.4.9 from the existing Codex workspace dependency bundle 26.1123.11515 and DejaVu Sans from the locked Matplotlib installation. Set REPORT_PYTHON to the bundled Python reported by the Codex dependency loader if that host path differs.

~~~sh
REPORT_PYTHON="${REPORT_PYTHON:-$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3}"
"$REPORT_PYTHON" analysis/render_m1.py
~~~

The report uses no model dependencies outside the existing locked analysis environment. The authoring script uses the bundled renderer only. It ships with all four plots as independent PNGs and an editable report template.

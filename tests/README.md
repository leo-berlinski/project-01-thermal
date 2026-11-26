# Automated checks

Run the [M1 pytest command](../analysis/README.md#m1-analysis-and-optimization) from the repository root. It uses the locked local environment and keeps test artifacts under the repository's virtual environment.

The M1 checks cover closed-form conduction and flow, developing pressure, fin and air-capacity limits, the base spreading series, installed pressure/continuity and thermal balances, the measurement guard, data validation and the scheduled normal CLI entry point. The CLI variant test replays the same changed configuration twice and compares the hashes of its emitted numerical results and plots. The [frozen criteria](../analysis/M1_CRITERIA.md) and [independent reproduction](../reviews/m1_verification.md) define the gate.

The invalid-input test exercises both the inherited font cache and an explicitly empty `MPLCONFIGDIR`. It parses the full stderr stream as JSON and checks that rejected input leaves the cold cache empty. A separate test injects a stage notice before a handled failure and checks both output streams.

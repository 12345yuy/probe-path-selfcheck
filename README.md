# probe-path-selfcheck

Verify the measurement path itself before trusting a probe result:
unverified-path results are marked untrusted and must not support
conclusions. Shell only — pure functions and design notes, no probing
implementation and no real data.

## What it does

A probe result arrives as `{"value": ..., "path_evidence": {...}}`.
`verify_path(evidence)` classifies the path into three states:

| Path state | Meaning |
|------------|---------|
| `verified` | Positive evidence the probe went via the expected channel (and the observed marker matches, when markers are present). |
| `bypassed` | Evidence the path was not taken: a bypass flag was set, the probe did not go via the expected channel, or the observed marker differs from the expected one. |
| `unverified` | No positive evidence either way. Absence of evidence is unverified, never verified. |

Only a `verified` path makes the result `trusted` with
`may_conclude: true` (`trust_verdict`). `classify_observation` folds a new
result into the last trusted value: trusted data is accepted, untrusted
data holds the previous trusted value instead of flapping, and untrusted
data with no previous value is `inconclusive`. `summarize` counts a batch.

## Where the idea comes from

A proxy-pool probe once reported exits rotating between two countries.
Retest showed the conclusion was an artifact of the measurement itself: a
probe flag had silently disabled the proxy, so the probe measured the
local gateway instead of the pool — a bypassed path producing a convincing,
wrong result. The standing rule since: verify the measurement path itself
before reporting what a probe supposedly showed, and treat any result whose
path was not verified as untrusted, however clean the number looks.

## Design notes

- Three mutually exclusive path states; `unverified` is the default, not a
  pass.
- A marker match alone is not verification — the channel confirmation is
  required; a marker mismatch is positive evidence of bypass.
- Hold-previous semantics: untrusted observations never overwrite a trusted
  value, so one bad probe cannot flip a reported state.
- Pure functions in `src/selfcheck.py`; `src/cli.py` only reads JSON,
  prints JSON, and maps trust to an exit code. Evidence is input data —
  this shell performs no probing.
- Example values only; never commit real probe targets or markers
  (`config.example.yaml` shows the shape, real files are gitignored).

## Usage

```bash
python3 -m src.cli observation.json
```

Input: `{"previous_trusted_value": ..., "result": {"value": ...,
"path_evidence": {"bypass_flag": false, "via_expected_channel": true,
"observed_marker": "example-marker", "expected_marker": "example-marker"}}}`.
Output JSON merges the classification (`action`, `value`, `trust`) with the
verdict (`may_conclude`, `path_status`, `reasons`).
Exit code 0 when trusted, 2 when untrusted.

## Tests

```bash
python3 -m unittest discover -s test
```

## License

MIT — see `LICENSE`.

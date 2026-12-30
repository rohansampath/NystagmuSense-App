# Eye movement analysis

## Plot

```bash
python3 -m venv .venv && source .venv/bin/activate
python3 -m pip install -r scripts/requirements.txt
python3 scripts/plot_gaze.py path/to/NS_20261024-101500_ABCD1234.csv
# → prints stats, writes NS_..._ABCD1234.png next to the CSV
#   --output file.png to choose the path, --show to open an interactive window
```

The plot shows raw, uncalibrated signals against time: left/right eye direction x,
lookAtPoint x and lookAtPoint y. Untracked periods are shaded, and lines are broken
wherever frames are missing (gap > 2.5× the median frame interval), so unobserved
time is never drawn as data. Non-finite values count as missing. It doesn't classify
OKN. Interpret it by eye. It refuses empty, malformed, or time-decreasing files
rather than reordering or interpolating, and exits with an error (no PNG) if no sample
has a tracked face.

## Candidate OKN detection (offline)

```bash
python3 scripts/detect_okn.py path/to/NS_20261024-101500_ABCD1234.csv --plot okn.png
# Omit --plot okn.png for the text report only.
```

To test a new phone recording:

1. Record the moving stimulus as described above, then export **both** CSV and
   JSON to the computer where the Python environment is set up.
2. Keep the original files together. Inspect `issues`, tracked sample count and
   observed rate in the JSON. Partial sessions or poor face tracking need review.
3. Run `plot_gaze.py` on the CSV to inspect the raw traces, then run
   `detect_okn.py` with `--plot` to compare candidate slow/fast phases with them.
   The detector reads the CSV; retain the JSON for stimulus/device context.
4. Record what the participant was doing, the phone model, viewing distance and
   lighting. Collect separate watch-the-bars, fixation and deliberate-saccade
   recordings; do not treat a deliberate movement as a confirmed OKN response.

New phone recordings can now be tested with this SG-based workflow. The analysis
runs on an exported recording on a computer, not live on the phone. The method estimates
eye velocity and flags candidate patterns; it is not a trained prediction model.
A positive window does not establish true OKN, and no windows does not prove that
OKN was absent, especially when little usable data remains.

A baseline, interpretable detector (no ML). It converts each eye's direction vector to a
horizontal angle, masks untracked samples and blinks (padded 50 ms), and estimates
velocity with a local polynomial derivative (5 samples, polyorder 2; equivalent to Savitzky–Golay
on uniform samples) using the actual camera timestamps, then finds fast
phases (|v| > 40 deg/s), slow phases (line fits ≥ 0.15 s) and OKN beats (a slow phase followed
within 0.1 s by an opposite-direction fast phase). Proposed slow phases must also
pass provisional quality gates: line-fit R² ≥ 0.8 and ≥ 80% of time-weighted SG
velocity samples agreeing with the fitted direction. A large net slope across
several reversals is therefore insufficient. OKN is a candidate where a 2 s window
(0.5 s step) has ≥ 2 beats with ≥ 75 % in one direction. Every threshold is a CLI flag; run
with `--help`.

The report gives fit rejection reasons and per-beat timestamps/quality metrics.
The plot shows rejected fits as dashed grey lines, qualified fits in blue and
numbered green markers for accepted slow/reset pairs. The green strip remains
**window support**, not continuous proof of OKN. When `stim_bg_gray` is present, a
third panel shows the scheduled display value; it is not measured contrast.

These new gates are conservative heuristics, **not calibrated accuracy or
confidence estimates**. Curved or noisy true slow phases may fail them. The flags
`--min-slow-r2` and `--min-slow-direction-agreement` expose the criteria; setting
both to 0 provides a comparison with the earlier slope-only pairing behavior.
Do not tune these thresholds merely to make a particular screenshot look right.

The entire pipeline splits on invalid samples and timestamp gaps greater than
2.5× the median frame interval. It does not join slow/fast phases, count beats
across missing data, or merge candidate windows across those boundaries. Each
available blink channel is checked independently; missing/non-finite values in
an available channel invalidate that sample. Opposite-direction candidate windows
stay separate, and reported bounds never extend beyond the observed segment.
Bounds are sliding-window support, **not measured physiological onset/offset**;
beat counts and median slow velocity refer to the interval's dominant direction.
Reversing stimulus displacement is reported as unknown rather than reduced to
one net direction. Parameter and malformed CSV errors return a clean error.

Caveats: thresholds were tuned on synthetic data only, the eye-angle sign (+ = subject's
right) is **unverified on device**, and output is a research candidate with no clinical or
contrast-sensitivity meaning.

**Known specificity limitation:** the earlier slope-only baseline labelled the
deliberate left/right saccade recording `a fixation trial` as candidate OKN.
The new quality gates reject its proposed beats under current defaults. This
recording was examined during development, so that result is a regression check,
not an independent specificity estimate. Voluntary movements with sufficiently
linear drift can still pass. Collect independently labelled positive recordings
and controls, verify the eye-angle sign with known left/right gaze movements, and
measure sensitivity and false positives on held-out recordings before enabling
detection in the app. Do not flip eye-angle sign solely to match the stimulus.

Relevant validation precedent: [Sangi et al. (2015)](https://pmc.ncbi.nlm.nih.gov/articles/PMC4848063/)
compared detections with masked human annotations. Our provisional fit gates are
an implementation choice and have not been validated by that study.

### Experimental hybrid: raw-angle change points + SG

The existing SG pipeline remains the default. A second, opt-in implementation
is in `scripts/hybrid_okn.py`; it uses change-point segmentation to locate
short, steep resets in the **raw angle**, then computes SG velocity only within
the slow intervals between resets. Identified reset samples never enter those
SG windows. Both detectors reuse the same blink/gap masks, eye-angle sign,
slow-fit quality gates, beat pairing and candidate-window logic. Neither runs
in the iOS app, and existing Pilot 01 outputs are untouched.

```bash
# Original method (also the default when --method is omitted)
python3 scripts/detect_okn.py path/to/recording.csv --method sg --plot sg.png
# Alternative method
python3 scripts/detect_okn.py path/to/recording.csv --method hybrid --plot hybrid.png
# Run BOTH on identical inputs: side-by-side PNGs + reproducible summary.json
python3 scripts/compare_okn.py path/to/recording.csv --output-dir analysis/hybrid_comparison
# Batch comparison (use explicit paths if only some trials should be included)
python3 scripts/compare_okn.py trials/*/*.csv --output-dir analysis/hybrid_comparison
# Once human labels exist: evaluate both against the SAME complete reviews
python3 scripts/evaluate_okn.py --detector both
```

The comparison JSON includes source CSV checksums, parameter sets, reset times
and durations, accepted slow-phase and beat counts, candidate windows, and median
beat SPV. These generated comparisons stay git-ignored. `--no-plots` writes only
JSON. Evaluation uses each method's defaults and keeps manual and assisted
labels separate; annotation suggestions themselves remain unchanged.

**Segmentation model.** Within each contiguous valid run, dynamic programming
minimises raw-angle squared error plus a penalty per additional line segment.
Line segments join at observed samples, allowing even a one-camera-interval
reset. The penalty is `6 × noise_sigma² × log(sample_count)` by default. Noise
is estimated robustly from three-sample interpolation residuals at the actual
timestamps, with a 0.05° floor. This is a constrained polyline model, inspired
by penalised piecewise-linear segmentation, rather than an implementation of
[CPOP](https://www.jstatsoft.org/article/view/v109i07) (which optimises knot heights).
It uses O(n²) time and O(n) working memory per valid run, suitable for the current
short offline recordings; long continuous recordings will cost more.

Adjacent same-direction steep segments are combined. A hybrid reset must exceed
the **same 40°/s speed gate** as the SG baseline, have amplitude ≥ 0.5°, and last
≤ 150 ms. The extra gates suppress tiny/noisy excursions and long fast ramps;
they are provisional. Its report's `peak_velocity` is the steepest segment slope,
not an estimated physiological peak. Hybrid plots show SG velocity in slow
intervals and unsmoothed frame differences inside accepted resets, with the
piecewise-linear fit in orange on comparison plots.

Hybrid-specific flags are `--cp-penalty-scale`, `--cp-noise-floor-deg`,
`--cp-min-reset-amplitude-deg`, and `--cp-max-reset-s`. The existing
`--fast-threshold` applies to both methods in a comparison. All defaults are
experimental, not fitted to the available trial recordings. A larger penalty
can miss resets; a smaller one can oversegment noise. Resets with sampled slopes
below the speed gate, low amplitudes, or insufficient camera samples can still
be missed. More reset candidates do **not** establish better accuracy: compare
precision/recall and fixation false detections on held-out human-labelled trials.

## Relationship to the original paper's score

The original project paper's Methods (pp. 7–8, *Contrast Sensitivity Function Test
App Using Optokinetic Nystagmus*, Rohan Sampath) describes black moving bars over
a white → black background, two cycles, a 100–150 pixel eye-movement rule, gaps
longer than one second to mark pauses, and the common logarithm of the average
background values at selected timestamps.

The current app restores that **stimulus polarity and fading behavior**, with
one full downward sweep during the existing ten-second recording and the
requested 40% increase in speed. It does not reproduce the paper's two-cycle
protocol or pixel-distance detector: current ARKit exports are face-relative
vectors/metres, and the SG script uses angle-derived velocities. Its candidate
window boundaries are not precise, validated stop-tracking timestamps.

**The paper's score is not currently calculated.** SG differentiation alone
does not implement sustained OKN-loss detection, rejection of blinks/dropouts,
selection of fade crossings or aggregation across cycles. That validated event
logic must precede any timestamp-to-background score. The old `ScoreCalculator`
is kept only for historical results and remains disconnected. Even reproducing
`log10(mean(background values))` would yield an experimental project index,
not a calibrated CSF or a clinically validated result.

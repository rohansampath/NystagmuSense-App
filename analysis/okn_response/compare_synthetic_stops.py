"""Compare candidate stopping times on synthetic traces only."""
from pathlib import Path
import sys
import tempfile

import numpy as np

scripts = Path(__file__).resolve().parents[2] / "scripts"
sys.path[:0] = [str(scripts), str(scripts / "tests")]
import detect_okn
import response_metrics
from test_detect_okn import RATE, okn_angle, synthetic_csv


def trace(case, direction):
    def angle(t):
        if case == "gradual":
            # Scale the sawtooth amplitude from full at 4 s to zero at 8 s.
            scale = np.clip((8 - t) / 4, 0, 1)
            return -direction * scale * okn_angle(2 + t % 0.4)
        if case == "weak" or (case != "throughout" and t >= 6):
            return 0
        if case == "dip" and 4 <= t < 4.4:
            return 0
        # Repeat the fixture's 0.4 s cycle from the start of the trial.
        return -direction * okn_angle(2 + t % 0.4)

    rows = synthetic_csv(angle).splitlines()
    for i in range(1, len(rows)):
        t = (i - 1) / RATE
        fields = rows[i].split(",")
        if case == "gap" and 5 <= t < 7:
            fields[2] = "0"
        fields[-2:] = [str(1 - t / 10), str(direction * 126 * t)]
        rows[i] = ",".join(fields)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "synthetic.csv"
        path.write_text("\n".join(rows) + "\n")
        data = detect_okn.load_session(path)
    return detect_okn.analyse(data, response_metrics.FROZEN), detect_okn.stimulus_direction(data)


def estimate(result, direction):
    # Illustrative settings for the synthetic 10 deg/s signal only.
    usable = response_metrics.slow_mask(result)
    aligned = -direction * result["velocity"]
    established = False
    missing = False
    weak_start = None
    for start in np.arange(0, 10, 0.5):
        window = (result["t"] >= start) & (result["t"] < start + 0.5)
        samples = aligned[window & usable]
        if len(samples) < 0.2 * RATE:
            missing = established
            weak_start = None
            continue
        speed = np.median(samples)
        if speed >= 5:
            established = True
            missing = False
        if not established or speed >= 2:
            weak_start = None
        elif weak_start is None:
            weak_start = start
        else:
            if missing:
                return "gap: stop unknown"
            return f"{weak_start:.1f}s confirmed {start + 0.5:.1f}s"
    if not established:
        return "no initial response"
    return "gap: stop unknown" if missing else "stop unobserved"


if __name__ == "__main__":
    print("case         direction  last beat-window end   slow-phase result")
    for case in ("stop", "dip", "gradual", "gap", "weak", "throughout"):
        for sign, name in [(-1, "left"), (1, "right")]:
            result, direction = trace(case, sign)
            intervals = result["intervals"]
            end = f"{intervals[-1]['offset']:.2f}s" if intervals else "none"
            print(f"{case:12} {name:10} {end:22} {estimate(result, direction)}")

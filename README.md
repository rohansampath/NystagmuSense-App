# NystagmuSense

NystagmuSense uses an iPhone to display moving stripes and record how the eyes follow them. The eyes often drift with the stripes, then snap back in the opposite direction. This pattern is called **optokinetic nystagmus (OKN)**.

We’re studying whether this response can help measure contrast sensitivity. The app records eye movements and stimulus settings. Python scripts analyze the recordings offline. Measuring contrast thresholds is the next research goal.

For access or questions about the project, email [Rohan Sampath](mailto:rrs248@cornell.edu).

## Try a synthetic recording

From the repository root, run these commands with Python 3.9 or later. Both plots go to `/tmp`.

```sh
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r scripts/requirements.txt
python3 scripts/plot_gaze.py examples/okn.csv --output /tmp/gaze.png
python3 scripts/detect_okn.py examples/okn.csv --plot /tmp/okn.png
```

The example simulates six seconds of tracking and resets between two periods of fixation. The [analysis guide](docs/ANALYSIS.md) explains the detector and its limitations.

## Record on an iPhone

Use Xcode 16.4 or later and a TrueDepth iPhone running iOS 18.5 or later. ARKit face tracking requires a physical device.

1. Open `NystagmuSense.xcodeproj`, select your signing team and iPhone, then run the app. Allow camera access.
2. Choose **General Test**, **OKN** and a direction. Tap **Record 10 Seconds**, rotate to landscape and tap **Check Position**.
3. Hold the phone steady. When the estimated distance stays within 25–30 cm for one second, tap **Start Trial**. Watch the bars as the background fades from white to black.
4. Tap **Export** to save the CSV and JSON together. The [recording guide](docs/RECORDING.md) covers automatic Mac transfer, fixation controls and file formats.

## How it works

The app timestamps the eye vectors and stripe position together. The offline detector masks blinks and tracking gaps, estimates horizontal eye velocity with a Savitzky–Golay filter and looks for slow drift followed by a fast reset. The example uses simulated data.

## Development

- [App architecture](docs/ARCHITECTURE.md) · [Analysis and annotation guide](docs/ANALYSIS.md)
- Python tests: `python3 -m unittest discover scripts/tests`
- iOS tests: select a simulator in Xcode and press **⌘U**.

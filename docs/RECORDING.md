# Recording and transferring trials

## Experiment workflow

1. On the Mac, start the receiver (see [Automatic Wi-Fi Recording Transfer](#automatic-wi-fi-recording-transfer)).
2. On the menu, pick the **Test Type** (default *General Test*). The app
   remembers it across launches, and the line below it shows the next name,
   e.g. `DIR_T004`. Test type only labels the recording; it doesn't change the
   stimulus.
   For **Pilot 03** (`P01` / `P02`) and **Pilot 04** (`P01` / `P02` / `P03`)
   also pick the **participant** (remembered until changed); **Record** stays
   disabled until one is chosen.
3. Pick the **condition** (`OKN`, `Dot + moving`, `Dot + still`) and, for
   moving stripes, the **stripe direction** (`← Left` or `Right →`; Right is
   the default). Still stripes show "Direction: none" and are named `NONE`.
   The line below shows the next name without its timestamp, e.g.
   `P03-P01_T041_OKN_LEFT`.
4. Tap **Record 10 Seconds**, rotate to landscape, and tap **Check Position**.
   Test type, participant, condition and direction are fixed from here on. The
   card shows face detection and an approximate distance:
   - "No face detected", "Move closer (35 cm)" or "Move farther away (20 cm)";
   - "Good positioning — 28 cm" once the distance is in range;
   - **Start Trial** enables once the smoothed distance has stayed inside
     **25–30 cm** for 1 s ("Ready to record").
5. Tap **Start Trial**. The recording begins on the next tracked frame, using
   the same ARKit session. Moving out of range during the trial does **not**
   stop it; the deviation is saved in the sidecar.
6. Check that the result card shows the file name and **Uploaded to Mac**.

**Start without distance check (development)** skips the gate, for example when
the distance readout isn't working. The trial is recorded as
`faceDistance.check = "bypassed"`, never as passed.

**The distance is approximate.** It is ARKit's estimate of the distance from the
front camera to the midpoint between the eyes, and it is uncalibrated. The camera
sits at the screen edge, so this isn't the eye-to-screen-centre distance (about
3 % less at 28 cm). The 25–30 cm range is a preliminary choice for experiments,
not a validated requirement.

### File names

Every recording is named
`{TEST}_T{trial}_{MODE}_{DIRECTION}_{yyyyMMdd_HHmmss}` (**file-name contract
1**), and the folder, CSV and JSON all share that name. For example:

```
DEV_T001_OKN_RIGHT_20261104_143022.csv / .json
DIR_T002_OKN_LEFT_20261104_143105.csv / .json
FIX_T003_FIXSTILL_NONE_20261104_143145.csv / .json
P02_T004_FIXMOVE_RIGHT_20261104_143220.csv / .json
P03-P01_T005_OKN_LEFT_20261106_150030.csv / .json
```

A trial with a participant (Pilots 03–05) writes `{code}-{participant}` in the
`TEST` field, e.g. `P03-P01`. That already fit contract 1 (`TEST` allows
`A–Z 0–9 -`).

**Contract 2** adds one optional field after the direction for Pilot 05
contrast trials: `_C###`, the nominal Michelson contrast in whole percent, e.g.
`P05-P01_T120_OKN_LEFT_C020_20261113_150100`. Every contract-1 name is still
valid. A contract-1 receiver refuses P05 names, and **Test Connection** warns.

| Test Type (menu) | Code | Purpose |
|---|---|---|
| General Test (default) | `DEV` | General debugging and quick experiments |
| Gaze Validation | `GAZE` | Verify eye-angle tracking |
| Blink Test | `BLINK` | Test blink masking and artifacts |
| OKN Detection | `OKNTEST` | Test OKN fast/slow phases |
| Direction Test | `DIR` | Compare leftward and rightward motion |
| Fixation Control | `FIX` | Test fixation without OKN |
| Distance Test | `DIST` | Validate pre-trial distance measurement |
| Pilot 02 | `P02` | Formal next pilot recordings |
| Pilot 03 | `P03` | High-contrast OKN validation, participants `P01`/`P02`; constant white background |
| Pilot 04 | `P04` | External validation of the frozen Pilot 03 detector, participants `P01`/`P02`/`P03`; same stimulus as Pilot 03 |
| Pilot 05 | `P05` | Contrast-response feasibility: regular OKN at nominal Michelson contrasts 0–80 % with constant mean luminance; names add `_C###` (file-name contract 2) |

- **Timestamp:** the recording start in **UTC**, the same instant as
  `startedAt` in the JSON.
- **Trial counter:** one sequence shared by all test types on the phone, so the
  numbers follow recording order. It survives app restarts but not deleting
  the app. The counter moves forward only when a recording is **saved
  locally**; a successful upload isn't needed, and a failed upload never frees
  a number. Retry Export keeps the same name. Cancelled, empty and never-saved
  recordings don't use a number.
- **One contract on both sides.** `RecordingName` in Swift and `STEM_RE` in
  `scripts/receive_recordings.py` are both tested against
  `scripts/tests/fixtures/recording_names.json`. The receiver's `/health`
  reports `name_contract`, and **Test Connection** warns if the running
  receiver is older than the app. When changing the format, update all three
  places and bump the contract number.
- **Older recordings** keep their names (`NS_<date>_<id>_<mode>`, and schema 4
  `EXP_T…`). The receiver and every script still accept them.

The sidecar (schema 6; schema 7 adds `stimulus.michelsonContrast` and `stimulus.meanRelativeLuminance` for Pilot 05) adds:
- `experimentID` (the test-type code), `testTypeName`, `trialNumber`,
  `recordingName`;
- schema 6: `participantID` (Pilot 03) and `directionCode` (`RIGHT` / `LEFT` /
  `NONE`, as in the name). The receiver refuses a sidecar whose
  `recordingName` or `participantID` disagrees with the file name
  (`mismatched_metadata`);
- `faceDistance`: `check`, `recommendedRangeCm`, `atStartCm`, `medianCm`,
  `minCm`, `maxCm`, `fractionOutsideRange`, and the definition above.

`stimulus.trialMode` and `stimulus.direction` stay separate fields.

`sessionID` stays the unique recording ID, and the CSV columns are unchanged.

### Checks to do on a physical iPhone

Neither distance nor direction can be tested in the Simulator.
1. **Distance:**
   - Hold a ruler from the eyes (bridge of the nose) to the front camera at
     about **20, 28 and 35 cm**.
   - Note the cm shown at each distance, and whether "Move farther away",
     "Good positioning / Ready" and "Move closer" appear as expected.
   - Expect a few cm of error. Treat the readout as **uncalibrated** until it
     has been checked like this.
2. **Direction:**
   - Run an OKN trial with `← Left` and check that the bars move toward the
     screen's left edge.
   - The JSON should have `"direction": "leftward"`, the name should contain
     `_OKN_LEFT_`, and `stim_displacement_pt` in the CSV should decrease.
   - Repeat with `Right →`.
   - With *Dot + Still Stripes*, the bars never move and the name says `NONE`.
3. **Names:**
   - Record two trials and check that the names go `T001`, `T002`.
   - Quit and relaunch the app (swipe it away), record again, and check that
     the next name is `T003`.

## Record 10 seconds

1. Tap **Record 10 Seconds**, then rotate the phone into landscape. If the screen
   won't rotate, turn off Portrait Orientation Lock. **Check Position** stays
   disabled until the app is displayed in landscape.
2. Keep your face fully visible to the front camera in good light, tap
   **Check Position**, then **Start Trial** once the distance is in range (see
   [Experiment workflow](#experiment-workflow)). The first time, iOS asks for camera access; this doesn't
   fail the session. From Start until the session ends, the screen is locked to the
   landscape side you're holding, so it can't rotate mid-trial. The static
   stimulus frame is already showing, and once a face is tracked the stimulus starts
   moving and the recording clock starts together.
3. Keep your head still and watch the black vertical bars move rightward at
   **126 SwiftUI points/s** (40% faster than 90 pt/s). Over the ten-second capture,
   the background fades steadily from white to black, where it matches the bars.
   The static white-background frame before capture avoids a brightness step at
   motion onset. The compact card shows face-tracking status.
4. After ~10 s, the stimulus disappears and **Recording saved** shows sample count
   and observed rate. If the surface changes despite the orientation lock (for
   example, iPad multitasking), or the app becomes inactive during recording,
   capture stops and saves partial data with a reason in `issues`.
   **Cancel** discards the recording. Failed exports offer **Retry Export**; other
   failures (no camera frames within 5 s, no face found within 5 s of the first
   frame, camera denied) offer **Try Again**. Backgrounding the app before a face
   is found returns to the Ready state.

The sidecar records the full stimulus surface size (`stimulusViewport`, in
points) and stripe/background grey levels, alongside speed, direction and spacing.
The default capture uses black bars (`stripeGray = 0`) with a ten-second
background fade (`fixedBackgroundGray = nil`, `fadeHalfCycleSeconds = 10`).
Longer explicitly configured sessions continue the triangle wave back to white.
A fixed-background control can set `fixedBackgroundGray` to a grey code value.
The recorded background is a scheduled sRGB display value, not measured luminance
or a calibrated contrast threshold.
These changes support repeatable data collection. OKN detection is available
offline in Python; it is not enabled in the iOS app.

## Fixation-control trials

Two extra menu buttons run the same 10 s flow (landscape, start on the first
tracked frame, status card, export, cancel, retry) with a control stimulus. In
both, the subject keeps looking at a solid **red dot** (12 pt diameter, 1.5 pt dark
outline) fixed at the exact centre of the screen, drawn over the stripes for the
whole trial:

| Button | `stimulus.trialMode` | File suffix | Stripes | What it's for |
|---|---|---|---|---|
| **Record 10 Seconds** | `okn` | `_okn` | moving, no dot (unchanged) | the OKN trial |
| **Control: Dot + Moving Stripes** | `fixationMovingStripes` | `_fixmove` | same stripes and motion as `okn` | how much OKN breaks through while holding gaze on a fixed target |
| **Control: Dot + Still Stripes** | `fixationStillStripes` | `_fixstill` | same stripes, speed 0 (`stim_displacement_pt` stays 0) | baseline for what a still eye looks like to ARKit |

The status card shows the mode name while recording. `scripts/plot_gaze.py` and
`scripts/detect_okn.py` print the mode and add it to plot titles (`okn` if the
sidecar has none). Detection logic is the same for every mode.

## Export

- Tap **Export** on the result card to AirDrop, Save to Files, email, etc.
  (sends `{experiment}_T{trial}_{MODE}_{DIRECTION}_{UTC}.csv` and `.json`; see
  [File names](#file-names). Recordings before schema 4 are named
  `NS_<date>_<id>[_<mode>]`), **or**
- open *Files › On My iPhone › NystagmuSense › Recordings/*, **or**
- in Finder, select the iPhone › Files › NystagmuSense.

## Automatic Wi-Fi Recording Transfer

With a small receiver running on your Mac, each recording is uploaded
automatically after it is saved on the phone, into
`trials/<recording name>/` (the same CSV + JSON, byte-for-byte). The phone
always keeps its own copy. No paid Apple Developer account, cloud service or
extra dependencies; the receiver is Python standard library only.

1. **Start the Mac server** (from the repository folder). Create a token once,
   then start the receiver; `--lan` lets the iPhone reach it:

   ```bash
   openssl rand -hex 6 > ~/.nystagmusense_token     # once; stays outside the repo
   NS_UPLOAD_TOKEN=$(cat ~/.nystagmusense_token) python3 scripts/receive_recordings.py --lan
   ```

   If macOS asks whether Python may accept incoming connections, choose **Allow**.
   Without `--lan` it only listens on `127.0.0.1` (this Mac). `--port` changes the
   default port 8765.

2. **Find the Mac's IP address** (Wi-Fi is usually `en0`):

   ```bash
   ipconfig getifaddr en0
   ```

3. **Configure the iPhone.** Both devices must be on the same Wi-Fi. In the app,
   tap **Mac Transfer** and enter:
   - *Server*: `http://<that IP>:8765`, e.g. `http://192.168.1.20:8765`
   - *Upload token*: the output of `cat ~/.nystagmusense_token`

   Settings are stored only on the phone. Only local-network addresses
   (`192.168.x.x`, `10.x.x.x`, `172.16–31.x.x`, `*.local`) are accepted.

4. **Test the connection.** Tap **Test Connection**. The first time, iOS asks to
   find devices on your local network; tap **Allow**, then test again.
   "Connected" means the server is reachable *and* the token matches. From the Mac
   you can check the server too:

   ```bash
   curl -H "X-Upload-Token: $(cat ~/.nystagmusense_token)" http://localhost:8765/health
   ```

5. **Record and verify.** Record a trial as usual. The result card shows
   *Saved locally · Uploading to Mac…*, then **Uploaded to Mac** once the Mac has
   written both files. The server prints `saved trials/P02_T001_…`. Then:

   ```bash
   ls trials/
   python3 scripts/plot_gaze.py trials/P02_T001_<…>/P02_T001_<…>.csv
   ```

   If no server is set up, the card says *Saved locally (Mac transfer not set up)*.

   New folders in `trials/` are git-ignored because this repository is public;
   keep recordings in private storage.

6. **Retry a failed upload.** If the card says **Upload failed: saved locally**,
   fix the cause it shows (server not running, wrong IP or token, different Wi-Fi)
   and tap **Retry Upload**. Re-sending a recording the Mac already has is
   harmless; a *different* recording with the same name is refused, never
   overwritten. Recordings stay in *Files › On My iPhone › NystagmuSense ›
   Recordings*, and **Export** still works.

7. **Stop the server.** Press **Ctrl+C** in its Terminal window.

## CSV format (schema v3)

`schemaVersion` in the sidecar tells recordings apart:

- **v1**: black bars on a white→black fading
  background, so `stim_bg_gray` changes over time.
- **v2**: the sidecar adds `stimulusViewport`, `stimulus.fixedBackgroundGray` and
  `stimulus.stripeGray`. Earlier v2 settings used white bars on fixed black; the
  current default uses black bars, a white → black fade over ten seconds, and
  126 pt/s motion. Read the saved stimulus settings for each session rather than
  inferring appearance from schema version. CSV columns are unchanged.
- **v3**: the sidecar adds `stimulus.trialMode` (`okn`, `fixationMovingStripes`,
  `fixationStillStripes`; missing means `okn`) and, in fixation trials only,
  `fixationDot` (`centerXPoints`, `centerYPoints`, `diameterPoints`,
  `outlinePoints`, in SwiftUI points within `stimulusViewport`, origin top-left).
  A `fields` key describes these. Still-stripe trials record
  `speedPointsPerSecond` 0. CSV columns are unchanged.

| column | meaning | units |
|---|---|---|
| `t_s` | time since session start (monotonic) | s |
| `host_time_s` | `ARFrame.timestamp` (system uptime clock) | s |
| `tracked` | 1 if `ARFaceAnchor.isTracked`, else 0 (gaze fields then empty) | – |
| `lookat_{x,y,z}_m` | `ARFaceAnchor.lookAtPoint`, face-anchor coords | m |
| `left_dir_{x,y,z}`, `right_dir_{x,y,z}` | unit z-axis of each eye transform, face-anchor coords | unitless |
| `blink_left`, `blink_right` | `eyeBlinkLeft/Right` blend-shape coefficient, 0 open … 1 closed (not used to reject samples) | – |
| `stim_bg_gray` | scheduled background grey, sRGB code value 0–1 (not luminance) | – |
| `stim_displacement_pt` | scheduled cumulative stripe displacement (+ = rightward) | SwiftUI points |

Face-anchor coordinates: +x toward the subject's left, +y up, +z out of the face.
The `.json` sidecar has session ID, device model, iOS version, sample counts,
observed rate, stimulus settings, column definitions, and any capture issues.

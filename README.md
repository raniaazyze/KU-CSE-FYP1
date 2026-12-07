# Sign Language Learning and Gesture Recognition Platform

A web-based sign language learning system (Konkuk University final-year project). Users learn signs from reference images/videos, then practise in front of a webcam. The system extracts hand landmarks with MediaPipe, compares them with stored reference data, and replies **correct** or **try again**.

Goal: make sign language learning more accessible and ease communication between hearing and deaf people.

## Features

- **Learning mode** – choose a sign and study it from its reference image or video.
- **Exercise mode** – sign in front of the webcam; the app scores your hand shape against the reference and gives feedback. Repeat until it passes.
- **Static signs (A–I, K–Y and the numbers)** – scored from 10 finger-joint angles. The reference is the mean of 5 captures, and the pass threshold is set per sign. Many signs add a second check on top of the angles: fingertip contact or separation (F, O, S, T, X, N, P, Q), finger spread or togetherness (W, V, U), and finger crossing (R, U). Details are in `static_recognition.py`.
- **Moving signs (J and Z)** – the practice page records about 3 seconds of hand landmarks, and the server compares the path of one fingertip (pinky for J, index finger for Z) with recorded reference paths using Dynamic Time Warping (DTW), plus a hand-shape and movement-size check (`moving_signs.py`).
- **Previous / Next buttons** on the learn and practice pages follow the order of the category list.
- **Admin page** – add, update and delete lessons and categories.
- **Planned UI languages:** English, Malay, Korean.

## Tech stack

Python, Flask, MediaPipe Hands, OpenCV, MySQL, plain HTML/JS frontend.

## Setup

1. Clone the repo and create a virtual environment:
   ```bash
   python -m venv venv
   source venv/Scripts/activate      # Windows (Git Bash); on macOS/Linux: source venv/bin/activate
   pip install -r requirements.txt
   ```
   Versions are pinned (`opencv-contrib-python==4.11.0.86`, `numpy==1.26.4`, `mediapipe==0.10.21`). Please do not upgrade them.
2. Create a MySQL database named `sueo_platform` and load the schema from `db.sql`.
3. Copy `config.example.py` to `config.py` and fill in your database credentials. Do not commit `config.py`.
4. Run the app and open the address it prints:
   ```bash
   python app.py
   ```
   **Restart the app after every branch switch or change to `recognition/static_profiles.json`**, otherwise an old process may keep serving the old scoring.

## Project structure

| Path | Purpose |
|---|---|
| `app.py` | Flask server and API endpoints |
| `sign_language_platform_v2.html`, `static/` | Frontend and experiment pages |
| `gesture_utils.py` | Landmark validation, joint angles and comparison methods |
| `static_recognition.py` | Per-lesson scoring for static signs using profiles |
| `moving_signs.py` | Scoring for moving signs (J, Z): fingertip path with DTW |
| `recognition/static_profiles.json` | Static-sign profiles, keyed by **local lesson ID** (not committed; each laptop has its own) |
| `recognition/moving_profiles.json` | Moving-sign profiles, keyed by **sign name** (committed) |
| `tools/make_profile.py` | Builds a static profile from a reference-experiment JSON export |
| `tools/make_moving_profile.py` | Builds a moving-sign profile from DTW-experiment recordings |
| `tools/lesson_transfer.py` | Exports and imports lessons between laptops (static signs, and moving signs J/Z, which carry only the lesson text and use `recognition/moving_profiles.json`) |
| `tools/check_lessons.py`, `tools/check_categories.py` | Print lesson and category IDs from your local database |
| `shared_lessons/` | Exported lesson JSON files shared through git |
| `test_*.py` | Unit tests (tip contact, finger crossing, DTW features, moving signs) |
| `experiments/data` | Experiment recordings (large; new exports are kept locally) |
| `gesture_data/`, `capture_landmark.py`, `upload_gestures.py` | Older tools for reference data, kept for now |
| `scratch/` | Local, git-ignored experiments (not part of the app) |

## Adding a new sign

A lesson only gets the improved scoring if it has an enabled profile in `recognition/static_profiles.json`. Without one, the app falls back to the old lenient method.

1. Add the lesson in the admin page.
2. Open `static/reference_experiment_multi.html`, capture 5 references plus correct and wrong test poses, and export the JSON.
3. Preview the profile, then write it:
   ```bash
   python tools/make_profile.py path/to/lesson-XX_experiment.json
   python tools/make_profile.py path/to/lesson-XX_experiment.json --apply
   ```
   Extra checks are options on the same command, for example `--tip-contact thumb-index` (tips must touch, like F), `--tip-apart thumb-middle` (tips must stay apart, like T), `--spread-check` (fingers spread, like W), `--together-check` (fingers together, like U) and `--cross-check crossed` (like R). Run `python tools/make_profile.py --help` for the list.
4. Restart the app and test correct and wrong poses.

## Adding a moving sign

Moving signs (J, Z) use `moving_signs.py`. The lesson must be named exactly like the sign (`J`, `Z`).

1. Open `static/dtw_experiment.html`, set the sign name, record a reference and 5 or more correct attempts, then 4 or more wrong attempts that have real motion (a wave, a straight swipe, a different shape). Export the JSON.
2. Preview, then write the profile:
   ```bash
   python tools/make_moving_profile.py --sign Z --files path/to/Z_dtw_experiment.json
   python tools/make_moving_profile.py --sign Z --files path/to/Z_dtw_experiment.json --apply
   ```
3. Restart the app. In Practice the Capture button counts down, records about 3 seconds, and scores the whole movement.

## Sharing lessons between laptops

Each laptop has its own database, and git does not carry database rows. Use the transfer tool:

```bash
# on the laptop that made the lesson
python tools/lesson_transfer.py export --lesson-ids 23 --language ASL
git add shared_lessons && git commit && git push

# on the other laptop, after git pull
python tools/lesson_transfer.py import --files shared_lessons/<file>.json          # preview
python tools/lesson_transfer.py import --files shared_lessons/<file>.json --apply  # write
```

## Tests

```bash
python -m unittest test_lesson_transfer_moving test_moving_signs test_dtw_sequences test_tip_contact test_finger_cross
```

## Known limitations

- Results so far come from small development datasets; thresholds are provisional and need testing with more people and both hands.
- DTW handles speed differences only. For Z, the path is compared at its recorded size, so a very small Z can fail.
- Every letter A–Z has a profile (A–M by Rania, N–Z by Rujhan), but the weakest are N (can be confused with M and T), Q (angles are noisy; it relies on a thumb-distance check), and the fist-like signs (A, E, M, N, S, T), where the thumb position is hard to measure.
- Right-hand attempts often score lower than left-hand ones when the reference was recorded with the left hand.
- Moving-sign thresholds were tuned on one person's recordings.

## Team

Rujhan and Rania, Konkuk University.

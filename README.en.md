[한국어](README.md) | [English](README.en.md)

# Sign Language Learning and Gesture Recognition Platform

**Konkuk University, Department of Computer Science and Engineering — Graduation Project Result**

Advisor: Professor 문창주

Team 7 Members: 루즈한 (202314516), 라니아 (202313534)

A web-based platform for learning and practising signs with a webcam. Users study a reference image or video, then perform the sign in front of the camera. The system extracts hand landmarks with MediaPipe and compares them with reference data to provide a score and pass/fail feedback.

The current lessons cover the 26 American Sign Language (ASL) letters, numbers 0–9 and two greetings. The interface supports Korean, English and Malay; changing the interface language does not change the sign language being taught.

The goal of this platform is to make sign language learning more accessible and user-friendly through self-paced lessons and webcam-based practice. 

## Features

- **Learn:** view reference images/videos and instructions.
- **Practise:** receive scores and feedback from webcam input.
- **Static signs:** A–I, K–Y and numbers 0–9 are compared using 10 finger-joint angles. Most references average five captures; number 1 uses a single reference. Thresholds and extra checks are configured per sign.
- **Additional shape checks:** selected signs use fingertip contact/separation, finger spacing, crossing and other checks (`static_recognition.py`).
- **Moving signs:** J, Z, Hello and Thank You compare about three seconds of fingertip motion with reference paths using DTW. The tracked tip is the pinky for J, index for Z and middle finger for the greetings. Hand shape and movement size are also checked (`moving_signs.py`).
- **Progress:** practice results are stored in the database and remain available after logging in again.
- **Interface:** KO / EN / MS language selection, light/dark themes and Previous/Next navigation following lesson-list order.
- **Lesson text:** descriptions containing `[KO]`, `[EN]` and `[MS]` sections display the selected language. This is not automatic translation. Some legacy descriptions also use stored frontend translations.
- **Admin:** add, edit and delete lessons/categories and upload demonstration media.

The default import creates `ASL · 지문자`, `ASL · 숫자` and `ASL · 인사` categories.

## Technology and prerequisites

- Python **3.11**: the commands below explicitly select this version.
- Git: required to clone the repository. Access permission is required for a private repository.
- MySQL Server: must be installed and running, with an account permitted to create the database. Installing Workbench alone does not replace installing the server.
- Webcam, browser and internet access: needed for dependency installation and browser resources loaded from external services.
- Backend: Flask, PyMySQL, MediaPipe Hands and OpenCV. Frontend: HTML/JavaScript.

Dependency installation in a fresh macOS virtual environment and the main app flow have been checked. This does not establish a complete Windows installation test.

## Installation and setup

### 1. Clone the repository

Run in a terminal. The VS Code terminal also works.

```bash
git clone https://github.com/raniaazyze/KU-CSE-FYP1.git
cd KU-CSE-FYP1
```

### 2. Create a virtual environment and install dependencies

**macOS/Linux:**

```bash
python3.11 --version
python3.11 -m venv venv
source venv/bin/activate
```

**Windows PowerShell:**

```powershell
py -3.11 --version
py -3.11 -m venv venv
.\venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, run the following for the current terminal session, then retry activation.

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\venv\Scripts\Activate.ps1
```

On Windows Git Bash, activate with `source venv/Scripts/activate` after creating the environment. In Command Prompt (cmd.exe), use `venv\Scripts\activate.bat`.

**After activation, on all platforms:**

```bash
python --version
python -m pip install -r requirements.txt
python -m pip check
```

`python --version` should report 3.11.x. A successful dependency check reports `No broken requirements found.` Do not arbitrarily upgrade the repository's dependency versions.

Install dependencies using the supplied `requirements.txt`. It includes `bcrypt==5.0.0` and `sentencepiece==0.2.2`, which were verified during a fresh macOS installation.

### 3. Initialize the database

`db.sql` creates the `sueo_platform` database, tables and demo accounts. The current version does not insert old sample lessons or categories.

**This is for a fresh installation. Do not rerun it on an existing database.** If a database with that name already exists, preserve it and use a separate database. The database name in the SQL creation/selection statements must match `MYSQL_DB` in `config.py`.

**macOS/Linux or Windows Git Bash/cmd.exe:**

```bash
mysql --default-character-set=utf8mb4 -u root -p < db.sql
```

Enter your MySQL password; characters are not displayed while typing.

**Windows PowerShell, or when the `mysql` command is unavailable:** connect to the local server in MySQL Workbench, open `db.sql` using `File → Open SQL Script` and execute the full script. Do not use the `<` redirection command above directly in PowerShell.

Resolve any server or SQL-import errors before continuing.

### 4. Create the local configuration

Copy `config.example.py` to `config.py`.

**macOS/Linux or Windows Git Bash:**

```bash
cp config.example.py config.py
```

**Windows PowerShell:**

```powershell
Copy-Item config.example.py config.py
```

Open `config.py` in an editor and fill in:

| Setting | Value |
|---|---|
| `MYSQL_HOST` | Usually `localhost` for a local server |
| `MYSQL_USER` | Your MySQL username |
| `MYSQL_PASSWORD` | That MySQL account's password |
| `MYSQL_DB` | The database created above; default: `sueo_platform` |
| `SECRET_KEY` | A random string generated with the command below |

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Place the generated string between the quotes for `SECRET_KEY`. **Do not commit `config.py`, real passwords or secret keys.**

### 5. Import lessons

If the app is running, stop it with `Control + C`. The first command previews the import; the second applies it.

```bash
python tools/lesson_transfer.py import --files "shared_lessons/*.json"
python tools/lesson_transfer.py import --files "shared_lessons/*.json" --apply
```

The default import creates three categories and 38 lessons: 26 letters, 10 numbers and two greetings. It also imports demonstration media and static profiles mapped to local database IDs. Moving profiles are read from `recognition/moving_profiles.json`. It does not import another computer's user progress.

`--category-name` is an option for explicitly targeting an existing category; it is not needed for a fresh installation. Check category and lesson names in the preview before applying.

### 6. Start and check the app

```bash
python app.py
```

Open http://127.0.0.1:5000 or http://localhost:5000 in your browser and allow camera access. A LAN IP address without HTTPS may cause the browser to block webcam access.

Check:

- Learner and Admin login.
- Three categories with lesson counts 26 / 10 / 2, and no old Eat lesson.
- Demonstration images/videos and KO / EN / MS descriptions.
- Static and moving-sign practice and feedback.
- Successful practice appearing in progress and remaining after logging in again.

New accounts start with zero progress. Installation checks are not an accuracy evaluation of every sign.

Restart the server after switching branches or changing/importing recognition profiles. Stop it with `Control + C`.

## Demo accounts

These accounts are created by `db.sql` for local demonstrations. Change their passwords before real deployment.

| Role | Email | Password |
|---|---|---|
| Admin | `admin@sueo.com` | `test1234` |
| Learner | `ruzhan@email.com` or `rania@email.com` | `test1234` |

Select Learner or Admin before logging in. Registered accounts are learners.

## Project structure

| Path | Purpose |
|---|---|
| `app.py` | Flask server and API |
| `sign_language_platform_v2.html`, `static/` | Frontend and experiment pages |
| `gesture_utils.py` | Landmark validation, joint angles and comparison utilities |
| `static_recognition.py` | Profile-based static-sign scoring |
| `moving_signs.py` | Moving-sign scoring for J, Z and greetings |
| `recognition/static_profiles.json` | Static profiles keyed by local lesson ID; created/updated per computer through import. Keep local mappings out of shared commits |
| `recognition/moving_profiles.json` | Shared moving profiles keyed by sign name |
| `tools/make_profile.py` | Build static profiles from experiment JSON |
| `tools/make_moving_profile.py` | Build moving profiles from experiment JSON |
| `tools/lesson_transfer.py` | Export/import lessons, references, profiles and media |
| `tools/check_lessons.py`, `tools/check_categories.py` | Inspect local lesson/category IDs |
| `tools/delete_category_lessons.py` | Preview and back up lesson deletion within a category; use `--drop-category` to also remove the category |
| `shared_lessons/` | Lesson JSON and media shared through Git |
| `test_*.py` | Automated tests |
| `experiments/data` | Experiment recordings; new large recordings are kept locally |
| `gesture_data/`, `capture_landmark.py`, `upload_gestures.py` | Older reference-data tools |
| `scratch/` | Local experiments outside the app |

## Adding a static sign

Improved scoring requires an enabled static profile. A lesson without one falls back to the original coordinate-comparison method.

With the app running, open http://127.0.0.1:5000/static/reference_experiment_multi.html in your browser.

1. Add the lesson in Admin and save its initial camera reference.
2. In `static/reference_experiment_multi.html`, capture five references and separate correct/incorrect test poses, then export JSON.
3. Preview the profile, then apply it.

```bash
python tools/make_profile.py path/to/lesson-XX_experiment.json
python tools/make_profile.py path/to/lesson-XX_experiment.json --apply
```

Extra options include `--tip-contact thumb-index`, `--tip-apart thumb-middle`, `--spread-check`, `--together-check` and `--cross-check crossed`. Use `python tools/make_profile.py --help` for the full list. Restart the server after applying and evaluate fresh correct and look-alike incorrect inputs on both hands. Distinguish replay of tuning inputs from evaluation on new inputs.

## Adding a moving sign

The lesson name must exactly match its moving-profile sign name. Current names are `J`, `Z`, `안녕하세요` and `감사합니다`.

1. In `static/dtw_experiment.html`, set the sign name and record a reference, at least five correct attempts and at least four wrong attempts with real movement.
2. Export JSON and use one cumulative file. Providing copies containing the same recordings counts them twice.
3. Preview, then apply:

```bash
python tools/make_moving_profile.py --sign Z --files path/to/Z_dtw_experiment.json
python tools/make_moving_profile.py --sign Z --files path/to/Z_dtw_experiment.json --apply
```

For signs other than J/Z, specify the tracked fingertip with `--tip`, for example `--tip 12` for the middle finger. Keep the hand visible and perform the motion slowly over about one second. Very fast motions may be rejected as having no clear motion. Inspect correct/wrong separation in the preview.

Restart the server after applying. Practice counts down, records about three seconds and scores the movement.

## Sharing lessons between computers

Git does not copy database rows. On the computer that created a lesson, check its local ID and export it. The ID `23` below is an example.

```bash
python tools/lesson_transfer.py export --lesson-ids 23 --language ASL
git add shared_lessons/
git commit -m "Share lesson export"
```

Pull remote changes and resolve conflicts before pushing. Do not include `config.py`, local profile mappings, virtual environments or personal experiment recordings in that commit. Changes to moving recognition settings also require reviewing and sharing `recognition/moving_profiles.json` separately.

On the receiving computer, run `git pull`, stop the app and use the commands below. Replace `EXPORTED_FILE.json` with the actual filename.

```bash
python tools/lesson_transfer.py import --files shared_lessons/EXPORTED_FILE.json
python tools/lesson_transfer.py import --files shared_lessons/EXPORTED_FILE.json --apply
```

Default import separates categories with a language prefix, for example `ASL · 지문자`. To target an existing unprefixed category, explicitly use an option such as `--category-name 지문자` and group only lessons of the same sign language. Otherwise, similarly named categories may be added. Changes to the SQL initialization file do not automatically clean up existing databases.

## Automated tests

```bash
python -m unittest test_lesson_transfer_moving test_moving_signs test_dtw_sequences test_tip_contact test_finger_cross
```

Also perform the live app checks above for webcam recognition, media display and progress persistence.

## Known limitations

- Evaluation uses small development datasets. Thresholds are provisional and need broader testing with more users and both hands.
- Correct signs may be rejected due to lighting, camera/hand angle, occlusion or landmark estimation errors. Similar wrong poses may also pass.
- Weaker static signs include N (confusion with M/T), Q (noisy angles) and fist-like A/E/M/N/S/T (thumb-position measurement). Right-hand scores may be lower when references were recorded with the left hand.
- DTW aligns timing/speed differences. It does not by itself resolve size, position or camera-angle differences; a small Z can be rejected.
- Moving thresholds were tuned on one person's recordings. Hello and Thank You can be confused as one-hand motions near the face. Thank You's hand-shape limit of 0.30 was also selected from development recordings.
- Practice records at about 7fps versus about 17fps on the experiment page, so live scores may be lower than preview scores.
- Signs requiring two hands simultaneously are not currently scored. This is distinct from testing a one-hand sign with the right and left hands.
- Translations are manually prepared and may be incomplete for some lessons.
- Experiment landmarks were recorded by team members and are not representative of all users.

## Team

루즈한 (202314516), 라니아 (202313534) — Department of Computer Science and Engineering, Konkuk University, 4th Year Graduation Project (2026).

# Sign Language Learning and Gesture Recognition Platform

**건국대학교 컴퓨터공학부 졸업프로젝트 결과물**

*Konkuk University, Department of Computer Science and Engineering – Graduation Project Result*

Team: 루즈한 (202314516), 라니아 (202313534). The software is registered here for the Anchor Project (앵커사업) first-year report.

<details>
<summary><b>🇰🇷 한국어 설명 보기 (클릭하여 펼치기) / Korean version (click to expand)</b></summary>

## 수어 학습 및 제스처 인식 플랫폼

웹캠으로 손 동작을 인식해 수어를 배우고 연습할 수 있는 웹 기반 수어 학습 시스템입니다 (건국대학교 졸업프로젝트). 사용자는 참조 이미지/영상으로 수어를 학습한 뒤, 웹캠 앞에서 직접 따라 합니다. 시스템은 MediaPipe로 손 랜드마크를 추출하고 저장된 기준 데이터와 비교하여 **정답** 또는 **다시 시도**로 알려 줍니다.

목표: 수어 학습의 접근성을 높이고 청인과 농인 사이의 의사소통 장벽을 낮추는 것.

### 주요 기능

- **학습 모드** – 수어를 선택하고 참조 이미지나 영상으로 학습합니다.
- **연습 모드** – 웹캠 앞에서 수어를 하면 기준 데이터와 비교하여 점수와 피드백을 줍니다. 통과할 때까지 반복할 수 있습니다.
- **정적 수어 (A–I, K–Y, 숫자 0–9)** – 손가락 관절 각도 10개로 평가합니다. 기준은 5회 촬영의 평균이며 통과 점수는 수어마다 다릅니다. 일부 수어는 손끝 접촉/분리, 손가락 벌림/붙임, 손가락 교차 확인을 추가로 사용합니다 (`static_recognition.py`).
- **움직이는 수어 (J, Z, 안녕하세요, 감사합니다)** – 연습 화면에서 약 3초간 손 랜드마크를 녹화하고, 서버가 손끝 한 점의 이동 경로를 DTW(동적 시간 정합)로 기준 경로와 비교합니다. 손 모양과 동작 크기도 함께 확인합니다 (`moving_signs.py`).
- **UI 언어** – 한국어 / English / Bahasa Melayu (헤더의 KO / EN / MS 버튼), 밝은/어두운 테마.
- **카테고리** – `ASL · 지문자`(A–Z), `ASL · 숫자`(0–9), `ASL · 인사`.
- **관리자 페이지** – 수어(레슨)와 카테고리 추가, 수정, 삭제.

### 기술 스택

Python, Flask, MediaPipe Hands, OpenCV, MySQL, HTML/JS 프런트엔드.

### 실행 방법

Python 3.11을 권장합니다.

```bash
python -m venv venv
source venv/Scripts/activate      # Windows (Git Bash)
# PowerShell: venv\Scripts\Activate.ps1   (오류가 나면 먼저: Set-ExecutionPolicy -Scope Process Bypass)
# cmd.exe:    venv\Scripts\activate.bat
pip install -r requirements.txt
```

1. MySQL에서 `db.sql`을 실행합니다. `sueo_platform` 데이터베이스와 테이블이 함께 만들어집니다 (`mysql -u root -p < db.sql` 또는 MySQL Workbench에서 파일 실행. Windows에서 `mysql` 명령이 없다고 나오면 Workbench를 사용하세요).
2. `config.example.py`를 `config.py`로 복사하고 5줄(`MYSQL_HOST`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DB`, `SECRET_KEY`)을 모두 채웁니다 (`config.py`는 커밋하지 않습니다).
3. 레슨 불러오기 (앱을 먼저 종료하세요. 첫 명령은 미리보기입니다):
   ```bash
   python tools/lesson_transfer.py import --files shared_lessons/*.json
   python tools/lesson_transfer.py import --files shared_lessons/*.json --apply
   ```
4. 실행: `python app.py` 후 `http://127.0.0.1:5000` 또는 `http://localhost:5000`으로 접속합니다 (IP 주소로 접속하면 Chrome이 웹캠을 막습니다).

### 데모 계정 (`db.sql`이 생성, 데모 전용)

| 역할 | 로그인(이메일) | 비밀번호 |
|---|---|---|
| 관리자 | `admin@sueo.com` | `test1234` |
| 학습자 | `ruzhan@email.com` 또는 `rania@email.com` | `test1234` |

로그인 화면에서 **학습자** 또는 **관리자**를 먼저 선택하세요. 회원가입으로 만든 계정은 항상 학습자입니다.

### 새 수어 추가, 레슨 공유, 테스트

자세한 명령어는 아래 영어 본문의 *Adding a new sign*, *Adding a moving sign*, *Sharing lessons between laptops*, *Tests* 항목과 같습니다.

### 알려진 한계

- 결과는 소규모 개발 데이터로 얻은 것이며, 기준값은 잠정적입니다. 더 많은 사람과 양손으로 추가 검증이 필요합니다.
- 움직이는 수어의 기준값은 한 사람의 녹화 데이터로 조정했습니다. 안녕하세요와 감사합니다는 둘 다 얼굴 근처에서 하는 한 손 동작이라 서로 혼동될 수 있습니다.
- 연습 화면은 초당 약 7프레임으로 녹화하여 실험 화면(약 17프레임)보다 점수가 낮게 나올 수 있습니다.
- N(M, T와 혼동), Q(각도 오차가 큼), 주먹 모양 수어(A, E, M, N, S, T)는 인식이 상대적으로 약합니다.
- 말레이어 UI 문구는 팀이 직접 작성했으며 원어민 검수를 거치지 않았습니다.
- 양손 수어는 현재 점수화하지 않습니다.

### 팀

루즈한 (202314516), 라니아 (202313534) – 건국대학교 컴퓨터공학부 (졸업프로젝트, 2026).

</details>

A web-based sign language learning system (Konkuk University final-year project). Users learn signs from reference images/videos, then practise in front of a webcam. The system extracts hand landmarks with MediaPipe, compares them with stored reference data, and replies **correct** or **try again**.

Goal: make sign language learning more accessible and ease communication between hearing and deaf people.

## Features

- **Learning mode** – choose a sign and study it from its reference image or video.
- **Exercise mode** – sign in front of the webcam; the app scores your hand shape against the reference and gives feedback. Repeat until it passes.
- **Static signs (A–I, K–Y and the numbers)** – scored from 10 finger-joint angles. The reference is the mean of 5 captures, and the pass threshold is set per sign. Many signs add a second check on top of the angles: fingertip contact or separation (F, O, S, T, X, N, P, Q), finger spread or togetherness (W, V, U), and finger crossing (R, U). Details are in `static_recognition.py`.
- **Moving signs (J, Z, 안녕하세요 "Hello" and 감사합니다 "Thank you")** – the practice page records about 3 seconds of hand landmarks, and the server compares the path of one fingertip (pinky for J, index finger for Z, middle finger for the two greetings) with recorded reference paths using Dynamic Time Warping (DTW), plus a hand-shape and movement-size check (`moving_signs.py`).
- **Previous / Next buttons** on the learn and practice pages follow the order of the category list.
- **Admin page** – add, update and delete lessons and categories.
- **UI languages:** Korean, English and Malay, switched from the header (KO / EN / MS), with a light and a dark theme. Lesson text is stored in the database as `[KO]`, `[EN]` and `[MS]` sections and shown in the selected language.
- **Categories:** `ASL · 지문자` (fingerspelling A–Z), `ASL · 숫자` (numbers 0–9) and `ASL · 인사` (greetings).

## Tech stack

Python, Flask, MediaPipe Hands, OpenCV, MySQL, plain HTML/JS frontend.

## Setup

1. Install Python 3.11 (recommended), clone the repo and create a virtual environment:
   ```bash
   python -m venv venv
   source venv/Scripts/activate      # Windows (Git Bash); on macOS/Linux: source venv/bin/activate
   # PowerShell: venv\Scripts\Activate.ps1   (if blocked, first run: Set-ExecutionPolicy -Scope Process Bypass)
   # cmd.exe:    venv\Scripts\activate.bat
   pip install -r requirements.txt
   ```
   Versions are pinned (`opencv-contrib-python==4.11.0.86`, `mediapipe==0.10.21`, `numpy<2`, which installs 1.26.x). Please do not upgrade them.
2. Run `db.sql` in MySQL. It creates the `sueo_platform` database and its tables: `mysql -u root -p < db.sql`, or open the file in MySQL Workbench. On Windows, if `mysql` is not recognised, use Workbench.
3. Copy `config.example.py` to `config.py` and fill in all five lines (`MYSQL_HOST`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DB`, `SECRET_KEY`). Do not commit `config.py`.
4. Run the app and open `http://127.0.0.1:5000` (or `http://localhost:5000`). Opening it through a LAN IP address makes Chrome block the webcam:
   ```bash
   python app.py
   ```
   **Restart the app after every branch switch or change to `recognition/static_profiles.json`**, otherwise an old process may keep serving the old scoring.
5. A new database has no lessons. Load the shared lessons (stop the app first; the first command is only a preview):
   ```bash
   python tools/lesson_transfer.py import --files shared_lessons/*.json
   python tools/lesson_transfer.py import --files shared_lessons/*.json --apply
   ```
   This creates the categories, lessons, demo images and videos, and the static-sign profiles for your own database. Moving-sign profiles are read from `recognition/moving_profiles.json`.

## Demo accounts

`db.sql` creates these accounts for local testing. The shared password is for demos only; change it before any real deployment.

| Role | Login (email) | Password |
|---|---|---|
| Admin | `admin@sueo.com` | `test1234` |
| Learner | `ruzhan@email.com` or `rania@email.com` | `test1234` |

On the login page choose **Learner** or **Admin** before signing in. New accounts created from the register page are always learners.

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
| `tools/delete_category_lessons.py` | Deletes all lessons in one category, with a backup (preview by default) |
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

Moving signs (J, Z, 안녕하세요, 감사합니다) use `moving_signs.py`. The lesson must be named exactly like the sign (`J`, `Z`, `안녕하세요`, `감사합니다`).

1. Open `static/dtw_experiment.html`, set the sign name, record a reference and 5 or more correct attempts, then 4 or more wrong attempts that have real motion (a wave, a straight swipe, a different shape). Export the JSON.
2. Preview, then write the profile. Use **one** export file (the page keeps adding to the same export; passing a copy of the same file counts every recording twice). For signs other than J and Z, give the tracked fingertip with `--tip` (for example `--tip 12`):
   ```bash
   python tools/make_moving_profile.py --sign Z --files path/to/Z_dtw_experiment.json
   python tools/make_moving_profile.py --sign Z --files path/to/Z_dtw_experiment.json --apply
   ```
   Do the motion slowly (about 1 second) and keep the hand in view; very fast motions are rejected as "no clear motion". The preview prints whether correct and wrong recordings separate; read it before using `--apply`.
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
- Every letter A–Z has a profile (A–M by 라니아, N–Z by 루즈한), but the weakest are N (can be confused with M and T), Q (angles are noisy; it relies on a thumb-distance check), and the fist-like signs (A, E, M, N, S, T), where the thumb position is hard to measure.
- Right-hand attempts often score lower than left-hand ones when the reference was recorded with the left hand.
- Moving-sign thresholds were tuned on one person's recordings. Hello and Thank you are both one-hand motions near the face, and Thank you also uses a hand-set hand-shape limit (0.30) chosen from the recordings. Practice records at about 7 frames per second against about 17 on the experiment page, so live scores can be lower than the profile preview.
- The Malay interface text was written by the team and has not been reviewed by a native speaker. Lesson descriptions are only translated where the database holds `[KO]`, `[EN]` and `[MS]` sections.
- `recognition/static_profiles.json` is local to each laptop (it is keyed by local lesson ID); other laptops recreate their profiles with the lesson import.
- The experiment recordings contain camera hand landmarks of the team members only.

## Team

루즈한 (202314516) and 라니아 (202313534), Department of Computer Science and Engineering, Konkuk University (graduation project, 2026).

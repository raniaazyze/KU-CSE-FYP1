[한국어](README.md) | [English](README.en.md)

# 수어 학습 및 제스처 인식 플랫폼

**건국대학교 컴퓨터공학부 졸업프로젝트 결과물**

지도 교수님 : 문창주 교수님

7조 팀원: 루즈한(202314516), 라니아(202313534)

웹캠으로 수어를 배우고 연습하는 웹 기반 플랫폼입니다. 사용자는 참조 사진이나 영상으로 수어를 익힌 후 카메라 앞에서 수어를 합니다. 이 시스템은 MediaPipe로 손 랜드마크를 추출하고 참조 데이터와 비교하여 점수와 통과 여부를 제공합니다.

현재 레슨은 미국 수어(ASL) 알파벳 26개, 숫자 0–9, 인사 표현 두 개로 구성됩니다. 인터페이스는 한국어, 영어, 말레이어를 지원하며 인터페이스 언어를 변경해도 학습하는 수어 자체가 바뀌지는 않습니다.

이 플랫폼은 사용자가 자신의 속도에 맞춰 학습할 수 있는 레슨과 웹캠 기반 연습을 제공하여 수어 학습의 접근성과 편의성을 높이는 것을 목표로 합니다.

## 주요 기능

- **학습:** 시범 사진·영상과 설명을 확인합니다.
- **연습:** 웹캠 입력을 채점하고 피드백을 제공합니다.
- **정적 수어:** A–I, K–Y와 숫자 0–9를 손가락 관절 각도 10개로 비교합니다. 대부분 참조 5회의 평균을 사용하며, 숫자 1은 단일 참조를 사용합니다. 통과 기준과 추가 조건은 수어별 프로필에 설정됩니다.
- **추가 자세 검사:** 필요한 수어에 손끝 접촉·분리, 손가락 간격, 교차 여부 등의 조건을 적용합니다 (`static_recognition.py`).
- **움직이는 수어:** J, Z, 안녕하세요, 감사합니다는 약 3초간 기록한 손끝 경로를 DTW로 비교합니다. J는 새끼손가락, Z는 검지, 인사 표현은 중지 끝을 추적하며 손 모양과 동작 크기도 확인합니다 (`moving_signs.py`).
- **진행도:** 연습 결과를 데이터베이스에 저장하고 다시 로그인한 후에도 확인합니다.
- **화면:** KO / EN / MS 언어 선택, 밝은·어두운 테마, 레슨 목록 순서에 따른 이전·다음 이동을 제공합니다.
- **레슨 설명:** `[KO]`, `[EN]`, `[MS]` 구역이 있는 설명은 선택한 언어로 표시합니다. 자동 번역 기능은 아닙니다. 기존 일부 설명에는 프런트엔드의 저장된 번역도 사용됩니다.
- **관리자:** 레슨·카테고리를 추가·수정·삭제하고 시범 미디어를 업로드합니다.

기본 가져오기 후 카테고리는 `ASL · 지문자`, `ASL · 숫자`, `ASL · 인사`입니다.

## 기술 스택 및 준비 사항

- Python **3.11**: 아래 설치 명령은 이 버전을 명시적으로 선택합니다.
- Git: 저장소 복제에 필요합니다. 비공개 저장소는 GitHub 접근 권한이 필요합니다.
- MySQL Server: 설치 후 실행 중이어야 하며 데이터베이스 생성 권한이 있는 계정이 필요합니다. Workbench만 설치하는 것으로 서버 설치가 대체되지는 않습니다.
- 웹캠과 브라우저, 인터넷 연결: 의존성 설치와 브라우저 외부 리소스 로딩에 필요합니다.
- 백엔드: Flask, PyMySQL, MediaPipe Hands, OpenCV. 프런트엔드: HTML/JavaScript.

macOS의 새 가상환경에서 의존성 설치와 주요 앱 흐름을 확인했습니다. 이 확인은 Windows 전체 설치 검증을 대신하지 않습니다.

## 설치 및 실행

### 1. 리포조터리 복제

터미널에서 실행합니다. VS Code의 터미널도 사용할 수 있습니다.

```bash
git clone https://github.com/raniaazyze/KU-CSE-FYP1.git
cd KU-CSE-FYP1
```

### 2. 가상환경 생성 및 의존성 설치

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

PowerShell에서 활성화가 차단되면 현재 터미널에만 적용되는 다음 명령을 실행한 후 활성화를 다시 시도합니다.

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\venv\Scripts\Activate.ps1
```

Windows Git Bash를 쓰는 경우 생성 후 `source venv/Scripts/activate`로, 명령 프롬프트(cmd.exe)에서는 `venv\Scripts\activate.bat`로 활성화합니다.

**활성화 후 모든 운영체제에서:**

```bash
python --version
python -m pip install -r requirements.txt
python -m pip check
```

`python --version`은 3.11.x여야 합니다. 검사 성공 시 `No broken requirements found.`가 표시됩니다. 저장소의 의존성 버전을 임의로 업그레이드하지 마세요.

제공된 `requirements.txt`로 의존성을 설치하세요. 새 macOS 환경에서 설치를 확인한 `bcrypt==5.0.0`과 `sentencepiece==0.2.2`가 포함되어 있습니다.

### 3. 데이터베이스 초기화

`db.sql`은 `sueo_platform` 데이터베이스, 테이블과 데모 계정을 생성합니다. 현재 버전은 예전 샘플 레슨이나 카테고리를 넣지 않습니다.

**새 설치용입니다. 기존 데이터베이스에 다시 실행하지 마세요.** 이미 같은 이름의 데이터베이스가 있다면 기존 데이터를 보존하고 별도 데이터베이스를 사용하세요. SQL 파일의 데이터베이스 생성·선택 이름과 `config.py`의 `MYSQL_DB`가 같아야 합니다.

**macOS/Linux 또는 Windows Git Bash/cmd.exe:**

```bash
mysql --default-character-set=utf8mb4 -u root -p < db.sql
```

MySQL 비밀번호를 입력합니다. 입력한 문자는 화면에 표시되지 않습니다.

**Windows PowerShell 또는 `mysql` 명령을 찾지 못하는 경우:** MySQL Workbench에서 로컬 서버에 연결하고 `File → Open SQL Script`로 `db.sql`을 열어 전체 스크립트를 실행합니다. 위의 `<` 리디렉션 명령은 PowerShell에서 그대로 사용하지 마세요.

서버나 SQL 가져오기에서 오류가 나면 먼저 해결한 후 다음 단계로 진행합니다.

### 4. 로컬 설정 파일 작성

`config.example.py`를 `config.py`로 복사합니다.

**macOS/Linux 또는 Windows Git Bash:**

```bash
cp config.example.py config.py
```

**Windows PowerShell:**

```powershell
Copy-Item config.example.py config.py
```

편집기로 `config.py`를 열고 다음 값을 입력합니다.

| 항목 | 설정 내용 |
|---|---|
| `MYSQL_HOST` | 로컬 서버는 보통 `localhost` |
| `MYSQL_USER` | MySQL 계정 이름 |
| `MYSQL_PASSWORD` | 해당 MySQL 계정의 비밀번호 |
| `MYSQL_DB` | 위에서 만든 데이터베이스 이름. 기본값: `sueo_platform` |
| `SECRET_KEY` | 아래 명령으로 생성한 임의 문자열 |

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

생성한 문자열을 `SECRET_KEY`의 따옴표 사이에 넣습니다. **`config.py`와 실제 비밀번호·비밀 키는 커밋하지 마세요.**

### 5. 레슨 가져오기

앱이 실행 중이라면 먼저 `Control + C`로 종료합니다. 아래 첫 명령은 미리보기이고, 두 번째 명령이 실제 반영입니다.

```bash
python tools/lesson_transfer.py import --files "shared_lessons/*.json"
python tools/lesson_transfer.py import --files "shared_lessons/*.json" --apply
```

기본 가져오기는 카테고리 3개와 레슨 38개(알파벳 26개, 숫자 10개, 인사 2개)를 만듭니다. 시범 미디어와 데이터베이스 ID에 맞는 정적 인식 프로필도 가져옵니다. 동적 인식 프로필은 `recognition/moving_profiles.json`에서 읽습니다. 다른 컴퓨터의 사용자 진행도는 가져오지 않습니다.

`--category-name`은 기존 카테고리에 명시적으로 합칠 때 쓰는 옵션이며 새 설치에는 필요하지 않습니다. 가져오기 전에 미리보기의 카테고리와 레슨 이름을 확인하세요.

### 6. 앱 실행 및 확인

```bash
python app.py
```

브라우저에서 http://127.0.0.1:5000 또는 http://localhost:5000 을 엽니다. 카메라 권한을 허용하세요. HTTPS 없는 LAN IP 주소로 접속하면 브라우저가 카메라 접근을 차단할 수 있습니다.

다음 항목을 확인합니다.

- 학습자·관리자 로그인
- 카테고리 3개와 레슨 수 26 / 10 / 2, 예전 밥 레슨이 없는지 확인
- 시범 이미지·영상 및 KO / EN / MS 설명
- 정적 수어와 움직이는 수어의 연습 및 결과 표시
- 통과 기록의 진행도 반영과 재로그인 후 유지

새 계정은 진행도가 0에서 시작합니다. 설치 확인은 모든 수어의 정확도를 보장하는 성능 검증과는 다릅니다.

브랜치 변경이나 인식 프로필 변경·가져오기 후에는 서버를 재시작하세요. 종료는 `Control + C`입니다.

## 데모 계정

`db.sql`로 생성하는 로컬 시연용 계정입니다. 실제 서비스에 사용하기 전 비밀번호를 변경하세요.

| 역할 | 이메일 | 비밀번호 |
|---|---|---|
| 관리자 | `admin@sueo.com` | `test1234` |
| 학습자 | `ruzhan@email.com` 또는 `rania@email.com` | `test1234` |

로그인 전 학습자 또는 관리자를 선택하세요. 회원가입으로 생성한 계정은 학습자입니다.

## 프로젝트 구조

| 경로 | 역할 |
|---|---|
| `app.py` | Flask 서버와 API |
| `sign_language_platform_v2.html`, `static/` | 화면 및 실험 페이지 |
| `gesture_utils.py` | 랜드마크 검증, 관절 각도 및 비교 기능 |
| `static_recognition.py` | 프로필 기반 정적 수어 채점 |
| `moving_signs.py` | J, Z, 인사 표현의 동적 수어 채점 |
| `recognition/static_profiles.json` | 로컬 레슨 ID로 연결된 정적 프로필. 가져오기 후 컴퓨터별로 생성·갱신하며 로컬 매핑을 공유 커밋에 포함하지 않음 |
| `recognition/moving_profiles.json` | 수어 이름으로 연결된 공유 동적 프로필 |
| `tools/make_profile.py` | 정적 실험 JSON으로 프로필 생성 |
| `tools/make_moving_profile.py` | 움직임 실험 JSON으로 프로필 생성 |
| `tools/lesson_transfer.py` | 레슨·참조·프로필·미디어 내보내기 및 가져오기 |
| `tools/check_lessons.py`, `tools/check_categories.py` | 로컬 레슨·카테고리 ID 확인 |
| `tools/delete_category_lessons.py` | 미리보기·백업 후 카테고리의 레슨 삭제. 카테고리 자체 삭제는 `--drop-category` 사용 |
| `shared_lessons/` | Git으로 공유하는 레슨 JSON 및 미디어 |
| `test_*.py` | 자동화 테스트 |
| `experiments/data` | 실험 기록. 새 대용량 기록은 로컬 보관 |
| `gesture_data/`, `capture_landmark.py`, `upload_gestures.py` | 이전 참조 데이터 도구 |
| `scratch/` | 앱에 포함되지 않는 로컬 실험 폴더 |

## 새 정적 수어 추가

개선된 채점은 활성화된 정적 프로필이 있는 레슨에만 적용됩니다. 프로필이 없으면 기존 좌표 비교 방식으로 돌아갑니다.

앱을 실행한 상태에서 브라우저로 http://127.0.0.1:5000/static/reference_experiment_multi.html 에 접속합니다.

1. 관리자 화면에서 레슨을 추가하고 카메라로 기본 참조를 저장합니다.
2. `static/reference_experiment_multi.html`에서 참조 5회와 별도의 올바른·잘못된 자세를 촬영하고 JSON을 내보냅니다.
3. 프로필을 미리 확인한 후 반영합니다.

```bash
python tools/make_profile.py path/to/lesson-XX_experiment.json
python tools/make_profile.py path/to/lesson-XX_experiment.json --apply
```

추가 옵션 예시는 `--tip-contact thumb-index`, `--tip-apart thumb-middle`, `--spread-check`, `--together-check`, `--cross-check crossed`입니다. 전체 옵션은 `python tools/make_profile.py --help`로 확인합니다. 반영 후 서버를 재시작하고 새 입력으로 올바른 자세와 유사한 오답을 양손에서 평가합니다. 조정에 사용한 기록의 재평가와 새로운 입력의 평가는 구분하여 기록합니다.

## 새 움직이는 수어 추가

레슨 이름은 동적 프로필의 수어 이름과 정확히 같아야 합니다. 현재 이름은 `J`, `Z`, `안녕하세요`, `감사합니다`입니다.

1. `static/dtw_experiment.html`에서 수어 이름을 설정하고 참조 동작, 올바른 시도 5회 이상, 실제 움직임이 있는 오답 4회 이상을 촬영합니다.
2. JSON을 내보내고 하나의 누적 파일만 사용합니다. 같은 기록이 들어 있는 복사본을 함께 입력하면 중복 집계됩니다.
3. 다음과 같이 미리보기 후 반영합니다.

```bash
python tools/make_moving_profile.py --sign Z --files path/to/Z_dtw_experiment.json
python tools/make_moving_profile.py --sign Z --files path/to/Z_dtw_experiment.json --apply
```

J·Z 외 수어에는 추적 손끝을 `--tip`으로 지정합니다. 예: 중지는 `--tip 12`입니다. 손을 화면 안에 유지하고 약 1초에 걸쳐 천천히 움직입니다. 매우 빠른 동작은 명확한 움직임이 없다고 판정될 수 있습니다. 미리보기에서 정답·오답 분리 결과를 확인하세요.

반영 후 서버를 재시작합니다. 연습 화면에서는 카운트다운 후 약 3초간 녹화하여 동작을 채점합니다.

## 컴퓨터 간 레슨 공유

Git은 데이터베이스 행을 복사하지 않습니다. 레슨을 만든 컴퓨터에서 로컬 레슨 ID를 확인하고 내보냅니다. 아래 `23`은 예시입니다.

```bash
python tools/lesson_transfer.py export --lesson-ids 23 --language ASL
git add shared_lessons/
git commit -m "Share lesson export"
```

원격 변경을 가져와 충돌을 해결한 후 푸시합니다. `config.py`, 로컬 프로필 매핑, 가상환경, 개인 실험 기록은 함께 커밋하지 않습니다. 동적 인식 설정을 변경했다면 `recognition/moving_profiles.json`도 별도로 검토하여 공유해야 합니다.

받는 컴퓨터에서는 `git pull` 후 앱을 종료하고 다음을 실행합니다. `EXPORTED_FILE.json`은 실제 파일명으로 바꾸세요.

```bash
python tools/lesson_transfer.py import --files shared_lessons/EXPORTED_FILE.json
python tools/lesson_transfer.py import --files shared_lessons/EXPORTED_FILE.json --apply
```

기본 가져오기는 언어 접두사(예: `ASL · 지문자`)로 카테고리를 구분합니다. 기존의 접두사 없는 카테고리에 합칠 때는 같은 수어 언어의 레슨만 묶어 `--category-name 지문자`와 같이 명시합니다. 그렇지 않으면 비슷한 이름의 카테고리가 추가될 수 있습니다. SQL 초기화 파일의 수정은 기존 데이터베이스를 자동으로 정리하지 않습니다.

## 자동화 테스트

```bash
python -m unittest test_lesson_transfer_moving test_moving_signs test_dtw_sequences test_tip_contact test_finger_cross
```

카메라 인식·미디어 표시·진행도 저장은 위의 실제 앱 확인도 함께 수행하세요.

## 알려진 한계

- 평가 자료는 소규모 개발 데이터입니다. 통과 기준은 잠정적이며 여러 사용자와 양손에서 추가 검증이 필요합니다.
- 올바른 자세도 조명, 카메라·손의 각도, 손가락 가림이나 랜드마크 추정 오류로 거부될 수 있습니다. 비슷한 오답이 통과하는 경우도 있습니다.
- 정적 수어 중 N(M·T와 혼동), Q(각도 추정 오차), 주먹 모양 수어 A·E·M·N·S·T(엄지 위치 측정)가 상대적으로 약합니다. 왼손 참조를 사용하는 경우 오른손 점수가 낮아질 수 있습니다.
- DTW는 시간에 따른 속도 차이를 정렬합니다. 그것만으로 크기·위치·카메라 각도 차이가 해결되지는 않으며, 특히 작은 Z 동작이 거부될 수 있습니다.
- 동적 기준은 한 사람의 기록으로 조정했습니다. Hello와 Thank You는 얼굴 근처의 한 손 동작이어서 혼동될 수 있습니다. Thank You의 손 모양 한계 0.30도 개발 기록을 보고 정한 값입니다.
- 연습 녹화는 약 7fps, 실험 페이지는 약 17fps로 기록되어 실제 연습 점수가 미리보기보다 낮아질 수 있습니다.
- 현재 두 손을 동시에 사용하는 수어는 채점하지 않습니다. 한 손 수어를 오른손·왼손으로 평가하는 것과는 다른 제한입니다.
- 번역은 수동으로 작성했으며 일부 레슨에는 번역이 완전하게 제공되지 않을 수 있습니다.
- 실험 랜드마크는 팀원의 촬영 자료이며 다양한 사용자 전체를 대표하지 않습니다.

## 팀

루즈한(202314516), 라니아(202313534) — 건국대학교 컴퓨터공학부, 4학년 졸업프로젝트(2026).

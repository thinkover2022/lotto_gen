# LottoGen

로또 당첨번호 이력을 자동으로 수집하고, 출현 빈도 기반 가중치를 적용하여 새로운 번호를 생성한 뒤 이메일로 발송하는 자동화 도구입니다.

## 실행 흐름

```
데이터 다운로드 → 데이터 가공/분석 → 번호 생성 → 이메일 발송
```

## 의존성

| 패키지 | 용도 |
|---|---|
| pandas | 엑셀 데이터 로딩 및 가공 |
| openpyxl | 엑셀 파일 읽기 엔진 |
| selenium | 브라우저 자동화 (데이터 다운로드) |
| webdriver-manager | ChromeDriver 자동 설치/관리 |

## 모듈별 상세 분석

---

### `main.py` - 메인 실행 모듈

#### `main()`
프로그램의 전체 파이프라인을 4단계로 순차 실행합니다.

| 단계 | 동작 |
|---|---|
| Step 1 | `LottoDownloader`로 동행복권 사이트에서 당첨 이력 엑셀 다운로드 |
| Step 2 | `LottoProcessor`로 엑셀 데이터 가공, 중복 회차 탐지, 번호별 가중치 산출 |
| Step 3 | `LottoGenerator`로 가중치 기반 추천 번호 5게임 생성 |
| Step 4 | `LottoMailer`로 생성된 번호를 이메일 발송 |

각 단계에서 예외 발생 시 에러 메시지를 출력하고 프로그램을 종료합니다.

---

### `lotto_downloader.py` - 당첨 이력 다운로드 모듈

#### `LottoDownloader` 클래스

Selenium을 이용해 [동행복권](https://dhlottery.co.kr) 사이트에서 전체 회차 당첨번호 엑셀 파일을 다운로드합니다.

| 메서드 | 기능 |
|---|---|
| `__init__(download_dir)` | Chrome 옵션 설정 (다운로드 경로, sandbox 비활성화 등) 및 다운로드 디렉토리 초기화 |
| `start_driver()` | `webdriver-manager`를 통해 ChromeDriver를 자동 설치하고 Chrome 브라우저 인스턴스를 시작 |
| `close_driver()` | 브라우저 인스턴스 종료 |
| `download_excel()` | 동행복권 결과 페이지에 접속하여 1회차~최신 회차 범위를 선택한 후 엑셀 파일을 다운로드. 다운로드 완료를 최대 30초간 대기하며, 완료 시 `lotto_history.xls`로 파일명을 통일 |

---

### `lotto_processor.py` - 데이터 가공/분석 모듈

#### `LottoProcessor` 클래스

다운로드한 엑셀 파일을 분석하여 당첨번호 이력 세트와 번호별 출현 빈도 가중치를 산출합니다.

| 메서드 | 기능 |
|---|---|
| `__init__(file_path)` | 파일 경로 저장, DataFrame/이력 세트/가중치 딕셔너리 초기화 |
| `load_and_process()` | 엑셀 파일 로딩 (`read_excel` 실패 시 `read_html`로 폴백), `보너스` 컬럼 위치를 기준으로 앞 6개 당첨번호 컬럼을 자동 식별하여 추출. 각 회차를 정렬된 튜플로 변환하고, 동일 번호 조합이 나온 중복 회차를 탐지. 1~45 번호 각각의 전체 출현 횟수를 집계하여 가중치 딕셔너리 생성 |
| `get_latest_draw()` | 최신 회차 번호 반환 |
| `get_history_set()` | 전체 당첨번호 조합 세트 반환 (`set of tuples`) |
| `get_weights()` | 번호별 출현 빈도 딕셔너리 반환 (`{번호: 출현횟수}`, 1~45) |

---

### `lotto_generator.py` - 번호 생성 모듈

#### `LottoGenerator` 클래스

과거 출현 빈도 가중치를 반영하여 중복 없는 새로운 로또 번호 조합을 생성합니다.

| 메서드 | 기능 |
|---|---|
| `__init__(history_set, weights)` | 과거 당첨 이력 세트와 번호별 가중치를 저장 |
| `_weighted_sample_no_replacement(k)` | 비복원 가중 추출로 `k`개(기본 6개) 번호를 선택. 하나를 뽑을 때마다 풀에서 제거하여 중복 선택을 방지하고, 결과를 오름차순 정렬된 튜플로 반환 |
| `generate(games, attempts)` | `games`개(기본 5)의 고유한 번호 조합을 생성. 각 조합마다 최대 `attempts`회(기본 100) 시도하며, 과거 당첨 이력 및 이미 생성된 조합과 중복되지 않는 번호만 채택 |
| `get_recommended_numbers(games)` | `generate()`의 래퍼 함수. 추천 번호 조합 리스트를 반환 |

---

### `lotto_mailer.py` - 이메일 발송 모듈

#### `LottoMailer` 클래스

생성된 번호를 Gmail SMTP를 통해 이메일로 발송합니다.

| 메서드 | 기능 |
|---|---|
| `__init__(config_path, log_path)` | `config.ini`에서 발신자/비밀번호/수신자 목록을 읽고, 파일 로거를 설정 (`lotto_mail.log`) |
| `_build_body(games, latest_draw)` | 최신 회차, 생성 날짜, 게임별 번호를 포함한 이메일 본문 텍스트를 구성 |
| `send(games, latest_draw)` | Gmail SMTP(587 포트, STARTTLS)로 접속하여 이메일을 발송하고, 발송 내역을 로그 파일에 기록 |

## 설정 파일

`config.ini` (Git 추적 제외 대상)

```ini
[email]
sender = your_email@gmail.com
password = your_app_password
recipients = recipient1@gmail.com, recipient2@gmail.com
```

## 실행 방법

```bash
python main.py
```

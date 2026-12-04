# Music to Tab

기타 음원에서 편집 가능한 TAB을 만드는 **로컬 실행 프로그램**입니다.
MuScriptor로 음표를 채보하고, 필요할 때 기타 분리 음원에서 연주 주법을 분석합니다.
현재 Docker 실행 대상은 **Windows + NVIDIA GPU + Docker Desktop WSL2**입니다.

## 기능

- **음원 채보:** MP3·WAV·M4A, 최대 100 MiB·5분. 브라우저에서 디코딩한 음원을 MuScriptor Medium에 전달합니다.
- **구성 악기 선택:** 기타 단독·전체 믹스·악기 직접 선택으로 채보 조건을 지정합니다.
- **TAB 생성·운지 정리:** 표준 튜닝 6현 기타에 음표를 배치합니다. 프렛 차이, 줄 간격, 앞뒤 이동 거리와 시간 간격을 고려해 운지를 비교합니다.
- **주법 분석:** HTDemucs `htdemucs_6s`로 기타를 분리하고, MuScriptor 음표의 음높이 변경 구간별로 CRNN을 실행합니다.
- **후보 편집:** 주법 점수가 **70% 이상**인 후보를 자동 적용합니다. 사용자가 다른 후보나 주법 없음으로 변경하고 표시할 기호를 선택할 수 있습니다.
- **연습·수정:** 원본과 TAB 합성음의 재생 비율·속도를 조절하고, 음높이·줄·프렛·시작 시점·길이·주법을 편집합니다.
- **내보내기:** MIDI·악보 JSON 저장, 브라우저 인쇄를 통한 PDF 출력. MIDI에는 편집한 음표를 반영하며 주법 기호는 포함하지 않습니다.
- **한국어·영어:** 초기 언어를 지역·시간대 설정에 따라 선택하고 화면에서 변경할 수 있습니다.

현재 주법 가중치의 분류 대상은 얼터네이트 피킹, 벤딩, 해머링온, 레가토, 팜뮤트,
풀링오프, 슬라이드, 스윕 피킹, 태핑, 비브라토입니다.

## Docker로 실행하기 — Windows + NVIDIA

### 준비

1. NVIDIA 드라이버를 업데이트하고 Docker Desktop을 설치합니다.
2. Docker Desktop에서 **WSL2 백엔드와 Linux 컨테이너 모드**를 사용합니다.
3. [MuScriptor Medium](https://huggingface.co/MuScriptor/muscriptor-medium)의 이용 조건을 확인하고 모델 접근 승인을 받습니다.

CUDA 런타임과 Python 패키지는 이미지에 포함됩니다. Windows에 별도의 Python 환경을 설치할 필요는 없습니다.
Docker 이미지·빌드 캐시·모델을 저장할 충분한 디스크 공간이 필요합니다.
모든 NVIDIA GPU에서의 실행이나 특정 VRAM 용량에서의 처리를 보장하지는 않습니다.

### 최초 설치

PowerShell에서:

```powershell
git clone https://github.com/hadeun/Music-to-TAB.git
cd Music-to-TAB
docker compose build
docker compose run --rm --no-deps --entrypoint hf studio auth login
docker compose up -d
docker compose ps
docker compose logs -f
```

로그인 명령의 숨김 입력창에 Hugging Face 토큰을 입력합니다. 토큰을 소스코드나 Dockerfile에 넣지 마세요.
접근 승인 계정으로 로그인해야 합니다. 토큰과 다운로드한 모델은 로컬 Docker 볼륨에 보관됩니다.
첫 실행과 첫 채보에서는 모델 다운로드가 발생할 수 있습니다. 박자 추정용 보조 모델도 캐시에 저장됩니다.
`docker compose ps`에서 `healthy`가 확인되면 [http://127.0.0.1:4181/](http://127.0.0.1:4181/)을 엽니다.
로그 보기만 끝내려면 Ctrl+C를 누릅니다. `-d`로 시작한 서비스는 계속 실행됩니다.

4181 포트를 다른 프로그램이 사용한다면 시작 전에 변경합니다.

```powershell
$env:MUSIC_TAB_PORT = '4182'
docker compose up -d
```

이 경우 `http://127.0.0.1:4182/`로 접속합니다. 컨테이너를 재생성할 때도 같은 포트 값을 설정하세요.
브라우저 저장소는 주소·포트별로 분리되므로 포트를 바꾸기 전에 필요한 악보를 JSON으로 내보내세요.

### 다시 실행·종료·업데이트

```powershell
# 이미 생성한 컨테이너를 기존 포트 설정으로 시작
docker compose start

# 서비스 종료
docker compose stop

# 소스 업데이트 후 이미지와 컨테이너 갱신
git pull --ff-only
docker compose build
docker compose up -d
```

`docker compose down`은 컨테이너를 제거하지만 모델 볼륨은 유지합니다.
`docker compose down -v`는 모델·로그인 정보·기타 분리 캐시도 삭제하므로 초기화할 때만 사용합니다.
모든 모델을 캐시한 뒤에는 `$env:HF_HUB_OFFLINE = '1'`로 Hugging Face 오프라인 모드를 사용할 수 있습니다.
최초 다운로드가 필요한 환경에서는 이 설정을 사용하지 않습니다.

## Docker 없이 개발 환경에서 실행하기

Windows PowerShell, Node.js 24 이상, Python 3.10과 `uv`를 기준으로 합니다.
저장소 루트에서:

```powershell
cd prototype
uv venv --python 3.10 .venv-muscriptor
$py = '.\.venv-muscriptor\Scripts\python.exe'
uv pip install --python $py --index https://download.pytorch.org/whl/cu128 torch==2.11.0 torchaudio==2.11.0 torchvision==0.26.0
uv pip install --python $py muscriptor==0.4.0 -r techniques/requirements.txt
.\.venv-muscriptor\Scripts\hf.exe auth login
& $py techniques/download_separator.py
```

`prototype/`에서 아래 명령을 각각 별도 터미널에 실행합니다.

```powershell
# 음표 채보
.\.venv-muscriptor\Scripts\muscriptor.exe serve --model medium --device cuda --port 8222

# 기타 분리·주법 분석
$env:TECHNIQUE_DEVICE = 'cuda'
.\.venv-muscriptor\Scripts\python.exe techniques/server.py

# 웹 화면
node muscriptor-server.cjs
```

별도 프런트엔드 빌드는 필요하지 않습니다. `http://127.0.0.1:4181/`에서 사용합니다.
Docker와 직접 실행 환경의 모델 캐시는 별개입니다.

## 처리와 저장 방식

```text
음원 → MuScriptor Medium → 기타 음표·MIDI → 줄·프렛 배치 → TAB
원본 음원 → HTDemucs 6s 기타 스템 → 음높이 구간별 CRNN → 주법 후보 → TAB
```

주법 분석에 MIDI 소리를 입력하는 것은 아닙니다. MIDI에서 얻은 시간·음높이 구간을 기준으로
분리된 기타 오디오의 멜 스펙트로그램을 분석합니다. 기타 분리가 실패하면 원본 믹스를 대신 분석하지 않습니다.

Docker는 웹 서버·MuScriptor·주법 서버를 함께 실행합니다. 웹 포트는 PC의 `127.0.0.1`에만 연결되고,
모델 서버 포트는 컨테이너 내부에서만 사용합니다. 서버 하나가 종료되면 나머지도 함께 종료합니다.

| 저장 위치 | 내용 |
| --- | --- |
| 브라우저 로컬 저장소·IndexedDB | 악보 프로젝트와 원본 재생 음원 |
| Docker `model-cache` 볼륨 | 모델 파일·Hugging Face 로그인 정보·박자 모델 캐시 |
| Docker `guitar-cache` 볼륨 | 기타 분리 오디오와 캐시 정보 |

프로젝트는 생성 후 30일이 지나면 앱을 열 때 정리합니다. 기타 분리 캐시의 수명과는 별개입니다.
필요한 악보와 음원은 별도로 보관하세요.

## 코드 구성과 검증

| 경로 | 역할 |
| --- | --- |
| `Dockerfile`, `compose.yaml`, `docker/` | 로컬 컨테이너 빌드·GPU 연결·서비스 시작 및 상태 확인 |
| `prototype/dist/` | TAB 화면·운지·편집·재생·내보내기 |
| `prototype/muscriptor-server.cjs` | 로컬 웹 서버와 모델 API 연결 |
| `prototype/techniques/server.py` | 주법 분석 요청 처리 |
| `prototype/techniques/guitar_separation.py` | 기타 스템 분리와 캐시 |
| `prototype/techniques/pitch_spans.py` | 추론된 음표의 음높이 변경 구간 계산 |
| `prototype/techniques/tab_pitch_model.py`, `tab_pitch_inference.py` | CRNN 구조·전처리·추론 |
| `prototype/techniques/active-backend.json` | 사용할 주법 가중치 경로 |

브라우저 로직 테스트는 `prototype/`에서 `node --test tests/*.test.cjs`로 실행합니다.
Python 환경에서는 저장소 루트에서 다음을 실행합니다.

```powershell
$py = '.\prototype\.venv-muscriptor\Scripts\python.exe'
& $py -m unittest discover -s prototype/techniques -p 'test_*.py'
& $py -m unittest discover -s docker -p 'test_*.py'
```

Windows WSL2·NVIDIA 환경에서 컨테이너 빌드, CUDA 연산, 모델 캐시 유지, 웹·모델 서버 정상 상태와
생성한 짧은 음원의 채보·MIDI 생성·기타 분리·주법 추론을 확인했습니다.
이 검증은 실제 곡의 채보 정확도나 최대 길이 음원의 처리 속도를 보장하지 않습니다.

## 한계와 문제 해결

- **GPU를 찾지 못함:** Docker Desktop WSL2 설정과 NVIDIA 드라이버를 확인합니다. AMD·Intel·Apple GPU는 이 CUDA 이미지의 지원 대상이 아닙니다.
- **시작 실패·모델 접근 거절:** `docker compose logs`에서 오류를 확인하고 모델 접근 승인과 로그인 계정을 점검합니다.
- **메모리 부족:** 다른 GPU 작업을 종료하고 짧은 음원부터 확인합니다. 기타 분리는 GPU 메모리가 부족하면 CPU로 전환할 수 있습니다.
- **오디오 디코딩 실패:** MP3·WAV·M4A의 브라우저·운영체제 코덱 지원 제약은 Docker로 바뀌지 않습니다.
- 채보 누락, 부정확한 운지·주법이 생길 수 있습니다. 70% 표기 기준은 모델 점수이며 실제 정답률을 뜻하지 않습니다.
- 마디 표시는 선택한 박자표와 고정 120 BPM 기준입니다. 원곡의 템포를 완전히 재현하지 않습니다.
- 벤딩 도착음·복합 주법의 정확한 자동 판별은 보장하지 않습니다. 리드·리듬 분리, TuxGuitar 내보내기, 링크 입력, 계정 동기화는 제공하지 않습니다.

## 모델·학습 데이터 출처

공개본은 추론 코드와 주법 모델 가중치를 제공합니다. 학습 데이터 원본과 학습 실행 코드는 포함하지 않습니다.

- [MuScriptor Medium](https://huggingface.co/MuScriptor/muscriptor-medium): 음표·MIDI 채보 모델. 가중치는 CC BY-NC 4.0과 모델 페이지의 별도 이용 조건을 따릅니다.
- [Demucs](https://github.com/facebookresearch/demucs): 공식 `htdemucs_6s` 기타 분리 모델.
- 주법 가중치의 학습 자료로 고지한 데이터셋: [Guitar Style Dataset](https://github.com/magcil/guitar_style_dataset), [Guitar-TECHS](https://zenodo.org/records/14963133), [EGSet12](https://zenodo.org/records/11406378), [GuitarSet](https://zenodo.org/records/3371780), [EG-IPT](https://zenodo.org/records/15205644).

데이터별 이용 조건과 원저작자 표기는 각 배포처를 확인하세요.
저장소의 `LICENSE`와 `prototype/techniques/DATASET-LICENSE.txt`는 유지합니다.

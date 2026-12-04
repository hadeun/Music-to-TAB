# Windows + NVIDIA 로컬 Docker 실행

웹 화면, Muscriptor Medium, 기타 분리와 주법 분석을 하나의 Linux 컨테이너에서 실행합니다.
Docker Desktop의 **WSL2 / Linux containers** 환경을 대상으로 합니다.
공개 웹서비스·Runpod·Cloudflare 코드나 키는 포함하지 않습니다.

## 준비

- 최신 NVIDIA 드라이버와 WSL2 GPU 지원이 설정된 Windows PC
- Docker Desktop 실행, WSL2 백엔드 활성화 및 Linux 컨테이너 모드
- 충분한 디스크 공간: CUDA 이미지·빌드 캐시·모델 캐시가 수 GB 이상 필요
- Muscriptor Medium 접근 권한이 있는 Hugging Face 계정

VRAM 최소 요구량과 처리 속도는 곡 길이·장비별로 다릅니다. 모든 NVIDIA GPU 지원을
보장하지 않습니다. GPU 드라이버는 Windows에 설치하며 CUDA 런타임은 이미지에 포함됩니다.

## 첫 실행

저장소 루트에서 PowerShell을 열고:

```powershell
docker compose build
docker compose run --rm --no-deps --entrypoint hf studio auth login
docker compose up -d
docker compose ps
docker compose logs -f
```

로그인 명령의 입력창에 토큰을 입력합니다. 토큰은 Docker named volume에 저장되며
Dockerfile, Git, 이미지 레이어에 포함되지 않습니다. 모델 페이지에서 접근 승인을 먼저 받아야 합니다.
처음 시작하면 모델을 내려받으므로 시간이 걸립니다. 상태가 `healthy`가 되면
[http://127.0.0.1:4181/](http://127.0.0.1:4181/)을 엽니다.
첫 다운로드가 오래 걸려 상태가 일시적으로 `unhealthy`여도 로그에서 다운로드 진행을 확인하세요.
첫 채보 시 박자 추정용 보조 모델을 추가로 내려받을 수 있으며, 이 모델도 같은 캐시 볼륨에 보관됩니다.

다른 프로그램이 4181 포트를 사용하고 있다면:

```powershell
$env:MUSIC_TAB_PORT = '4182'
docker compose up -d
```

이 경우 `http://127.0.0.1:4182/`로 접속합니다. 재실행할 때도 동일한 포트 값을 사용하세요.
브라우저 저장소는 포트마다 분리되므로, 기존 프로젝트가 있다면 먼저 JSON으로 내보내세요.

## 평소 실행과 종료

```powershell
docker compose up -d
docker compose stop
```

`docker compose down`은 컨테이너를 제거하지만 모델 캐시는 유지합니다.
`docker compose down -v`는 로그인 정보·모델·분리 캐시까지 삭제하므로 캐시를 초기화할 때만 사용합니다.
악보와 원본 재생 음원은 기존처럼 브라우저 저장소에 보관됩니다.
기타 분리 캐시는 PC의 Docker 볼륨에 별도로 남습니다.

## 구성

| 항목 | 내용 |
| --- | --- |
| 이미지 | `music-to-tab-local:nvidia`, Linux amd64 |
| 실행 계정 | 컨테이너 내부 일반 사용자 `music` |
| 외부 포트 | PC의 `127.0.0.1:4181`만 공개 |
| 모델 서버 | 컨테이너 내부 8222·8224, 호스트에 별도 공개하지 않음 |
| GPU | Compose로 NVIDIA GPU 1개 전달 |
| 모델 캐시 | `model-cache` named volume |
| 기타 분리 캐시 | `guitar-cache` named volume |
| 종료 처리 | 세 서비스 중 하나가 실패하면 전체 컨테이너 종료, 종료 신호를 모두 전달 |

Muscriptor와 주법 분석은 CUDA를 사용합니다. 기타 분리의 GPU 메모리가 부족하면
기존 CPU 전환 처리가 작동할 수 있습니다. 다른 GPU 프로그램과 함께 실행하면
가용 VRAM이 줄어듭니다. 오류가 나면 먼저 `docker compose logs`를 확인하세요.

## 자주 발생하는 문제

- **GPU unavailable:** Docker Desktop WSL2 설정과 NVIDIA 드라이버를 확인합니다.
- **모델 접근 거절:** Hugging Face의 gated 모델 승인 계정과 로그인 토큰을 확인합니다.
- **서비스 즉시 종료:** 모델 초기화·CUDA·포트 오류를 로그에서 확인합니다.
- **기존 Python 실행은 정상인데 컨테이너에서 모델을 못 찾음:** Windows의 모델 캐시와
  Docker 볼륨은 별개이므로, 컨테이너에서도 최초 로그인·다운로드가 필요합니다.
- **모델을 미리 캐시한 PC에서 오프라인 실행:** `$env:HF_HUB_OFFLINE = '1'`을
  설정하고 시작할 수 있습니다. 다운로드가 필요한 최초 실행에는 설정하지 않습니다.
- **오디오 파일 디코딩 실패:** MP3/WAV/M4A의 브라우저 디코딩 제약은 Docker로 바뀌지 않습니다.

공식 안내: [Docker Windows GPU](https://docs.docker.com/desktop/features/gpu/),
[Compose GPU 설정](https://docs.docker.com/compose/how-tos/gpu-support/).

## 이번 환경에서 확인한 범위

Windows WSL2 + RTX 5060 Laptop GPU(8 GB)에서 이미지 빌드, 일반 사용자 실행,
CUDA 12.8 연산, 컨테이너 재생성 후 모델 캐시 유지와 `healthy` 상태를 확인했습니다.
생성한 3초 음원을 실제 API에 입력해 Muscriptor 채보·MIDI 생성과,
그 결과의 음표 구간을 사용한 기타 분리·CRNN 추론이 통과했습니다.
기타 분리 실행 장치도 `cuda`였습니다. 이는 기능 연결 검증이며,
5분 음원의 성능이나 실제 곡의 채보 정확도를 보장하는 결과는 아닙니다.
기존 기능·서버 시작 및 종료 테스트 총 46개도 통과했습니다.

이 PC에서는 기존 4181 포트와 겹치지 않도록 **4182**로 실행했습니다.
이미 생성된 컨테이너는 `docker compose start` / `docker compose stop`으로
포트 설정을 유지하며 시작·종료할 수 있습니다.

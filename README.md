# 합창 악보 플레이어

MusicXML 악보를 브라우저에서 보고, 파트별(소프라노·알토·테너·베이스·피아노)로 소리를 들을 수 있는 정적 웹페이지예요.
서버 프로그램 없이 HTML 파일만으로 돌아가서 GitHub Pages, Netlify, Cloudflare Pages 같은 곳에 그대로 올릴 수 있어요.

## 폴더 구조

```
index.html          플레이어 (이 파일 하나가 앱 전체)
lib/                악보 그리기(OpenSheetMusicDisplay)와 소리(Tone.js) 라이브러리
scores/index.json   곡 목록 (제목, 파일 이름, 템포)
scores/*.musicxml   곡별 악보 파일
tools/              PDF 인식 결과를 MusicXML로 정리하는 스크립트 (웹에는 필요 없음)
.nojekyll           GitHub Pages가 파일을 그대로 쓰게 하는 빈 파일
```

## GitHub Pages에 올리기

1. GitHub에서 새 저장소를 만들고 이 폴더의 내용을 그대로 올려요 (`index.html`이 저장소 맨 위에 있어야 해요).
2. 저장소의 **Settings → Pages**에서 Source를 `Deploy from a branch`, 브랜치를 `main`, 폴더를 `/ (root)`로 정해요.
3. 1~2분 뒤 `https://<아이디>.github.io/<저장소이름>/` 주소로 열려요.

### 저작권 주의 (중요)
- 무료 GitHub 계정의 Pages 사이트는 **저장소를 비공개로 해도 주소를 아는 사람은 누구나 볼 수 있어요.**
- 악보 파일을 사이트에 올리지 않으려면 `scores/` 폴더를 빼고 올리세요. 그러면 첫 화면에서
  "MusicXML 열기" 버튼으로 각자 가진 파일을 열어 쓰게 돼요. 악보 파일(.musicxml)은 단원 단톡방 등으로 따로 나눠 주시면 돼요.
- 로그인한 사람만 보게 하려면 Cloudflare Pages + Cloudflare Access(무료, 이메일 허용 목록) 같은 방식을 쓰면 돼요.

## 내 컴퓨터에서 미리 보기

`index.html`을 더블클릭하면 브라우저 보안 때문에 악보 목록을 못 읽어요. 이 폴더에서 아래 명령을 실행한 뒤
`http://localhost:8000` 을 열어 주세요.

```
python3 -m http.server 8000
```

## 곡 추가하기

1. MusicXML 파일(.musicxml 또는 .xml)을 `scores/`에 넣어요. MuseScore에서 "내보내기 → MusicXML"로 만들 수 있어요.
2. `scores/index.json`에 한 줄을 추가해요.

```json
{"title": "곡 제목", "file": "파일이름.musicxml", "bpm": 96}
```

선택 항목:
- `"tempos": [{"m": 12, "bpm": 110}]` 마디 번호별 템포 변경
- `"roles": ["SA","TB","R","L"]` 위에서부터 각 단이 어떤 파트인지 (SA=소프라노+알토, TB=테너+베이스, S/A/T/B=한 파트, R/L=피아노 오른손/왼손, X=재생 안 함). 없으면 단 개수로 자동 추측해요. 화면의 "단 배치 설정"에서도 바꿀 수 있어요.

## PDF를 MusicXML로 바꾸기

PDF 인식은 브라우저에서 할 수 없어서 따로 해요.
- 가장 쉬운 방법: [Audiveris](https://github.com/Audiveris/audiveris/releases)(무료)를 설치해서 PDF를 열고 MusicXML로 내보내기.
  결과를 MuseScore에서 열어 틀린 음을 고친 뒤 다시 MusicXML로 내보내면 가장 정확해요.
- `tools/sanitize.py`: Audiveris 결과에서 잘못 인식된 반복 괄호·조표·글자를 정리해요.
  `python3 tools/sanitize.py 입력.mxl scores/출력.musicxml "곡 제목" "소프라노·알토,테너·베이스,피아노"`
- `tools/merge.py`, `tools/groups.py`: homr로 쪽마다 인식한 결과를 합창/피아노 단으로 묶어 한 곡으로 합쳐요.

## 라이선스
`lib/`의 OpenSheetMusicDisplay(BSD-3-Clause)와 Tone.js(MIT)는 각 라이선스 파일을 따라요.

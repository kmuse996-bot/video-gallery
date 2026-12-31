# video-gallery 업로드 가이드 (고화질 / 용량 분리)

대상 저장소: `kmuse996-bot/video-gallery`
라이브: https://kmuse996-bot.github.io/video-gallery/

## 왜 Release인가

- GitHub Pages / 저장소 soft limit ≈ **1GB**. 시트→Actions 동기화는 Drive 파일을 `videos/<DriveId>.mp4`로 **저장소에 복사**한다. 원본 1080p를 계속 넣으면 Pages 용량이 금방 찬다.
- **GitHub Release 에셋**은 파일당 최대 약 **2GB**, **Pages/repo 용량에 포함되지 않는다**. 브라우저에서 `<video src="release URL">` 재생이 확인됐다(CORS 없이도 동작, content-type이 octet-stream이어도 Chrome이 재생).
- Google Drive 업로드는 Cursor `UploadFile(connection=google-drive)` 도구로 가능하지만, **지금 이 봇 환경에서는 Drive MCP가 설치만 되어 있고 로그인(`needsAuth`)되지 않았다**. 셸 rclone/서비스계정 업로드도 없다. Drive를 쓰려면 오너가 Drive 커넥터에 로그인한 뒤 **2단계**(도구 업로드 → `drive-register`)를 쓴다.

## 탑(bot)용 한 줄 명령 (권장 · 원본 화질)

```bash
/home/box/reference/gallery-video-upload.sh \
  "/path/to/original.mp4" <id> "<제목>" <비율> <YYYY-MM-DD> "<영문설명>" "<한글설명>"
```

기본 `--mode release`: **재인코딩 없음**(faststart remux만). Release 에셋 + `videos/local.json` + (작은) 포스터 jpg만 커밋. mp4는 저장소에 넣지 않는다.

예:

```bash
/home/box/reference/gallery-video-upload.sh \
  /workspace/video-src/crane-obi-untie-orig.mp4 \
  crane-obi-untie "학 매듭 풀기" 3/2 2026-04-18 \
  "Unfastening a crane-shaped decorative knot." \
  "학 모양 장식 매듭을 푸는 장면."
```

같은 id를 덮어쓸 때: `--replace` 추가.

## 모드

| 모드 | 명령 | 결과 |
|------|------|------|
| **release** (기본) | `--mode release` | 원본 화질 → GitHub Release. Pages 용량 밖. |
| **repo** | `--mode repo` | 예전처럼 CRF 압축 후 `videos/<id>.mp4` 커밋. 용량 빡쁠 때만. |
| **drive-register** | `--mode drive-register --drive-id <ID>` | Drive에 이미 올린 파일 id만 등록. iframe 재생. **시트 I열에 넣지 말 것**(Actions가 repo로 복사함). |

### Drive 2단계 (커넥터 로그인 후)

1. Cursor `UploadFile`로 mp4를 Drive 카메라 폴더(`1u2_waUmtWEUVaM4dWH76ChI8yu4hn4Js`)에 업로드 → file id 확보.
2. 등록만:

```bash
/home/box/reference/gallery-video-upload.sh --mode drive-register --drive-id <FILE_ID> \
  <id> "<제목>" <비율> <YYYY-MM-DD> "<en>" "<ko>"
```

시트에 Drive id를 적으면 Actions가 다시 repo에 복사하므로 **고화질은 시트 I열에 넣지 않는다.**

## JSON 일괄

```bash
/home/box/reference/gallery-video-upload.sh --json /tmp/entry.json
```

```json
{
  "video_path": "/path/to.mp4",
  "id": "my-clip",
  "title": "제목",
  "ratio": "9/16",
  "date": "2026-10-29",
  "en": "...",
  "ko": "...",
  "mode": "release"
}
```

## dry-run / 푸시 끄기

```bash
... --dry-run ...
NO_PUSH=1 ...
```

## id 규칙

소문자·숫자·하이픈만 (`crane-obi-untie`). Drive 동기화 id(긴 문자열)와 섞이지 않게 짧게.

## 기존 시트(Drive) 항목

그대로 유지. Actions가 시트 I열 Drive id → `videos/<id>.mp4` 동기화. 고화질 신규는 **release 또는 drive-register(시트 밖)** 로만 추가.

## 첨부파일 (attachments)

영상과 함께 참고 이미지·파일(시작 이미지, 메모 등)을 올리려면 `--attach <파일경로>`를 필요한 만큼 반복해서 붙인다.
이미지 첨부파일(PNG, JPG/JPEG, GIF, WebP, AVIF, BMP, SVG; 최대 50MB)은 저장소의 `attachments/<id>/`에 커밋되어 GitHub Pages에서 표시·복사된다. 이미지가 아닌 파일, 브라우저에서 지원하지 않는 형식, 50MB를 넘는 이미지는 해당 항목의 GitHub Release(태그 video-<id>)에 에셋으로 올라간다. videos/local.json 항목에는 다음처럼 기록된다.

```json
"attachments": [
  {"name": "원본 파일명.png", "url": "attachments/<id>/att-1-....png", "type": "image/png"}
]
```

```bash
/home/box/reference/gallery-video-upload.sh \
  /path/to/original.mp4 my-clip "제목" 9/16 2026-12-31 "en prompt" "ko prompt" \
  --attach /path/to/start-image.png --attach /path/to/memo.txt
```

- 기존 위치 인자 방식은 그대로 동작한다. `--attach`를 쓰지 않으면 이전과 완전히 같다.
- 기존 id에 첨부를 추가할 때는 `--replace`와 함께 쓴다. `--replace`만 하면 기존 첨부파일은 **유지**된다.
- 기존 첨부파일을 모두 비우려면 `--replace --clear-attachments`.
- `--json entry.json`에서는 `"attachments": ["/path/a.png", "/path/b.txt"]` 로 지정할 수 있다.
- Release 에셋 이름은 ASCII로 정리된다(`att-<n>-<정리된 이름>`). 화면에 보이는 이름은 원본 파일명이다.
- 모든 모드에서 이미지는 저장소에 저장된다. repo / drive-register 모드에서 Release에 올릴 첨부파일이 있으면 video-<id> Release를 만들어(없으면) 거기에 올린다.

사이트 표시: 카드와 크게 보기(뷰어)의 프롬프트 아래에 첨부 이미지 바가 나온다. '첨부 이미지'는 크게 보기, '복사'는 이미지를 클립보드에 복사한다. 그 외 파일은 파일명 다운로드 링크. 첨부가 없는 항목은 이전과 똑같이 보인다.

## 사이트에서 수정하기

사이트의 **⚙ 편집 설정**에서 GitHub fine-grained 토큰(저장소 `video-gallery`만, 권한 Contents: Read and write)을 한 번 넣으면,
크게 보기에 **✎ 수정** 버튼이 생긴다. 제목, 영어/한글 프롬프트, 첨부파일 추가·삭제를 저장할 수 있다.
토큰은 그 브라우저의 localStorage에만 저장되며, **토큰 지우기**로 삭제할 수 있다.

- 저장: GitHub Contents API로 `videos/local.json`을 sha와 함께 갱신한다. 다른 업로드와 겹치면(409/422) 다시 읽어서 다시 적용한다(최대 4회).
- 사이트에서 추가하는 첨부파일은 브라우저에서 Release 업로드 주소(`uploads.github.com`)가 CORS로 막혀 있어, 저장소의 `attachments/<id>/`에 Contents API로 올린다. 그래서 사이트에서 추가한 첨부의 url은 `attachments/...` 상대경로다.
- 첨부 삭제: 목록에서 빼고, Release 에셋이면 `DELETE /releases/assets/{id}`, 저장소 파일이면 Contents API로 삭제한다. 영상 파일(`<id>.mp4`)은 절대 지우지 않는다.

## 영상 삭제

### 사이트에서 삭제
편집 설정에 토큰을 넣으면 크게 보기 화면의 **✎ 수정** 옆과 수정 화면 아래에 **🗑 삭제** 버튼이 나온다.
영상 제목이 표시된 확인 창에서 **삭제**를 누르면 영구 삭제된다. 시트(Drive)에서 가져온 항목은 시트에서 삭제한다.

삭제 순서:
1. GitHub Contents API로 해당 항목을 videos/local.json에서 제거한다(sha 충돌 시 다시 시도).
2. 저장소의 해당 항목 첨부파일, 포스터, 저장소에 들어 있는 해당 영상 파일을 삭제한다.
3. 해당 항목만 사용하는 GitHub Release와 태그를 삭제한다. 다른 항목이 사용 중이면 남겨둔다.
4. Release 삭제가 실패해도 카드는 삭제된 상태로 유지하고, 영상 파일이 Releases에 남아 있다는 알림을 보여준다.

필요한 토큰 권한은 기존 편집과 같은 **Contents: Read and write**다. 변경 사항이 사이트에 반영되기까지 잠시 걸릴 수 있다.

### 명령으로 삭제 (되돌릴 수 없음)
```bash
# 삭제할 대상만 확인
/home/box/reference/gallery-video-upload.sh --delete <id> --dry-run

# 실제 삭제 (추가 확인 없이 바로 삭제됨)
/home/box/reference/gallery-video-upload.sh --delete <id>

# 같은 기능의 별도 스크립트
/home/box/reference/gallery-video-delete.py <id> [--dry-run]
```

- <id>는 videos/local.json에 있는 항목 id다(예: crane-obi-untie).
- 사이트 삭제와 같은 범위로 항목, 첨부파일, 포스터, Release, 태그를 삭제한다.
- NO_PUSH=1이면 로컬 커밋만 하고 Release와 태그는 남겨둔다.
- 시트 항목과 Google Drive 원본은 삭제하지 않는다.
- 종료 코드: 0 성공, 1 삭제 실패, 2 카드는 삭제됐지만 일부 파일·Release 정리 실패.

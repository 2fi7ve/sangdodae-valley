# Sangdodae Valley 웹사이트 설정 안내

Sangdodae Valley를 내 웹사이트로 여는 방법이에요. 처음 한 번만 하면 되고 30분쯤 걸려요.
필요한 계정은 **Google 계정**(Firebase용)과 **GitHub 계정** 두 개예요. 둘 다 무료예요.

---

## 1단계. Firebase 프로젝트 만들기

1. https://console.firebase.google.com 에 Google 계정으로 들어가요.
2. **프로젝트 만들기**를 눌러요. 이름은 `pocketroom`처럼 자유롭게 정해요.
3. Google 애널리틱스는 **사용 안 함**으로 두고 만들어요.

## 2단계. 로그인 켜기

1. 왼쪽 메뉴에서 **빌드 > Authentication**으로 가서 **시작하기**를 눌러요.
2. **로그인 방법** 탭에서 두 가지를 켜요.
   - **Google**: 사용 설정 → 지원 이메일 선택 → 저장
   - **이메일/비밀번호**: 사용 설정 → 저장 (교번 로그인에 필요해요)

## 3단계. 데이터베이스 만들고 웹 앱 연결하기

1. 왼쪽 메뉴 **빌드 > Firestore Database** → **데이터베이스 만들기**
   - 위치: `asia-northeast3 (서울)`
   - **프로덕션 모드**로 시작
2. 만들어지면 **규칙** 탭을 열고, 안에 있는 내용을 지운 뒤 이 폴더의 `firestore.rules` 내용을 붙여 넣고 **게시**를 눌러요.
3. 왼쪽 위 톱니바퀴 **프로젝트 설정**으로 가서, 아래쪽 **내 앱**에서 웹 아이콘 `</>`을 눌러요.
   - 앱 닉네임: `pocketroom` / Firebase Hosting은 체크하지 않아요 → **앱 등록**
4. 화면에 나오는 `firebaseConfig = { ... }` 안의 값 6개를 이 폴더의 `firebase-config.js`에 그대로 옮겨 적어요.
5. 같은 파일의 `ADMIN_EMAILS`에 내 이메일을 적으면, 그 이메일로 로그인할 때 처음 한 번 코인 100,000개를 받아요.

## 4단계. GitHub에 올리고 사이트 열기

1. https://github.com 에서 오른쪽 위 **+ > New repository**를 눌러요.
   - 이름: `pocketroom` / **Public** 선택 → **Create repository**
2. 새 저장소 화면에서 **uploading an existing file**을 눌러요.
3. 이 폴더 안의 파일과 `assets` 폴더를 **전부** 끌어다 놓고 **Commit changes**를 눌러요.
   (`index.html`이 저장소 맨 위에 있어야 해요.)
4. 저장소의 **Settings > Pages**로 가서
   - Source: **Deploy from a branch**
   - Branch: **main** / **/(root)** → **Save**
5. 1~2분 뒤 같은 화면 위쪽에 사이트 주소가 나와요.
   `https://내아이디.github.io/pocketroom/`

## 5단계. 사이트 주소를 Firebase에 등록하기

1. Firebase **Authentication > 설정 > 승인된 도메인**으로 가요.
2. **도메인 추가**를 누르고 `내아이디.github.io`를 넣어요. (뒤의 `/pocketroom`은 빼요.)

이제 사이트 주소를 친구들에게 보내면 누구나 가입하고 방을 꾸밀 수 있어요.

---

## 나중에 수정할 때

- **채팅으로 부탁하기**: Claude 채팅에 GitHub 저장소를 연결해 두면, 수정 내용을 말하는 것만으로 Claude가 코드를 고쳐 저장소에 올려요. 1~2분 뒤 사이트에 반영돼요.
- **직접 올리기**: Claude가 보내 준 파일을 GitHub 저장소 화면에서 **Add file > Upload files**로 같은 이름의 파일 위에 올리면 교체돼요.

사이트를 고쳐도 가입 정보와 방 데이터는 Firebase에 그대로 남아요.

## 알아 두면 좋은 것

- 코인, 산 아이템, 쿠폰 사용 기록은 각자의 브라우저에 저장돼요. 방 모습과 가입 정보는 Firebase에 저장돼서, 같은 계정으로 다른 기기에서 열면 방이 다시 불러와져요.
- 쿠폰 번호는 `index.html` 안에 들어 있어서, 코드를 열어 보는 사람은 알 수 있어요.
- Firebase 무료 요금제(Spark) 안에서 동기·친구끼리 쓰기에 충분해요. 사용자가 아주 많아지면 Firebase 콘솔의 사용량 화면을 확인해 주세요.

## 교번 비밀번호를 잊은 사람이 있을 때

로그인 화면에서 교번을 적고 **비밀번호를 잊었어요**를 누르면, 가입 때 적은 이메일로 재설정 메일이 가요. 이메일 없이 예전에 가입한 교번은 Firebase **Authentication > 사용자**에서 `교번@cadet.sangdodae-valley.app` 계정을 삭제하면 다시 가입할 수 있어요.

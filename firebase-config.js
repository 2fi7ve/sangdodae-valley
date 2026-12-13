// Firebase 콘솔 > 프로젝트 설정 > 내 앱(웹)에 나오는 firebaseConfig 값을 그대로 붙여 넣으세요.
// 이 값들은 공개되어도 괜찮아요. 데이터 보호는 firestore.rules가 맡아요.
export const firebaseConfig = {
  apiKey: "여기에 apiKey",
  authDomain: "여기에 authDomain",
  projectId: "여기에 projectId",
  storageBucket: "여기에 storageBucket",
  messagingSenderId: "여기에 messagingSenderId",
  appId: "여기에 appId",
};

// 이 이메일로 로그인한 사람은 처음 한 번 코인 100,000개를 받아요. (관리자용)
export const ADMIN_EMAILS = ["여기에-내-이메일@gmail.com"];

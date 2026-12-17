// 포켓룸 ↔ Firebase 연결
// 페이지 코드는 이 파일이 만든 작은 db/user 도구만 사용해요.
import { initializeApp } from "https://www.gstatic.com/firebasejs/10.12.2/firebase-app.js";
import {
  getAuth, onAuthStateChanged, GoogleAuthProvider, signInWithPopup,
  signOut, setPersistence, browserLocalPersistence,
  createUserWithEmailAndPassword, signInWithEmailAndPassword,
} from "https://www.gstatic.com/firebasejs/10.12.2/firebase-auth.js";
import {
  initializeFirestore, doc, getDoc, setDoc, deleteDoc, onSnapshot, collection, query, limit, getDocs,
} from "https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js";
import { firebaseConfig, ADMIN_EMAILS } from "./firebase-config.js";

const errBox = document.getElementById("lerr");
if (!firebaseConfig || String(firebaseConfig.apiKey || "").startsWith("여기에")) {
  if (errBox) errBox.textContent = "firebase-config.js 설정이 아직 비어 있어요. 안내서 3단계를 확인해 주세요.";
  throw new Error("firebase-config.js not set");
}

const app = initializeApp(firebaseConfig);
const auth = getAuth(app);
auth.languageCode = "ko"; // Google 로그인 창과 메일을 한국어로
setPersistence(auth, browserLocalPersistence).catch(() => {}); // 한 번 로그인하면 계속 유지
const fs = initializeFirestore(app, { ignoreUndefinedProperties: true }); // 빈 값이 있어도 저장되게

// 스냅샷을 페이지가 쓰는 모양으로 바꿔요.
const wrapDoc = (s) => ({
  id: s.id,
  exists: s.exists(),
  data: () => s.data(),
  metadata: { fromCache: s.metadata.fromCache },
});
const split = (p) => p.split("/");

const db = {
  doc(path) {
    const ref = doc(fs, ...split(path));
    return {
      get: async () => wrapDoc(await getDoc(ref)),
      set: (data) => setDoc(ref, data),
      delete: () => deleteDoc(ref),
      onSnapshot: (next, err) => onSnapshot(ref, (s) => next(wrapDoc(s)), err),
    };
  },
  collection(path) {
    const col = collection(fs, ...split(path));
    return {
      limit: (n) => ({
        get: async () => {
          const q = await getDocs(query(col, limit(n)));
          return { docs: q.docs.map(wrapDoc), metadata: { fromCache: q.metadata.fromCache } };
        },
      }),
    };
  },
};

window.PRAUTH = {
  google: () => signInWithPopup(auth, new GoogleAuthProvider()),
  // 교번 로그인: 교번을 내부용 주소로 바꿔서 써요 (메일은 보내지 않아요)
  cadet: async (id, pw) => {
    const em = id.toLowerCase() + "@cadet.sangdodae-valley.app";
    try {
      return await signInWithEmailAndPassword(auth, em, pw);
    } catch (err) {
      if (err && (err.code === "auth/invalid-credential" || err.code === "auth/user-not-found")) {
        try {
          return await createUserWithEmailAndPassword(auth, em, pw);
        } catch (e2) {
          if (e2 && e2.code === "auth/email-already-in-use") throw err; // 이미 있는 교번 → 비밀번호가 틀린 것
          throw e2;
        }
      }
      throw err;
    }
  },
  out: () => signOut(auth),
};

onAuthStateChanged(auth, (user) => {
  const u = user && {
    id: async () => user.uid,
    isOwner: async () => !!user.email && ADMIN_EMAILS.map((x) => x.toLowerCase()).includes(user.email.toLowerCase()),
    can: async () => true,
  };
  if (window.onPRAuth) window.onPRAuth(user ? { db, u } : null, user);
});

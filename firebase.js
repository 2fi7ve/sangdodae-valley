// 포켓룸 ↔ Firebase 연결
// 페이지 코드는 이 파일이 만든 작은 db/user 도구만 사용해요.
import { initializeApp } from "https://www.gstatic.com/firebasejs/10.12.2/firebase-app.js";
import {
  getAuth, onAuthStateChanged, GoogleAuthProvider, signInWithPopup,
  createUserWithEmailAndPassword, signInWithEmailAndPassword, signOut,
} from "https://www.gstatic.com/firebasejs/10.12.2/firebase-auth.js";
import {
  getFirestore, doc, getDoc, setDoc, deleteDoc, onSnapshot, collection, query, limit, getDocs,
} from "https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js";
import { firebaseConfig, ADMIN_EMAILS } from "./firebase-config.js";

const errBox = document.getElementById("lerr");
if (!firebaseConfig || String(firebaseConfig.apiKey || "").startsWith("여기에")) {
  if (errBox) errBox.textContent = "firebase-config.js 설정이 아직 비어 있어요. 안내서 3단계를 확인해 주세요.";
  throw new Error("firebase-config.js not set");
}

const app = initializeApp(firebaseConfig);
const auth = getAuth(app);
const fs = getFirestore(app);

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
  signUp: (e, p) => createUserWithEmailAndPassword(auth, e, p),
  signIn: (e, p) => signInWithEmailAndPassword(auth, e, p),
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

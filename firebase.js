// 포켓룸 ↔ Firebase 연결
// 페이지 코드는 이 파일이 만든 작은 db/user 도구만 사용해요.
import { initializeApp } from "https://www.gstatic.com/firebasejs/10.12.2/firebase-app.js";
import {
  getAuth, onAuthStateChanged, GoogleAuthProvider, signInWithPopup,
  signOut, setPersistence, browserLocalPersistence,
  createUserWithEmailAndPassword, signInWithEmailAndPassword, sendPasswordResetEmail,
} from "https://www.gstatic.com/firebasejs/10.12.2/firebase-auth.js";
import {
  initializeFirestore, doc, getDoc, setDoc, deleteDoc, onSnapshot, collection, query, limit, getDocs, addDoc, orderBy,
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

// ---------- 커뮤니티: 방명록 · 좋아요 · 선물 · 채팅 ----------
const me = () => auth.currentUser && auth.currentUser.uid;
const rows = (q) => q.docs.map((d) => ({ id: d.id, ...d.data() }));
window.PRCOMM = {
  gbList: async (owner) => rows(await getDocs(query(collection(fs, "rooms", owner, "guestbook"), orderBy("t", "desc"), limit(50)))),
  gbAdd: (owner, name, text) => addDoc(collection(fs, "rooms", owner, "guestbook"), { from: me(), name, text, t: Date.now() }),
  gbDel: (owner, id) => deleteDoc(doc(fs, "rooms", owner, "guestbook", id)),
  likes: async (owner) => {
    const q = await getDocs(query(collection(fs, "rooms", owner, "likes"), limit(1000)));
    return { count: q.size, mine: q.docs.some((d) => d.id === me()) };
  },
  like: (owner, on) => (on ? setDoc(doc(fs, "rooms", owner, "likes", me()), { t: Date.now() }) : deleteDoc(doc(fs, "rooms", owner, "likes", me()))),
  giftSend: (owner, name, item, msg) => addDoc(collection(fs, "rooms", owner, "gifts"), { from: me(), name, item, msg, t: Date.now() }),
  giftList: async () => rows(await getDocs(query(collection(fs, "rooms", me(), "gifts"), orderBy("t", "desc"), limit(50)))),
  giftOpen: (id) => deleteDoc(doc(fs, "rooms", me(), "gifts", id)),
  chatSub: (cb, err) => onSnapshot(query(collection(fs, "chat"), orderBy("t", "desc"), limit(50)), (q) => cb(rows(q).reverse()), err),
  chatSend: (name, text) => addDoc(collection(fs, "chat"), { uid: me(), name, text, t: Date.now() }),
  chatDel: (id) => deleteDoc(doc(fs, "chat", id)),
};

window.PRAUTH = {
  google: () => signInWithPopup(auth, new GoogleAuthProvider()),
  // 교번 로그인: 교번 → 가입 때 적은 이메일을 찾아서 로그인해요. 짝이 없으면 한 번만 이메일을 물어봐요.
  cadet: async (id, pw, email) => {
    const key = id.toLowerCase();
    const ref = doc(fs, "cadets", key);
    let snap = null;
    try { snap = await getDoc(ref); } catch (e) { snap = null; } // 규칙 문제로 못 읽어도 계속 진행
    const ensureMap = async (em, uid) => {
      try {
        const cur = await getDoc(ref);
        if (!cur.exists()) await setDoc(ref, { email: em, uid });
        return false;
      } catch (e) {
        return true; // 짝 저장 실패 (보안 규칙 확인 필요)
      }
    };
    if (snap && snap.exists() && snap.data().email) {
      const cred = await signInWithEmailAndPassword(auth, snap.data().email, pw);
      return { cred };
    }
    // 이메일 없이 먼저 가입했던 교번(예전 방식)
    try {
      return { cred: await signInWithEmailAndPassword(auth, key + "@cadet.sangdodae-valley.app", pw) };
    } catch (err) {
      if (err.code !== "auth/invalid-credential" && err.code !== "auth/user-not-found") throw err;
    }
    if (!email) throw Object.assign(new Error("need email"), { code: "pr/need-email" });
    // 이미 이 이메일로 가입했으면 로그인하고 짝을 다시 저장해요
    try {
      const cred = await signInWithEmailAndPassword(auth, email, pw);
      return { cred, mapFailed: await ensureMap(email, cred.user.uid) };
    } catch (err) {
      if (err.code !== "auth/invalid-credential" && err.code !== "auth/user-not-found") throw err;
    }
    let cred;
    try {
      cred = await createUserWithEmailAndPassword(auth, email, pw);
    } catch (err) {
      if (err.code === "auth/email-already-in-use") throw Object.assign(new Error("wrong pw"), { code: "auth/invalid-credential" });
      throw err;
    }
    return { cred, mapFailed: await ensureMap(email, cred.user.uid) };
  },
  // 비밀번호 찾기: 교번에 등록된 이메일로 재설정 메일을 보내요
  reset: async (id) => {
    const snap = await getDoc(doc(fs, "cadets", id.toLowerCase()));
    if (!snap.exists()) throw Object.assign(new Error("no cadet"), { code: "pr/no-cadet" });
    const em = snap.data().email;
    if (!em) throw Object.assign(new Error("no email"), { code: "pr/no-email" });
    await sendPasswordResetEmail(auth, em);
    return em;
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

// Nơi duy nhất gọi backend. Các trang chỉ dùng: api("/api/products"), api("/api/cart/items", { method: "POST", body: {...} })

// Mở bằng Live Server của VS Code (cổng 5500) thì backend nằm ở cổng 8000, còn lại thì chung một địa chỉ
export const API_BASE = location.port === "5500" ? `${location.protocol}//${location.hostname}:8000` : "";

export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

// ---------- Phiên của khách vãng lai ----------
const SESSION_KEY = "fh_session";

function newSession() {
  // crypto.randomUUID chỉ có trên localhost hoặc HTTPS nên dùng getRandomValues cho chắc
  const bytes = crypto.getRandomValues(new Uint8Array(16));
  const id = [...bytes].map((b) => b.toString(16).padStart(2, "0")).join("");
  localStorage.setItem(SESSION_KEY, id);
  return id;
}

export const sessionId = () => localStorage.getItem(SESSION_KEY) || newSession();
export const randomKey = () => [...crypto.getRandomValues(new Uint8Array(16))].map((b) => b.toString(16).padStart(2, "0")).join("");

// ---------- Đăng nhập ----------
// Access token nằm trong sessionStorage. Refresh token nằm trong cookie HttpOnly, JavaScript không đọc được
const LOGGED_IN = "fh_logged_in";

export const currentUser = () => JSON.parse(sessionStorage.getItem("fh_user") || "null");

export function saveLogin(result) {
  sessionStorage.setItem("fh_token", result.access_token);
  sessionStorage.setItem("fh_user", JSON.stringify(result.user));
  localStorage.setItem(LOGGED_IN, "1");
}

export const updateUser = (user) => sessionStorage.setItem("fh_user", JSON.stringify(user));

function forgetLogin() {
  sessionStorage.removeItem("fh_token");
  sessionStorage.removeItem("fh_user");
  localStorage.removeItem(LOGGED_IN);
}

async function requestRefresh() {
  const response = await fetch(`${API_BASE}/api/auth/refresh`, { method: "POST", credentials: "include" });
  if (response.ok) saveLogin(await response.json());
  else if (response.status === 401) forgetLogin();
  return response.ok;
}

// Mỗi refresh token chỉ dùng một lần, nên nhiều yêu cầu hay nhiều tab phải xếp hàng chờ nhau
let refreshing = null;
function refreshToken() {
  refreshing ??= (navigator.locks ? navigator.locks.request("fh_refresh", requestRefresh) : requestRefresh())
    .finally(() => { refreshing = null; });
  return refreshing;
}

// Mở tab mới: chưa có access token nhưng trước đó đã đăng nhập thì xin lại
export async function restoreLogin() {
  if (!sessionStorage.getItem("fh_token") && localStorage.getItem(LOGGED_IN)) {
    try { await refreshToken(); } catch { /* mất mạng: coi như khách vãng lai */ }
  }
  return currentUser();
}

export async function logout() {
  try {
    await fetch(`${API_BASE}/api/auth/logout`, { method: "POST", credentials: "include" });
  } finally {
    forgetLogin();
    // Máy dùng chung: người sau không được thấy giỏ hàng, tin nhắn và đơn của người trước
    newSession();
    sessionStorage.clear();
  }
}

// ---------- Gọi API ----------
async function send(path, { method = "GET", body, headers = {} }) {
  const token = sessionStorage.getItem("fh_token");
  try {
    return await fetch(API_BASE + path, {
      method,
      credentials: "include",
      headers: {
        "X-Session-Id": sessionId(),
        ...(body !== undefined && { "Content-Type": "application/json" }),
        ...(token && { Authorization: `Bearer ${token}` }),
        ...headers,
      },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, "Không kết nối được máy chủ. Bạn kiểm tra mạng rồi thử lại.");
  }
}

export async function api(path, options = {}) {
  await restoreLogin();
  let response = await send(path, options);
  if (response.status === 401 && sessionStorage.getItem("fh_token")) {
    await refreshToken(); // token hết hạn: xin token mới rồi gửi lại đúng một lần
    response = await send(path, options);
  }
  if (response.status === 204) return null;
  const data = await response.json().catch(() => null);
  if (!response.ok) throw new ApiError(response.status, data?.detail || "Có lỗi xảy ra, bạn thử lại sau ít phút.");
  return data;
}

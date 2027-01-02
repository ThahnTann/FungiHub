// Công cụ giao diện dùng chung: tạo HTML an toàn, biểu tượng, định dạng tiền và ngày

// ---------- HTML an toàn ----------
// html`<b>${ten}</b>` tự đổi các ký tự < > & " ' trong ${...} nên khách gõ <script> cũng vô hại (chống XSS)
// Chỉ HTML do chính hàm html tạo ra mới được chèn nguyên vẹn
class SafeHtml {
  constructor(text) { this.text = text; }
}

const ESCAPES = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };

function toText(value) {
  if (value instanceof SafeHtml) return value.text;
  if (Array.isArray(value)) return value.map(toText).join("");
  if (value === null || value === undefined || value === false) return "";
  return String(value).replace(/[&<>"']/g, (char) => ESCAPES[char]);
}

export function html(strings, ...values) {
  return new SafeHtml(strings.reduce((result, part, i) => result + toText(values[i - 1]) + part));
}

export function render(element, content) {
  element.innerHTML = toText(content);
  return element;
}

export const $ = (selector, parent = document) => parent.querySelector(selector);
export const $$ = (selector, parent = document) => [...parent.querySelectorAll(selector)];

// Bắt sự kiện cho cả những nút được vẽ ra sau: on(el, "click", ".nut", (nut, event) => ...)
export function on(parent, type, selector, handler) {
  parent.addEventListener(type, (event) => {
    const target = event.target.closest(selector);
    if (target && parent.contains(target)) handler(target, event);
  });
}

// ---------- Định dạng ----------
export const money = (amount) => `${Number(amount).toLocaleString("vi-VN")}đ`;
export const number = (value) => Number(value).toLocaleString("vi-VN");
export const dateTime = (iso) => new Date(iso).toLocaleString("vi-VN", { hour: "2-digit", minute: "2-digit", day: "2-digit", month: "2-digit", year: "numeric" });
export const dateOnly = (iso) => iso.split("-").reverse().join("/");

// Ảnh trong DB ghi "images/a.jpg", thêm "/" để trang trong thư mục admin cũng dùng được
export const imageUrl = (path) => (!path ? "/images/logo.svg" : path.startsWith("https://") ? path : `/${path}`);

// ---------- Biểu tượng ----------
const ICONS = {
  search: '<circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/>',
  cart: '<path d="M3 4h2l2.4 11.2a2 2 0 0 0 2 1.6h7.7a2 2 0 0 0 2-1.5L21 8H6.2"/><circle cx="10" cy="20.5" r="1.3"/><circle cx="17" cy="20.5" r="1.3"/>',
  user: '<circle cx="12" cy="8" r="4"/><path d="M4 21c1.5-4 4.5-6 8-6s6.5 2 8 6"/>',
  chat: '<path d="M21 12a8 8 0 0 1-11.6 7.2L4 20.5l1.4-4.6A8 8 0 1 1 21 12z"/>',
  send: '<path d="M4 12l16-8-6 16-2.5-6.5z"/><path d="M11.5 13.5L20 4"/>',
  leaf: '<path d="M5 19c0-9 6-14 15-14 0 9-5 15-14 15"/><path d="M5 19l8-8"/>',
  truck: '<path d="M2 6h11v10H2z"/><path d="M13 9h4.5l3.5 3.5V16h-8"/><circle cx="6" cy="17.5" r="1.8"/><circle cx="17" cy="17.5" r="1.8"/>',
  shield: '<path d="M12 3l8 3v6c0 4.5-3.4 8.2-8 9-4.6-.8-8-4.5-8-9V6z"/><path d="M8.5 12l2.5 2.5 4.5-5"/>',
  qr: '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><path d="M14 14h3v3h-3zM18 18h3v3h-3zM14 20h2M20 14v2"/>',
  cash: '<rect x="2.5" y="6" width="19" height="12" rx="2"/><circle cx="12" cy="12" r="2.6"/><path d="M6 9.5v5M18 9.5v5"/>',
  arrow: '<path d="M5 12h14M13 6l6 6-6 6"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  minus: '<path d="M5 12h14"/>',
  check: '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  pin: '<path d="M12 21s-7-6.2-7-11.5A7 7 0 0 1 19 9.5C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>',
  phone: '<path d="M5 3h4l2 5-2.5 1.5a11 11 0 0 0 6 6L16 13l5 2v4a2 2 0 0 1-2 2A17 17 0 0 1 3 5a2 2 0 0 1 2-2z"/>',
  thermo: '<path d="M10 4a2 2 0 0 1 4 0v10a4 4 0 1 1-4 0z"/><path d="M12 9v7"/>',
  x: '<path d="M6 6l12 12M18 6L6 18"/>',
  trash: '<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v5M14 11v5"/>',
  edit: '<path d="M4 20h4L19 9l-4-4L4 16z"/><path d="M13 7l4 4"/>',
  home: '<path d="M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z"/>',
  box: '<path d="M3 7l9-4 9 4v10l-9 4-9-4z"/><path d="M3 7l9 4 9-4M12 11v10"/>',
  chart: '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
  users: '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c1-3.5 3.5-5.5 6.5-5.5s5.5 2 6.5 5.5"/><path d="M16 4.5a3.5 3.5 0 0 1 0 7M18 14.6c1.8.8 3 2.6 3.5 5.4"/>',
  book: '<path d="M4 4.5A1.5 1.5 0 0 1 5.5 3H20v15H5.5A1.5 1.5 0 0 0 4 19.5z"/><path d="M4 19.5A1.5 1.5 0 0 0 5.5 21H20"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 7.5v.5"/>',
  logout: '<path d="M14 4H5v16h9M10 12h11M17 8l4 4-4 4"/>',
};

export function icon(name, size = 20, stroke = 1.8) {
  return new SafeHtml(
    `<svg viewBox="0 0 24 24" width="${size}" height="${size}" fill="none" stroke="currentColor" stroke-width="${stroke}" ` +
    `stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONS[name]}</svg>`);
}

// ---------- Thông báo, hộp thoại ----------
export function toast(message, isError = false) {
  let box = $("#toasts");
  if (!box) {
    box = document.createElement("div");
    box.id = "toasts";
    box.setAttribute("role", "status");
    document.body.append(box);
  }
  const item = document.createElement("div");
  item.className = `toast${isError ? " toast-error" : ""}`;
  item.textContent = message;
  box.append(item);
  setTimeout(() => item.remove(), isError ? 6000 : 3500);
}

// Mở hộp thoại có form. onSubmit nhận form, báo lỗi bằng cách throw thì hộp thoại không đóng
export function openDialog(title, body, onSubmit, submitLabel = "Lưu") {
  const dialog = document.createElement("dialog");
  render(dialog, html`
    <form class="dialog-form" novalidate>
      <div class="between"><h2>${title}</h2><button type="button" class="icon-btn" data-close aria-label="Đóng">${icon("x")}</button></div>
      <div class="dialog-body">${body}</div>
      <p class="form-error" role="alert" hidden></p>
      ${onSubmit && html`<div class="dialog-foot"><button type="button" class="btn btn-light" data-close>Hủy</button>
        <button class="btn btn-primary">${submitLabel}</button></div>`}
    </form>`);
  document.body.append(dialog);
  dialog.addEventListener("close", () => dialog.remove());
  on(dialog, "click", "[data-close]", () => dialog.close());
  const form = $("form", dialog);
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    submitForm(form, async () => { await onSubmit(form); dialog.close(); });
  });
  dialog.showModal();
  return dialog;
}

// Khóa nút trong lúc gửi để không gửi hai lần, và hiện lỗi ngay trong form
export async function submitForm(form, action) {
  const error = $(".form-error", form);
  error.hidden = true;
  if (!form.checkValidity()) {
    form.reportValidity();
    return;
  }
  const buttons = $$("button", form);
  buttons.forEach((button) => { button.disabled = true; });
  try {
    await action();
  } catch (problem) {
    error.textContent = problem.message;
    error.hidden = false;
    error.scrollIntoView({ block: "nearest" });
  } finally {
    buttons.forEach((button) => { button.disabled = false; });
  }
}

// ---------- Trạng thái ----------
const STATUS_CLASS = {
  CHO_THANH_TOAN: "st-wait", CHO_XU_LY: "st-new", DA_XAC_NHAN: "st-new", DANG_GIAO: "st-ship", DA_GIAO: "st-done", DA_HUY: "st-cancel",
};
export const statusBadge = (order) => html`<span class="st ${STATUS_CLASS[order.status]}">${order.status_label}</span>`;

export const loading = () => html`<p class="empty">Đang tải...</p>`;
export const empty = (message, action = "") => html`<div class="empty"><p>${message}</p>${action}</div>`;

// Đếm ngược tới thời điểm hết hạn, tự dừng khi phần tử bị gỡ khỏi trang
export function countdown(element, expiresAt, onEnd) {
  const tick = () => {
    if (!element.isConnected) return clearInterval(timer);
    const seconds = Math.max(0, Math.floor((new Date(expiresAt) - Date.now()) / 1000));
    element.textContent = seconds ? `Còn ${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}` : "Hết hạn";
    if (!seconds) {
      clearInterval(timer);
      onEnd?.();
    }
  };
  const timer = setInterval(tick, 1000);
  tick();
}

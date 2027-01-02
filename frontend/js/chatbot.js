// Khung chat FungiBot. Backend trả dữ liệu có cấu trúc, file này chỉ lo hiển thị
// Dùng ở hai nơi: cửa sổ nhỏ trên mọi trang (mountChatbot) và trang chat.html (createChat)
import { API_BASE, api, sessionId } from "./api.js";
import { $, $$, countdown, html, icon, imageUrl, money, on, render } from "./ui.js";

const HISTORY = "fh_chat"; // nhật ký chat của tab này, mất khi đóng tab hoặc đăng xuất
const MAX_HISTORY = 60;
const WELCOME = {
  text: "Chào bạn, mình là FungiBot.\n\nMình tư vấn các loại nấm đang bán và giúp bạn đặt hàng. Bạn cần gì nào?",
  quick_replies: ["Nấm nào nấu lẩu ngon?", "Nấm rơm có độc không?", "Phí giao hàng bao nhiêu?", "Đặt BN01 500g x2"],
};

let chat; // khung chat đang dùng trên trang
let product = null; // sản phẩm khách đang xem, để bot hiểu "nấm này"

// ---------- Vẽ từng loại tin nhắn ----------
// "**đậm**" -> chữ đậm. Phần còn lại vẫn được html`` đổi ký tự đặc biệt nên an toàn
const rich = (text) => text.split("**").map((part, i) => (i % 2 ? html`<b>${part}</b>` : part));
const bubbles = (text) => text.split("\n\n").filter(Boolean);

const productCard = (p) => html`
  <a class="chat-product" href="/product.html?id=${p.code}"><img src="${imageUrl(p.image_url)}" alt="">
    <span><b>${p.name} <span class="code">${p.code}</span></b><small>${p.detail}</small></span><strong>${money(p.price)}</strong></a>`;

const summaryCard = (s) => html`
  <div class="chat-card"><h3>Xác nhận đơn hàng</h3>
    ${s.lines.map((line) => html`<div class="chat-line"><img src="${imageUrl(line.image_url)}" alt="">
      <span><b>${line.name}</b><small>${line.detail}</small></span><strong>${money(line.line_total)}</strong></div>`)}
    <dl><dt>Tạm tính</dt><dd>${money(s.subtotal)}</dd>
      <dt>Phí giao hàng</dt><dd>${s.shipping_fee ? money(s.shipping_fee) : "Miễn phí"}</dd>
      <dt>Thanh toán</dt><dd>${s.payment_method}</dd>
      <dt class="total">Tổng cộng</dt><dd class="total">${money(s.total)}</dd></dl>
    <address><b>${s.receiver_name}</b> · ${s.phone}<br>${s.address}</address></div>`;

function orderCard(order) {
  const t = order.transfer;
  return html`
    <div class="chat-card chat-order"><h3>Đơn <span class="code">${order.code}</span></h3>
      <dl><dt>Trạng thái</dt><dd>${order.status_label}</dd><dt class="total">Tổng cộng</dt><dd class="total">${money(order.total)}</dd></dl>
      ${t && html`
        <div class="chat-qr"><img src="${API_BASE}${t.qr_url}" width="150" height="150" alt="Mã VietQR của đơn ${order.code}">
          <p><span class="tag tag-amber" data-expires="${order.expires_at}"></span><small>Nội dung</small><b>${t.content}</b><small>${t.bank_name}</small><b>${t.account}</b></p></div>
        ${t.is_demo && html`<p class="notice notice-red">Tài khoản demo. Đừng chuyển tiền thật vào mã này.</p>`}`}
      <a class="link" href="/order.html?code=${order.code}">Xem chi tiết đơn ${icon("arrow", 16)}</a></div>`;
}

function botMessage(reply, isLast) {
  // Nút của tin nhắn cũ không còn tác dụng nên chỉ hiện ở tin cuối cùng
  return html`
    ${bubbles(reply.text ?? "").map((text) => html`<div class="bubble bot ${reply.is_error ? "bubble-error" : ""}">${rich(text)}</div>`)}
    ${(reply.products ?? []).map(productCard)}
    ${reply.order_summary && summaryCard(reply.order_summary)}
    ${reply.order && orderCard(reply.order)}
    ${isLast && reply.buttons?.length > 0 && html`<div class="chat-buttons">${reply.buttons.map((b, i) => html`
      <button type="button" class="btn ${b.hint || i ? "btn-light" : "btn-primary"}" data-action="${b.action}" data-label="${b.label}">
        <span>${b.label}${b.hint && html`<small>${b.hint}</small>`}</span></button>`)}</div>`}
    ${isLast && reply.quick_replies?.length > 0 && html`<div class="chat-quick">${reply.quick_replies.map((text) => html`
      <button type="button" data-quick="${text}">${text}</button>`)}</div>`}`;
}

// ---------- Khung chat ----------
export function createChat(root, onClose) {
  let messages = JSON.parse(sessionStorage.getItem(HISTORY) || "null") ?? [{ bot: WELCOME }];
  let waiting = false;

  render(root, html`
    <section class="chat" aria-label="Trò chuyện với FungiBot">
      <header class="chat-head"><img src="/images/logo.svg" width="38" height="38" alt="">
        <div><b>FungiBot</b><small>Trả lời tự động, hoạt động cả ngày</small></div>
        ${onClose && html`<button type="button" class="icon-btn" data-close aria-label="Đóng khung chat">${icon("x", 18)}</button>`}</header>
      <div class="chat-body" role="log" aria-live="polite" tabindex="0"></div>
      <form class="chat-input"><input name="message" maxlength="500" autocomplete="off" placeholder="Nhập tin nhắn..." aria-label="Tin nhắn">
        <button aria-label="Gửi">${icon("send", 18)}</button></form>
    </section>`);
  const body = $(".chat-body", root);
  const form = $("form", root);

  function draw() {
    render(body, html`${messages.map((m, i) => (m.me ? html`<div class="bubble me">${m.me}</div>` : botMessage(m.bot, i === messages.length - 1 && !waiting)))}
      ${waiting && html`<div class="bubble bot typing" aria-label="FungiBot đang trả lời"><i></i><i></i><i></i></div>`}`);
    $$("[data-expires]", body).forEach((element) => countdown(element, element.dataset.expires));
    body.scrollTop = body.scrollHeight;
  }

  async function send(message, action = null, label = message) {
    if (waiting || (!message && !action)) return;
    messages.push({ me: label });
    waiting = true;
    draw();
    let reply;
    try {
      reply = await api("/api/chat", {
        method: "POST",
        body: { session_id: sessionId(), message, action, context_product_id: product?.id ?? null },
      });
    } catch (error) {
      reply = { text: error.message, is_error: true, quick_replies: action ? [] : [message] };
    }
    waiting = false;
    messages.push({ bot: reply });
    messages = messages.slice(-MAX_HISTORY);
    sessionStorage.setItem(HISTORY, JSON.stringify(messages));
    if (reply.order) sessionStorage.setItem(`fh_phone_${reply.order.code}`, reply.order.phone);
    draw();
    if (reply.cart_changed) {
      document.dispatchEvent(new CustomEvent("cart:changed"));
      document.dispatchEvent(new CustomEvent("chat:cart-changed"));
    }
  }

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    const text = form.elements.message.value.trim();
    if (!text || waiting) return;
    form.reset();
    send(text);
  });
  on(body, "click", "[data-quick]", (button) => send(button.dataset.quick));
  on(body, "click", "[data-action]", (button) => send("", button.dataset.action, button.dataset.label));
  if (onClose) on(root, "click", "[data-close]", onClose);
  draw();

  chat = { send, focus: () => form.elements.message.focus(), scroll: () => { body.scrollTop = body.scrollHeight; } };
  return chat;
}

// ---------- Cửa sổ nhỏ ở góc màn hình ----------
let openWindow = () => {};

export function mountChatbot() {
  const box = document.createElement("div");
  box.className = "chat-window";
  box.hidden = true;
  const fab = document.createElement("button");
  fab.type = "button";
  fab.className = "chat-fab";
  fab.setAttribute("aria-expanded", "false");
  render(fab, html`${icon("chat", 24)} <span>Hỏi FungiBot</span>`);
  document.body.append(box, fab);

  const toggle = (open) => {
    box.hidden = !open;
    fab.hidden = open;
    fab.setAttribute("aria-expanded", String(open));
    if (open) {
      chat.scroll();
      chat.focus();
    } else {
      fab.focus();
    }
  };
  createChat(box, () => toggle(false));
  box.addEventListener("keydown", (event) => { if (event.key === "Escape") toggle(false); });
  fab.addEventListener("click", () => toggle(true));
  openWindow = () => toggle(true);
}

// Mở khung chat, có thể gửi luôn một câu hỏi
export function openChat(message = "") {
  openWindow();
  if (message.trim()) chat?.send(message.trim());
  else chat?.focus();
}

export function setChatProduct(current) {
  product = current;
}
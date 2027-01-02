// Trang chat toàn màn hình
import { createChat } from "./chatbot.js";
import { $, html, on, render } from "./ui.js";

const SAMPLES = [
  "Nấm kim châm nấu món gì ngon?", "Bảo quản nấm rơm thế nào?", "Nấm hương bao nhiêu calo?", "Nấm nào hợp ăn chay?",
  "Bà bầu ăn nấm linh chi được không?", "Đặt NR01 200g x2", "Đơn của tôi tới đâu rồi?", "Cửa hàng giao những đâu?",
];
const chat = createChat($("#chat-full"));
render($("#samples"), html`${SAMPLES.map((text) => html`<button type="button">${text}</button>`)}`);
on($("#samples"), "click", "button", (button) => chat.send(button.textContent));
"""Cửa vào của chatbot: nhận một tin nhắn, trả về một câu trả lời"""
from app.application.cart_service import CartService
from app.application.chatbot.context import ChatContext
from app.application.chatbot.entities import EntityExtractor
from app.application.chatbot.handlers import build_handlers
from app.application.chatbot.intents import Intent, IntentClassifier
from app.application.chatbot.reply import ReplyBuilder
from app.application.dto.chat import ChatIn, ChatOut
from app.application.dto.sales import BankInfo
from app.application.order_service import OrderService
from app.domain.chat import ChatMessage, ChatSession
from app.domain.enums import ChatSender, ChatState
from app.domain.exceptions import ValidationError
from app.domain.repositories import UnitOfWork
from app.domain.users import Customer


class ChatbotService:
    def __init__(self, uow: UnitOfWork, orders: OrderService, carts: CartService, bank: BankInfo):
        self.uow = uow
        self.orders = orders
        self.carts = carts
        self.bank = bank
        self.classifier = IntentClassifier()
        self.handlers = build_handlers()

    def reply(self, data: ChatIn, customer: Customer | None) -> ChatOut:
        """Đọc phiên chat từ DB -> hiểu câu khách gõ -> tìm bộ xử lý phù hợp -> lưu lại phiên"""
        if not data.message and not data.action:
            raise ValidationError("Bạn chưa nhập nội dung.")
        ctx = self._build_context(data, customer)

        for handler in self.handlers:  # chuỗi xử lý: ai nhận thì dừng ở đó
            if handler.handle(ctx):
                break

        result = ctx.reply.build(ctx.session.state)
        self._save(ctx, result)
        return result

    def _build_context(self, data: ChatIn, customer: Customer | None) -> ChatContext:
        session = self._get_session(data.session_id, customer)
        products = self.uow.products.list_active()
        faq_phrases = [keyword for faq in self.uow.faqs.list_all() for keyword in faq.keywords]
        return ChatContext(
            uow=self.uow, orders=self.orders, carts=self.carts, bank=self.bank,
            session=session, draft=session.load_draft(),
            message=data.message, action=data.action,
            intent=self.classifier.classify(data.message) if data.message else Intent.NHAP_LIEU,
            entities=EntityExtractor(products, faq_phrases).extract(data.message),
            products=products,
            page_product=next((p for p in products if p.id == data.context_product_id), None),
            customer=customer, reply=ReplyBuilder(),
        )

    def _get_session(self, session_id: str, customer: Customer | None) -> ChatSession:
        session = self.uow.chats.get_by_session(session_id)
        if session is None:
            session = ChatSession(session_id=session_id)
            self.uow.chats.add(session)
        customer_id = customer.id if customer else None
        if session.customer_id not in (None, customer_id):
            # Đã đăng xuất hoặc đổi sang tài khoản khác: quên sạch thông tin người trước trong đơn nháp
            session.draft_data = {}
            session.transition_to(ChatState.IDLE)
        session.customer_id = customer_id
        return session

    def _save(self, ctx: ChatContext, result: ChatOut) -> None:
        content = ctx.message or f"[nút] {(ctx.action or '').partition(':')[0]}"
        ctx.session.messages.append(ChatMessage(ChatSender.USER, content, ctx.intent.value))
        ctx.session.messages.append(ChatMessage(ChatSender.BOT, result.text))
        ctx.session.transition_to(ctx.session.state)  # cập nhật thời điểm hoạt động gần nhất
        ctx.session.save_draft(ctx.draft)
        self.uow.commit()
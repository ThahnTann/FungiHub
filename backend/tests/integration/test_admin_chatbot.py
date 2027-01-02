"""Trang quản trị: dữ liệu tư vấn cho chatbot"""


def test_chatbot_reads_edited_data(client, admin):
    faq = {"question": "Có gói quà không?", "answer": "Có gói quà miễn phí.", "keywords": ["gói quà"]}
    created = client.post("/api/admin/faqs", json=faq, headers=admin)
    assert created.status_code == 201
    chat = {"session_id": "phien-faq-001", "message": "shop có gói quà không"}
    assert "gói quà miễn phí" in client.post("/api/chat", json=chat).json()["text"]
    assert client.delete(f"/api/admin/faqs/{created.json()['id']}", headers=admin).status_code == 204
    assert client.get("/api/admin/reports/chat", headers=admin).json()["total"] == 1
    assert client.get("/api/admin/chats", headers=admin).json()[0]["messages"]


def test_new_faq_about_mushrooms_is_used(client, admin):
    faq = {"question": "Có bán phôi nấm không?", "answer": "Chưa bán phôi.", "keywords": ["phôi nấm"]}
    client.post("/api/admin/faqs", json=faq, headers=admin)

    def ask(message):
        return client.post("/api/chat", json={"session_id": "phien-faq-002", "message": message}).json()["text"]

    assert ask("shop co ban phoi nam ko") == "Chưa bán phôi."
    assert "tuyệt đối không nên ăn" in ask("phôi nấm mọc trong rừng ăn được không")  # vẫn ưu tiên an toàn


def test_edit_mushroom_keeps_details(client, admin):
    mushroom = next(m for m in client.get("/api/admin/mushrooms", headers=admin).json() if m["name"] == "Nấm rơm")
    form = {**mushroom, "description": "Mô tả mới", "tag_ids": [t["id"] for t in mushroom["tags"]],
            "recipe_ids": [r["id"] for r in mushroom["recipes"]]}
    updated = client.put(f"/api/admin/mushrooms/{mushroom['id']}", json=form, headers=admin).json()
    assert updated["description"] == "Mô tả mới"
    assert updated["nutrition"] == mushroom["nutrition"] and len(updated["recipes"]) == len(mushroom["recipes"])
    # Loại nấm đang có sản phẩm thì không xóa được
    assert client.delete(f"/api/admin/mushrooms/{mushroom['id']}", headers=admin).status_code == 409
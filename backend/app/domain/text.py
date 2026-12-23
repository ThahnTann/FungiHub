"""Chuẩn hóa tiếng Việt: chữ thường, bỏ dấu, bỏ dấu câu, gộp khoảng trắng"""

import re
import unicodedata

def strip_accents(text: str) -> str:
    text = text.replace("đ", "d").replace("Đ", "D")
    decomposed = unicodedata.normalize("NFD", text)
    return "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")

def normalize(text: str) -> str:
    text = strip_accents(text).lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return text.strip()

def format_money(amount: int) -> str:
    return f"{amount:,}".replace(",", ".") + "đ"

def format_weight(gram: int) -> str:
    return f"{gram / 1000:g}kg" if gram >= 1000 else f"{gram}g"

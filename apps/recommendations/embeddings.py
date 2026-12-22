"""Đổi chữ thành vector bằng multilingual-e5-small, chạy trên CPU qua FastEmbed (ONNX, không cần PyTorch).

Model chỉ được tải về khi chạy `manage.py build_recommendations`. Trang web không bao giờ tự tải:
chưa có model thì tìm kiếm và gợi ý vẫn chạy bằng từ khoá và luật.
"""
import hashlib
import logging
import threading
from functools import lru_cache

from django.conf import settings
from django.utils.html import strip_tags

logger = logging.getLogger(__name__)
_lock = threading.Lock()


@lru_cache(maxsize=1)
def _load(allow_download):
    from fastembed import TextEmbedding
    from fastembed.common.model_description import ModelSource, PoolingType

    cfg = settings.EMBEDDING
    if cfg["MODEL"] not in {m["model"] for m in TextEmbedding.list_supported_models()}:
        TextEmbedding.add_custom_model(
            model=cfg["MODEL"], pooling=PoolingType.MEAN, normalization=True, dim=384,
            sources=ModelSource(hf=cfg["REPO"]), model_file=cfg["FILE"])
    return TextEmbedding(cfg["MODEL"], cache_dir=str(cfg["CACHE_DIR"]), local_files_only=not allow_download)


def _encode(texts, allow_download=False):
    with _lock:  # tránh hai luồng cùng nạp model vào RAM
        model = _load(allow_download)
    return [v.tolist() for v in model.embed(texts)]


def embed_passages(texts):
    """Vector cho nội dung sản phẩm. Lỗi (không tải được model...) thì ném ra để lệnh chạy nền báo rõ."""
    return _encode([f"passage: {t}" for t in texts], allow_download=True)


@lru_cache(maxsize=2000)
def _query_vector(text):
    return tuple(_encode([f"query: {text}"])[0])


def embed_query(text):
    """Vector cho câu khách gõ, hoặc None nếu model chưa sẵn sàng."""
    try:
        return list(_query_vector(text.strip().lower()))
    except Exception:  # noqa: BLE001 - tìm kiếm không được hỏng vì model
        logger.warning("Chưa dùng được model embedding, tạm tìm bằng từ khoá", exc_info=True)
        return None


def product_text(product):
    """Nội dung sản phẩm đưa vào model. Phần quan trọng đứng trước vì model chỉ đọc 512 token đầu."""
    specs = "; ".join(f"{s.name}: {s.value}" for s in product.specs.all() if s.value)
    parts = [
        f"{product.category.name} {product.name}, hãng {product.brand.name}",
        "Nhu cầu: " + ", ".join(t.name for t in product.tags.all()) if product.tags.all() else "",
        product.subtitle,
        " ".join(strip_tags(product.description.replace("><", "> <")).split()),
        specs,
    ]
    return ". ".join(p for p in parts if p)


def text_hash(text):
    return hashlib.sha256(text.encode()).hexdigest()

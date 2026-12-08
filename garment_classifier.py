"""
Определение типа изделия по фото.
- Если доступны transformers+torch → CLIP zero-shot.
- Иначе → эвристика по пропорциям (MediaPipe Pose) + заглушка.
Всегда возвращает словарь с полями:
  garment: str (один из GARMENTS)
  confidence: float 0..1
  source: 'clip' | 'heuristic' | 'fallback'
"""

from dataclasses import dataclass

GARMENTS = ["jumpsuit", "dress", "pants", "skirt", "top", "coat"]

LABELS_RU = {
    "jumpsuit": "Комбинезон",
    "dress":    "Платье",
    "pants":    "Брюки",
    "skirt":    "Юбка",
    "top":      "Топ / блуза",
    "coat":     "Пальто / куртка",
}

# англоязычные промпты для CLIP
_CLIP_PROMPTS = [
    "a photo of a jumpsuit",
    "a photo of a dress",
    "a photo of pants",
    "a photo of a skirt",
    "a photo of a top or blouse",
    "a photo of a coat or jacket",
]


def _try_clip(image_bytes: bytes) -> dict | None:
    try:
        import io
        import torch
        from PIL import Image
        from transformers import CLIPModel, CLIPProcessor
    except Exception:
        return None

    try:
        model_name = "openai/clip-vit-base-patch32"
        model = CLIPModel.from_pretrained(model_name)
        processor = CLIPProcessor.from_pretrained(model_name)
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")

        inputs = processor(
            text=_CLIP_PROMPTS, images=image, return_tensors="pt",
            padding=True
        )
        with torch.no_grad():
            out = model(**inputs)
        logits = out.logits_per_image.softmax(dim=1)[0]
        idx = int(logits.argmax())
        conf = float(logits[idx])
        return {
            "garment": GARMENTS[idx],
            "confidence": round(conf, 3),
            "source": "clip",
        }
    except Exception:
        return None


def _heuristic(image_bytes: bytes) -> dict:
    """
    Очень грубая эвристика: если поза определяется — смотрим на
    соотношение длины видимой области (грубо). Но честно: без CLIP
    фото почти не даёт информации о типе одежды, поэтому confidence
    всегда низкий, а garment — 'jumpsuit' по умолчанию.
    """
    try:
        from pose_estimator import estimate_proportions
        info = estimate_proportions(image_bytes, 170)
        conf = info.get("confidence", 0)
        if conf > 0.5:
            # если видно всё тело — чаще это комбинезон/платье;
            # выбираем 'jumpsuit' как безопасный дефолт
            return {
                "garment": "jumpsuit",
                "confidence": round(min(conf, 0.55), 3),
                "source": "heuristic",
            }
    except Exception:
        pass
    return {"garment": "jumpsuit", "confidence": 0.2, "source": "fallback"}


def classify_garment(image_bytes: bytes) -> dict:
    res = _try_clip(image_bytes)
    if res:
        return res
    return _heuristic(image_bytes)


def label_ru(garment: str) -> str:
    return LABELS_RU.get(garment, garment)
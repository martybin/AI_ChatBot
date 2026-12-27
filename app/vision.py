import base64
import logging
import re
from io import BytesIO

from langchain_core.messages import HumanMessage
from PIL import Image, ImageEnhance, ImageOps, UnidentifiedImageError

from app.config import Config
from app.llm import get_vision_llm
from app.prompt import EXTRACTION_PROMPT


logger = logging.getLogger(__name__)

THINK_TAG_PATTERN = re.compile(
    r"<think>.*?</think>",
    flags=re.DOTALL | re.IGNORECASE
)


class UnreadableImageError(ValueError):
    """Raised when a math problem cannot be read from an image."""


def clean_model_text(text: str) -> str:
    cleaned = THINK_TAG_PATTERN.sub("", text or "")
    cleaned = cleaned.strip()

    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:\w+)?\n?", "", cleaned)
        cleaned = re.sub(r"\n?```$", "", cleaned)

    return cleaned.strip()


def preprocess_image(image_bytes: bytes) -> bytes:
    try:
        image = Image.open(BytesIO(image_bytes))
        image.load()
    except (UnidentifiedImageError, OSError) as exc:
        raise UnreadableImageError(
            "The uploaded file is not a valid image."
        ) from exc

    image = ImageOps.exif_transpose(image)
    image = image.convert("RGB")
    image.thumbnail(
        (Config.IMAGE_MAX_DIMENSION, Config.IMAGE_MAX_DIMENSION),
        Image.Resampling.LANCZOS
    )
    image = ImageEnhance.Contrast(image).enhance(1.15)
    image = ImageEnhance.Sharpness(image).enhance(1.1)

    output = BytesIO()
    image.save(output, format="JPEG", quality=90)
    return output.getvalue()


def image_to_data_url(image_bytes: bytes) -> str:
    processed = preprocess_image(image_bytes)
    encoded = base64.b64encode(processed).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"


def is_unreadable(text: str) -> bool:
    normalized = text.strip().upper()
    return (
        not normalized
        or normalized == "UNREADABLE"
        or normalized.startswith("UNREADABLE")
    )


async def extract_math_from_image(
    image_bytes: bytes,
    caption: str = ""
) -> str:
    if len(image_bytes) > Config.MAX_IMAGE_BYTES:
        raise UnreadableImageError(
            "The image is larger than the allowed size."
        )

    instruction = EXTRACTION_PROMPT
    caption = (caption or "").strip()

    if caption:
        instruction += (
            "\n\nThe user also sent this caption. "
            "Use it only as extra context. "
            "Do not replace the image text with the caption "
            "unless the caption itself contains the full problem.\n"
            f"{caption}"
        )

    llm = get_vision_llm()
    message = HumanMessage(
        content=[
            {
                "type": "text",
                "text": instruction
            },
            {
                "type": "image_url",
                "image_url": image_to_data_url(image_bytes)
            }
        ]
    )

    response = await llm.ainvoke([message])
    extracted = clean_model_text(
        response.text or str(response.content or "")
    )

    if Config.DEBUG:
        logger.info("Extracted math problem: %s", extracted)

    if is_unreadable(extracted):
        raise UnreadableImageError(
            "The math problem could not be read from the image."
        )

    return extracted

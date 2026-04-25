import logging
import instructor
from openai import OpenAI

from app.core.config import settings
from app.schemas.schema_verifier import (
    rawListingInput,
    listingVerifiedOutput,
)
from app.prompts.prompt_verifier import SYSTEM_PROMPT

logger = logging.getLogger(__name__)


GEMINI_MODEL = "gemini-2.5-flash"

def _build_instructor_client() -> instructor.Instructor:

    openai_client = OpenAI(
        api_key=settings.gemini_api_key,
        base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
    )

    return instructor.from_openai(
        client=openai_client,
        mode=instructor.Mode.JSON,
    )


async def verify_listing(payload: rawListingInput) -> listingVerifiedOutput:

    client = _build_instructor_client()

    user_message = f"""
Hãy phân tích và chuẩn hoá mô tả bất động sản sau đây:

---
{payload.rawText}
---

Trả về dữ liệu có cấu trúc theo đúng schema được yêu cầu.
Lưu ý đặc biệt: mỗi tiện nghi trong apartment_meta.amenities phải có
đúng 2 trường là amenities_name (string) và category (furniture/building/policy).
""".strip()

    logger.info(
        f"[Agent1] Bắt đầu xử lý — owner_id={payload.owner_id}, "
        f"input_length={len(payload.rawText)} ký tự"
    )

    result: listingVerifiedOutput = client.chat.completions.create(
        model=GEMINI_MODEL,
        response_model=listingVerifiedOutput,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        max_retries=0,
    )

    logger.info(
        f"[Agent1] Hoàn tất — "
        f"status={result.listing.status.value}, "
        f"score={result.validation.score}/100, "
        f"amenities={len(result.apartment_meta.amenities)} items, "
        f"owner_id={payload.owner_id}"
    )

    return result
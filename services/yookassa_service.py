import logging
import uuid

from yookassa import Configuration, Payment

from config import Config

logger = logging.getLogger(__name__)

if not Config.YOOKASSA_SHOP_ID or not Config.YOOKASSA_SECRET_KEY:
    raise ValueError(
        "YOOKASSA_SHOP_ID и YOOKASSA_SECRET_KEY должны быть заданы в переменных окружения"
    )
if not Config.YOOKASSA_RETURN_URL:
    raise ValueError("YOOKASSA_RETURN_URL должен быть задан в переменных окружения")

Configuration.configure(
    Config.YOOKASSA_SHOP_ID,
    Config.YOOKASSA_SECRET_KEY,
)

# === ДИАГНОСТИКА: что реально доходит до SDK ===
logger.info(
    "YooKassa debug: shop_id=%r, secret_len=%d, secret_prefix=%r, auth_token=%r",
    Config.YOOKASSA_SHOP_ID,
    len(Config.YOOKASSA_SECRET_KEY or ""),
    str(Config.YOOKASSA_SECRET_KEY or "")[:5],
    Configuration.auth_token,
)


def create_payment(
    amount: float,
    description: str,
    label: str,
    user_id: int,
) -> tuple[str, str]:
    """Создаёт платёж ЮKassa и возвращает (payment_id, confirmation_url)."""
    logger.debug("Создаю платёж: amount=%s, label=%s, user_id=%s", amount, label, user_id)
    payment = Payment.create(
        {
            "amount": {"value": f"{amount:.2f}", "currency": "RUB"},
            "capture": True,
            "confirmation": {
                "type": "redirect",
                "return_url": Config.YOOKASSA_RETURN_URL,
            },
            "description": description,
            "metadata": {"label": label, "user_id": user_id},
        },
        uuid.uuid4(),
    )
    return payment.id, payment.confirmation.confirmation_url
"""
Monobank Payment Integration
"""
import os
import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, Optional
import aiohttp
from fastapi import HTTPException

logger = logging.getLogger(__name__)

MONOBANK_API_URL = "https://api.monobank.ua/api/merchant"
MONOBANK_TOKEN = os.environ.get('MONOBANK_TOKEN')

# Pricing
PREMIUM_PRICE_USD = 7  # $7
PREMIUM_PRICE_UAH = 280  # 280 грн (примерный курс)
PREMIUM_DURATION_DAYS = 30

# Use USD for international users (Europe)
USE_UAH = False  # Set to True to use UAH


async def create_monobank_invoice(user_id: str, redirect_url: str, webhook_url: str) -> Dict:
    """
    Create Monobank invoice for premium subscription
    
    Args:
        user_id: User identifier
        redirect_url: URL to redirect after payment
        webhook_url: URL for webhook callback
        
    Returns:
        Dict with invoiceId and pageUrl
    """
    url = f"{MONOBANK_API_URL}/invoice/create"
    
    headers = {
        "X-Token": MONOBANK_TOKEN,
        "Content-Type": "application/json"
    }
    
    # Choose currency and amount
    if USE_UAH:
        amount = PREMIUM_PRICE_UAH * 100  # Convert to kopecks
        currency_code = 980  # UAH
        price_display = f"{PREMIUM_PRICE_UAH} грн"
    else:
        amount = PREMIUM_PRICE_USD * 100  # Convert to cents
        currency_code = 840  # USD
        price_display = f"${PREMIUM_PRICE_USD}"
    
    payload = {
        "amount": amount,
        "ccy": currency_code,
        "merchantPaymInfo": {
            "reference": user_id,
            "destination": f"Market Now Premium Subscription - 30 days ({price_display})",
            "comment": f"Premium subscription for user {user_id}"
        },
        "redirectUrl": redirect_url,
        "webHookUrl": webhook_url,
        "validity": 3600,  # 1 hour validity
        "paymentType": "debit"
    }
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload, headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    logger.info(f"Invoice created for user {user_id}: {data.get('invoiceId')}")
                    return {
                        "invoiceId": data.get("invoiceId"),
                        "pageUrl": data.get("pageUrl"),
                        "amount": PREMIUM_PRICE_UAH if USE_UAH else PREMIUM_PRICE_USD,
                        "currency": "UAH" if USE_UAH else "USD"
                    }
                else:
                    error_text = await response.text()
                    logger.error(f"Monobank API error: {response.status} - {error_text}")
                    raise HTTPException(
                        status_code=response.status,
                        detail=f"Ошибка создания инвойса: {error_text}"
                    )
    except aiohttp.ClientError as e:
        logger.error(f"Network error creating invoice: {e}")
        raise HTTPException(
            status_code=500,
            detail="Ошибка подключения к Monobank API"
        )


async def verify_monobank_signature(request_body: bytes, signature: str) -> bool:
    """
    Verify Monobank webhook signature
    
    Note: Monobank uses X-Sign header with base64-encoded signature
    For production, implement proper signature verification
    """
    # For now, we'll accept all webhooks
    # In production, verify using public key from Monobank
    return True


def calculate_premium_expiry() -> datetime:
    """Calculate premium subscription expiry date (30 days from now)"""
    return datetime.now(timezone.utc) + timedelta(days=PREMIUM_DURATION_DAYS)


async def activate_premium_subscription(db, user_id: str, invoice_id: str, amount: int) -> bool:
    """
    Activate premium subscription for user
    
    Args:
        db: MongoDB database connection
        user_id: User identifier
        invoice_id: Monobank invoice ID
        amount: Payment amount in kopecks
        
    Returns:
        True if activation successful
    """
    try:
        # Verify amount (check both UAH and USD)
        expected_uah = PREMIUM_PRICE_UAH * 100
        expected_usd = PREMIUM_PRICE_USD * 100
        
        if amount not in [expected_uah, expected_usd]:
            logger.warning(f"Payment amount mismatch: expected {expected_uah} (UAH) or {expected_usd} (USD), got {amount}")
            # Don't fail - still activate if amount is close enough
            if amount < expected_usd * 100 or amount > expected_uah * 100 * 2:
                logger.error(f"Amount too far from expected: {amount}")
                return False
        
        # Calculate expiry
        premium_until = calculate_premium_expiry()
        
        # Update or create user
        result = await db.users.update_one(
            {"user_id": user_id},
            {
                "$set": {
                    "user_id": user_id,
                    "is_premium": True,
                    "premium_until": premium_until.isoformat(),
                    "last_payment_invoice": invoice_id,
                    "last_payment_date": datetime.now(timezone.utc).isoformat(),
                    "last_payment_amount": amount
                }
            },
            upsert=True
        )
        
        logger.info(f"Premium activated for user {user_id} until {premium_until}")
        return True
        
    except Exception as e:
        logger.error(f"Error activating premium for user {user_id}: {e}")
        return False


async def check_premium_status(db, user_id: str) -> Dict:
    """
    Check if user has active premium subscription
    
    Returns:
        Dict with is_premium and premium_until
    """
    try:
        user = await db.users.find_one({"user_id": user_id}, {"_id": 0})
        
        if not user:
            return {"is_premium": False, "premium_until": None}
        
        is_premium = user.get("is_premium", False)
        premium_until_str = user.get("premium_until")
        
        # Check if premium expired
        if is_premium and premium_until_str:
            premium_until = datetime.fromisoformat(premium_until_str)
            now = datetime.now(timezone.utc)
            
            if now > premium_until:
                # Expired - deactivate
                await db.users.update_one(
                    {"user_id": user_id},
                    {"$set": {"is_premium": False}}
                )
                is_premium = False
                premium_until_str = None
        
        return {
            "is_premium": is_premium,
            "premium_until": premium_until_str
        }
        
    except Exception as e:
        logger.error(f"Error checking premium status for user {user_id}: {e}")
        return {"is_premium": False, "premium_until": None}

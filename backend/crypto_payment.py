"""
USDT (TRC-20) Payment Integration
"""
import os
import logging
import random
from datetime import datetime, timezone, timedelta
from typing import Dict, Optional
import aiohttp
from fastapi import HTTPException

logger = logging.getLogger(__name__)

# Configuration
USDT_WALLET_ADDRESS = os.environ.get('USDT_WALLET_ADDRESS')
USDT_CONTRACT_ADDRESS = "TR7NHqjeKQxGTCi8q8ZY4pL8otSzgjLj6t"  # USDT on TRON
TRONSCAN_API = "https://apilist.tronscan.org/api"
PREMIUM_PRICE_USD = 7.0
PREMIUM_DURATION_DAYS = 30


def generate_unique_amount(base_price: float = PREMIUM_PRICE_USD) -> float:
    """Generate unique payment amount by adding random cents"""
    random_cents = random.randint(1, 99) / 1000  # 0.001 to 0.099
    return round(base_price + random_cents, 3)


async def create_crypto_payment(db, user_id: str, email: str) -> Dict:
    """
    Create new crypto payment record with unique amount
    
    Args:
        db: MongoDB database
        user_id: User identifier
        email: User email
        
    Returns:
        Dict with payment details
    """
    try:
        # Generate unique amount
        amount = generate_unique_amount()
        
        # Create payment record
        payment = {
            "payment_id": f"crypto_{int(datetime.now(timezone.utc).timestamp())}_{user_id[:8]}",
            "user_id": user_id,
            "email": email,
            "amount": amount,
            "currency": "USDT",
            "wallet_address": USDT_WALLET_ADDRESS,
            "status": "pending",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "expires_at": (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat(),
            "tx_hash": None,
            "confirmed_at": None
        }
        
        # Save to database
        await db.crypto_payments.insert_one(payment)
        
        logger.info(f"Crypto payment created: {payment['payment_id']} for user {user_id}, amount: {amount} USDT")
        
        return {
            "success": True,
            "payment_id": payment["payment_id"],
            "amount": amount,
            "wallet_address": USDT_WALLET_ADDRESS,
            "currency": "USDT",
            "network": "TRC-20 (TRON)",
            "expires_at": payment["expires_at"]
        }
        
    except Exception as e:
        logger.error(f"Error creating crypto payment: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def check_payment_status(db, payment_id: str) -> Dict:
    """
    Check status of crypto payment
    
    Args:
        db: MongoDB database
        payment_id: Payment identifier
        
    Returns:
        Dict with payment status
    """
    try:
        payment = await db.crypto_payments.find_one({"payment_id": payment_id})
        
        if not payment:
            raise HTTPException(status_code=404, detail="Payment not found")
        
        # Check if expired
        expires_at = datetime.fromisoformat(payment["expires_at"])
        if datetime.now(timezone.utc) > expires_at and payment["status"] == "pending":
            await db.crypto_payments.update_one(
                {"payment_id": payment_id},
                {"$set": {"status": "expired"}}
            )
            payment["status"] = "expired"
        
        return {
            "payment_id": payment["payment_id"],
            "status": payment["status"],
            "amount": payment["amount"],
            "currency": payment["currency"],
            "wallet_address": payment.get("wallet_address", USDT_WALLET_ADDRESS),
            "tx_hash": payment.get("tx_hash"),
            "confirmed_at": payment.get("confirmed_at")
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error checking payment status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def verify_tron_transaction(amount: float) -> Optional[str]:
    """
    Check TronScan API for incoming USDT transaction with specific amount
    
    Args:
        amount: Expected payment amount
        
    Returns:
        Transaction hash if found, None otherwise
    """
    try:
        url = f"{TRONSCAN_API}/token_trc20/transfers"
        params = {
            "limit": "50",
            "start": "0",
            "sort": "-timestamp",
            "relatedAddress": USDT_WALLET_ADDRESS,
            "contractAddress": USDT_CONTRACT_ADDRESS
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.get(url, params=params, timeout=10) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    # Check recent transactions
                    for tx in data.get("token_transfers", []):
                        # Check if transaction is TO our wallet
                        if tx.get("to_address") == USDT_WALLET_ADDRESS:
                            # USDT has 6 decimals
                            tx_amount = float(tx.get("quant", 0)) / 1_000_000
                            
                            # Match amount (with small tolerance for rounding)
                            if abs(tx_amount - amount) < 0.001:
                                tx_hash = tx.get("transaction_id")
                                logger.info(f"Found matching transaction: {tx_hash}, amount: {tx_amount} USDT")
                                return tx_hash
                
                return None
                
    except Exception as e:
        logger.error(f"Error verifying TRON transaction: {e}")
        return None


async def activate_premium_for_crypto_payment(db, payment_id: str, tx_hash: str) -> bool:
    """
    Activate premium subscription after successful crypto payment
    
    Args:
        db: MongoDB database
        payment_id: Payment identifier
        tx_hash: Transaction hash
        
    Returns:
        True if activation successful
    """
    try:
        payment = await db.crypto_payments.find_one({"payment_id": payment_id})
        
        if not payment:
            logger.error(f"Payment not found: {payment_id}")
            return False
        
        if payment["status"] == "completed":
            logger.warning(f"Payment already completed: {payment_id}")
            return True
        
        # Update payment status
        await db.crypto_payments.update_one(
            {"payment_id": payment_id},
            {
                "$set": {
                    "status": "completed",
                    "tx_hash": tx_hash,
                    "confirmed_at": datetime.now(timezone.utc).isoformat()
                }
            }
        )
        
        # Activate premium for user
        user_id = payment["user_id"]
        premium_until = datetime.now(timezone.utc) + timedelta(days=PREMIUM_DURATION_DAYS)
        
        await db.users.update_one(
            {"id": user_id},
            {
                "$set": {
                    "is_premium": True,
                    "premium_until": premium_until.isoformat(),
                    "last_payment_date": datetime.now(timezone.utc).isoformat(),
                    "last_payment_amount": payment["amount"],
                    "last_payment_type": "crypto_usdt"
                }
            }
        )
        
        logger.info(f"Premium activated for user {user_id} via crypto payment {payment_id}")
        return True
        
    except Exception as e:
        logger.error(f"Error activating premium: {e}")
        return False

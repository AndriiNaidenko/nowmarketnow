"""
Background worker to monitor incoming USDT TRC-20 transactions
"""
import os
import sys
import asyncio
import logging
from datetime import datetime, timezone
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Import crypto payment functions
from crypto_payment import verify_tron_transaction, activate_premium_for_crypto_payment

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
db_name = os.environ.get('DB_NAME', 'market_now')
client = AsyncIOMotorClient(mongo_url)
db = client[db_name]


async def update_heartbeat():
    """Update worker heartbeat in system_status collection"""
    try:
        await db.system_status.update_one(
            {"_id": "crypto_monitor_worker"},
            {
                "$set": {
                    "last_heartbeat": datetime.now(timezone.utc).isoformat(),
                    "status": "running"
                }
            },
            upsert=True
        )
    except Exception as e:
        logger.error(f"Failed to update heartbeat: {e}")


async def monitor_pending_payments():
    """Check all pending crypto payments and verify on blockchain"""
    try:
        # Find all pending payments
        pending_payments = await db.crypto_payments.find({"status": "pending"}).to_list(length=100)
        
        if not pending_payments:
            return
        
        logger.info(f"Checking {len(pending_payments)} pending crypto payments...")
        
        for payment in pending_payments:
            payment_id = payment["payment_id"]
            amount = payment["amount"]
            
            # Check if expired
            expires_at = datetime.fromisoformat(payment["expires_at"])
            if datetime.now(timezone.utc) > expires_at:
                await db.crypto_payments.update_one(
                    {"payment_id": payment_id},
                    {"$set": {"status": "expired"}}
                )
                logger.info(f"Payment {payment_id} expired")
                continue
            
            # Verify transaction on blockchain
            tx_hash = await verify_tron_transaction(amount)
            
            if tx_hash:
                logger.info(f"✓ Payment confirmed! {payment_id}, tx: {tx_hash}")
                
                # Activate premium
                success = await activate_premium_for_crypto_payment(db, payment_id, tx_hash)
                
                if success:
                    logger.info(f"✓ Premium activated for payment {payment_id}")
                    
                    # Send email notification
                    try:
                        from email_service import send_premium_activated_email
                        user = await db.users.find_one({"id": payment["user_id"]})
                        if user and user.get('email'):
                            premium_until = user.get('premium_until')
                            if premium_until:
                                if isinstance(premium_until, str):
                                    premium_until = datetime.fromisoformat(premium_until)
                                premium_until = premium_until.strftime('%d.%m.%Y')
                            
                            send_premium_activated_email(
                                email=user['email'],
                                expires_at=premium_until
                            )
                            logger.info(f"✓ Activation email sent to {user['email']}")
                    except Exception as e:
                        logger.error(f"Failed to send activation email: {e}")
                else:
                    logger.error(f"✗ Failed to activate premium for payment {payment_id}")
        
    except Exception as e:
        logger.error(f"Error monitoring payments: {e}", exc_info=True)


async def main():
    """Main worker loop"""
    logger.info("🚀 Crypto payment monitor worker started")
    logger.info(f"Monitoring wallet: {os.environ.get('USDT_WALLET_ADDRESS')}")
    
    while True:
        try:
            # Update heartbeat
            await update_heartbeat()
            
            await monitor_pending_payments()
            
            # Check every 30 seconds
            await asyncio.sleep(30)
            
        except KeyboardInterrupt:
            logger.info("Worker stopped by user")
            break
        except Exception as e:
            logger.error(f"Worker error: {e}", exc_info=True)
            await asyncio.sleep(60)  # Wait longer on error
    
    client.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Worker shutting down...")
        sys.exit(0)

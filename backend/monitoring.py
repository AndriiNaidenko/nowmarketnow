"""
Monitoring and Alerting System
Sends email alerts when critical issues are detected
"""
import asyncio
import logging
import os
from datetime import datetime, timezone, timedelta
from email_service import send_email
from motor.motor_asyncio import AsyncIOMotorClient

logger = logging.getLogger(__name__)

# Configuration
ALERT_EMAIL = os.environ.get('ALERT_EMAIL', os.environ.get('SENDER_EMAIL', ''))
ALERT_THRESHOLD_MINUTES = 30  # Alert if worker hasn't run for 30 minutes
ALERT_COOLDOWN_HOURS = 2  # Don't send same alert more than once every 2 hours


class MonitoringSystem:
    """Monitoring system for tracking service health"""
    
    def __init__(self, db):
        self.db = db
        self.last_alerts = {}
    
    async def can_send_alert(self, alert_key: str) -> bool:
        """Check if we can send this alert (respects cooldown)"""
        last_sent = self.last_alerts.get(alert_key)
        
        if not last_sent:
            return True
        
        elapsed = (datetime.now(timezone.utc) - last_sent).total_seconds() / 3600
        return elapsed >= ALERT_COOLDOWN_HOURS
    
    async def record_alert(self, alert_key: str):
        """Record that we sent an alert"""
        self.last_alerts[alert_key] = datetime.now(timezone.utc)
        
        # Also store in database
        await self.db.monitoring_alerts.insert_one({
            "alert_key": alert_key,
            "sent_at": datetime.now(timezone.utc).isoformat()
        })
    
    async def check_worker_health(self, worker_name: str) -> dict:
        """Check if worker is healthy"""
        try:
            status = await self.db.system_status.find_one({"_id": worker_name})
            
            if not status:
                return {
                    "healthy": False,
                    "issue": "no_status",
                    "message": f"No status record found for {worker_name}"
                }
            
            # Check last run time
            last_run = status.get('last_run')
            if not last_run:
                return {
                    "healthy": False,
                    "issue": "no_last_run",
                    "message": f"{worker_name} has never run"
                }
            
            last_run_time = datetime.fromisoformat(last_run)
            minutes_since_run = (datetime.now(timezone.utc) - last_run_time).total_seconds() / 60
            
            if minutes_since_run > ALERT_THRESHOLD_MINUTES:
                return {
                    "healthy": False,
                    "issue": "stale",
                    "message": f"{worker_name} hasn't run for {minutes_since_run:.1f} minutes",
                    "last_run": last_run,
                    "minutes_since_run": minutes_since_run
                }
            
            # Check for errors
            if status.get('status') == 'error':
                return {
                    "healthy": False,
                    "issue": "error_status",
                    "message": f"{worker_name} reported error: {status.get('error', 'Unknown error')}",
                    "error": status.get('error')
                }
            
            # Check heartbeat if available
            heartbeat = await self.db.system_status.find_one({"_id": f"{worker_name}_heartbeat"})
            if heartbeat:
                last_heartbeat = datetime.fromisoformat(heartbeat.get('last_heartbeat'))
                minutes_since_heartbeat = (datetime.now(timezone.utc) - last_heartbeat).total_seconds() / 60
                
                if minutes_since_heartbeat > 20:  # 20 minutes without heartbeat is concerning
                    return {
                        "healthy": False,
                        "issue": "stale_heartbeat",
                        "message": f"{worker_name} heartbeat is {minutes_since_heartbeat:.1f} minutes old",
                        "minutes_since_heartbeat": minutes_since_heartbeat
                    }
            
            return {
                "healthy": True,
                "message": f"{worker_name} is healthy",
                "last_run": last_run
            }
            
        except Exception as e:
            logger.error(f"Error checking {worker_name} health: {e}")
            return {
                "healthy": False,
                "issue": "check_failed",
                "message": f"Failed to check {worker_name}: {str(e)}"
            }
    
    async def send_alert_email(self, subject: str, message: str):
        """Send alert email"""
        if not ALERT_EMAIL:
            logger.warning("No alert email configured, skipping alert")
            return
        
        try:
            html_message = f"""
            <html>
            <body style="font-family: Arial, sans-serif; padding: 20px;">
                <h2 style="color: #d32f2f;">⚠️ System Alert</h2>
                <div style="background-color: #fff3e0; border-left: 4px solid #ff9800; padding: 15px; margin: 20px 0;">
                    <p style="margin: 0; color: #333;">{message}</p>
                </div>
                <p style="color: #666; font-size: 12px;">
                    Time: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}<br>
                    System: Рынок Сейчас (Market Now)
                </p>
                <p style="color: #666; font-size: 12px;">
                    This is an automated alert from your monitoring system.
                </p>
            </body>
            </html>
            """
            
            await send_email(
                to_email=ALERT_EMAIL,
                subject=f"[ALERT] {subject}",
                html_content=html_message
            )
            
            logger.info(f"Alert email sent to {ALERT_EMAIL}")
            
        except Exception as e:
            logger.error(f"Failed to send alert email: {e}")
    
    async def check_all_workers(self):
        """Check health of all workers and send alerts if needed"""
        workers_to_check = [
            'background_worker',
            'telegram_poster_worker',
            'daily_top_worker'
        ]
        
        issues_found = []
        
        for worker_name in workers_to_check:
            health_status = await self.check_worker_health(worker_name)
            
            if not health_status['healthy']:
                alert_key = f"{worker_name}_{health_status['issue']}"
                
                # Check if we can send this alert
                if await self.can_send_alert(alert_key):
                    issues_found.append({
                        "worker": worker_name,
                        "issue": health_status['issue'],
                        "message": health_status['message']
                    })
                    
                    await self.record_alert(alert_key)
        
        # Send consolidated alert if there are issues
        if issues_found:
            subject = f"{len(issues_found)} Worker(s) Need Attention"
            
            message_parts = ["<h3>Issues detected:</h3><ul>"]
            for issue in issues_found:
                message_parts.append(f"<li><strong>{issue['worker']}</strong>: {issue['message']}</li>")
            message_parts.append("</ul>")
            message_parts.append("<p>Please check the system status and logs.</p>")
            
            message = "".join(message_parts)
            
            await self.send_alert_email(subject, message)
            
            return {
                "status": "alerts_sent",
                "issues_count": len(issues_found),
                "issues": issues_found
            }
        
        return {
            "status": "all_healthy",
            "message": "All workers are healthy"
        }


async def monitoring_loop():
    """Main monitoring loop"""
    logger.info("🔍 Monitoring system starting...")
    
    # Connect to MongoDB
    MONGO_URL = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
    DB_NAME = os.environ.get('DB_NAME', 'test_database')
    
    client = AsyncIOMotorClient(MONGO_URL)
    db = client[DB_NAME]
    
    try:
        await db.command('ping')
        logger.info("✓ Connected to MongoDB")
    except Exception as e:
        logger.error(f"✗ Failed to connect to MongoDB: {e}")
        return
    
    monitoring = MonitoringSystem(db)
    
    # Check every 10 minutes
    CHECK_INTERVAL = 600
    
    while True:
        try:
            logger.info("Running health checks...")
            result = await monitoring.check_all_workers()
            
            if result['status'] == 'all_healthy':
                logger.info("✓ All workers healthy")
            else:
                logger.warning(f"⚠️ {result['issues_count']} issues found and alerts sent")
            
            # Wait before next check
            await asyncio.sleep(CHECK_INTERVAL)
            
        except KeyboardInterrupt:
            logger.info("Monitoring stopped by user")
            break
        except Exception as e:
            logger.error(f"Error in monitoring loop: {e}")
            await asyncio.sleep(60)  # Wait a minute before retrying


if __name__ == "__main__":
    asyncio.run(monitoring_loop())

"""
Email service using Resend API for sending verification codes and transactional emails
"""
import os
import logging
import resend
from typing import Optional

logger = logging.getLogger(__name__)

# Initialize Resend
RESEND_API_KEY = os.environ.get('RESEND_API_KEY')
SENDER_EMAIL = os.environ.get('SENDER_EMAIL', 'noreply@rynoksejchas.ru')
FRONTEND_URL = os.environ.get('FRONTEND_URL', 'https://ai-news-platform.preview.emergentagent.com')

resend.api_key = RESEND_API_KEY


def send_verification_code_email(email: str, code: str, username: Optional[str] = None) -> bool:
    """
    Send email verification code to user
    
    Args:
        email: Recipient email address
        code: 6-digit verification code
        username: Optional username for personalization
        
    Returns:
        True if email sent successfully, False otherwise
    """
    try:
        greeting = f"Hello, {username}!" if username else "Hello!"
        
        html_content = f"""
        <html>
            <head>
                <style>
                    body {{ font-family: Arial, sans-serif; color: #333; }}
                    .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                    .header {{ background: linear-gradient(135deg, #06b6d4 0%, #8b5cf6 100%); color: white; padding: 30px; border-radius: 10px; text-align: center; }}
                    .content {{ background: #f9fafb; padding: 30px; border-radius: 10px; margin-top: 20px; }}
                    .code-box {{ background: white; border: 2px solid #06b6d4; padding: 20px; border-radius: 10px; text-align: center; margin: 20px 0; }}
                    .code {{ font-size: 32px; font-weight: bold; color: #06b6d4; letter-spacing: 5px; font-family: monospace; }}
                    .footer {{ color: #666; font-size: 12px; margin-top: 20px; text-align: center; }}
                    .warning {{ background: #fef3c7; border-left: 4px solid #f59e0b; padding: 12px; margin: 20px 0; }}
                </style>
            </head>
            <body>
                <div class="container">
                    <div class="header">
                        <h1>🔐 Verification Code</h1>
                        <p>Market Now - AI-powered crypto analytics</p>
                    </div>
                    <div class="content">
                        <p>{greeting}</p>
                        <p>Thank you for registering with Market Now! To verify your email, please enter the following code:</p>
                        
                        <div class="code-box">
                            <div class="code">{code}</div>
                        </div>
                        
                        <div class="warning">
                            <strong>⏱ Important:</strong> This code is valid for 15 minutes.
                        </div>
                        
                        <p>If you did not register for Market Now, please ignore this email.</p>
                    </div>
                    <div class="footer">
                        <p>© 2025 Market Now. All rights reserved.</p>
                        <p>Market Now - AI-powered crypto analytics</p>
                        <p>nowmarketnow.com</p>
                    </div>
                </div>
            </body>
        </html>
        """
        
        text_content = f"""
        Verification Code - Market Now
        
        {greeting}
        
        Thank you for registering with Market Now!
        
        Your verification code: {code}
        
        This code is valid for 15 minutes.
        
        If you did not register for Market Now, please ignore this email.
        
        © 2025 Market Now
        """
        
        params = {
            "from": SENDER_EMAIL,
            "to": [email],
            "subject": f"Your verification code: {code}",
            "html": html_content,
            "text": text_content,
        }
        
        response = resend.Emails.send(params)
        logger.info(f"Verification code email sent to {email}. Response ID: {response.get('id')}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send verification code email to {email}: {e}")
        return False


def send_password_reset_code_email(email: str, code: str, username: Optional[str] = None) -> bool:
    """
    Send password reset code to user
    
    Args:
        email: Recipient email address
        code: 6-digit reset code
        username: Optional username for personalization
        
    Returns:
        True if email sent successfully, False otherwise
    """
    try:
        greeting = f"Hello, {username}!" if username else "Hello!"
        
        html_content = f"""
        <html>
            <head>
                <style>
                    body {{ font-family: Arial, sans-serif; color: #333; }}
                    .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                    .header {{ background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%); color: white; padding: 30px; border-radius: 10px; text-align: center; }}
                    .content {{ background: #f9fafb; padding: 30px; border-radius: 10px; margin-top: 20px; }}
                    .code-box {{ background: white; border: 2px solid #ef4444; padding: 20px; border-radius: 10px; text-align: center; margin: 20px 0; }}
                    .code {{ font-size: 32px; font-weight: bold; color: #ef4444; letter-spacing: 5px; font-family: monospace; }}
                    .footer {{ color: #666; font-size: 12px; margin-top: 20px; text-align: center; }}
                    .warning {{ background: #fee2e2; border-left: 4px solid #ef4444; padding: 12px; margin: 20px 0; }}
                </style>
            </head>
            <body>
                <div class="container">
                    <div class="header">
                        <h1>🔑 Password Reset</h1>
                        <p>Market Now</p>
                    </div>
                    <div class="content">
                        <p>{greeting}</p>
                        <p>We received a request to reset the password for your account. Use the following code:</p>
                        
                        <div class="code-box">
                            <div class="code">{code}</div>
                        </div>
                        
                        <div class="warning">
                            <strong>🔒 Security:</strong> This code is valid for 15 minutes. Never share this code with anyone!
                        </div>
                        
                        <p>If you did not request a password reset, please contact us immediately.</p>
                    </div>
                    <div class="footer">
                        <p>© 2025 Market Now. All rights reserved.</p>
                        <p>Market Now - AI-powered crypto analytics</p>
                        <p>nowmarketnow.com</p>
                    </div>
                </div>
            </body>
        </html>
        """
        
        text_content = f"""
        Password Reset - Market Now
        
        {greeting}
        
        We received a request to reset the password for your account.
        
        Your password reset code: {code}
        
        This code is valid for 15 minutes.
        
        If you did not request a password reset, please contact us immediately.
        
        © 2025 Market Now
        """
        
        params = {
            "from": SENDER_EMAIL,
            "to": [email],
            "subject": f"Password reset code: {code}",
            "html": html_content,
            "text": text_content,
        }
        
        response = resend.Emails.send(params)
        logger.info(f"Password reset code email sent to {email}. Response ID: {response.get('id')}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send password reset email to {email}: {e}")
        return False


def send_premium_activated_email(email: str, username: Optional[str] = None, expires_at: Optional[str] = None) -> bool:
    """
    Send email notifying user that premium has been activated
    
    Args:
        email: Recipient email address
        username: Optional username
        expires_at: Premium expiration date
        
    Returns:
        True if email sent successfully, False otherwise
    """
    try:
        greeting = f"Hello, {username}!" if username else "Hello!"
        expiry_text = f"until {expires_at}" if expires_at else ""
        
        html_content = f"""
        <html>
            <head>
                <style>
                    body {{ font-family: Arial, sans-serif; color: #333; }}
                    .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                    .header {{ background: linear-gradient(135deg, #8b5cf6 0%, #a855f7 100%); color: white; padding: 30px; border-radius: 10px; text-align: center; }}
                    .content {{ background: #f9fafb; padding: 30px; border-radius: 10px; margin-top: 20px; }}
                    .success-box {{ background: white; border: 2px solid #8b5cf6; padding: 20px; border-radius: 10px; text-align: center; margin: 20px 0; }}
                    .footer {{ color: #666; font-size: 12px; margin-top: 20px; text-align: center; }}
                    ul {{ text-align: left; }}
                </style>
            </head>
            <body>
                <div class="container">
                    <div class="header">
                        <h1>👑 Premium Activated!</h1>
                        <p>Market Now</p>
                    </div>
                    <div class="content">
                        <p>{greeting}</p>
                        <p>Your Premium subscription has been successfully activated {expiry_text}!</p>
                        
                        <div class="success-box">
                            <h2 style="color: #8b5cf6;">✨ You now have access to:</h2>
                            <ul>
                                <li>🎯 Deep AI news analysis</li>
                                <li>📊 Price change scenarios</li>
                                <li>⚡ Timeframe analysis</li>
                                <li>🔮 AI predictions and recommendations</li>
                            </ul>
                        </div>
                        
                        <p>Start using all features right now!</p>
                        <p><a href="{FRONTEND_URL}" style="color: #8b5cf6; text-decoration: none;">Go to site →</a></p>
                    </div>
                    <div class="footer">
                        <p>© 2025 Market Now. All rights reserved.</p>
                    </div>
                </div>
            </body>
        </html>
        """
        
        params = {
            "from": SENDER_EMAIL,
            "to": [email],
            "subject": "🎉 Your Premium subscription is activated!",
            "html": html_content,
        }
        
        response = resend.Emails.send(params)
        logger.info(f"Premium activated email sent to {email}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send premium activated email to {email}: {e}")
        return False

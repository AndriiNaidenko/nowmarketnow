"""
Data models for multilingual support
"""
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict
import uuid
from datetime import datetime, timezone


class NewsArticle(BaseModel):
    """Multilingual news article model"""
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    
    # English version
    title_en: str = ""
    content_en: str = ""
    tags_en: List[str] = Field(default_factory=list)
    
    # Russian version
    title_ru: str = ""
    content_ru: str = ""
    tags_ru: List[str] = Field(default_factory=list)
    
    # Common fields
    source_name: str
    source_url: str
    image_url: Optional[str] = None
    published_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    analyzed: bool = False
    is_published: bool = False  # Only show on site when True
    is_top: bool = False
    
    # Ranking fields
    source_reliability: int = 2  # 1-3 (1=low, 2=medium, 3=high)
    social_buzz: int = 0  # 0-3
    top_score: float = 0.0
    source_type: str = "news"  # "news" | "tweet"
    
    # Daily top news
    is_daily_top: bool = False  # True if in today's top-6
    daily_top_date: Optional[str] = None  # Date when added to daily top (YYYY-MM-DD)
    
    # Legacy compatibility
    @property
    def title(self) -> str:
        return self.title_en or self.title_ru
    
    @property
    def content(self) -> str:
        return self.content_en or self.content_ru
    
    @property
    def coins(self) -> List[str]:
        return self.tags_en or self.tags_ru


class MarketImpact(BaseModel):
    level_en: str = ""
    level_ru: str = ""
    sentiment_en: str = ""
    sentiment_ru: str = ""
    score: int = Field(ge=1, le=3)
    
    # Legacy compatibility
    @property
    def level(self) -> str:
        return self.level_en or self.level_ru
    
    @property
    def sentiment(self) -> str:
        return self.sentiment_en or self.sentiment_ru


class FreeContent(BaseModel):
    """Free analysis content in both languages"""
    # English
    headline_en: str = ""
    brief_description_en: str = ""
    for_beginners_en: str = ""
    
    # Russian
    headline_ru: str = ""
    brief_description_ru: str = ""
    for_beginners_ru: str = ""
    
    # Common
    tags_en: List[str] = Field(default_factory=list)
    tags_ru: List[str] = Field(default_factory=list)
    market_impact: MarketImpact
    
    # Legacy compatibility
    @property
    def headline(self) -> str:
        return self.headline_en or self.headline_ru
    
    @property
    def brief_description(self) -> str:
        return self.brief_description_en or self.brief_description_ru
    
    @property
    def for_beginners(self) -> str:
        return self.for_beginners_en or self.for_beginners_ru
    
    @property
    def tags(self) -> List[str]:
        return self.tags_en or self.tags_ru


class PremiumContent(BaseModel):
    """Premium analysis content in both languages"""
    # English
    context_analysis_en: str = ""
    market_connection_en: str = ""
    scenarios_en: Dict[str, str] = Field(default_factory=dict)
    price_analysis_en: Optional[str] = None
    timeframes_en: Dict[str, str] = Field(default_factory=dict)
    risks_en: List[str] = Field(default_factory=list)
    disclaimer_en: str = ""
    
    # Russian
    context_analysis_ru: str = ""
    market_connection_ru: str = ""
    scenarios_ru: Dict[str, str] = Field(default_factory=dict)
    price_analysis_ru: Optional[str] = None
    timeframes_ru: Dict[str, str] = Field(default_factory=dict)
    risks_ru: List[str] = Field(default_factory=list)
    disclaimer_ru: str = ""
    
    # AI Opinion
    probability_of_growth_24h: Optional[int] = None  # 0-100%
    market_risk: Optional[str] = None  # "low" | "medium" | "high"
    best_asset_today: Optional[str] = None
    
    # Legacy compatibility
    @property
    def context_analysis(self) -> str:
        return self.context_analysis_en or self.context_analysis_ru
    
    @property
    def market_connection(self) -> str:
        return self.market_connection_en or self.market_connection_ru
    
    @property
    def scenarios(self) -> Dict[str, str]:
        return self.scenarios_en or self.scenarios_ru
    
    @property
    def price_analysis(self) -> Optional[str]:
        return self.price_analysis_en or self.price_analysis_ru
    
    @property
    def timeframes(self) -> Dict[str, str]:
        return self.timeframes_en or self.timeframes_ru
    
    @property
    def risks(self) -> List[str]:
        return self.risks_en or self.risks_ru
    
    @property
    def disclaimer(self) -> str:
        return self.disclaimer_en or self.disclaimer_ru


class NewsAnalysis(BaseModel):
    """Multilingual news analysis"""
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    news_id: str
    source_info: str
    free_content: FreeContent
    premium_content: PremiumContent
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Analysis caching and status
    analysis_status: str = "none"  # "none" | "in_progress" | "ready"
    analysis_updated_at: Optional[datetime] = None


class CryptoPrice(BaseModel):
    symbol: str
    name: str
    current_price: float
    price_change_24h: float
    price_change_percentage_24h: float
    market_cap: float
    volume_24h: float


class User(BaseModel):
    """User model with authentication"""
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: str
    password_hash: str
    
    # Email verification
    email_verified: bool = False
    verification_code: Optional[str] = None
    verification_code_expires: Optional[datetime] = None
    
    # Admin access
    is_admin: bool = False
    
    # Premium subscription
    is_premium: bool = False
    premium_until: Optional[datetime] = None
    
    # Payment tracking
    last_payment_invoice: Optional[str] = None
    last_payment_date: Optional[datetime] = None
    last_payment_amount: Optional[int] = None
    
    # Account metadata
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_login: Optional[datetime] = None
    
    # Password reset
    reset_code: Optional[str] = None
    reset_code_expires: Optional[datetime] = None


class UserLogin(BaseModel):
    """Login request model"""
    email: str
    password: str


class UserRegister(BaseModel):
    """Registration request model"""
    email: str
    password: str


class EmailVerification(BaseModel):
    """Email verification with code"""
    email: str
    code: str


class ResendVerificationCode(BaseModel):
    """Request to resend verification code"""
    email: str
    
    
class PasswordResetRequest(BaseModel):
    """Password reset request"""
    email: str


class PasswordResetWithCode(BaseModel):
    """Password reset with code"""
    email: str
    code: str
    new_password: str

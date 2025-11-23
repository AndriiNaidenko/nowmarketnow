#!/usr/bin/env python3
"""
Test script to verify OpenAI API integration with GPT-5.1
"""
import os
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from openai import AsyncOpenAI

# Load environment variables
ROOT_DIR = Path(__file__).parent / "backend"
load_dotenv(ROOT_DIR / '.env')

async def test_openai_connection():
    """Test OpenAI API connection and GPT-5.1 model"""
    
    api_key = os.environ.get('OPENAI_API_KEY')
    if not api_key:
        print("❌ OPENAI_API_KEY not found in environment")
        return False
    
    print(f"✓ API Key found: {api_key[:20]}...")
    
    try:
        client = AsyncOpenAI(api_key=api_key)
        
        print("\n🧪 Testing GPT-5.1 model...")
        
        completion = await client.chat.completions.create(
            model="gpt-5.1",
            messages=[
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": "Say 'Hello from GPT-5.1!' if you're working correctly."}
            ],
            temperature=0.7,
            max_completion_tokens=100
        )
        
        response = completion.choices[0].message.content
        print(f"✅ GPT-5.1 Response: {response}")
        
        # Test translation capability
        print("\n🧪 Testing translation (crypto news)...")
        
        translation_completion = await client.chat.completions.create(
            model="gpt-5.1",
            messages=[
                {"role": "system", "content": "You are a professional translator for cryptocurrency news."},
                {"role": "user", "content": """Translate to Russian: 'Bitcoin reaches new all-time high of $95,000'
Respond ONLY with JSON: {"title_ru": "Russian translation"}"""}
            ],
            temperature=0.3,
            max_completion_tokens=200
        )
        
        translation = translation_completion.choices[0].message.content
        print(f"✅ Translation Response: {translation}")
        
        print("\n✅ All tests passed! OpenAI GPT-5.1 is working correctly.")
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == "__main__":
    result = asyncio.run(test_openai_connection())
    exit(0 if result else 1)

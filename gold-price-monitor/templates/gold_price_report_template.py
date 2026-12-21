#!/usr/bin/env python3
"""
Gold Price Report Generator Template

This script fetches current gold prices and exchange rates,
calculates CNY prices, and generates investment advice.

Usage:
    python3 gold_price_report.py

Output:
    Formatted report string to stdout

Dependencies:
    - urllib (standard library)
    - json (standard library)
    - datetime (standard library)

Note:
    This is a template script. Modify as needed for your specific use case.
"""

import json
import urllib.request
import urllib.error
from datetime import datetime
import sys

def get_gold_price():
    """
    Fetch current gold price in USD per ounce
    
    Returns:
        float: Gold price in USD/oz, or None if failed
    """
    try:
        url = "https://api.gold-api.com/price/XAU"
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=10) as response:
            data = json.loads(response.read().decode())
            return data.get('price', 0)
    except Exception as e:
        print(f"Error fetching gold price: {e}", file=sys.stderr)
        return None

def get_exchange_rate():
    """
    Fetch USD to CNY and CNH exchange rates
    
    Returns:
        tuple: (CNY_rate, CNH_rate) or (None, None) if failed
    """
    try:
        url = "https://open.er-api.com/v6/latest/USD"
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=10) as response:
            data = json.loads(response.read().decode())
            rates = data.get('rates', {})
            return rates.get('CNY', 6.8), rates.get('CNH', 6.79)
    except Exception as e:
        print(f"Error fetching exchange rates: {e}", file=sys.stderr)
        return None, None

def generate_investment_advice(usd_price, cny_rate):
    """
    Generate investment advice based on current price level
    
    Args:
        usd_price (float): Current gold price in USD
        cny_rate (float): Current USD/CNY exchange rate
    
    Returns:
        str: Investment advice text
    """
    if not usd_price or not cny_rate:
        return "Unable to generate investment advice"
    
    # Calculate CNY price per ounce
    cny_price_per_oz = usd_price * cny_rate
    
    # Price level analysis
    if usd_price > 4500:
        level = "historical high"
        advice = "Current gold price is at historical highs. Consider profit-taking or wait for pullback."
        position = "light positions"
    elif usd_price > 4000:
        level = "relatively high"
        advice = "Gold price is at relatively high levels. Control position size, avoid chasing highs."
        position = "control positions"
    elif usd_price > 3500:
        level = "medium level"
        advice = "Gold price is at medium levels. Consider moderate allocation based on risk tolerance."
        position = "moderate allocation"
    elif usd_price > 3000:
        level = "relatively low"
        advice = "Gold price is at relatively low levels. Good opportunity for gradual accumulation."
        position = "gradual accumulation"
    else:
        level = "historical low"
        advice = "Gold price is at historical lows. Excellent opportunity for building positions."
        position = "active accumulation"
    
    return f"""
Gold Investment Advice (for reference only):
1. Current Price Level: {level}
2. Position Sizing: {position}
3. Strategy: {advice}
4. Risk Warning: Gold prices are affected by global economic conditions, geopolitical events, and USD movements. Invest with caution.
"""

def format_price(price, currency="USD"):
    """Format price with appropriate currency symbol"""
    if currency == "USD":
        return f"${price:.2f}"
    elif currency == "CNY":
        return f"¥{price:.2f}"
    else:
        return f"{price:.2f}"

def main():
    """Main function to generate the gold price report"""
    
    # Fetch data
    gold_price_usd = get_gold_price()
    cny_rate, cnh_rate = get_exchange_rate()
    
    if gold_price_usd and cny_rate:
        # Calculate prices
        cny_price_per_oz = gold_price_usd * cny_rate
        cny_price_per_gram = cny_price_per_oz / 31.1035
        
        # Generate timestamp
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # Generate investment advice
        advice = generate_investment_advice(gold_price_usd, cny_rate)
        
        # Build report
        report = f"""
📊 Gold Price Report
Time: {now}

💰 Real-time Gold Price:
• International Price: {format_price(gold_price_usd)}/oz
• CNY Price: {format_price(cny_price_per_oz, 'CNY')}/oz ({format_price(cny_price_per_gram, 'CNY')}/g)

💱 Exchange Rate Information:
• USD/CNY: {cny_rate:.4f}
• USD/CNH: {cnh_rate:.4f}

📈 Price Conversion:
• 1 oz gold = {format_price(gold_price_usd)} = {format_price(cny_price_per_oz, 'CNY')}
• 1 g gold = {format_price(gold_price_usd/31.1035)} = {format_price(cny_price_per_gram, 'CNY')}

💡 {advice}
"""
        print(report)
        return True
    else:
        error_msg = "❌ Unable to fetch gold price or exchange rate data. Please check network connection or API service."
        print(error_msg)
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
# Gold Price API Integration Guide

## Primary API: Gold API

### Endpoint
```
GET https://api.gold-api.com/price/XAU
```

### Response Format
```json
{
  "currency": "USD",
  "currencySymbol": "$",
  "exchangeRate": 1.0,
  "name": "Gold",
  "price": 4487.600098,
  "symbol": "XAU",
  "updatedAt": "2026-05-27T07:25:18Z",
  "updatedAtReadable": "a few seconds ago"
}
```

### Rate Limits
- Free tier: 100 requests/day
- No authentication required
- Response time: ~200ms

### Error Responses
```json
{
  "error": "Rate limit exceeded",
  "message": "Too many requests"
}
```

## Exchange Rate API

### Endpoint
```
GET https://open.er-api.com/v6/latest/USD
```

### Response Format
```json
{
  "result": "success",
  "documentation": "https://www.exchangerate-api.com/docs",
  "terms_of_use": "https://www.exchangerate-api.com/terms",
  "time_last_update_unix": 1685185201,
  "time_last_update_utc": "Wed, 27 May 2026 00:00:01 +0000",
  "time_next_update_unix": 1685271601,
  "time_next_update_utc": "Thu, 28 May 2026 00:00:01 +0000",
  "base_code": "USD",
  "rates": {
    "USD": 1,
    "CNY": 6.8,
    "CNH": 6.79,
    "EUR": 0.92,
    "GBP": 0.79,
    "JPY": 149.5
  }
}
```

### Important Notes
- Updates daily at midnight UTC
- Free tier: 1500 requests/month
- No API key required for basic usage

## Implementation Patterns

### Basic Price Fetch
```python
import urllib.request
import json

def get_gold_price():
    try:
        url = "https://api.gold-api.com/price/XAU"
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=10) as response:
            data = json.loads(response.read().decode())
            return data.get('price', 0)
    except Exception as e:
        print(f"Error fetching gold price: {e}")
        return None
```

### Exchange Rate Fetch
```python
def get_exchange_rate():
    try:
        url = "https://open.er-api.com/v6/latest/USD"
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=10) as response:
            data = json.loads(response.read().decode())
            rates = data.get('rates', {})
            return rates.get('CNY', 6.8), rates.get('CNH', 6.79)
    except Exception as e:
        print(f"Error fetching exchange rates: {e}")
        return None, None
```

## Error Handling Strategies

### Timeout Handling
```python
import socket

def fetch_with_timeout(url, timeout=10):
    try:
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=timeout) as response:
            return json.loads(response.read().decode())
    except socket.timeout:
        print("Request timed out")
        return None
    except urllib.error.URLError as e:
        print(f"URL error: {e}")
        return None
```

### Retry Logic
```python
import time

def fetch_with_retry(url, max_retries=3, delay=1):
    for attempt in range(max_retries):
        try:
            req = urllib.request.Request(url)
            with urllib.request.urlopen(req, timeout=10) as response:
                return json.loads(response.read().decode())
        except Exception as e:
            if attempt == max_retries - 1:
                print(f"Failed after {max_retries} attempts: {e}")
                return None
            time.sleep(delay * (2 ** attempt))  # Exponential backoff
    return None
```

## Data Validation

### Price Validation
```python
def validate_price(price):
    if price is None:
        return False
    if not isinstance(price, (int, float)):
        return False
    if price <= 0 or price > 10000:  # Reasonable range for gold
        return False
    return True
```

### Exchange Rate Validation
```python
def validate_exchange_rate(rate):
    if rate is None:
        return False
    if not isinstance(rate, (int, float)):
        return False
    if rate <= 0 or rate > 20:  # Reasonable range for USD/CNY
        return False
    return True
```

## Caching Strategy

### Simple File Cache
```python
import json
import os
from datetime import datetime, timedelta

def get_cached_price(cache_file, max_age_hours=1):
    try:
        if not os.path.exists(cache_file):
            return None
        
        with open(cache_file, 'r') as f:
            cache_data = json.load(f)
        
        cached_time = datetime.fromisoformat(cache_data['timestamp'])
        if datetime.now() - cached_time > timedelta(hours=max_age_hours):
            return None
        
        return cache_data['price']
    except:
        return None

def save_to_cache(cache_file, price):
    try:
        cache_data = {
            'price': price,
            'timestamp': datetime.now().isoformat()
        }
        with open(cache_file, 'w') as f:
            json.dump(cache_data, f)
    except:
        pass
```

## Rate Limiting

### Respect API Limits
```python
import time

class RateLimiter:
    def __init__(self, max_calls, time_window):
        self.max_calls = max_calls
        self.time_window = time_window
        self.calls = []
    
    def can_call(self):
        now = time.time()
        self.calls = [call for call in self.calls if now - call < self.time_window]
        return len(self.calls) < self.max_calls
    
    def record_call(self):
        self.calls.append(time.time())

# Usage
gold_limiter = RateLimiter(max_calls=100, time_window=86400)  # 100/day
exchange_limiter = RateLimiter(max_calls=50, time_window=86400)  # 50/day
```

## Testing

### Mock API Responses
```python
def mock_gold_api_response():
    return {
        "currency": "USD",
        "price": 4487.60,
        "symbol": "XAU",
        "updatedAt": "2026-05-27T07:25:18Z"
    }

def mock_exchange_api_response():
    return {
        "base_code": "USD",
        "rates": {
            "CNY": 6.8,
            "CNH": 6.79
        }
    }
```

### Integration Test
```python
def test_gold_price_integration():
    price = get_gold_price()
    if price is None:
        print("❌ Gold price fetch failed")
        return False
    
    if not validate_price(price):
        print(f"❌ Invalid price: {price}")
        return False
    
    print(f"✅ Gold price: ${price:.2f}")
    return True
```

## Monitoring and Logging

### Simple Logging
```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

def log_api_call(api_name, success, response_time=None, error=None):
    if success:
        logger.info(f"{api_name} API call successful, response time: {response_time:.2f}s")
    else:
        logger.error(f"{api_name} API call failed: {error}")
```

## Best Practices

1. **Always implement timeout handling** - APIs can be slow
2. **Use retry logic with exponential backoff** - Handle transient failures
3. **Validate all data** - Don't trust external APIs
4. **Implement caching** - Reduce API calls and improve performance
5. **Respect rate limits** - Avoid being blocked
6. **Log API calls** - For debugging and monitoring
7. **Handle errors gracefully** - Provide meaningful error messages
8. **Use connection pooling** - For better performance
9. **Monitor API health** - Track success rates and response times
10. **Keep fallback options** - Have backup data sources
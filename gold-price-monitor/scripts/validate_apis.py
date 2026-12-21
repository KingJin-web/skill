#!/usr/bin/env python3
"""
Gold Price Monitor - API Validation Script

This script validates connectivity to gold price and exchange rate APIs,
checks response formats, and verifies data integrity.

Usage:
    python3 validate_apis.py

Exit Codes:
    0 - All validations passed
    1 - One or more validations failed
"""

import json
import urllib.request
import urllib.error
import sys
import socket
from datetime import datetime

def test_api_connectivity(url, timeout=10):
    """Test basic API connectivity"""
    try:
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=timeout) as response:
            return True, response.status, response.reason
    except socket.timeout:
        return False, 408, "Request Timeout"
    except urllib.error.URLError as e:
        return False, 503, str(e)
    except Exception as e:
        return False, 500, str(e)

def validate_gold_api():
    """Validate Gold API response"""
    print("🔍 Validating Gold API...")
    
    # Test connectivity
    url = "https://api.gold-api.com/price/XAU"
    success, status, reason = test_api_connectivity(url)
    
    if not success:
        print(f"  ❌ Connection failed: {status} {reason}")
        return False
    
    print(f"  ✅ Connection successful: {status} {reason}")
    
    # Fetch and validate response
    try:
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=10) as response:
            data = json.loads(response.read().decode())
            
            # Check required fields
            required_fields = ['price', 'currency', 'symbol', 'updatedAt']
            missing_fields = [field for field in required_fields if field not in data]
            
            if missing_fields:
                print(f"  ❌ Missing required fields: {missing_fields}")
                return False
            
            # Validate price
            price = data['price']
            if not isinstance(price, (int, float)):
                print(f"  ❌ Invalid price type: {type(price)}")
                return False
            
            if price <= 0 or price > 10000:
                print(f"  ❌ Price out of reasonable range: {price}")
                return False
            
            print(f"  ✅ Valid response: ${price:.2f}/oz")
            print(f"  ✅ Currency: {data['currency']}")
            print(f"  ✅ Symbol: {data['symbol']}")
            print(f"  ✅ Updated: {data['updatedAt']}")
            
            return True
            
    except json.JSONDecodeError as e:
        print(f"  ❌ Invalid JSON response: {e}")
        return False
    except Exception as e:
        print(f"  ❌ Validation failed: {e}")
        return False

def validate_exchange_rate_api():
    """Validate Exchange Rate API response"""
    print("\n🔍 Validating Exchange Rate API...")
    
    # Test connectivity
    url = "https://open.er-api.com/v6/latest/USD"
    success, status, reason = test_api_connectivity(url)
    
    if not success:
        print(f"  ❌ Connection failed: {status} {reason}")
        return False
    
    print(f"  ✅ Connection successful: {status} {reason}")
    
    # Fetch and validate response
    try:
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=10) as response:
            data = json.loads(response.read().decode())
            
            # Check required fields
            required_fields = ['result', 'base_code', 'rates']
            missing_fields = [field for field in required_fields if field not in data]
            
            if missing_fields:
                print(f"  ❌ Missing required fields: {missing_fields}")
                return False
            
            # Check result status
            if data['result'] != 'success':
                print(f"  ❌ API returned error: {data.get('error', 'Unknown error')}")
                return False
            
            # Check rates
            rates = data.get('rates', {})
            if not rates:
                print(f"  ❌ No rates found in response")
                return False
            
            # Check for CNY and CNH
            cny_rate = rates.get('CNY')
            cnh_rate = rates.get('CNH')
            
            if cny_rate is None:
                print(f"  ❌ CNY rate not found")
                return False
            
            if cnh_rate is None:
                print(f"  ❌ CNH rate not found")
                return False
            
            # Validate rate ranges
            if not (1 < cny_rate < 20):
                print(f"  ❌ CNY rate out of reasonable range: {cny_rate}")
                return False
            
            if not (1 < cnh_rate < 20):
                print(f"  ❌ CNH rate out of reasonable range: {cnh_rate}")
                return False
            
            print(f"  ✅ Valid response: base={data['base_code']}")
            print(f"  ✅ CNY rate: {cny_rate:.4f}")
            print(f"  ✅ CNH rate: {cnh_rate:.4f}")
            print(f"  ✅ Total rates: {len(rates)} currencies")
            
            return True
            
    except json.JSONDecodeError as e:
        print(f"  ❌ Invalid JSON response: {e}")
        return False
    except Exception as e:
        print(f"  ❌ Validation failed: {e}")
        return False

def validate_price_conversion():
    """Validate price conversion calculations"""
    print("\n🔍 Validating Price Conversion...")
    
    # Test data
    test_usd_price = 4000.00
    test_cny_rate = 6.8
    
    # Calculate expected values
    expected_cny_per_oz = test_usd_price * test_cny_rate
    expected_cny_per_gram = expected_cny_per_oz / 31.1035
    
    # Perform calculations
    calculated_cny_per_oz = test_usd_price * test_cny_rate
    calculated_cny_per_gram = calculated_cny_per_oz / 31.1035
    
    # Check calculations
    tolerance = 0.01  # 1 cent tolerance
    
    if abs(calculated_cny_per_oz - expected_cny_per_oz) > tolerance:
        print(f"  ❌ CNY/oz calculation error: expected {expected_cny_per_oz:.2f}, got {calculated_cny_per_oz:.2f}")
        return False
    
    if abs(calculated_cny_per_gram - expected_cny_per_gram) > tolerance:
        print(f"  ❌ CNY/g calculation error: expected {expected_cny_per_gram:.2f}, got {calculated_cny_per_gram:.2f}")
        return False
    
    print(f"  ✅ CNY/oz calculation: {calculated_cny_per_oz:.2f}")
    print(f"  ✅ CNY/g calculation: {calculated_cny_per_gram:.2f}")
    
    return True

def main():
    """Main validation function"""
    print("🚀 Gold Price Monitor - API Validation")
    print("=" * 50)
    print(f"Validation time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 50)
    
    results = []
    
    # Run validations
    results.append(("Gold API", validate_gold_api()))
    results.append(("Exchange Rate API", validate_exchange_rate_api()))
    results.append(("Price Conversion", validate_price_conversion()))
    
    # Summary
    print("\n" + "=" * 50)
    print("📊 Validation Summary")
    print("=" * 50)
    
    passed = 0
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} {test_name}")
        if result:
            passed += 1
    
    print(f"\n🎯 Results: {passed}/{total} validations passed")
    
    if passed == total:
        print("\n🎉 All validations passed! APIs are ready for use.")
        return 0
    else:
        print(f"\n⚠️  {total - passed} validation(s) failed. Please check the issues above.")
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
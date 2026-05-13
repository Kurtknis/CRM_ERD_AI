#!/usr/bin/env python3
"""
Route Validation Script
Detects duplicate endpoints and validates Flask route registration
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app

def validate_routes():
    """Validate Flask routes for duplicates and issues"""
    print("🔍 Validating Flask routes...")
    
    try:
        app = create_app()
        
        # Check for duplicate endpoints
        endpoint_counts = {}
        duplicate_endpoints = []
        
        for rule in app.url_map.iter_rules():
            endpoint = rule.endpoint
            if endpoint in endpoint_counts:
                endpoint_counts[endpoint] += 1
                if endpoint_counts[endpoint] == 2:  # First time we detect duplicate
                    duplicate_endpoints.append(endpoint)
            else:
                endpoint_counts[endpoint] = 1
        
        # Report results
        print(f"\n📊 Route Summary:")
        print(f"  Total routes: {len(list(app.url_map.iter_rules()))}")
        print(f"  Unique endpoints: {len(endpoint_counts)}")
        
        if duplicate_endpoints:
            print(f"\n❌ Duplicate Endpoints Found:")
            for endpoint in duplicate_endpoints:
                print(f"  - {endpoint} (count: {endpoint_counts[endpoint]})")
                # Show all routes for this endpoint
                for rule in app.url_map.iter_rules():
                    if rule.endpoint == endpoint:
                        print(f"    {rule.rule} [{', '.join(rule.methods)}]")
            return False
        else:
            print(f"\n✅ No duplicate endpoints found")
            
        # Check health endpoints specifically
        health_endpoints = []
        for rule in app.url_map.iter_rules():
            if 'health' in rule.rule:
                health_endpoints.append((rule.rule, rule.endpoint, ', '.join(rule.methods)))
        
        print(f"\n🏥 Health Endpoints:")
        for rule, endpoint, methods in health_endpoints:
            print(f"  {rule} -> {endpoint} [{methods}]")
        
        return True
        
    except Exception as e:
        print(f"❌ Route validation failed: {str(e)}")
        return False

if __name__ == "__main__":
    success = validate_routes()
    sys.exit(0 if success else 1)

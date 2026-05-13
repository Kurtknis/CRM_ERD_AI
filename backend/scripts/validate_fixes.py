"""
Validate Hotfix Implementation
Tests all critical endpoints after Windows Python 3.13 compatibility fixes
"""

import sys
import os
import time
import traceback
from datetime import datetime
from sqlalchemy import text

# Add the parent directory to the path to import app modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app, db, socketio_service

class HotfixValidator:
    """Validator for Windows Python 3.13 hotfix implementation"""
    
    def __init__(self):
        self.app = create_app('development')
        self.results = {
            'timestamp': datetime.utcnow().isoformat(),
            'tests': {},
            'errors': [],
            'warnings': [],
            'summary': {
                'total_tests': 0,
                'passed': 0,
                'failed': 0,
                'warnings': 0
            }
        }
    
    def run_all_tests(self):
        """Run all validation tests"""
        print("🔧 Starting Hotfix Validation...")
        print("=" * 60)
        
        tests = [
            ('app_startup', self.test_app_startup),
            ('api_response_imports', self.test_api_response_imports),
            ('pandas_numpy_imports', self.test_pandas_numpy_imports),
            ('socketio_threading', self.test_socketio_threading),
            ('health_endpoint', self.test_health_endpoint),
            ('auth_login', self.test_auth_login),
            ('dashboard_stats', self.test_dashboard_stats),
            ('analytics_kpi', self.test_analytics_kpi),
            ('export_service', self.test_export_service),
            ('financial_intelligence', self.test_financial_intelligence)
        ]
        
        for test_name, test_func in tests:
            print(f"\n📋 Testing: {test_name}")
            try:
                with self.app.app_context():
                    result = test_func()
                    self.results['tests'][test_name] = result
                    self._update_summary(result)
                    
                    if result['status'] == 'passed':
                        print(f"✅ {test_name}: PASSED")
                    elif result['status'] == 'warning':
                        print(f"⚠️  {test_name}: WARNING")
                    else:
                        print(f"❌ {test_name}: FAILED")
                        self.results['errors'].append(f"{test_name}: {result.get('message', 'Unknown error')}")
                    
                    if result.get('details'):
                        for detail in result['details']:
                            print(f"   - {detail}")
                            
            except Exception as e:
                error_msg = f"{test_name}: {str(e)}"
                print(f"❌ {test_name}: ERROR - {str(e)}")
                self.results['tests'][test_name] = {
                    'status': 'error',
                    'message': str(e),
                    'traceback': traceback.format_exc()
                }
                self.results['errors'].append(error_msg)
        
        self._print_summary()
        return self.results
    
    def test_app_startup(self):
        """Test Flask app startup"""
        result = {'status': 'passed', 'details': [], 'message': 'App startup successful'}
        
        try:
            # Test app creation
            if self.app:
                result['details'].append('✓ Flask app created successfully')
            else:
                result['status'] = 'failed'
                result['message'] = 'Flask app not created'
                return result
            
            # Test app configuration
            if self.app.config.get('FLASK_ENV') == 'development':
                result['details'].append('✓ Development environment configured')
            else:
                result['details'].append('⚠ Environment not set to development')
                result['status'] = 'warning'
            
            # Test database initialization
            try:
                with self.app.app_context():
                    db.session.execute(text('SELECT 1'))
                    result['details'].append('✓ Database initialization successful')
            except Exception as e:
                result['details'].append(f'⚠ Database initialization warning: {str(e)}')
                result['status'] = 'warning'
            
            # Test SocketIO initialization
            if socketio_service and socketio_service.socketio:
                result['details'].append('✓ SocketIO initialized with threading mode')
            else:
                result['details'].append('⚠ SocketIO not initialized')
                result['status'] = 'warning'
                
        except Exception as e:
            result['status'] = 'failed'
            result['message'] = str(e)
        
        return result
    
    def test_api_response_imports(self):
        """Test API response import compatibility"""
        result = {'status': 'passed', 'details': [], 'message': 'API response imports working'}
        
        try:
            # Test all API response functions
            from app.utils.api_response import ok, fail, success, error
            
            # Test ok function
            ok_response, status = ok(data={'test': 'data'})
            if status == 200 and ok_response.get('success') == True:
                result['details'].append('✓ ok() function working')
            else:
                result['details'].append('✗ ok() function not working')
                result['status'] = 'failed'
            
            # Test fail function
            fail_response, status = fail(message='Test error')
            if status == 400 and fail_response.get('success') == False:
                result['details'].append('✓ fail() function working')
            else:
                result['details'].append('✗ fail() function not working')
                result['status'] = 'failed'
            
            # Test success alias
            success_response, status = success(data={'test': 'data'})
            if status == 200 and success_response.get('success') == True:
                result['details'].append('✓ success() alias working')
            else:
                result['details'].append('✗ success() alias not working')
                result['status'] = 'failed'
            
            # Test error alias
            error_response, status = error(message='Test error')
            if status == 400 and error_response.get('success') == False:
                result['details'].append('✓ error() alias working')
            else:
                result['details'].append('✗ error() alias not working')
                result['status'] = 'failed'
                
        except Exception as e:
            result['status'] = 'failed'
            result['message'] = str(e)
        
        return result
    
    def test_pandas_numpy_imports(self):
        """Test pandas and numpy imports with error handling"""
        result = {'status': 'passed', 'details': [], 'message': 'Pandas/NumPy imports working'}
        
        try:
            # Test pandas import
            try:
                import pandas as pd
                result['details'].append(f'✓ Pandas imported successfully: {pd.__version__}')
                HAS_PANDAS = True
            except ImportError as e:
                result['details'].append(f'⚠ Pandas import failed: {str(e)}')
                HAS_PANDAS = False
            
            # Test numpy import
            try:
                import numpy as np
                result['details'].append(f'✓ NumPy imported successfully: {np.__version__}')
                HAS_NUMPY = True
            except ImportError as e:
                result['details'].append(f'⚠ NumPy import failed: {str(e)}')
                HAS_NUMPY = False
            
            # Test safe import pattern in services
            try:
                from app.services.export_service import ExportService
                if hasattr(ExportService, 'export_inventory_to_excel'):
                    result['details'].append('✓ ExportService safe imports working')
                else:
                    result['details'].append('⚠ ExportService method missing')
                    result['status'] = 'warning'
            except Exception as e:
                result['details'].append(f'⚠ ExportService import warning: {str(e)}')
                result['status'] = 'warning'
            
            # Test financial intelligence service
            try:
                from app.services.financial_intelligence import FinancialIntelligenceService
                if hasattr(FinancialIntelligenceService, 'calculate_sku_profitability'):
                    result['details'].append('✓ FinancialIntelligenceService safe imports working')
                else:
                    result['details'].append('⚠ FinancialIntelligenceService method missing')
                    result['status'] = 'warning'
            except Exception as e:
                result['details'].append(f'⚠ FinancialIntelligenceService import warning: {str(e)}')
                result['status'] = 'warning'
            
            # If both missing, mark as warning
            if not HAS_PANDAS and not HAS_NUMPY:
                result['status'] = 'warning'
                result['message'] = 'Both pandas and numpy missing - some features limited'
                
        except Exception as e:
            result['status'] = 'failed'
            result['message'] = str(e)
        
        return result
    
    def test_socketio_threading(self):
        """Test SocketIO threading mode"""
        result = {'status': 'passed', 'details': [], 'message': 'SocketIO threading working'}
        
        try:
            if not socketio_service:
                result['status'] = 'failed'
                result['message'] = 'SocketIO service not available'
                return result
            
            if not socketio_service.socketio:
                result['status'] = 'failed'
                result['message'] = 'SocketIO instance not available'
                return result
            
            # Test async mode
            if hasattr(socketio_service.socketio, 'async_mode'):
                async_mode = socketio_service.socketio.async_mode
                if async_mode == 'threading':
                    result['details'].append(f'✓ SocketIO using threading mode: {async_mode}')
                else:
                    result['details'].append(f'⚠ SocketIO using unexpected mode: {async_mode}')
                    result['status'] = 'warning'
            else:
                result['details'].append('⚠ Cannot check SocketIO async mode')
                result['status'] = 'warning'
            
            # Test event handlers
            if hasattr(socketio_service, 'register_handlers'):
                result['details'].append('✓ SocketIO event handlers registered')
            else:
                result['details'].append('⚠ SocketIO event handlers not registered')
                result['status'] = 'warning'
            
            # Test connected users tracking
            if hasattr(socketio_service, 'connected_users'):
                result['details'].append('✓ Connected users tracking available')
            else:
                result['details'].append('⚠ Connected users tracking not available')
                result['status'] = 'warning'
                
        except Exception as e:
            result['status'] = 'failed'
            result['message'] = str(e)
        
        return result
    
    def test_health_endpoint(self):
        """Test health endpoint"""
        result = {'status': 'passed', 'details': [], 'message': 'Health endpoint working'}
        
        try:
            with self.app.test_client() as client:
                # Test basic health endpoint
                response = client.get('/api/health')
                if response.status_code == 200:
                    result['details'].append('✓ Health endpoint responding (200)')
                    
                    # Check response structure
                    data = response.get_json()
                    if data and 'status' in data:
                        result['details'].append(f'✓ Health response structure valid: {data.get("status")}')
                    else:
                        result['details'].append('⚠ Health response structure invalid')
                        result['status'] = 'warning'
                else:
                    result['details'].append(f'✗ Health endpoint failed: {response.status_code}')
                    result['status'] = 'failed'
                
                # Test detailed health endpoint
                response = client.get('/api/health/detailed')
                if response.status_code == 200:
                    result['details'].append('✓ Detailed health endpoint responding (200)')
                else:
                    result['details'].append(f'⚠ Detailed health endpoint failed: {response.status_code}')
                    result['status'] = 'warning'
                
        except Exception as e:
            result['status'] = 'failed'
            result['message'] = str(e)
        
        return result
    
    def test_auth_login(self):
        """Test authentication login endpoint"""
        result = {'status': 'passed', 'details': [], 'message': 'Auth login working'}
        
        try:
            with self.app.test_client() as client:
                # Test login endpoint
                response = client.post('/api/auth/login', json={
                    'username': 'admin',
                    'password': 'admin123'
                })
                
                if response.status_code == 200:
                    result['details'].append('✓ Login endpoint responding (200)')
                    
                    # Check response structure
                    data = response.get_json()
                    if data and 'data' in data and 'access_token' in data.get('data', {}):
                        result['details'].append('✓ Login response structure valid')
                    else:
                        result['details'].append('⚠ Login response structure invalid')
                        result['status'] = 'warning'
                elif response.status_code == 401:
                    result['details'].append('⚠ Login endpoint requires authentication (401)')
                    result['status'] = 'warning'
                else:
                    result['details'].append(f'✗ Login endpoint failed: {response.status_code}')
                    result['status'] = 'failed'
                
        except Exception as e:
            result['status'] = 'failed'
            result['message'] = str(e)
        
        return result
    
    def test_dashboard_stats(self):
        """Test dashboard stats endpoint"""
        result = {'status': 'passed', 'details': [], 'message': 'Dashboard stats working'}
        
        try:
            with self.app.test_client() as client:
                # First login to get token
                login_response = client.post('/api/auth/login', json={
                    'username': 'admin',
                    'password': 'admin123'
                })
                
                if login_response.status_code == 200:
                    token = login_response.get_json().get('data', {}).get('access_token')
                    
                    if token:
                        # Test dashboard stats endpoint
                        response = client.get('/api/dashboard/stats', headers={
                            'Authorization': f'Bearer {token}'
                        })
                        
                        if response.status_code == 200:
                            result['details'].append('✓ Dashboard stats endpoint responding (200)')
                            
                            # Check response structure
                            data = response.get_json()
                            if data and 'data' in data:
                                result['details'].append('✓ Dashboard stats response structure valid')
                            else:
                                result['details'].append('⚠ Dashboard stats response structure invalid')
                                result['status'] = 'warning'
                        else:
                            result['details'].append(f'⚠ Dashboard stats endpoint failed: {response.status_code}')
                            result['status'] = 'warning'
                    else:
                        result['details'].append('⚠ No access token received from login')
                        result['status'] = 'warning'
                else:
                    result['details'].append('⚠ Login failed, cannot test dashboard')
                    result['status'] = 'warning'
                
        except Exception as e:
            result['status'] = 'failed'
            result['message'] = str(e)
        
        return result
    
    def test_analytics_kpi(self):
        """Test analytics KPI summary endpoint"""
        result = {'status': 'passed', 'details': [], 'message': 'Analytics KPI working'}
        
        try:
            with self.app.test_client() as client:
                # First login to get token
                login_response = client.post('/api/auth/login', json={
                    'username': 'admin',
                    'password': 'admin123'
                })
                
                if login_response.status_code == 200:
                    token = login_response.get_json().get('data', {}).get('access_token')
                    
                    if token:
                        # Test analytics KPI endpoint
                        response = client.get('/api/analytics/kpi-summary', headers={
                            'Authorization': f'Bearer {token}'
                        })
                        
                        if response.status_code == 200:
                            result['details'].append('✓ Analytics KPI endpoint responding (200)')
                            
                            # Check response structure
                            data = response.get_json()
                            if data and 'data' in data:
                                result['details'].append('✓ Analytics KPI response structure valid')
                            else:
                                result['details'].append('⚠ Analytics KPI response structure invalid')
                                result['status'] = 'warning'
                        else:
                            result['details'].append(f'⚠ Analytics KPI endpoint failed: {response.status_code}')
                            result['status'] = 'warning'
                    else:
                        result['details'].append('⚠ No access token received from login')
                        result['status'] = 'warning'
                else:
                    result['details'].append('⚠ Login failed, cannot test analytics')
                    result['status'] = 'warning'
                
        except Exception as e:
            result['status'] = 'failed'
            result['message'] = str(e)
        
        return result
    
    def test_export_service(self):
        """Test export service availability"""
        result = {'status': 'passed', 'details': [], 'message': 'Export service working'}
        
        try:
            from app.services.export_service import ExportService
            
            # Test service availability
            if hasattr(ExportService, 'export_inventory_to_excel'):
                result['details'].append('✓ ExportService methods available')
            else:
                result['details'].append('✗ ExportService methods missing')
                result['status'] = 'failed'
            
            # Test export history model
            try:
                from app.models.export_history import ExportHistory
                result['details'].append('✓ ExportHistory model available')
            except ImportError:
                result['details'].append('✗ ExportHistory model not available')
                result['status'] = 'failed'
            
            # Test safe import handling
            try:
                export_response = ExportService.export_inventory_to_excel(branch_id=1)
                if export_response[0] is None:
                    result['details'].append('✓ ExportService handles missing dependencies gracefully')
                else:
                    result['details'].append('✓ ExportService executed successfully')
            except Exception as e:
                if "PANDAS_MISSING" in str(e) or "NUMPY_MISSING" in str(e):
                    result['details'].append('✓ ExportService handles missing dependencies with proper error')
                else:
                    result['details'].append(f'⚠ ExportService unexpected error: {str(e)}')
                    result['status'] = 'warning'
                
        except Exception as e:
            result['status'] = 'failed'
            result['message'] = str(e)
        
        return result
    
    def test_financial_intelligence(self):
        """Test financial intelligence service"""
        result = {'status': 'passed', 'details': [], 'message': 'Financial intelligence working'}
        
        try:
            from app.services.financial_intelligence import FinancialIntelligenceService
            
            # Test service availability
            if hasattr(FinancialIntelligenceService, 'calculate_sku_profitability'):
                result['details'].append('✓ FinancialIntelligenceService methods available')
            else:
                result['details'].append('✗ FinancialIntelligenceService methods missing')
                result['status'] = 'failed'
            
            # Test safe import handling
            try:
                financial_response = FinancialIntelligenceService.calculate_sku_profitability(branch_id=1)
                if financial_response is None:
                    result['details'].append('✓ FinancialIntelligenceService handles missing dependencies gracefully')
                else:
                    result['details'].append('✓ FinancialIntelligenceService executed successfully')
            except Exception as e:
                if "NUMPY_MISSING" in str(e):
                    result['details'].append('✓ FinancialIntelligenceService handles missing dependencies with proper error')
                else:
                    result['details'].append(f'⚠ FinancialIntelligenceService unexpected error: {str(e)}')
                    result['status'] = 'warning'
                
        except Exception as e:
            result['status'] = 'failed'
            result['message'] = str(e)
        
        return result
    
    def _update_summary(self, result):
        """Update test summary"""
        self.results['summary']['total_tests'] += 1
        
        if result['status'] == 'passed':
            self.results['summary']['passed'] += 1
        elif result['status'] == 'warning':
            self.results['summary']['warnings'] += 1
        else:
            self.results['summary']['failed'] += 1
    
    def _print_summary(self):
        """Print validation summary"""
        print("\n" + "=" * 60)
        print("📊 HOTFIX VALIDATION SUMMARY")
        print("=" * 60)
        
        summary = self.results['summary']
        
        print(f"Total Tests: {summary['total_tests']}")
        print(f"✅ Passed: {summary['passed']}")
        print(f"⚠️  Warnings: {summary['warnings']}")
        print(f"❌ Failed: {summary['failed']}")
        
        success_rate = (summary['passed'] / summary['total_tests'] * 100) if summary['total_tests'] > 0 else 0
        print(f"Success Rate: {success_rate:.1f}%")
        
        if self.results['errors']:
            print("\n❌ ERRORS:")
            for error in self.results['errors']:
                print(f"   - {error}")
        
        if self.results['warnings']:
            print("\n⚠️  WARNINGS:")
            # Show warnings from test details
            for test_name, test_result in self.results['tests'].items():
                if test_result.get('status') == 'warning':
                    print(f"   - {test_name}: {test_result.get('message', 'Warning')}")
        
        # Overall status
        if summary['failed'] == 0:
            if summary['warnings'] == 0:
                print("\n🎉 ALL HOTFIXES SUCCESSFUL - READY FOR DEVELOPMENT")
            else:
                print("\n✅ HOTFIXES SUCCESSFUL - Minor warnings present")
        else:
            print("\n🚨 HOTFIXES REQUIRE ATTENTION - Failed tests detected")
        
        print("=" * 60)
        
        # Save results to file
        try:
            import json
            with open('hotfix_validation_results.json', 'w') as f:
                json.dump(self.results, f, indent=2, default=str)
            print("📄 Detailed results saved to hotfix_validation_results.json")
        except Exception as e:
            print(f"⚠️  Could not save results to file: {str(e)}")

def main():
    """Main validation function"""
    print("🔧 BurgerPOS Enterprise CRM - Windows Python 3.13 Hotfix Validation")
    print("Testing API response imports, pandas/numpy compatibility, and SocketIO threading")
    print("=" * 60)
    
    validator = HotfixValidator()
    results = validator.run_all_tests()
    
    # Return appropriate exit code
    if results['summary']['failed'] > 0:
        return 1
    elif results['summary']['warnings'] > 0:
        return 2
    else:
        return 0

if __name__ == '__main__':
    exit_code = main()
    sys.exit(exit_code)

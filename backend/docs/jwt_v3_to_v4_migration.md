# Flask-JWT-Extended v3 to v4 Migration Guide

## Overview

This document outlines the breaking changes and migration path from Flask-JWT-Extended v3.x to v4.5.x for the BurgerPOS Enterprise CRM backend.

## Breaking Changes

### 1. Removed Functions

| v3 Function | v4 Equivalent | Status |
|-------------|---------------|---------|
| `verify_jwt_in_request_optional()` | `verify_jwt_in_request(optional=True)` | **REMOVED** |
| `get_raw_jwt()` | `get_jwt()` | **REMOVED** |
| `user_claims_loader` | `additional_claims_loader` | **REMOVED** |
| `jwt_refresh_token_required` | `jwt_required(refresh=True)` | **REMOVED** |

### 2. Modified Functions

| Function | Change | Impact |
|----------|--------|--------|
| `verify_jwt_in_request()` | No changes | Compatible |
| `get_jwt_identity()` | No changes | Compatible |
| `create_access_token()` | No changes | Compatible |
| `create_refresh_token()` | No changes | Compatible |
| `jwt_required()` | Added `refresh` parameter | Enhanced |

### 3. New Features

| Feature | Description |
|---------|-------------|
| `optional=True` parameter | Optional JWT verification |
| `refresh=True` parameter | Refresh token verification |
| Enhanced error messages | More detailed JWT error information |
| Better type hints | Improved IDE support |

## Migration Steps

### Step 1: Update Imports

#### Before (v3.x)
```python
from flask_jwt_extended import (
    verify_jwt_in_request,
    verify_jwt_in_request_optional,
    get_jwt_identity,
    get_raw_jwt,
    create_access_token,
    create_refresh_token,
    jwt_required,
    jwt_refresh_token_required
)
```

#### After (v4.5.x)
```python
from flask_jwt_extended import (
    verify_jwt_in_request,
    get_jwt_identity,
    get_jwt,
    create_access_token,
    create_refresh_token,
    jwt_required,
    current_user
)
```

### Step 2: Update Function Calls

#### Optional JWT Verification

**Before (v3.x):**
```python
@functools.wraps(f)
def decorated_function(*args, **kwargs):
    try:
        verify_jwt_in_request_optional()
        current_user_id = get_jwt_identity()
        if current_user_id:
            # User is authenticated
            pass
        else:
            # User is not authenticated
            pass
    except Exception as e:
        # Handle error
        pass
```

**After (v4.5.x):**
```python
@functools.wraps(f)
def decorated_function(*args, **kwargs):
    try:
        verify_jwt_in_request(optional=True)
        current_user_id = get_jwt_identity()
        if current_user_id:
            # User is authenticated
            pass
        else:
            # User is not authenticated
            pass
    except Exception as e:
        # Handle error
        pass
```

#### Raw JWT Access

**Before (v3.x):**
```python
raw_jwt = get_raw_jwt()
user_id = raw_jwt.get('sub')
claims = raw_jwt.get('claims', {})
```

**After (v4.5.x):**
```python
jwt_data = get_jwt()
user_id = jwt_data.get('sub')
claims = jwt_data.get('claims', {})
```

#### Refresh Token Verification

**Before (v3.x):**
```python
@jwt_refresh_token_required
def refresh_token_route():
    # Refresh token logic
    pass
```

**After (v4.5.x):**
```python
@jwt_required(refresh=True)
def refresh_token_route():
    # Refresh token logic
    pass
```

### Step 3: Update Claims Loader

**Before (v3.x):**
```python
@jwt.user_claims_loader
def add_claims_to_access_token(identity):
    return {
        'role': 'admin',
        'branch_id': 1
    }
```

**After (v4.5.x):**
```python
@jwt.additional_claims_loader
def add_claims_to_access_token(identity):
    return {
        'role': 'admin',
        'branch_id': 1
    }
```

## Error Handling Changes

### Enhanced Error Messages

#### v3.x Error Messages
- "No authorization header"
- "Token has expired"
- "Not enough segments"
- "Invalid header string"

#### v4.5.x Enhanced Error Messages
- "Missing Authorization Header"
- "Token has expired"
- "Not enough segments"
- "Invalid header string"
- "Invalid audience"
- "Invalid issuer"

### New Error Types

#### Audience Errors
```python
try:
    verify_jwt_in_request()
except Exception as e:
    if "Invalid audience" in str(e):
        # Handle invalid audience
        pass
```

#### Issuer Errors
```python
try:
    verify_jwt_in_request()
except Exception as e:
    if "Invalid issuer" in str(e):
        # Handle invalid issuer
        pass
```

## Configuration Changes

### JWT Configuration

#### v3.x Configuration
```python
app.config['JWT_SECRET_KEY'] = 'your-secret-key'
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=1)
app.config['JWT_REFRESH_TOKEN_EXPIRES'] = timedelta(days=30)
```

#### v4.5.x Enhanced Configuration
```python
app.config['JWT_SECRET_KEY'] = 'your-secret-key'
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=1)
app.config['JWT_REFRESH_TOKEN_EXPIRES'] = timedelta(days=30)

# New configuration options
app.config['JWT_ALGORITHM'] = 'HS256'
app.config['JWT_DECODE_ALGORITHMS'] = ['HS256']
app.config['JWT_ENCODE_ALGORITHM'] = 'HS256'
```

## Decorator Migration

### Authentication Decorators

#### Before (v3.x)
```python
def role_required(roles):
    def decorator(f):
        @functools.wraps(f)
        def decorated_function(*args, **kwargs):
            try:
                verify_jwt_in_request()
                current_user_id = get_jwt_identity()
                # Role validation logic
                return f(*args, **kwargs)
            except Exception as e:
                # Basic error handling
                return jsonify({'error': str(e)}), 401
        return decorated_function
    return decorator
```

#### After (v4.5.x)
```python
def role_required(roles, require_all=False):
    def decorator(f):
        @functools.wraps(f)
        def decorated_function(*args, **kwargs):
            try:
                verify_jwt_in_request()
                current_user_id = get_jwt_identity()
                if not current_user_id:
                    raise AuthenticationError(
                        "Authentication required",
                        code="AUTH_REQUIRED",
                        status_code=401
                    )
                # Enhanced role validation logic
                return f(*args, **kwargs)
            except AuthenticationError as auth_error:
                # Custom error handling
                return fail(
                    message=auth_error.message,
                    code=auth_error.code,
                    status_code=auth_error.status_code
                ), auth_error.status_code
            except Exception as e:
                # Enhanced JWT error mapping
                if "Token has expired" in str(e):
                    return fail(
                        message="Token has expired",
                        code="TOKEN_EXPIRED",
                        details={"refresh_required": True},
                        status_code=401
                    ), 401
                # Additional error handling
                return fail(
                    message="Authentication error",
                    code="AUTH_ERROR",
                    details={"error": str(e)},
                    status_code=401
                ), 401
        return decorated_function
    return decorator
```

## Testing Migration

### Unit Test Updates

#### Before (v3.x)
```python
def test_optional_auth():
    with app.test_request_context():
        # Mock optional JWT
        response = client.get('/api/public')
        assert response.status_code == 200
```

#### After (v4.5.x)
```python
def test_optional_auth():
    with app.test_request_context():
        # Mock optional JWT with new API
        response = client.get('/api/public')
        assert response.status_code == 200
```

### Integration Test Updates

#### JWT Token Creation
```python
def test_jwt_creation():
    user = User.query.first()
    
    # v3.x style
    # access_token = create_access_token(identity=user.id)
    # refresh_token = create_refresh_token(identity=user.id)
    
    # v4.5.x style (same API)
    access_token = create_access_token(identity=user.id)
    refresh_token = create_refresh_token(identity=user.id)
    
    # Test token verification
    with app.test_request_context(headers={'Authorization': f'Bearer {access_token}'}):
        response = client.get('/api/protected')
        assert response.status_code == 200
```

## Performance Considerations

### Caching JWT Verification

#### v3.x Approach
```python
# No built-in caching
@jwt_required()
def expensive_operation():
    # JWT verification on every request
    pass
```

#### v4.5.x Approach
```python
# Enhanced caching capabilities
@jwt_required()
def expensive_operation():
    # JWT verification with potential caching
    pass
```

## Security Enhancements

### Token Validation

#### v3.x Security
- Basic token validation
- Simple error messages
- Limited configuration options

#### v4.5.x Security
- Enhanced token validation
- Audience and issuer validation
- Algorithm specification
- Detailed error messages
- Better configuration options

### Refresh Token Security

#### v3.x Refresh Tokens
```python
@jwt_refresh_token_required
def refresh():
    # Basic refresh token validation
    pass
```

#### v4.5.x Refresh Tokens
```python
@jwt_required(refresh=True)
def refresh():
    # Enhanced refresh token validation
    pass
```

## Rollback Plan

### If Migration Fails

#### Step 1: Pin Dependencies
```bash
# Pin to v3.x versions
pip install "Flask-JWT-Extended<4.0.0"
```

#### Step 2: Revert Changes
```bash
# Use git to revert changes
git checkout HEAD~1  # Before migration
```

#### Step 3: Gradual Migration
```python
# Support both versions during transition
try:
    from flask_jwt_extended import verify_jwt_in_request_optional
    LEGACY_JWT = True
except ImportError:
    from flask_jwt_extended import verify_jwt_in_request
    LEGACY_JWT = False

def verify_jwt():
    if LEGACY_JWT:
        return verify_jwt_in_request_optional()
    else:
        return verify_jwt_in_request(optional=True)
```

## Best Practices

### Error Handling

#### Use Custom Exception Classes
```python
class AuthenticationError(Exception):
    def __init__(self, message, code="AUTH_ERROR", status_code=401):
        self.message = message
        self.code = code
        self.status_code = status_code
        super().__init__(self.message)
```

#### Structured Error Responses
```python
def handle_auth_error(error):
    return fail(
        message=error.message,
        code=error.code,
        status_code=error.status_code
    ), error.status_code
```

### Request Context Management

#### Use Flask Global Context
```python
from flask import g

def set_user_context(user):
    g.current_user = user
    g.current_employee = user.employee
```

#### Context-Aware Decorators
```python
def context_aware_decorator(f):
    @functools.wraps(f)
    def decorated_function(*args, **kwargs):
        # Access request context
        user = getattr(g, 'current_user', None)
        return f(*args, **kwargs)
    return decorated_function
```

## Verification Checklist

### Pre-Migration Checklist

- [ ] Backup current codebase
- [ ] Pin Flask-JWT-Extended to v3.x
- [ ] Document current JWT usage
- [ ] Identify all deprecated function calls
- [ ] Create test suite for current functionality

### Post-Migration Checklist

- [ ] Update all imports
- [ ] Replace all deprecated function calls
- [ ] Update error handling logic
- [ ] Run existing test suite
- [ ] Test new JWT features
- [ ] Update documentation
- [ ] Deploy to staging environment
- [ ] Monitor for JWT-related errors

### Migration Validation

#### Functional Tests
```python
def test_migration():
    # Test authentication
    assert test_login_works()
    
    # Test authorization
    assert test_role_based_access_works()
    
    # Test token refresh
    assert test_token_refresh_works()
    
    # Test error handling
    assert test_error_handling_works()
```

#### Security Tests
```python
def test_security():
    # Test token validation
    assert test_invalid_token_rejected()
    
    # Test token expiration
    assert test_expired_token_rejected()
    
    # Test audience validation
    assert test_invalid_audience_rejected()
```

## Troubleshooting

### Common Issues

#### Import Errors
```
ImportError: cannot import name 'verify_jwt_in_request_optional'
```

**Solution:** Replace with `verify_jwt_in_request(optional=True)`

#### Token Validation Errors
```
JWT token is invalid
```

**Solution:** Check JWT configuration and secret key

#### Refresh Token Issues
```
Refresh token is invalid
```

**Solution:** Ensure refresh token is properly generated and stored

### Performance Issues

#### Slow JWT Verification
```
Request latency increased after migration
```

**Solution:** Implement JWT verification caching

### Memory Issues

#### Increased Memory Usage
```
Memory usage increased after migration
```

**Solution:** Optimize JWT data handling and cleanup

This migration guide ensures a smooth transition from Flask-JWT-Extended v3.x to v4.5.x while maintaining security, performance, and functionality of the BurgerPOS Enterprise CRM backend.

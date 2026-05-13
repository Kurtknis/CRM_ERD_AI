# Enterprise Middleware Architecture & Flow

## Overview

This document explains the middleware flow and architecture of the BurgerPOS Enterprise CRM backend, focusing on authentication, authorization, and request processing patterns.

## Middleware Stack

### 1. Request Flow Pipeline

```
Client Request → Flask Router → Decorator Stack → Route Handler → Response
```

### 2. Decorator Execution Order

Decorators are executed from bottom to top (inside-out):

```python
@example_bp.route('/endpoint', methods=['GET'])
@cache_response(timeout=300)        # 4th executed (on response)
@rate_limit(limit=100, window=60)  # 3rd executed
@branch_access_required               # 2nd executed
@role_required(['admin', 'manager']) # 1st executed
def endpoint():
    return {'message': 'success'}
```

## Authentication & Authorization Flow

### 1. JWT Verification Process

```mermaid
sequenceDiagram
    participant Client
    participant Flask
    participant role_required
    participant JWT Service
    participant Database

    Client->>Flask: HTTP Request + JWT Token
    Flask->>role_required: Route with @role_required
    role_required->>JWT Service: verify_jwt_in_request()
    JWT Service-->>role_required: User Identity
    role_required->>Database: User Query
    Database-->>role_required: User Object
    role_required->>role_required: Validate Role & Status
    role_required->>Flask: Continue to Route
    Flask->>Client: Response
```

### 2. Role-Based Access Control (RBAC)

#### Role Hierarchy
```
admin (superuser)
├── manager (branch management)
├── finance (financial access)
├── procurement (purchase management)
└── cashier (sales operations)
```

#### Access Patterns

1. **Admin**: Full system access to all branches and features
2. **Manager**: Access to own branch + managed branches
3. **Finance**: Read-only access to all branches for analysis
4. **Procurement**: Access to procurement features across branches
5. **Cashier**: Limited to own branch operations

#### Branch Access Logic

```python
def check_branch_access(user, employee, requested_branch_id):
    if user.role == 'admin':
        return True  # Full access
    
    if user.role == 'manager':
        return (employee.branch_id == requested_branch_id or 
                employee.is_branch_manager and 
                requested_branch_id in employee.managed_branch_ids)
    
    if user.role in ['finance', 'procurement']:
        return True  # Cross-branch access for analysis
    
    if user.role == 'cashier':
        return employee.branch_id == requested_branch_id
    
    return False
```

## Decorator Categories

### 1. Authentication Decorators

#### `@role_required(roles, require_all=False)`
- **Purpose**: Enforce role-based access
- **Parameters**:
  - `roles`: String or list of allowed roles
  - `require_all`: If True, user needs ALL roles; if False, ANY role
- **Flow**:
  1. Verify JWT token
  2. Get user identity
  3. Query user from database
  4. Check user status (active/inactive)
  5. Validate role requirements
  6. Add user to request context

#### `@admin_required`
- **Purpose**: Shortcut for admin-only routes
- **Equivalent**: `@role_required('admin')`

#### `@optional_auth`
- **Purpose**: Optional authentication (guest access)
- **Flow**:
  1. Try to verify JWT (optional)
  2. Add user to context if token valid
  3. Continue regardless of auth status

### 2. Authorization Decorators

#### `@branch_access_required`
- **Purpose**: Enforce branch-level access control
- **Dependencies**: Must be used after authentication decorators
- **Flow**:
  1. Extract branch_id from URL params, query, or JSON body
  2. Check user role and branch permissions
  3. Allow or deny access based on role hierarchy

### 3. Validation Decorators

#### `@validate_json(schema)`
- **Purpose**: Validate incoming JSON data
- **Parameters**:
  - `schema`: Dict of required fields and types
- **Flow**:
  1. Check Content-Type is application/json
  2. Parse JSON body
  3. Validate required fields and types
  4. Return validation errors if any

### 4. Performance Decorators

#### `@rate_limit(limit, window)`
- **Purpose**: Rate limiting for API endpoints
- **Parameters**:
  - `limit`: Maximum requests allowed
  - `window`: Time window in seconds
- **Note**: Current implementation is basic; use Redis in production

#### `@cache_response(timeout)`
- **Purpose**: Cache response data
- **Parameters**:
  - `timeout`: Cache duration in seconds
- **Note**: Current implementation is placeholder; use Redis in production

#### `@log_requests`
- **Purpose**: Request logging and monitoring
- **Flow**:
  1. Log incoming request details
  2. Measure execution time
  3. Log response and timing
  4. Log errors if they occur

## Error Handling Strategy

### 1. Authentication Errors

| Error Type | HTTP Status | Error Code | Description |
|------------|-------------|-------------|-------------|
| Missing Token | 401 | AUTH_REQUIRED | No JWT token provided |
| Invalid Token | 401 | INVALID_TOKEN | Malformed JWT token |
| Token Expired | 401 | TOKEN_EXPIRED | JWT token has expired |
| User Not Found | 401 | USER_NOT_FOUND | User not in database |
| Account Inactive | 403 | ACCOUNT_INACTIVE | User account disabled |

### 2. Authorization Errors

| Error Type | HTTP Status | Error Code | Description |
|------------|-------------|-------------|-------------|
| Insufficient Permissions | 403 | INSUFFICIENT_PERMISSIONS | User lacks required role |
| Branch Access Denied | 403 | BRANCH_ACCESS_DENIED | User cannot access branch |
| Employee Not Found | 403 | EMPLOYEE_NOT_FOUND | No employee record |

### 3. Validation Errors

| Error Type | HTTP Status | Error Code | Description |
|------------|-------------|-------------|-------------|
| Invalid Content Type | 400 | INVALID_CONTENT_TYPE | Not JSON content |
| Empty JSON | 400 | EMPTY_JSON | No JSON body provided |
| Validation Failed | 400 | VALIDATION_ERROR | Field validation errors |
| Missing Field | 400 | FIELD_REQUIRED | Required field missing |

## Request Context

### 1. User Context

After successful authentication, decorators add user info to request context:

```python
request.current_user      # User object from database
request.current_employee  # Employee object (if available)
```

### 2. Usage in Routes

```python
@role_required(['admin', 'manager'])
@branch_access_required
def get_branch_data(branch_id):
    user = request.current_user
    employee = request.current_employee
    
    return {
        'user_id': user.id,
        'username': user.username,
        'role': user.role,
        'branch_id': employee.branch_id,
        'requested_branch': branch_id
    }
```

## Security Considerations

### 1. JWT Security

- **Token Validation**: Every protected route validates JWT
- **Token Expiration**: Tokens have limited lifetime
- **Token Refresh**: Implement refresh token mechanism
- **Token Revocation**: Support for token blacklisting

### 2. Role Security

- **Least Privilege**: Users get minimum required access
- **Role Validation**: Server-side role verification
- **Branch Isolation**: Data access limited by branch
- **Audit Trail**: All access logged for compliance

### 3. Input Validation

- **JSON Validation**: All input validated against schema
- **Type Checking**: Strict type validation
- **SQL Injection**: SQLAlchemy ORM prevents injection
- **XSS Protection**: Input sanitization and output encoding

## Performance Optimization

### 1. Caching Strategy

- **Response Caching**: Cache expensive operations
- **User Caching**: Cache user data temporarily
- **Permission Caching**: Cache role/branch permissions

### 2. Database Optimization

- **Query Optimization**: Efficient database queries
- **Connection Pooling**: Database connection management
- **Indexing**: Proper database indexes
- **Lazy Loading**: Load data only when needed

### 3. Rate Limiting

- **Per-User Limits**: Different limits per role
- **Endpoint Limits**: Specific limits per endpoint
- **Burst Protection**: Handle traffic spikes
- **Distributed Limits**: Redis-based for multi-server

## Monitoring & Logging

### 1. Request Logging

```python
{
    "timestamp": "2024-01-15T10:30:00Z",
    "method": "GET",
    "path": "/api/branches/1/data",
    "user": "admin",
    "ip": "192.168.1.100",
    "user_agent": "Mozilla/5.0...",
    "duration": 0.045,
    "status": 200
}
```

### 2. Error Logging

```python
{
    "timestamp": "2024-01-15T10:30:00Z",
    "error": "INSUFFICIENT_PERMISSIONS",
    "message": "User john (cashier) not in allowed roles: ['admin', 'manager']",
    "user": "john",
    "ip": "192.168.1.101",
    "path": "/api/admin/dashboard",
    "traceback": "..."
}
```

### 3. Performance Metrics

- **Response Times**: Track API response times
- **Error Rates**: Monitor error frequency
- **User Activity**: Track user access patterns
- **Resource Usage**: Monitor server resources

## Best Practices

### 1. Decorator Usage

- **Order Matters**: Place decorators in correct order
- **Specific First**: Use specific decorators before general ones
- **Error Handling**: Handle decorator errors gracefully
- **Documentation**: Document decorator requirements

### 2. Route Design

- **RESTful**: Follow REST principles
- **Consistent**: Use consistent response formats
- **Versioned**: API versioning strategy
- **Secure**: Always validate and sanitize input

### 3. Error Responses

- **Standardized**: Use consistent error format
- **Informative**: Provide helpful error messages
- **Secure**: Don't expose sensitive information
- **Actionable**: Include error codes for client handling

## Production Deployment

### 1. Environment Configuration

```python
# Production settings
FLASK_ENV=production
JWT_SECRET_KEY=<strong-random-key>
DATABASE_URL=postgresql://user:pass@host/db
REDIS_URL=redis://host:port
LOG_LEVEL=INFO
```

### 2. Security Headers

```python
# Security middleware
@app.after_request
def security_headers(response):
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    return response
```

### 3. Monitoring Setup

- **Application Monitoring**: APM tools (New Relic, DataDog)
- **Log Aggregation**: ELK stack or similar
- **Error Tracking**: Sentry or similar
- **Performance Monitoring**: Custom metrics and alerts

## Future Improvements

### 1. Advanced RBAC

- **Permission-Based**: Fine-grained permissions
- **Dynamic Roles**: Runtime role assignment
- **Resource-Based**: Resource-level permissions
- **Delegation**: Temporary permission delegation

### 2. Multi-Tenant Support

- **Tenant Isolation**: Complete data separation
- **Tenant Configuration**: Per-tenant settings
- **Tenant Routing**: Multi-database support
- **Tenant Monitoring**: Per-tenant metrics

### 3. Advanced Security

- **Multi-Factor Auth**: 2FA/MFA support
- **OAuth Integration**: Third-party authentication
- **API Keys**: Programmatic access control
- **Webhook Security**: Signed webhook requests

This architecture provides a solid foundation for enterprise-grade authentication, authorization, and request processing while maintaining security, performance, and scalability.

# Future Permission System Improvements

## Overview

This document outlines future enhancements for the BurgerPOS Enterprise CRM permission system, moving from role-based access control (RBAC) to a more sophisticated attribute-based access control (ABAC) system.

## Current System Limitations

### 1. Role-Based Constraints
- **Static Roles**: Fixed roles (admin, manager, finance, procurement, cashier)
- **Coarse Granularity**: Limited permission levels
- **Hardcoded Logic**: Role permissions embedded in decorators
- **Scalability Issues**: Adding new roles requires code changes

### 2. Branch Access Limitations
- **Simple Hierarchy**: Basic branch ownership model
- **No Delegation**: Cannot temporarily delegate permissions
- **Limited Context**: No time-based or location-based access
- **Rigid Structure**: Cannot handle complex organizational structures

## Future Permission System Architecture

### 1. Attribute-Based Access Control (ABAC)

#### Core Components

```python
# Permission Model
class Permission:
    id: int
    name: str
    resource: str
    action: str
    conditions: dict
    description: str

# Role Model (Enhanced)
class Role:
    id: int
    name: str
    permissions: List[Permission]
    is_system_role: bool
    is_active: bool
    created_at: datetime
    updated_at: datetime

# User Role Assignment
class UserRole:
    user_id: int
    role_id: int
    branch_id: Optional[int]
    granted_by: int
    granted_at: datetime
    expires_at: Optional[datetime]
    conditions: dict

# Permission Context
class PermissionContext:
    user_id: int
    branch_id: int
    resource: str
    action: str
    time_of_day: time
    day_of_week: int
    ip_address: str
    device_info: dict
```

#### Permission Evaluation Engine

```python
class PermissionEngine:
    def evaluate_access(self, user_id: int, resource: str, action: str, context: dict) -> bool:
        """
        Evaluate if user has permission for specific action on resource
        considering context and conditions
        """
        user = self.get_user(user_id)
        user_roles = self.get_user_roles(user_id, context.get('branch_id'))
        
        for role in user_roles:
            if self.role_has_permission(role, resource, action, context):
                return True
        
        return False
    
    def role_has_permission(self, role: Role, resource: str, action: str, context: dict) -> bool:
        """Check if role has permission considering conditions"""
        for permission in role.permissions:
            if permission.resource == resource and permission.action == action:
                return self.evaluate_conditions(permission.conditions, context)
        return False
```

### 2. Enhanced Permission Categories

#### Resource Types

```python
class ResourceType(Enum):
    # Core Resources
    USER = "user"
    BRANCH = "branch"
    EMPLOYEE = "employee"
    
    # Business Resources
    SALE = "sale"
    PRODUCT = "product"
    INVENTORY = "inventory"
    FINANCE = "finance"
    PROCUREMENT = "procurement"
    
    # System Resources
    REPORT = "report"
    EXPORT = "export"
    AUDIT = "audit"
    SETTING = "setting"
    
    # Real-time Resources
    NOTIFICATION = "notification"
    WEBSOCKET = "websocket"
    ALERT = "alert"

class Action(Enum):
    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    APPROVE = "approve"
    REJECT = "reject"
    EXPORT = "export"
    IMPORT = "import"
    BROADCAST = "broadcast"
```

#### Permission Conditions

```python
class PermissionCondition:
    # Time-based conditions
    time_range: dict  # {"start": "09:00", "end": "17:00"}
    days_of_week: list  # [1, 2, 3, 4, 5]  # Mon-Fri
    date_range: dict  # {"start": "2024-01-01", "end": "2024-12-31"}
    
    # Location-based conditions
    branch_ids: list  # [1, 2, 3]
    branch_types: list  # ["main", "warehouse", "kiosk"]
    ip_whitelist: list  # ["192.168.1.0/24"]
    
    # Resource-based conditions
    resource_owner: bool  # Only own resources
    resource_value_range: dict  # {"min": 0, "max": 10000}
    resource_status: list  # ["active", "pending"]
    
    # User-based conditions
    user_attributes: dict  # {"department": "finance", "level": "senior"}
    custom_attributes: dict  # Custom user properties
```

### 3. Dynamic Role Management

#### Role Templates

```python
class RoleTemplate:
    name: str
    description: str
    permissions: List[dict]
    is_system_role: bool
    category: str  # "system", "business", "custom"

# Predefined Role Templates
SYSTEM_ROLES = [
    {
        "name": "super_admin",
        "description": "Full system access",
        "permissions": ["*.*"],  # All resources, all actions
        "is_system_role": True,
        "category": "system"
    },
    {
        "name": "branch_manager",
        "description": "Branch management with delegation",
        "permissions": [
            "branch.read",
            "branch.update",
            "employee.*",
            "sale.*",
            "inventory.read",
            "inventory.update",
            "finance.read",
            "report.*"
        ],
        "is_system_role": False,
        "category": "business"
    }
]
```

#### Custom Role Creation

```python
class RoleService:
    def create_custom_role(self, name: str, permissions: List[str], creator_id: int) -> Role:
        """Create custom role with specific permissions"""
        role = Role(
            name=name,
            is_system_role=False,
            created_by=creator_id
        )
        
        # Parse and assign permissions
        for perm_string in permissions:
            permission = self.parse_permission_string(perm_string)
            role.permissions.append(permission)
        
        return role
    
    def assign_role_to_user(self, user_id: int, role_id: int, conditions: dict = None):
        """Assign role to user with optional conditions"""
        assignment = UserRole(
            user_id=user_id,
            role_id=role_id,
            conditions=conditions or {},
            granted_at=datetime.utcnow()
        )
        return assignment
```

### 4. Permission Delegation System

#### Delegation Model

```python
class PermissionDelegation:
    id: int
    delegator_id: int  # User granting permission
    delegatee_id: int  # User receiving permission
    permission_id: int
    conditions: dict
    starts_at: datetime
    expires_at: datetime
    is_active: bool
    reason: str
    approved_by: Optional[int]  # For delegated delegations

class DelegationService:
    def create_delegation(self, delegator_id: int, delegatee_id: int, 
                        permission: str, duration_hours: int, reason: str):
        """Create temporary permission delegation"""
        delegation = PermissionDelegation(
            delegator_id=delegator_id,
            delegatee_id=delegatee_id,
            permission_id=self.get_permission_id(permission),
            starts_at=datetime.utcnow(),
            expires_at=datetime.utcnow() + timedelta(hours=duration_hours),
            reason=reason
        )
        
        # Send notification to delegator
        self.notify_delegation_created(delegation)
        
        return delegation
    
    def validate_delegation(self, user_id: int, resource: str, action: str) -> bool:
        """Check if user has delegated permission"""
        active_delegations = self.get_active_delegations(user_id)
        
        for delegation in active_delegations:
            if self.delegation_covers_permission(delegation, resource, action):
                return True
        
        return False
```

### 5. Context-Aware Access Control

#### Context Evaluation

```python
class AccessContext:
    def __init__(self, request):
        self.user_id = getattr(request, 'current_user_id', None)
        self.branch_id = self.extract_branch_id(request)
        self.time_of_day = datetime.now().time()
        self.day_of_week = datetime.now().weekday()
        self.ip_address = request.remote_addr
        self.user_agent = request.headers.get('User-Agent')
        self.request_method = request.method
        self.endpoint = request.endpoint
        
    def to_dict(self):
        return {
            'user_id': self.user_id,
            'branch_id': self.branch_id,
            'time_of_day': self.time_of_day.strftime('%H:%M'),
            'day_of_week': self.day_of_week,
            'ip_address': self.ip_address,
            'user_agent': self.user_agent
        }

class ContextAwarePermissionEngine:
    def evaluate_with_context(self, user_id: int, resource: str, 
                           action: str, request_context: dict) -> dict:
        """
        Evaluate permission with full context awareness
        Returns detailed evaluation result
        """
        context = AccessContext(request_context)
        
        result = {
            'allowed': False,
            'reason': '',
            'conditions_matched': [],
            'conditions_failed': [],
            'delegation_used': None,
            'cache_hit': False
        }
        
        # Check cache first
        cache_key = f"{user_id}:{resource}:{action}:{hash(str(context))}"
        cached_result = self.get_cached_result(cache_key)
        if cached_result:
            result.update(cached_result)
            result['cache_hit'] = True
            return result
        
        # Evaluate direct permissions
        direct_result = self.evaluate_direct_permissions(user_id, resource, action, context)
        if direct_result['allowed']:
            result.update(direct_result)
            self.cache_result(cache_key, result)
            return result
        
        # Evaluate delegations
        delegation_result = self.evaluate_delegations(user_id, resource, action, context)
        if delegation_result['allowed']:
            result.update(delegation_result)
            result['delegation_used'] = delegation_result['delegation_id']
            self.cache_result(cache_key, result)
            return result
        
        # No permission found
        result['reason'] = f"No permission found for {action} on {resource}"
        self.cache_result(cache_key, result)
        return result
```

### 6. Advanced Permission Features

#### Time-Based Permissions

```python
class TimeBasedPermission:
    def __init__(self, permission: Permission, time_conditions: dict):
        self.permission = permission
        self.time_conditions = time_conditions
    
    def is_active_now(self) -> bool:
        """Check if permission is currently active"""
        now = datetime.now()
        
        # Check time range
        if 'time_range' in self.time_conditions:
            start_time = self.time_conditions['time_range']['start']
            end_time = self.time_conditions['time_range']['end']
            current_time = now.time()
            
            if not (start_time <= current_time <= end_time):
                return False
        
        # Check days of week
        if 'days_of_week' in self.time_conditions:
            allowed_days = self.time_conditions['days_of_week']
            if now.weekday() not in allowed_days:
                return False
        
        # Check date range
        if 'date_range' in self.time_conditions:
            start_date = self.time_conditions['date_range']['start']
            end_date = self.time_conditions['date_range']['end']
            current_date = now.date()
            
            if not (start_date <= current_date <= end_date):
                return False
        
        return True
```

#### Location-Based Permissions

```python
class LocationBasedPermission:
    def __init__(self, permission: Permission, location_conditions: dict):
        self.permission = permission
        self.location_conditions = location_conditions
    
    def is_valid_location(self, context: dict) -> bool:
        """Check if permission is valid for current location"""
        # Check IP whitelist
        if 'ip_whitelist' in self.location_conditions:
            allowed_ips = self.location_conditions['ip_whitelist']
            current_ip = context.get('ip_address')
            
            if not self.ip_in_allowed_range(current_ip, allowed_ips):
                return False
        
        # Check branch restrictions
        if 'branch_ids' in self.location_conditions:
            allowed_branches = self.location_conditions['branch_ids']
            current_branch = context.get('branch_id')
            
            if current_branch not in allowed_branches:
                return False
        
        return True
    
    def ip_in_allowed_range(self, ip: str, allowed_ranges: list) -> bool:
        """Check if IP is in allowed ranges"""
        import ipaddress
        
        try:
            current_ip = ipaddress.ip_address(ip)
            for range_str in allowed_ranges:
                allowed_range = ipaddress.ip_network(range_str)
                if current_ip in allowed_range:
                    return True
            return False
        except:
            return False
```

#### Resource-Based Permissions

```python
class ResourceBasedPermission:
    def __init__(self, permission: Permission, resource_conditions: dict):
        self.permission = permission
        self.resource_conditions = resource_conditions
    
    def can_access_resource(self, user_id: int, resource_id: int, 
                         resource_type: str) -> bool:
        """Check if user can access specific resource"""
        # Check ownership
        if 'resource_owner' in self.resource_conditions:
            if self.resource_conditions['resource_owner']:
                if not self.user_owns_resource(user_id, resource_id, resource_type):
                    return False
        
        # Check value ranges
        if 'resource_value_range' in self.resource_conditions:
            value_range = self.resource_conditions['resource_value_range']
            resource_value = self.get_resource_value(resource_id, resource_type)
            
            if not (value_range['min'] <= resource_value <= value_range['max']):
                return False
        
        # Check status
        if 'resource_status' in self.resource_conditions:
            allowed_statuses = self.resource_conditions['resource_status']
            current_status = self.get_resource_status(resource_id, resource_type)
            
            if current_status not in allowed_statuses:
                return False
        
        return True
```

### 7. Enhanced Decorators

#### Next-Gen Permission Decorators

```python
def require_permission(resource: str, action: str, conditions: dict = None):
    """
    Advanced permission decorator with ABAC support
    
    Args:
        resource: Resource type (e.g., 'sale', 'branch', 'employee')
        action: Action type (e.g., 'read', 'create', 'approve')
        conditions: Additional conditions for permission evaluation
    """
    def decorator(f):
        @functools.wraps(f)
        def decorated_function(*args, **kwargs):
            try:
                # Get user context
                user_id = get_jwt_identity()
                if not user_id:
                    return fail("Authentication required", code="AUTH_REQUIRED", status_code=401)
                
                # Build permission context
                context = {
                    'user_id': user_id,
                    'branch_id': kwargs.get('branch_id') or request.args.get('branch_id'),
                    'request': request,
                    **(conditions or {})
                }
                
                # Evaluate permission
                permission_engine = PermissionEngine()
                result = permission_engine.evaluate_with_context(
                    user_id=user_id,
                    resource=resource,
                    action=action,
                    request_context=context
                )
                
                if not result['allowed']:
                    logger.warning(f"Permission denied: {result['reason']}")
                    return fail(
                        message="Access denied",
                        code="PERMISSION_DENIED",
                        details=result,
                        status_code=403
                    )
                
                # Add permission info to request
                request.permission_result = result
                
                return f(*args, **kwargs)
                
            except Exception as e:
                logger.error(f"Permission evaluation error: {str(e)}")
                return fail(
                    message="Permission evaluation failed",
                    code="PERMISSION_ERROR",
                    status_code=500
                )
        
        return decorated_function
    return decorator

def require_delegated_permission(resource: str, action: str, delegator_role: str = None):
    """
    Require permission that can be delegated
    """
    def decorator(f):
        @functools.wraps(f)
        def decorated_function(*args, **kwargs):
            user_id = get_jwt_identity()
            
            # Check if user has direct permission
            if has_direct_permission(user_id, resource, action):
                return f(*args, **kwargs)
            
            # Check delegations
            delegation_service = DelegationService()
            if delegation_service.validate_delegation(user_id, resource, action):
                # Log delegation usage
                logger.info(f"Delegated permission used: {resource}.{action} by user {user_id}")
                return f(*args, **kwargs)
            
            return fail(
                message="Permission delegation required",
                code="DELEGATION_REQUIRED",
                status_code=403
            )
        
        return decorated_function
    return decorator

def require_contextual_permission(resource: str, action: str, context_builder: callable = None):
    """
    Permission decorator with custom context building
    """
    def decorator(f):
        @functools.wraps(f)
        def decorated_function(*args, **kwargs):
            user_id = get_jwt_identity()
            
            # Build custom context
            context = {}
            if context_builder:
                context = context_builder(request, *args, **kwargs)
            
            # Evaluate with context
            engine = ContextAwarePermissionEngine()
            result = engine.evaluate_with_context(user_id, resource, action, {
                'request': request,
                'custom': context
            })
            
            if not result['allowed']:
                return fail(
                    message="Contextual access denied",
                    code="CONTEXTUAL_PERMISSION_DENIED",
                    details=result,
                    status_code=403
                )
            
            return f(*args, **kwargs)
        
        return decorated_function
    return decorator
```

### 8. Implementation Roadmap

#### Phase 1: Foundation (3 months)
- [ ] Enhanced permission models
- [ ] Basic ABAC engine
- [ ] Migration from RBAC to ABAC
- [ ] Admin interface for permission management

#### Phase 2: Advanced Features (3 months)
- [ ] Permission delegation system
- [ ] Context-aware access control
- [ ] Time-based permissions
- [ ] Location-based permissions

#### Phase 3: Enterprise Features (3 months)
- [ ] Multi-tenant support
- [ ] Advanced reporting and analytics
- [ ] API for third-party integrations
- [ ] Performance optimization

#### Phase 4: AI/ML Integration (6 months)
- [ ] Anomaly detection
- [ ] Adaptive permission recommendations
- [ ] Risk-based authentication
- [ ] Automated permission optimization

### 9. Migration Strategy

#### Data Migration

```python
class PermissionMigration:
    def migrate_rbac_to_abac(self):
        """Migrate existing RBAC to ABAC system"""
        # Create default roles from existing roles
        existing_roles = ['admin', 'manager', 'finance', 'procurement', 'cashier']
        
        for role_name in existing_roles:
            role = self.create_role_from_template(role_name)
            self.migrate_users_to_role(role_name, role.id)
        
        # Create permission mappings
        self.create_permission_mappings()
        
        # Validate migration
        self.validate_migration_results()

class BackwardCompatibility:
    def maintain_rbac_compatibility(self):
        """Maintain compatibility with existing RBAC decorators"""
        # Map old role decorators to new permission system
        @role_required(['admin'])
        def admin_route():
            return self.require_permission('*', '*')(admin_route)
        
        @manager_or_admin_required
        def manager_route():
            return self.require_permission('management', 'read')(manager_route)
```

### 10. Security Considerations

#### Permission Escalation Prevention
- **Audit Trail**: Log all permission changes
- **Approval Workflow**: Require approvals for sensitive permissions
- **Separation of Duties**: Prevent conflicting permissions
- **Time Limits**: Automatic permission expiration

#### Performance Optimization
- **Permission Caching**: Cache evaluation results
- **Database Indexing**: Optimize permission queries
- **Lazy Loading**: Load permissions only when needed
- **Batch Evaluation**: Evaluate multiple permissions at once

#### Compliance and Auditing
- **GDPR Compliance**: Data access logging
- **SOX Compliance**: Financial access controls
- **Audit Reports**: Detailed permission usage reports
- **Compliance Monitoring**: Real-time compliance checking

This future permission system provides enterprise-grade access control with the flexibility to handle complex organizational structures, dynamic permissions, and advanced security requirements while maintaining backward compatibility with the current RBAC system.

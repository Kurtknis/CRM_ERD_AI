# Production-Grade Health Check Implementation

## Overview

The BurgerPOS Enterprise CRM backend now includes production-grade health monitoring with separate concerns for liveness, readiness, and comprehensive health checks. This implementation follows Kubernetes/Docker best practices and prevents false 503 Service Unavailable errors.

## Health Check Endpoints

### 1. `/api/health` - Main Health Endpoint
**Purpose**: Primary health check for load balancers and monitoring
**Returns**: 200 if ready, 503 if critical dependencies fail
**Usage**: 
```bash
curl http://localhost:5000/api/health
```

### 2. `/api/health/live` - Liveness Probe
**Purpose**: Fast check if app is running (Docker/Kubernetes liveness)
**Returns**: 200 if app is alive, 503 if dead
**Usage**:
```yaml
# Kubernetes deployment
livenessProbe:
  httpGet:
    path: /api/health/live
    port: 5000
  initialDelaySeconds: 30
  periodSeconds: 10
  timeoutSeconds: 5
  failureThreshold: 3
```

### 3. `/api/health/ready` - Readiness Probe
**Purpose**: Check if app is ready to accept traffic
**Returns**: 200 if ready, 503 if not ready
**Usage**:
```yaml
# Kubernetes deployment
readinessProbe:
  httpGet:
    path: /api/health/ready
    port: 5000
  initialDelaySeconds: 5
  periodSeconds: 5
  timeoutSeconds: 3
  failureThreshold: 3
```

### 4. `/api/health/detailed` - Comprehensive Health
**Purpose**: Full system health with detailed component information
**Returns**: 200 for healthy/warning, 503 only for critical errors
**Usage**:
```bash
curl http://localhost:5000/api/health/detailed
```

## Health Check Response Structure

### Healthy Response (200 OK)
```json
{
  "status": "healthy",
  "timestamp": "2024-05-12T08:30:00.000Z",
  "version": "1.0.0",
  "uptime": {
    "days": 2,
    "hours": 14,
    "minutes": 30,
    "seconds": 45,
    "total_seconds": 222045,
    "formatted": "2d 14h 30m 45s"
  },
  "components": {
    "database": {
      "status": "ok",
      "response_time_ms": 12.5,
      "message": "Database connected",
      "timestamp": "2024-05-12T08:30:00.000Z"
    },
    "cache": {
      "status": "ok",
      "message": "Cache available",
      "timestamp": "2024-05-12T08:30:00.000Z"
    },
    "resources": {
      "status": "warning",
      "cpu_percent": 85.2,
      "memory_percent": 78.5,
      "disk_percent": 45.1,
      "issues": ["CPU usage high: 85.2%"]
    }
  }
}
```

### Warning Response (200 OK)
```json
{
  "status": "warning",
  "timestamp": "2024-05-12T08:30:00.000Z",
  "version": "1.0.0",
  "uptime": {
    "days": 2,
    "hours": 14,
    "minutes": 30,
    "seconds": 45,
    "total_seconds": 222045,
    "formatted": "2d 14h 30m 45s"
  },
  "components": {
    "database": {
      "status": "ok",
      "response_time_ms": 12.5,
      "message": "Database connected"
    },
    "cache": {
      "status": "warning",
      "error": "Cache unavailable",
      "details": "Connection timeout"
    },
    "resources": {
      "status": "warning",
      "cpu_percent": 85.2,
      "memory_percent": 78.5,
      "disk_percent": 45.1,
      "issues": ["CPU usage high: 85.2%", "Memory usage high: 78.5%"]
    }
  },
  "issues": ["Cache: Connection timeout", "Resources: CPU usage high: 85.2%"]
}
```

### Critical Response (503 Service Unavailable)
```json
{
  "status": "critical",
  "timestamp": "2024-05-12T08:30:00.000Z",
  "version": "1.0.0",
  "components": {
    "database": {
      "status": "error",
      "error": "Database connection failed",
      "details": "Connection refused",
      "timestamp": "2024-05-12T08:30:00.000Z"
    }
  },
  "issues": ["Database: Connection refused"]
}
```

## Key Improvements Made

### 1. **Separation of Concerns**
- **Liveness**: Fast check if app is running
- **Readiness**: Check if app can handle traffic
- **Comprehensive**: Full system health with detailed diagnostics

### 2. **Robust Database Checking**
- **Connection Testing**: Uses SQLAlchemy engine connection with timeout
- **Error Handling**: Catches operational errors and general exceptions
- **Response Time**: Measures and reports database response times
- **Graceful Degradation**: Only fails on critical database issues

### 3. **Timeout Protection**
- **Database Check**: 2-second timeout prevents hanging
- **Cache Check**: 1-second timeout for fast response
- **Resource Check**: 1-second timeout for system metrics
- **Connection Limits**: Prevents health checks from blocking

### 4. **Structured Logging**
- **Debug Logging**: Detailed health check results
- **Error Logging**: Comprehensive error tracking
- **Performance Metrics**: Response times and system resource usage
- **Audit Trail**: Complete health check history

### 5. **Kubernetes/Docker Compatibility**
- **Standard Paths**: Follows Kubernetes probe conventions
- **Proper HTTP Status**: 200 for healthy, 503 for critical
- **OPTIONS Support**: Handles preflight requests
- **Container Ready**: Suitable for orchestration platforms

## Component Health Checks

### Database Health
```python
def _check_database(self, timeout=2):
    # Checks database connectivity and basic operations
    # Returns: status, response_time_ms, message, timestamp
    # Fails only on: connection errors, operational errors
```

### Cache Health
```python
def _check_cache(self, timeout=1):
    # Checks Redis/cache connectivity
    # Returns: status, message, timestamp
    # Non-critical: app works without cache
```

### System Resources
```python
def _check_system_resources(self, timeout=1):
    # Checks CPU, memory, disk usage
    # Returns: status, usage percentages, warnings
    # Non-critical: provides warnings but doesn't fail
```

## Error Handling Strategy

### Critical Failures (503)
- **Database connection failed**
- **Database engine not initialized**
- **Health check service errors**

### Warnings (200 OK)
- **High CPU usage (>90%)**
- **High memory usage (>90%)**
- **High disk usage (>90%)**
- **Cache unavailable**

### Non-Critical Issues
- **Cache slowness**
- **Resource warnings**
- **Response time degradation**

## Deployment Configuration

### Kubernetes Deployment
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: burgerpos-api
spec:
  replicas: 3
  selector:
    matchLabels:
      app: burgerpos-api
  template:
    metadata:
      labels:
        app: burgerpos-api
    spec:
      containers:
      - name: api
        image: burgerpos:latest
        ports:
        - containerPort: 5000
        livenessProbe:
          httpGet:
            path: /api/health/live
            port: 5000
          initialDelaySeconds: 30
          periodSeconds: 10
          timeoutSeconds: 5
          failureThreshold: 3
        readinessProbe:
          httpGet:
            path: /api/health/ready
            port: 5000
          initialDelaySeconds: 5
          periodSeconds: 5
          timeoutSeconds: 3
          failureThreshold: 3
        resources:
          requests:
            memory: "256Mi"
            cpu: "250m"
          limits:
            memory: "512Mi"
            cpu: "500m"
```

### Docker Health Check
```dockerfile
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:5000/api/health/live || exit 1
```

### Load Balancer Configuration
```nginx
upstream burgerpos_api {
    server burgerpos-1:5000;
    server burgerpos-2:5000;
    server burgerpos-3:5000;
}

server {
    listen 80;
    
    location /health {
        proxy_pass http://burgerpos_api/api/health;
        proxy_set_header Host $host;
        proxy_connect_timeout 2s;
        proxy_read_timeout 2s;
    }
    
    location / {
        proxy_pass http://burgerpos_api;
        proxy_set_header Host $host;
    }
}
```

## Monitoring Integration

### Prometheus Metrics
```python
# Health check metrics exposed
@app.route('/metrics', methods=['GET'])
def metrics():
    # Expose health check metrics for Prometheus
    return health_checker.get_prometheus_metrics()
```

### Grafana Dashboard
- **Health Status**: Overall system health
- **Component Status**: Database, cache, resources
- **Response Times**: Database and API response times
- **Uptime**: System uptime and availability

### Alerting Rules
```yaml
# Prometheus alerting rules
groups:
  - name: burgerpos-health
    rules:
      - alert: BurgerposDown
        expr: up{job="burgerpos"} == 0
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "BurgerPOS API is down"
          description: "BurgerPOS API has been down for more than 1 minute"
      
      - alert: BurgerposDatabaseDown
        expr: burgerpos_database_health == 0
        for: 30s
        labels:
          severity: critical
        annotations:
          summary: "BurgerPOS database is down"
          description: "Database health check has been failing for 30 seconds"
```

## Troubleshooting

### Common 503 Issues
1. **Database Connection Failed**
   - Check database connection string
   - Verify database server is running
   - Check network connectivity
   - Review database logs

2. **Database Engine Not Initialized**
   - Ensure SQLAlchemy is properly configured
   - Check app initialization order
   - Verify database URI is correct

3. **Health Check Timeout**
   - Check system resources
   - Verify database performance
   - Review network latency

### Debugging Health Checks
```bash
# Test individual endpoints
curl -v http://localhost:5000/api/health/live
curl -v http://localhost:5000/api/health/ready
curl -v http://localhost:5000/api/health/detailed

# Check logs
docker logs burgerpos-api | grep health
kubectl logs deployment/burgerpos-api -c api | grep health
```

## Best Practices

### 1. **Fast Liveness Checks**
- Keep liveness checks simple and fast
- Avoid database queries in liveness if possible
- Use minimal resource checks
- Return quickly (under 100ms)

### 2. **Comprehensive Readiness Checks**
- Check all critical dependencies
- Include database connectivity
- Verify external service connections
- Return detailed status information

### 3. **Graceful Degradation**
- Don't fail on non-critical issues
- Return warning status for degraded performance
- Provide detailed error information
- Log all health check results

### 4. **Monitoring Integration**
- Expose metrics for monitoring systems
- Use structured logging for observability
- Implement alerting for critical failures
- Track health check performance

This implementation ensures the BurgerPOS Enterprise CRM backend has reliable, production-grade health monitoring that prevents false 503 errors and provides comprehensive system observability.

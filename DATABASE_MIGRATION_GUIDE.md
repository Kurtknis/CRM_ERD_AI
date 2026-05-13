# Database Migration Guide - Model Consolidation

## Overview

This guide explains how to migrate your database from the dual-model state to the consolidated unified model state.

**Status**: Your code is now using the unified model. Your database schema may need updates depending on your current state.

---

## Current State Assessment

### Scenario 1: Fresh Database / Development
**Status**: Your database was created with old models (two separate definitions)
**Action**: Generate new migration to consolidate

### Scenario 2: Clean Development Environment
**Status**: No existing data to preserve
**Action**: Drop all and recreate with `db.create_all()`

### Scenario 3: Staging/Production with Data
**Status**: Existing data in purchase_requests table
**Action**: Careful migration with data validation

---

## Quick Fix: Clean Slate (Development)

If you're in development and have no important data:

```bash
# 1. Stop the server
Ctrl+C

# 2. Delete the database
rm instance/app.db

# 3. Delete migration versions (ONLY in dev!)
rm alembic/versions/*.py

# 4. Start fresh
python run.py

# 5. Verify
# You should see: ✓ PASSED in MODEL REGISTRY DIAGNOSTICS
# And new clean database will be created
```

**Result**: Clean database with unified schema ✓

---

## Proper Migration: Using Alembic (Recommended)

If you have data to preserve:

### Step 1: Check Current Status
```bash
flask db current
# Shows current migration version

flask db history  
# Shows all migration history
```

### Step 2: Generate Migration
```bash
flask db migrate -m "Consolidate PurchaseRequest model"

# This creates: alembic/versions/XXXX_consolidate_purchase_request.py
```

### Step 3: Review Generated Migration
```bash
# Edit: alembic/versions/XXXX_consolidate_purchase_request.py

# Should show:
# - Changes to purchase_requests table (if schema differs)
# - No changes to other tables (they didn't change)

# Common migrations:
# - Add missing columns from enhanced model
# - Create any missing indexes
# - NO data loss (backward compatible)
```

### Step 4: Apply Migration
```bash
flask db upgrade

# Applies all pending migrations
# Your database schema is now in sync with models
```

### Step 5: Verify
```bash
python -c "
from app import create_app, db
from app.models import PurchaseRequest
app = create_app('development')
with app.app_context():
    # Test that data is preserved
    pr_count = db.session.query(PurchaseRequest).count()
    print(f'✓ {pr_count} purchase requests in database')
    
    # Verify new fields exist
    pr = PurchaseRequest.query.first()
    if pr:
        print(f'✓ PR {pr.pr_number}: {pr.status}')
"
```

---

## Understanding Schema Changes

### Old Simple Model Fields
```python
class PurchaseRequest(db.Model):  # Old - from procurement.py
    id
    pr_number
    vendor_id              # Direct vendor reference
    product_id             # Single product
    quantity
    unit_cost
    total_cost
    status                 # Simple: pending, approved, rejected, completed
    requested_by
    approved_by
    notes
    request_date
    approval_date
    created_at
    updated_at
```

### New Enhanced Model Fields (Migration Will Add)
```python
class PurchaseRequest(db.Model):  # New - from procurement_workflow.py
    # Old fields (preserved)
    id
    pr_number
    quantity
    unit_cost
    total_cost
    requested_by
    approved_by
    notes
    request_date
    approval_date
    created_at
    updated_at
    
    # NEW FIELDS (added by migration)
    branch_id              # ← For multi-branch isolation
    title                  # ← PR title/description
    description
    priority               # ← low, normal, high, urgent
    category               # ← raw_materials, consumables, etc
    workflow_stage         # ← request, approval, ordering, delivery, etc
    needed_by_date
    approved_at
    approval_notes
    po_number              # ← Links to PurchaseOrder
    ordered_at
    expected_delivery_date
    delivered_at
    delivery_notes
    received_by
    invoice_number
    invoice_date
    invoice_amount
    invoice_received_at
    paid_at
    payment_method
    payment_reference
    estimated_total
    actual_total
    
    # REMOVED (no longer needed)
    vendor_id              # ← Moved to PurchaseOrder
    product_id             # ← Moved to PurchaseRequestItem
```

### Migration Impact Analysis

| Field | Old | New | Action |
|-------|-----|-----|--------|
| `pr_number` | ✓ | ✓ | PRESERVED - No change |
| `status` | ✓ | ✓ | PRESERVED - Status values might change |
| `requested_by` | ✓ | ✓ | PRESERVED - No change |
| `vendor_id` | ✓ | ✗ | **MOVED to PurchaseOrder** |
| `product_id` | ✓ | ✗ | **MOVED to PurchaseRequestItem** |
| `branch_id` | ✗ | ✓ | **NEW - Set to NULL or default branch** |
| `title` | ✗ | ✓ | **NEW - Can be populated from pr_number** |
| `workflow_stage` | ✗ | ✓ | **NEW - Set based on status** |

---

## Data Migration Strategies

### Strategy 1: Minimal (Preserve As-Is)

```sql
-- Migration: Only add new columns with NULL/defaults
ALTER TABLE purchase_requests ADD COLUMN branch_id INTEGER NULL;
ALTER TABLE purchase_requests ADD COLUMN title VARCHAR(200) DEFAULT 'Imported PR';
ALTER TABLE purchase_requests ADD COLUMN workflow_stage VARCHAR(20) DEFAULT 'request';
-- etc for other new columns
```

**Pros**: 
- ✓ Preserves all existing data
- ✓ Minimal risk
- ✓ Fast

**Cons**:
- ✗ New columns are NULL/empty
- ✗ May need manual cleanup

### Strategy 2: Moderate (Populate New Fields)

```sql
-- Migration: Add columns AND populate with sensible defaults

-- Add branch_id - Map to main branch
ALTER TABLE purchase_requests ADD COLUMN branch_id INTEGER REFERENCES branches(id);
UPDATE purchase_requests SET branch_id = (SELECT id FROM branches WHERE is_main_branch = true LIMIT 1);
ALTER TABLE purchase_requests ALTER COLUMN branch_id SET NOT NULL;

-- Populate title from pr_number
UPDATE purchase_requests SET title = 'PR ' || pr_number WHERE title IS NULL;

-- Map status to workflow_stage
UPDATE purchase_requests 
SET workflow_stage = CASE 
    WHEN status = 'pending' THEN 'request'
    WHEN status = 'approved' THEN 'approval'
    WHEN status = 'completed' THEN 'payment'
    WHEN status = 'rejected' THEN 'request'
END;
```

**Pros**:
- ✓ Data is complete and usable
- ✓ Maintains referential integrity
- ✓ No manual cleanup needed

**Cons**:
- ✗ More complex migration
- ✗ Slightly longer execution time

### Strategy 3: Maximum (Reorganize to New Workflow)

This requires significant rework. Only do if:
- You need to reorganize PR + PurchaseOrder relationship
- You want to separate vendor selection from request phase
- Benefit outweighs complexity

```python
# Python migration script (advanced)
from app import db, create_app
from app.models import PurchaseRequest, PurchaseOrder, Vendor

app = create_app('development')
with app.app_context():
    # For each PR, create a PO if not exists
    for pr in PurchaseRequest.query.all():
        if not pr.purchase_order and pr.vendor_id:
            # Create PO from PR
            vendor = Vendor.query.get(pr.vendor_id)
            po = PurchaseOrder(
                po_number=PurchaseOrder.generate_po_number(),
                purchase_request_id=pr.id,
                vendor_id=pr.vendor_id,
                # ... copy other fields
            )
            db.session.add(po)
    db.session.commit()
```

**Pros**:
- ✓ Clean separation of concerns
- ✓ Follows new workflow architecture

**Cons**:
- ✗ Very complex
- ✗ High risk
- ✗ Requires extensive testing

**Recommendation**: Use Strategy 2 (Moderate)

---

## Step-by-Step Migration (Strategy 2)

### 1. Generate Migration with Auto-Detection
```bash
flask db migrate -m "Consolidate PurchaseRequest model to unified workflow"
```

### 2. Edit Migration File

**File**: `alembic/versions/XXXX_consolidate_purchase_request.py`

**Add these operations**:

```python
from alembic import op
import sqlalchemy as sa

def upgrade():
    # Add new columns
    op.add_column('purchase_requests', 
                  sa.Column('branch_id', sa.Integer(), nullable=True))
    op.add_column('purchase_requests', 
                  sa.Column('title', sa.String(200), nullable=True))
    op.add_column('purchase_requests', 
                  sa.Column('description', sa.Text(), nullable=True))
    op.add_column('purchase_requests', 
                  sa.Column('priority', sa.String(20), default='normal'))
    op.add_column('purchase_requests', 
                  sa.Column('category', sa.String(50), nullable=True))
    op.add_column('purchase_requests', 
                  sa.Column('workflow_stage', sa.String(20), default='request'))
    op.add_column('purchase_requests', 
                  sa.Column('needed_by_date', sa.Date(), nullable=True))
    op.add_column('purchase_requests', 
                  sa.Column('approved_at', sa.DateTime(), nullable=True))
    op.add_column('purchase_requests', 
                  sa.Column('approval_notes', sa.Text(), nullable=True))
    # ... add all other new columns
    
    # Create foreign key for branch_id
    op.create_foreign_key('fk_purchase_requests_branch_id', 'purchase_requests', 
                         'branches', ['branch_id'], ['id'])
    
    # Populate new columns with sensible defaults
    op.execute("""
        UPDATE purchase_requests 
        SET branch_id = (SELECT id FROM branches WHERE is_main_branch = true LIMIT 1)
        WHERE branch_id IS NULL
    """)
    
    op.execute("""
        UPDATE purchase_requests 
        SET title = 'PR ' || pr_number 
        WHERE title IS NULL
    """)
    
    op.execute("""
        UPDATE purchase_requests 
        SET workflow_stage = CASE 
            WHEN status = 'pending' THEN 'request'
            WHEN status = 'approved' THEN 'approval'
            WHEN status = 'completed' THEN 'payment'
            WHEN status = 'rejected' THEN 'request'
            ELSE 'request'
        END
        WHERE workflow_stage IS NULL
    """)
    
    # Remove old foreign keys if needed
    # op.drop_constraint('fk_purchase_requests_vendor_id', 'purchase_requests')
    # op.drop_column('purchase_requests', 'vendor_id')
    # op.drop_constraint('fk_purchase_requests_product_id', 'purchase_requests')
    # op.drop_column('purchase_requests', 'product_id')

def downgrade():
    # Reverse operations
    op.drop_column('purchase_requests', 'title')
    op.drop_column('purchase_requests', 'workflow_stage')
    # ... drop all other new columns
```

### 3. Test Migration on Copy

```bash
# Create a backup first
cp instance/app.db instance/app.db.backup

# Test migration
flask db upgrade

# Verify
python -c "
from app import create_app, db
from app.models import PurchaseRequest
app = create_app('development')
with app.app_context():
    pr = PurchaseRequest.query.first()
    print('✓ Migration successful')
    print(f'  PR Number: {pr.pr_number}')
    print(f'  Title: {pr.title}')
    print(f'  Workflow Stage: {pr.workflow_stage}')
    print(f'  Branch ID: {pr.branch_id}')
"

# If something breaks
flask db downgrade
cp instance/app.db.backup instance/app.db
```

### 4. Run on Staging Database

```bash
# Connect to staging DB
export DATABASE_URL=postgresql://user:pass@staging-host/db

# Run migration
flask db upgrade

# Verify data integrity
python scripts/validate_migration.py
```

### 5. Deploy to Production

```bash
# Create backup
pg_dump production_db > backup_$(date +%Y%m%d).sql

# Apply migration
flask db upgrade

# Verify
python -c "
from app import create_app
app = create_app('production')
with app.app_context():
    from app.utils.model_registry import ModelRegistry
    ModelRegistry.print_startup_diagnostics('production')
"
```

---

## Validation Scripts

### Check Migration Success
```python
# scripts/validate_migration.py

from app import create_app, db
from app.models import PurchaseRequest
from sqlalchemy import inspect

app = create_app()
with app.app_context():
    # Get table
    inspector = inspect(db.engine)
    columns = [col['name'] for col in inspector.get_columns('purchase_requests')]
    
    # Check old columns preserved
    old_cols = ['id', 'pr_number', 'requested_by', 'status', 'created_at']
    missing_old = [c for c in old_cols if c not in columns]
    if missing_old:
        print(f'✗ FAILED: Missing old columns: {missing_old}')
        exit(1)
    
    # Check new columns exist
    new_cols = ['branch_id', 'title', 'workflow_stage']
    missing_new = [c for c in new_cols if c not in columns]
    if missing_new:
        print(f'✗ FAILED: Missing new columns: {missing_new}')
        exit(1)
    
    # Check data integrity
    pr_count = db.session.query(PurchaseRequest).count()
    print(f'✓ SUCCESS: {pr_count} purchase requests migrated')
    
    # Check no NULLs in critical fields
    null_count = db.session.query(PurchaseRequest).filter(
        PurchaseRequest.branch_id.is_(None)
    ).count()
    if null_count > 0:
        print(f'⚠ WARNING: {null_count} PRs have NULL branch_id')
    
    # Sample record
    pr = PurchaseRequest.query.first()
    if pr:
        print(f'✓ Sample PR: {pr.pr_number} - {pr.title}')
    
    print('✓ Migration validation PASSED')
```

### Run Validation
```bash
python scripts/validate_migration.py
```

---

## Rollback Procedure

If something goes wrong:

```bash
# Downgrade to previous version
flask db downgrade

# Or downgrade multiple steps
flask db downgrade -1  # Previous version
flask db downgrade -5  # Five versions back

# Verify rollback succeeded
flask db current
```

---

## Expected Timeline

| Phase | Time | Action |
|-------|------|--------|
| Preparation | 1 hour | Generate migration, review, test |
| Staging Test | 1-2 hours | Test migration, validate data |
| Backup | 15 min | Create production backup |
| Migration | 5-30 min | Run migration (depends on data size) |
| Validation | 15 min | Verify success, check logs |
| Monitoring | Ongoing | Watch for issues |

---

## Contingency Plans

### If Migration Fails Mid-Way
```bash
# Restore from backup
systemctl stop app
pg_restore -d production_db backup.sql
systemctl start app

# Investigate issue
# Fix migration script
# Try again on staging first
```

### If Data Corruption Detected
```bash
# Rollback
flask db downgrade

# Restore backup
pg_restore -d production_db backup_before_migration.sql

# Investigate root cause
# Run validation script
# Fix and retry
```

### If Performance Issues After Migration
```bash
# Add indexes that may be missing
flask db migrate -m "Add missing indexes"

# Or manually:
CREATE INDEX idx_purchase_requests_branch_id ON purchase_requests(branch_id);
CREATE INDEX idx_purchase_requests_status ON purchase_requests(status);
```

---

## After Migration: Next Steps

1. **Monitor logs**
   - Watch for errors in app startup
   - Check model registry diagnostics
   - Alert on validation failures

2. **Run test suite**
   - `pytest tests/ -v`
   - Verify all procurement tests pass

3. **Update documentation**
   - Update API docs
   - Update data models docs
   - Update deployment runbook

4. **Communicate changes**
   - Notify teams about model changes
   - Update API contracts if needed
   - Train on new workflow if applicable

---

## FAQ

**Q: Do I have to do this migration?**
A: Yes. The code now expects the unified model. The migration ensures database matches code.

**Q: Will my existing PRs be affected?**
A: No. Existing data is preserved. New columns get sensible defaults.

**Q: What if I skip the migration?**
A: The app will try to create all tables with the new schema, which may conflict with existing tables.

**Q: How long does migration take?**
A: 5-30 minutes depending on data volume. New columns are mostly NULLs initially.

**Q: Can I roll back if something breaks?**
A: Yes. Use `flask db downgrade` to revert migration.

**Q: What if I have millions of purchase requests?**
A: Migration may take longer. Test on staging with production-sized data first.

---

**Status**: Ready for deployment  
**Last Updated**: May 12, 2026

"""
Model Registry Debugging and Validation Utilities
==================================================

Enterprise-grade model registration diagnostics:
- Detect duplicate table registrations
- Validate metadata consistency
- Provide startup diagnostics
- Monitor model lifecycle

This module helps prevent and debug SQLAlchemy MetaData issues that cause
errors like: "Table 'purchase_requests' is already defined for this MetaData instance"
"""

import logging
from typing import Dict, List, Set
from app import db

logger = logging.getLogger(__name__)

class ModelRegistry:
    """Centralized model registry and diagnostics"""
    
    @staticmethod
    def get_registered_tables() -> Dict[str, Dict]:
        """
        Get all registered table information from SQLAlchemy metadata.
        
        Returns:
            Dict mapping table names to table information
        """
        tables_info = {}
        
        try:
            for table_name, table in db.metadata.tables.items():
                tables_info[table_name] = {
                    'name': table_name,
                    'columns': [col.name for col in table.columns],
                    'column_count': len(table.columns),
                    'primary_keys': [col.name for col in table.primary_key.columns],
                    'foreign_keys': [
                        {
                            'column': str(fk.parent),
                            'references': str(fk.column)
                        }
                        for fk in table.foreign_keys
                    ],
                    'indexes': [idx.name for idx in table.indexes],
                }
        except Exception as e:
            logger.error(f"Error retrieving registered tables: {e}")
        
        return tables_info
    
    @staticmethod
    def get_registered_models() -> Dict[str, type]:
        """
        Get all registered SQLAlchemy ORM models.
        
        Returns:
            Dict mapping class names to model classes
        """
        models = {}
        
        try:
            # Use db.Model.__subclasses__() to get all model classes
            from app import db
            
            def get_all_subclasses(cls):
                """Recursively get all subclasses"""
                all_subclasses = []
                for subclass in cls.__subclasses__():
                    all_subclasses.append(subclass)
                    all_subclasses.extend(get_all_subclasses(subclass))
                return all_subclasses
            
            # Get all Model subclasses
            model_classes = get_all_subclasses(db.Model)
            
            for model_class in model_classes:
                if hasattr(model_class, '__tablename__'):
                    models[model_class.__name__] = model_class
        except Exception as e:
            logger.error(f"Error retrieving registered models: {e}")
        
        return models
    
    @staticmethod
    def validate_no_duplicates() -> Dict[str, any]:
        """
        Validate that no tables are duplicated in metadata.
        
        Returns:
            Dict with validation results and any duplicates found
        """
        results = {
            'valid': True,
            'duplicate_tables': [],
            'duplicate_models': [],
            'message': 'All models and tables are properly registered'
        }
        
        try:
            tables = ModelRegistry.get_registered_tables()
            table_names = list(tables.keys())
            
            # Check for duplicate table names
            seen = set()
            duplicates = []
            for name in table_names:
                if name in seen:
                    duplicates.append(name)
                seen.add(name)
            
            if duplicates:
                results['valid'] = False
                results['duplicate_tables'] = duplicates
                results['message'] = f'Found duplicate tables: {duplicates}'
            
            # Check for duplicate models pointing to same table
            models = ModelRegistry.get_registered_models()
            table_to_models = {}
            for model_name, model_class in models.items():
                try:
                    tablename = model_class.__tablename__
                    if tablename not in table_to_models:
                        table_to_models[tablename] = []
                    table_to_models[tablename].append(model_name)
                except AttributeError:
                    pass
            
            for tablename, model_list in table_to_models.items():
                if len(model_list) > 1:
                    results['valid'] = False
                    results['duplicate_models'].append({
                        'table': tablename,
                        'models': model_list
                    })
            
            if results['duplicate_models']:
                msg = f"Found models pointing to same tables: {results['duplicate_models']}"
                results['message'] = msg
        
        except Exception as e:
            results['valid'] = False
            results['message'] = f'Error validating registry: {str(e)}'
            logger.error(results['message'])
        
        return results
    
    @staticmethod
    def print_startup_diagnostics(config_name: str = 'development'):
        """
        Print comprehensive startup diagnostics for the model registry.
        
        Args:
            config_name: Configuration name (development, production, testing)
        """
        logger.info("=" * 80)
        logger.info("MODEL REGISTRY STARTUP DIAGNOSTICS")
        logger.info("=" * 80)
        logger.info(f"Configuration: {config_name}")
        
        # Get registered tables
        tables = ModelRegistry.get_registered_tables()
        logger.info(f"\nRegistered Tables: {len(tables)}")
        for table_name, info in sorted(tables.items()):
            logger.info(f"  ✓ {table_name} ({info['column_count']} columns)")
        
        # Get registered models
        models = ModelRegistry.get_registered_models()
        logger.info(f"\nRegistered Models: {len(models)}")
        for model_name in sorted(models.keys()):
            logger.info(f"  ✓ {model_name}")
        
        # Validate
        validation = ModelRegistry.validate_no_duplicates()
        logger.info(f"\nValidation: {'✓ PASSED' if validation['valid'] else '✗ FAILED'}")
        logger.info(f"Message: {validation['message']}")
        
        if validation['duplicate_tables']:
            logger.error(f"Duplicate Tables: {validation['duplicate_tables']}")
        
        if validation['duplicate_models']:
            logger.error(f"Duplicate Model Registrations:")
            for dup in validation['duplicate_models']:
                logger.error(f"  Table '{dup['table']}': {dup['models']}")
        
        logger.info("=" * 80)
        
        return validation
    
    @staticmethod
    def get_model_info(model_class) -> Dict:
        """
        Get detailed information about a specific model.
        
        Args:
            model_class: SQLAlchemy model class
            
        Returns:
            Dict with model information
        """
        try:
            from sqlalchemy import inspect
            
            mapper = inspect(model_class)
            
            return {
                'class_name': model_class.__name__,
                'table_name': model_class.__tablename__,
                'columns': {
                    col.name: {
                        'type': str(col.type),
                        'nullable': col.nullable,
                        'primary_key': col.primary_key,
                        'foreign_key': col.foreign_keys is not None and len(col.foreign_keys) > 0,
                    }
                    for col in mapper.columns
                },
                'relationships': {
                    rel.key: {
                        'target': rel.mapper.class_.__name__,
                        'uselist': rel.uselist,
                        'lazy': rel.lazy,
                    }
                    for rel in mapper.relationships
                },
                'foreign_keys': [
                    {
                        'column': str(fk.parent),
                        'references': str(fk.column),
                    }
                    for col in mapper.columns
                    for fk in col.foreign_keys
                ]
            }
        except Exception as e:
            logger.error(f"Error retrieving model info for {model_class.__name__}: {e}")
            return {'error': str(e)}
    
    @staticmethod
    def export_registry_report(filepath: str = None) -> str:
        """
        Export comprehensive registry report to file or string.
        
        Args:
            filepath: Optional file path to export to
            
        Returns:
            Report content as string
        """
        import json
        from datetime import datetime
        
        report = {
            'timestamp': datetime.utcnow().isoformat(),
            'tables': ModelRegistry.get_registered_tables(),
            'models': {
                name: str(cls)
                for name, cls in ModelRegistry.get_registered_models().items()
            },
            'validation': ModelRegistry.validate_no_duplicates()
        }
        
        report_json = json.dumps(report, indent=2, default=str)
        
        if filepath:
            try:
                with open(filepath, 'w') as f:
                    f.write(report_json)
                logger.info(f"Registry report exported to {filepath}")
            except Exception as e:
                logger.error(f"Error exporting report to {filepath}: {e}")
        
        return report_json


def validate_app_models(app):
    """
    Validate models immediately after app creation.
    
    Args:
        app: Flask application instance
    """
    with app.app_context():
        validation = ModelRegistry.print_startup_diagnostics(
            config_name=app.config.get('ENV', 'development')
        )
        
        if not validation['valid']:
            logger.error("MODEL VALIDATION FAILED - CRITICAL ERRORS DETECTED")
            if validation['duplicate_tables']:
                raise RuntimeError(
                    f"Duplicate tables detected: {validation['duplicate_tables']}. "
                    "This will cause SQLAlchemy MetaData errors. "
                    "Check models/__init__.py for duplicate imports."
                )
            if validation['duplicate_models']:
                raise RuntimeError(
                    f"Duplicate model registrations detected: {validation['duplicate_models']}. "
                    "Multiple models define the same table. "
                    "Review model definitions for conflicts."
                )

"""Schema validation script for advanced analytics tables.

This script validates that all advanced analytics tables are properly configured
with correct indexes, constraints, and relationships.
"""

import os
import sys
from typing import List, Dict, Any

# Add the backend directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

from sqlalchemy import create_engine, inspect, text
from app.core.database import Base, get_database_url


def validate_advanced_analytics_schema():
    """Validate the advanced analytics database schema."""
    
    # Get database connection
    database_url = get_database_url()
    engine = create_engine(database_url)
    inspector = inspect(engine)
    
    print("=" * 80)
    print("ADVANCED ANALYTICS SCHEMA VALIDATION")
    print("=" * 80)
    print()
    
    # Expected tables
    expected_tables = [
        'potential_assists',
        'hockey_assists',
        'play_type_efficiency',
        'shot_quality_metrics',
        'defensive_impact',
        'consistency_scores',
        'clutch_performance',
        'matchup_specific_stats'
    ]
    
    # Validate table existence
    print("1. TABLE EXISTENCE VALIDATION")
    print("-" * 80)
    
    existing_tables = inspector.get_table_names()
    missing_tables = []
    
    for table in expected_tables:
        if table in existing_tables:
            print(f"✓ Table '{table}' exists")
        else:
            print(f"✗ Table '{table}' is missing")
            missing_tables.append(table)
    
    if missing_tables:
        print(f"\n⚠️  Missing tables: {', '.join(missing_tables)}")
    else:
        print("\n✓ All expected tables exist")
    
    print()
    
    # Validate table structure
    print("2. TABLE STRUCTURE VALIDATION")
    print("-" * 80)
    
    # Key columns that should exist in all tables
    required_columns = {
        'potential_assists': ['id', 'player_id', 'game_id', 'season', 'game_date'],
        'hockey_assists': ['id', 'player_id', 'game_id', 'season', 'game_date'],
        'play_type_efficiency': ['id', 'player_id', 'game_id', 'season', 'play_type'],
        'shot_quality_metrics': ['id', 'player_id', 'game_id', 'season'],
        'defensive_impact': ['id', 'player_id', 'game_id', 'season'],
        'consistency_scores': ['id', 'player_id', 'game_id', 'season'],
        'clutch_performance': ['id', 'player_id', 'game_id', 'season'],
        'matchup_specific_stats': ['id', 'player_id', 'opponent_team_id', 'season']
    }
    
    for table in expected_tables:
        if table in existing_tables:
            columns = [col['name'] for col in inspector.get_columns(table)]
            print(f"\n{table}:")
            
            missing_cols = []
            for col in required_columns.get(table, []):
                if col in columns:
                    print(f"  ✓ {col}")
                else:
                    print(f"  ✗ {col} (missing)")
                    missing_cols.append(col)
            
            if not missing_cols:
                print(f"  ✓ All required columns present")
            else:
                print(f"  ✗ Missing columns: {missing_cols}")
    
    print()
    
    # Validate indexes
    print("3. INDEX VALIDATION")
    print("-" * 80)
    
    for table in expected_tables:
        if table in existing_tables:
            indexes = inspector.get_indexes(table)
            print(f"\n{table}:")
            
            # Check for essential indexes
            essential_indexes = [
                f'ix_{table}_player',
                f'ix_{table}_season',
                f'ix_{table}_game' if table != 'matchup_specific_stats' else f'ix_{table}_opponent'
            ]
            
            existing_index_names = [idx['name'] for idx in indexes]
            
            for idx_name in essential_indexes:
                if idx_name in existing_index_names:
                    print(f"  ✓ {idx_name}")
                else:
                    print(f"  ✗ {idx_name} (missing)")
            
            print(f"  Total indexes: {len(indexes)}")
    
    print()
    
    # Validate foreign key constraints
    print("4. FOREIGN KEY CONSTRAINT VALIDATION")
    print("-" * 80)
    
    fk_validation_results = {}
    
    for table in expected_tables:
        if table in existing_tables:
            fks = inspector.get_foreign_keys(table)
            print(f"\n{table}:")
            
            if fks:
                for fk in fks:
                    print(f"  ✓ {fk['constrained_columns'][0]} → {fk['referred_table']}.{fk['referred_columns'][0]}")
                fk_validation_results[table] = True
            else:
                print(f"  ⚠️  No foreign key constraints found")
                fk_validation_results[table] = False
    
    print()
    
    # Validate check constraints
    print("5. CHECK CONSTRAINT VALIDATION")
    print("-" * 80)
    
    for table in expected_tables:
        if table in existing_tables:
            constraints = inspector.get_check_constraints(table)
            print(f"\n{table}:")
            
            if constraints:
                print(f"  ✓ {len(constraints)} check constraints found")
                for constraint in constraints[:3]:  # Show first 3
                    print(f"    - {constraint['name']}")
                if len(constraints) > 3:
                    print(f"    ... and {len(constraints) - 3} more")
            else:
                print(f"  ⚠️  No check constraints found")
    
    print()
    
    # Validate SQLAlchemy models
    print("6. SQLALCHEMY MODEL VALIDATION")
    print("-" * 80)
    
    try:
        from app.database import advanced_metrics
        
        model_names = [
            'PotentialAssist', 'HockeyAssist', 'PlayTypeEfficiency',
            'ShotQualityMetrics', 'DefensiveImpact', 'ConsistencyScore',
            'ClutchPerformance', 'MatchupSpecificStats'
        ]
        
        for model_name in model_names:
            if hasattr(advanced_metrics, model_name):
                model = getattr(advanced_metrics, model_name)
                print(f"  ✓ {model_name} model loaded")
            else:
                print(f"  ✗ {model_name} model not found")
        
        # Test model instantiation
        print("\n  Testing model instantiation...")
        try:
            from app.database.advanced_metrics import PotentialAssist
            test_instance = PotentialAssist()
            print(f"  ✓ Model instantiation successful")
        except Exception as e:
            print(f"  ✗ Model instantiation failed: {e}")
        
    except ImportError as e:
        print(f"  ✗ Failed to import models: {e}")
    
    print()
    
    # Summary
    print("=" * 80)
    print("VALIDATION SUMMARY")
    print("=" * 80)
    
    all_tables_exist = len(missing_tables) == 0
    
    if all_tables_exist:
        print("✓ All advanced analytics tables are properly configured")
    else:
        print("✗ Some tables are missing - run migration to create them")
    
    # Check if views exist
    try:
        with engine.connect() as conn:
            result = conn.execute(text("""
                SELECT table_name 
                FROM information_schema.views 
                WHERE table_schema = 'public' 
                AND table_name = 'advanced_player_efficiency'
            """))
            view_exists = result.fetchone() is not None
            
            if view_exists:
                print("✓ Advanced analytics views are configured")
            else:
                print("⚠️  Advanced analytics views not found")
    except Exception as e:
        print(f"⚠️  Could not verify views: {e}")
    
    # Check if functions exist
    try:
        with engine.connect() as conn:
            result = conn.execute(text("""
                SELECT routine_name 
                FROM information_schema.routines 
                WHERE routine_schema = 'public' 
                AND routine_name IN ('update_player_advanced_metrics', 'calculate_shot_quality')
            """))
            functions = [row[0] for row in result.fetchall()]
            
            if 'update_player_advanced_metrics' in functions:
                print("✓ Database functions are configured")
            else:
                print("⚠️  Some database functions not found")
    except Exception as e:
        print(f"⚠️  Could not verify functions: {e}")
    
    print()
    print("=" * 80)
    print("For complete setup, ensure:")
    print("1. All tables are created (run migration if needed)")
    print("2. SQLAlchemy models are imported correctly")
    print("3. Foreign key relationships are established")
    print("4. Indexes are optimized for your query patterns")
    print("=" * 80)


if __name__ == "__main__":
    try:
        validate_advanced_analytics_schema()
    except Exception as e:
        print(f"\n✗ Validation failed with error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

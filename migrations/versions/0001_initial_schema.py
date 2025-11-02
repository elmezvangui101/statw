"""Initial database schema

Revision ID: 0001_initial_schema
Revises: 
Create Date: 2025-10-31 08:12:19.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = '0001_initial_schema'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create initial database schema with all tables."""
    
    # Create ENUM types first
    league_status_enum = postgresql.ENUM(
        'active', 'inactive', 'suspended', name='league_status_enum'
    )
    league_status_enum.create(op.get_bind())
    
    game_status_enum = postgresql.ENUM(
        'scheduled', 'in_progress', 'completed', 'cancelled', name='game_status_enum'
    )
    game_status_enum.create(op.get_bind())
    
    # Create leagues table
    op.create_table('leagues',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('short_name', sa.String(50), nullable=True),
        sa.Column('country', sa.String(100), nullable=True),
        sa.Column('level', sa.Integer(), nullable=True, comment='League level/division'),
        sa.Column('status', league_status_enum, nullable=False, default='active'),
        sa.Column('founded_year', sa.Integer(), nullable=True),
        sa.Column('logo_url', sa.String(500), nullable=True),
        sa.Column('website', sa.String(255), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_leagues_name', 'leagues', ['name'], unique=True)
    op.create_index('ix_leagues_status', 'leagues', ['status'])
    
    # Create teams table
    op.create_table('teams',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('league_id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('short_name', sa.String(50), nullable=True),
        sa.Column('city', sa.String(100), nullable=True),
        sa.Column('country', sa.String(100), nullable=True),
        sa.Column('founded_year', sa.Integer(), nullable=True),
        sa.Column('stadium_name', sa.String(255), nullable=True),
        sa.Column('stadium_capacity', sa.Integer(), nullable=True),
        sa.Column('logo_url', sa.String(500), nullable=True),
        sa.Column('website', sa.String(255), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, default=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.ForeignKeyConstraint(['league_id'], ['leagues.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_teams_name', 'teams', ['name'])
    op.create_index('ix_teams_league_id', 'teams', ['league_id'])
    op.create_index('ix_teams_is_active', 'teams', ['is_active'])
    
    # Create players table
    op.create_table('players',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('team_id', sa.Integer(), nullable=True),
        sa.Column('first_name', sa.String(100), nullable=False),
        sa.Column('last_name', sa.String(100), nullable=False),
        sa.Column('full_name', sa.String(200), nullable=True),
        sa.Column('jersey_number', sa.Integer(), nullable=True),
        sa.Column('position', sa.String(50), nullable=True),
        sa.Column('birth_date', sa.Date(), nullable=True),
        sa.Column('height_cm', sa.Integer(), nullable=True),
        sa.Column('weight_kg', sa.Numeric(5, 2), nullable=True),
        sa.Column('nationality', sa.String(100), nullable=True),
        sa.Column('preferred_foot', sa.String(10), nullable=True, comment='left, right, or both'),
        sa.Column('market_value', sa.Numeric(15, 2), nullable=True),
        sa.Column('contract_expires', sa.Date(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, default=True),
        sa.Column('photo_url', sa.String(500), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.ForeignKeyConstraint(['team_id'], ['teams.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_players_team_id', 'players', ['team_id'])
    op.create_index('ix_players_position', 'players', ['position'])
    op.create_index('ix_players_is_active', 'players', ['is_active'])
    op.create_index('ix_players_full_name', 'players', ['full_name'])
    op.create_index('ix_players_jersey_number', 'players', ['jersey_number'])
    
    # Create games table
    op.create_table('games',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('league_id', sa.Integer(), nullable=False),
        sa.Column('home_team_id', sa.Integer(), nullable=False),
        sa.Column('away_team_id', sa.Integer(), nullable=False),
        sa.Column('game_date', sa.DateTime(timezone=True), nullable=False),
        sa.Column('season', sa.String(20), nullable=False),
        sa.Column('matchweek', sa.Integer(), nullable=True),
        sa.Column('status', game_status_enum, nullable=False, default='scheduled'),
        sa.Column('home_score', sa.Integer(), nullable=True),
        sa.Column('away_score', sa.Integer(), nullable=True),
        sa.Column('home_extra_time', sa.Integer(), nullable=True, default=0),
        sa.Column('away_extra_time', sa.Integer(), nullable=True, default=0),
        sa.Column('home_penalties', sa.Integer(), nullable=True, default=0),
        sa.Column('away_penalties', sa.Integer(), nullable=True, default=0),
        sa.Column('venue', sa.String(255), nullable=True),
        sa.Column('attendance', sa.Integer(), nullable=True),
        sa.Column('referee', sa.String(200), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.ForeignKeyConstraint(['away_team_id'], ['teams.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['home_team_id'], ['teams.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['league_id'], ['leagues.id'], ondelete='CASCADE'),
        sa.CheckConstraint('home_team_id != away_team_id', name='check_home_away_different'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_games_league_id', 'games', ['league_id'])
    op.create_index('ix_games_home_team_id', 'games', ['home_team_id'])
    op.create_index('ix_games_away_team_id', 'games', ['away_team_id'])
    op.create_index('ix_games_game_date', 'games', ['game_date'])
    op.create_index('ix_games_season', 'games', ['season'])
    op.create_index('ix_games_status', 'games', ['status'])
    op.create_index('ix_games_matchweek', 'games', ['matchweek'])
    
    # Create partitioned player_stats table
    # First create the parent table
    op.create_table('player_stats',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('player_id', sa.Integer(), nullable=False),
        sa.Column('game_id', sa.Integer(), nullable=False),
        sa.Column('season', sa.String(20), nullable=False),
        sa.Column('minutes_played', sa.Integer(), nullable=True, default=0),
        sa.Column('goals', sa.Integer(), nullable=True, default=0),
        sa.Column('assists', sa.Integer(), nullable=True, default=0),
        sa.Column('shots_total', sa.Integer(), nullable=True, default=0),
        sa.Column('shots_on_target', sa.Integer(), nullable=True, default=0),
        sa.Column('passes_total', sa.Integer(), nullable=True, default=0),
        sa.Column('passes_key', sa.Integer(), nullable=True, default=0),
        sa.Column('tackles_total', sa.Integer(), nullable=True, default=0),
        sa.Column('interceptions', sa.Integer(), nullable=True, default=0),
        sa.Column('fouls_committed', sa.Integer(), nullable=True, default=0),
        sa.Column('yellow_cards', sa.Integer(), nullable=True, default=0),
        sa.Column('red_cards', sa.Integer(), nullable=True, default=0),
        sa.Column('saves', sa.Integer(), nullable=True, default=0),
        sa.Column('clean_sheets', sa.Integer(), nullable=True, default=0),
        sa.Column('distance_covered_km', sa.Numeric(6, 2), nullable=True),
        sa.Column('sprint_speed_kmh', sa.Numeric(5, 2), nullable=True),
        sa.Column('rating', sa.Numeric(3, 1), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.ForeignKeyConstraint(['game_id'], ['games.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['player_id'], ['players.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        # Partitioning constraint
        sa.CheckConstraint("season ~ '^[0-9]{4}-[0-9]{4}$'", name='check_season_format')
    )
    
    # Create indexes on the parent table
    op.create_index('ix_player_stats_player_id', 'player_stats', ['player_id'])
    op.create_index('ix_player_stats_game_id', 'player_stats', ['game_id'])
    op.create_index('ix_player_stats_season', 'player_stats', ['season'])
    op.create_index('ix_player_stats_player_season', 'player_stats', ['player_id', 'season'])
    
    # Create child tables for partitioning by season
    # This allows efficient querying and management of historical data
    current_year = 2025
    for year in range(current_year - 5, current_year + 5):  # Create partitions for 5 years back and forward
        season = f"{year}-{year + 1}"
        partition_name = f"player_stats_{year}_{year + 1}"
        
        # Create partition table
        op.execute(f"""
            CREATE TABLE {partition_name} PARTITION OF player_stats
            FOR VALUES FROM ('{season}') TO ('{season[:-2]}{str(int(season[-2:]) + 1).zfill(2)}')
        """)
        
        # Create indexes on the partition
        op.create_index(f'ix_{partition_name}_player_id', partition_name, ['player_id'])
        op.create_index(f'ix_{partition_name}_game_id', partition_name, ['game_id'])
    
    # Create users table for application authentication
    op.create_table('users',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('username', sa.String(50), nullable=False, unique=True),
        sa.Column('email', sa.String(255), nullable=False, unique=True),
        sa.Column('hashed_password', sa.String(255), nullable=False),
        sa.Column('full_name', sa.String(100), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, default=True),
        sa.Column('is_superuser', sa.Boolean(), nullable=False, default=False),
        sa.Column('role', sa.String(50), nullable=False, default='user'),
        sa.Column('last_login', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint('role IN (\'user\', \'admin\', \'moderator\')', name='check_valid_roles')
    )
    op.create_index('ix_users_username', 'users', ['username'], unique=True)
    op.create_index('ix_users_email', 'users', ['email'], unique=True)
    op.create_index('ix_users_is_active', 'users', ['is_active'])
    
    # Create unique constraint for player stats (one record per player per game)
    op.create_unique_constraint(
        'uq_player_stats_player_game',
        'player_stats',
        ['player_id', 'game_id']
    )


def downgrade() -> None:
    """Drop all tables and custom types in reverse order."""
    
    # Drop partitioned tables first
    current_year = 2025
    for year in range(current_year - 5, current_year + 5):
        season = f"{year}-{year + 1}"
        partition_name = f"player_stats_{year}_{year + 1}"
        op.execute(f"DROP TABLE IF EXISTS {partition_name} CASCADE")
    
    # Drop the main player_stats table
    op.drop_table('player_stats')
    
    # Drop tables in reverse dependency order
    op.drop_table('users')
    op.drop_table('games')
    op.drop_table('players')
    op.drop_table('teams')
    op.drop_table('leagues')
    
    # Drop ENUM types
    op.execute("DROP TYPE IF EXISTS game_status_enum")
    op.execute("DROP TYPE IF EXISTS league_status_enum")
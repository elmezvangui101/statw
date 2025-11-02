-- =============================================================================
-- StatW Database Schema
-- Comprehensive PostgreSQL schema for WNBA statistics application
-- Created: 2025-10-31
-- =============================================================================

-- Enable necessary extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- =============================================================================
-- TABLES CREATION
-- =============================================================================

-- Users table for authentication and profile data
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    username VARCHAR(50) UNIQUE NOT NULL,
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    avatar_url TEXT,
    subscription_tier VARCHAR(20) DEFAULT 'free' CHECK (subscription_tier IN ('free', 'premium', 'pro')),
    email_verified BOOLEAN DEFAULT FALSE,
    is_active BOOLEAN DEFAULT TRUE,
    last_login_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Teams table for WNBA team information
CREATE TABLE teams (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    city VARCHAR(100) NOT NULL,
    abbreviation VARCHAR(3) UNIQUE NOT NULL,
    conference VARCHAR(10) NOT NULL CHECK (conference IN ('Eastern', 'Western')),
    division VARCHAR(20) NOT NULL,
    founded_year INTEGER,
    arena VARCHAR(150),
    arena_capacity INTEGER,
    colors JSONB, -- Store primary/secondary colors as JSON
    logo_url TEXT,
    website_url TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Players table for player information
CREATE TABLE players (
    id SERIAL PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    team_id INTEGER REFERENCES teams(id) ON DELETE SET NULL,
    position VARCHAR(10) CHECK (position IN ('G', 'F', 'C', 'PG', 'SG', 'SF', 'PF', 'C')), -- Guard/Forward/Center with specific positions
    height_inches INTEGER CHECK (height_inches > 0 AND height_inches < 120), -- Height in inches (0-120 inches)
    weight_lbs INTEGER CHECK (weight_lbs > 0 AND weight_lbs < 500), -- Weight in pounds
    birth_date DATE,
    age INTEGER GENERATED ALWAYS AS (DATE_PART('year', NOW()) - DATE_PART('year', birth_date)) STORED,
    college VARCHAR(100),
    country VARCHAR(2) DEFAULT 'US', -- ISO 3166-1 alpha-2 country code
    jersey_number INTEGER CHECK (jersey_number > 0 AND jersey_number <= 99),
    experience_years INTEGER DEFAULT 0,
    salary DECIMAL(10,2),
    photo_url TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    is_rookie BOOLEAN DEFAULT FALSE,
    rookie_year INTEGER,
    draft_pick INTEGER,
    draft_round INTEGER,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Games table for game information
CREATE TABLE games (
    id SERIAL PRIMARY KEY,
    home_team_id INTEGER NOT NULL REFERENCES teams(id),
    away_team_id INTEGER NOT NULL REFERENCES teams(id),
    game_date TIMESTAMP WITH TIME ZONE NOT NULL,
    season INTEGER NOT NULL, -- e.g., 2024, 2025
    game_type VARCHAR(20) DEFAULT 'regular' CHECK (game_type IN ('regular', 'playoff', 'preseason')),
    status VARCHAR(20) DEFAULT 'scheduled' CHECK (status IN ('scheduled', 'in_progress', 'completed', 'postponed', 'cancelled')),
    venue VARCHAR(150),
    attendance INTEGER,
    home_score INTEGER DEFAULT 0,
    away_score INTEGER DEFAULT 0,
    home_quarter_scores JSONB, -- Store quarter-by-quarter scores
    away_quarter_scores JSONB,
    game_duration_minutes INTEGER,
    attendance_final BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    CONSTRAINT check_different_teams CHECK (home_team_id != away_team_id),
    CONSTRAINT check_home_score_non_negative CHECK (home_score >= 0),
    CONSTRAINT check_away_score_non_negative CHECK (away_score >= 0)
);

-- Player Stats table (partitioned by season)
CREATE TABLE player_stats (
    id BIGSERIAL,
    player_id INTEGER NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    game_id INTEGER NOT NULL REFERENCES games(id) ON DELETE CASCADE,
    season INTEGER NOT NULL,
    game_date DATE NOT NULL,
    
    -- Basic Game Stats
    minutes_played NUMERIC(4,1) CHECK (minutes_played >= 0 AND minutes_played <= 48),
    points INTEGER DEFAULT 0 CHECK (points >= 0),
    field_goals_made INTEGER DEFAULT 0 CHECK (field_goals_made >= 0),
    field_goals_attempted INTEGER DEFAULT 0 CHECK (field_goals_attempted >= 0),
    field_goal_percentage NUMERIC(5,3) GENERATED ALWAYS AS (
        CASE 
            WHEN field_goals_attempted > 0 
            THEN ROUND(field_goals_made::NUMERIC / field_goals_attempted, 3)
            ELSE NULL 
        END
    ) STORED,
    three_points_made INTEGER DEFAULT 0 CHECK (three_points_made >= 0),
    three_points_attempted INTEGER DEFAULT 0 CHECK (three_points_attempted >= 0),
    three_point_percentage NUMERIC(5,3) GENERATED ALWAYS AS (
        CASE 
            WHEN three_points_attempted > 0 
            THEN ROUND(three_points_made::NUMERIC / three_points_attempted, 3)
            ELSE NULL 
        END
    ) STORED,
    free_throws_made INTEGER DEFAULT 0 CHECK (free_throws_made >= 0),
    free_throws_attempted INTEGER DEFAULT 0 CHECK (free_throws_attempted >= 0),
    free_throw_percentage NUMERIC(5,3) GENERATED ALWAYS AS (
        CASE 
            WHEN free_throws_attempted > 0 
            THEN ROUND(free_throws_made::NUMERIC / free_throws_attempted, 3)
            ELSE NULL 
        END
    ) STORED,
    offensive_rebounds INTEGER DEFAULT 0 CHECK (offensive_rebounds >= 0),
    defensive_rebounds INTEGER DEFAULT 0 CHECK (defensive_rebounds >= 0),
    total_rebounds INTEGER DEFAULT 0 CHECK (total_rebounds >= 0),
    assists INTEGER DEFAULT 0 CHECK (assists >= 0),
    steals INTEGER DEFAULT 0 CHECK (steals >= 0),
    blocks INTEGER DEFAULT 0 CHECK (blocks >= 0),
    turnovers INTEGER DEFAULT 0 CHECK (turnovers >= 0),
    personal_fouls INTEGER DEFAULT 0 CHECK (personal_fouls >= 0),
    plus_minus INTEGER DEFAULT 0,
    
    -- Advanced Stats
    true_shooting_percentage NUMERIC(5,3),
    effective_field_goal_percentage NUMERIC(5,3),
    usage_rate NUMERIC(5,3),
    player_efficiency_rating NUMERIC(6,2),
    win_shares NUMERIC(4,2),
    offensive_rating NUMERIC(5,1),
    defensive_rating NUMERIC(5,1),
    
    -- Additional Metrics
    double_doubles INTEGER DEFAULT 0,
    triple_doubles INTEGER DEFAULT 0,
    points_in_paint INTEGER DEFAULT 0,
    second_chance_points INTEGER DEFAULT 0,
    fast_break_points INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    -- Partitioning and constraints
    CONSTRAINT check_positive_stats CHECK (
        field_goals_made <= field_goals_attempted AND
        three_points_made <= three_points_attempted AND
        free_throws_made <= free_throws_attempted AND
        total_rebounds = offensive_rebounds + defensive_rebounds
    )
) PARTITION BY RANGE (season);

-- Create partitions for player_stats table
CREATE TABLE player_stats_2022 PARTITION OF player_stats
    FOR VALUES FROM (2022) TO (2023);
    
CREATE TABLE player_stats_2023 PARTITION OF player_stats
    FOR VALUES FROM (2023) TO (2024);
    
CREATE TABLE player_stats_2024 PARTITION OF player_stats
    FOR VALUES FROM (2024) TO (2025);
    
CREATE TABLE player_stats_2025 PARTITION OF player_stats
    FOR VALUES FROM (2025) TO (2026);
    
CREATE TABLE player_stats_future PARTITION OF player_stats
    FOR VALUES FROM (2026) TO (MAXVALUE);

-- Play by Play table for detailed game events
CREATE TABLE play_by_play (
    id BIGSERIAL PRIMARY KEY,
    game_id INTEGER NOT NULL REFERENCES games(id) ON DELETE CASCADE,
    quarter INTEGER NOT NULL CHECK (quarter >= 1 AND quarter <= 5), -- 5 for overtime
    time_remaining TIME NOT NULL, -- MM:SS format
    event_type VARCHAR(30) NOT NULL CHECK (event_type IN (
        'field_goal', 'free_throw', 'rebound', 'assist', 'steal', 'block', 
        'turnover', 'foul', 'timeout', 'substitution', 'jump_ball', 'violation'
    )),
    player_id INTEGER REFERENCES players(id) ON DELETE SET NULL,
    team_id INTEGER REFERENCES teams(id) ON DELETE CASCADE,
    event_details JSONB, -- Store event-specific data as JSON
    timestamp_ms BIGINT, -- Milliseconds since game start for precise ordering
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- User Favorites table (Many-to-Many relationship)
CREATE TABLE user_favorites (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    player_id INTEGER REFERENCES players(id) ON DELETE CASCADE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(user_id, player_id)
);

-- Comparison History table to track user comparisons
CREATE TABLE comparison_history (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    comparison_name VARCHAR(200),
    comparison_data JSONB NOT NULL, -- Store comparison criteria and results
    player_ids INTEGER[] NOT NULL, -- Array of player IDs being compared
    season INTEGER,
    comparison_type VARCHAR(30) DEFAULT 'stats' CHECK (comparison_type IN ('stats', 'career', 'head_to_head')),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- =============================================================================
-- INDEXES FOR PERFORMANCE
-- =============================================================================

-- Users table indexes
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_users_subscription_tier ON users(subscription_tier);
CREATE INDEX idx_users_created_at ON users(created_at);

-- Teams table indexes
CREATE INDEX idx_teams_conference ON teams(conference);
CREATE INDEX idx_teams_division ON teams(division);
CREATE INDEX idx_teams_active ON teams(is_active);
CREATE INDEX idx_teams_name_city ON teams(name, city);

-- Players table indexes
CREATE INDEX idx_players_team_id ON players(team_id);
CREATE INDEX idx_players_position ON players(position);
CREATE INDEX idx_players_active ON players(is_active);
CREATE INDEX idx_players_rookie_year ON players(rookie_year);
CREATE INDEX idx_players_college ON players(college);
CREATE INDEX idx_players_jersey_number ON players(jersey_number);
CREATE INDEX idx_players_name ON players(name);
CREATE INDEX idx_players_experience ON players(experience_years);

-- Games table indexes
CREATE INDEX idx_games_home_team ON games(home_team_id);
CREATE INDEX idx_games_away_team ON games(away_team_id);
CREATE INDEX idx_games_date ON games(game_date);
CREATE INDEX idx_games_season ON games(season);
CREATE INDEX idx_games_status ON games(status);
CREATE INDEX idx_games_team_season ON games(home_team_id, away_team_id, season);

-- Player Stats table indexes
CREATE INDEX idx_player_stats_player_id ON player_stats(player_id);
CREATE INDEX idx_player_stats_game_id ON player_stats(game_id);
CREATE INDEX idx_player_stats_season ON player_stats(season);
CREATE INDEX idx_player_stats_date ON player_stats(game_date);
CREATE INDEX idx_player_stats_points ON player_stats(points DESC);
CREATE INDEX idx_player_stats_rebounds ON player_stats(total_rebounds DESC);
CREATE INDEX idx_player_stats_assists ON player_stats(assists DESC);
CREATE INDEX idx_player_stats_advanced ON player_stats(player_efficiency_rating DESC, true_shooting_percentage DESC);

-- Partition-specific indexes for better performance
CREATE INDEX idx_player_stats_2024_player ON player_stats_2024(player_id);
CREATE INDEX idx_player_stats_2024_game ON player_stats_2024(game_id);
CREATE INDEX idx_player_stats_2025_player ON player_stats_2025(player_id);
CREATE INDEX idx_player_stats_2025_game ON player_stats_2025(game_id);

-- Play by Play table indexes
CREATE INDEX idx_play_by_play_game_id ON play_by_play(game_id);
CREATE INDEX idx_play_by_play_game_quarter ON play_by_play(game_id, quarter);
CREATE INDEX idx_play_by_play_timestamp ON play_by_play(game_id, timestamp_ms);
CREATE INDEX idx_play_by_play_event_type ON play_by_play(event_type);
CREATE INDEX idx_play_by_play_player_id ON play_by_play(player_id);
CREATE INDEX idx_play_by_play_team_id ON play_by_play(team_id);

-- User Favorites indexes
CREATE INDEX idx_user_favorites_user_id ON user_favorites(user_id);
CREATE INDEX idx_user_favorites_player_id ON user_favorites(player_id);
CREATE INDEX idx_user_favorites_created_at ON user_favorites(created_at);

-- Comparison History indexes
CREATE INDEX idx_comparison_history_user_id ON comparison_history(user_id);
CREATE INDEX idx_comparison_history_created_at ON comparison_history(created_at);
CREATE INDEX idx_comparison_history_season ON comparison_history(season);
CREATE INDEX idx_comparison_history_type ON comparison_history(comparison_type);

-- =============================================================================
-- VIEWS FOR COMMON QUERIES
-- =============================================================================

-- Player career stats view
CREATE VIEW player_career_stats AS
SELECT 
    p.id as player_id,
    p.name,
    t.name as team_name,
    t.conference,
    COUNT(ps.id) as games_played,
    SUM(ps.minutes_played) as total_minutes,
    SUM(ps.points) as total_points,
    ROUND(AVG(ps.points), 1) as avg_points,
    SUM(ps.total_rebounds) as total_rebounds,
    ROUND(AVG(ps.total_rebounds), 1) as avg_rebounds,
    SUM(ps.assists) as total_assists,
    ROUND(AVG(ps.assists), 1) as avg_assists,
    SUM(ps.steals) as total_steals,
    SUM(ps.blocks) as total_blocks,
    ROUND(AVG(ps.field_goal_percentage), 3) as career_fg_pct,
    ROUND(AVG(ps.three_point_percentage), 3) as career_3p_pct,
    ROUND(AVG(ps.free_throw_percentage), 3) as career_ft_pct,
    MAX(ps.player_efficiency_rating) as best_per,
    MAX(ps.win_shares) as best_win_shares
FROM players p
LEFT JOIN teams t ON p.team_id = t.id
LEFT JOIN player_stats ps ON p.id = ps.player_id
WHERE p.is_active = TRUE
GROUP BY p.id, p.name, t.name, t.conference;

-- Team stats summary view
CREATE VIEW team_season_stats AS
SELECT 
    t.id as team_id,
    t.name as team_name,
    t.conference,
    gs.season,
    COUNT(g.id) as games_played,
    COUNT(CASE WHEN g.home_team_id = t.id AND g.home_score > g.away_score THEN 1 END) as home_wins,
    COUNT(CASE WHEN g.home_team_id = t.id AND g.home_score < g.away_score THEN 1 END) as home_losses,
    COUNT(CASE WHEN g.away_team_id = t.id AND g.away_score > g.home_score THEN 1 END) as away_wins,
    COUNT(CASE WHEN g.away_team_id = t.id AND g.away_score < g.home_score THEN 1 END) as away_losses,
    SUM(CASE WHEN g.home_team_id = t.id THEN g.home_score ELSE 0 END) +
    SUM(CASE WHEN g.away_team_id = t.id THEN g.away_score ELSE 0 END) as total_points_scored,
    SUM(CASE WHEN g.home_team_id = t.id THEN g.away_score ELSE 0 END) +
    SUM(CASE WHEN g.away_team_id = t.id THEN g.home_score ELSE 0 END) as total_points_allowed,
    ROUND(AVG(g.home_score), 1) as avg_home_score,
    ROUND(AVG(g.away_score), 1) as avg_away_score
FROM teams t
JOIN games g ON (t.id = g.home_team_id OR t.id = g.away_team_id)
WHERE g.status = 'completed'
GROUP BY t.id, t.name, t.conference, gs.season;

-- =============================================================================
-- TRIGGERS FOR UPDATED_AT TIMESTAMPS
-- =============================================================================

-- Function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Triggers for tables with updated_at column
CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_teams_updated_at BEFORE UPDATE ON teams
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_players_updated_at BEFORE UPDATE ON players
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_games_updated_at BEFORE UPDATE ON games
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_player_stats_updated_at BEFORE UPDATE ON player_stats
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- =============================================================================
-- SAMPLE DATA INSERTS (OPTIONAL)
-- =============================================================================

-- Insert sample WNBA teams
INSERT INTO teams (name, city, abbreviation, conference, division, founded_year, arena, arena_capacity) VALUES
('Las Vegas Aces', 'Las Vegas', 'LAS', 'Western', 'Pacific', 2018, 'Michelob Ultra Arena', 12000),
('New York Liberty', 'New York', 'NYL', 'Eastern', 'Atlantic', 1997, 'Barclays Center', 17732),
('Phoenix Mercury', 'Phoenix', 'PHX', 'Western', 'Pacific', 1997, 'Footprint Center', 18055),
('Connecticut Sun', 'Uncasville', 'CON', 'Eastern', 'Atlantic', 1999, 'Mohegan Sun Arena', 10326),
('Seattle Storm', 'Seattle', 'SEA', 'Western', 'Pacific', 2000, 'Climate Pledge Arena', 17100);

-- Insert sample players
INSERT INTO players (name, team_id, position, height_inches, weight_lbs, birth_date, college, jersey_number, experience_years) VALUES
('A''ja Wilson', 1, 'F', 77, 195, '1996-08-08', 'South Carolina', 22, 7),
('Sabrina Ionescu', 2, 'G', 70, 140, '1997-06-07', 'Oregon', 4, 5),
('Diana Taurasi', 3, 'G', 72, 163, '1982-06-11', 'UConn', 3, 20),
('Alyssa Thomas', 4, 'F', 73, 185, '1992-04-12', 'Maryland', 25, 11),
('Breanna Stewart', 5, 'F', 78, 190, '1994-08-27', 'UConn', 10, 9);

-- =============================================================================
-- COMMENTS FOR DOCUMENTATION
-- =============================================================================

COMMENT ON TABLE users IS 'User accounts and authentication data for StatW application';
COMMENT ON TABLE teams IS 'WNBA teams information including conference and division data';
COMMENT ON TABLE players IS 'Player profiles and biographical information';
COMMENT ON TABLE games IS 'Game information and scores with quarter-by-quarter breakdowns';
COMMENT ON TABLE player_stats IS 'Individual player statistics partitioned by season for performance';
COMMENT ON TABLE play_by_play IS 'Detailed game events and play-by-play data';
COMMENT ON TABLE user_favorites IS 'User favorite players tracking';
COMMENT ON TABLE comparison_history IS 'Historical user comparison queries and results';

COMMENT ON COLUMN users.subscription_tier IS 'Free tier allows basic stats, Premium adds advanced analytics, Pro includes API access';
COMMENT ON COLUMN player_stats.true_shooting_percentage IS 'True Shooting Percentage = Points / (2 * (FGA + 0.44 * FTA))';
COMMENT ON COLUMN player_stats.player_efficiency_rating IS 'Player Efficiency Rating = (Points + Rebounds + Assists + etc.) / Minutes Played';
COMMENT ON COLUMN play_by_play.timestamp_ms IS 'Milliseconds since game start for precise event ordering';

-- =============================================================================
-- SCHEMA COMPLETE
-- =============================================================================

-- Final verification query to ensure all tables were created
SELECT table_name, table_type 
FROM information_schema.tables 
WHERE table_schema = 'public' 
AND table_name IN ('users', 'teams', 'players', 'games', 'player_stats', 'play_by_play', 'user_favorites', 'comparison_history')
ORDER BY table_name;
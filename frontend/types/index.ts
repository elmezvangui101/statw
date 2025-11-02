// API Response Types
export interface ApiResponse<T> {
  data: T;
  total?: number;
  page?: number;
  page_size?: number;
  total_pages?: number;
  has_next?: boolean;
  has_previous?: boolean;
}

export interface ApiError {
  detail: string;
  error_code?: string;
}

// Authentication Types
export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

export interface LoginCredentials {
  email: string;
  password: string;
}

export interface RegisterData {
  email: string;
  username: string;
  password: string;
}

export interface User {
  id: number;
  email: string;
  username: string;
  subscription_tier: 'free' | 'premium' | 'pro';
  created_at: string;
}

// Player Types
export interface Player {
  id: number;
  name: string;
  team_id: number;
  team_abbreviation: string;
  team_name: string;
  position: string;
  jersey_number: string | null;
  height: string | null;
  weight: number | null;
  birth_date: string | null;
  is_active: boolean;
  is_rookie: boolean;
  headshot_url: string | null;
}

export interface PlayerStats {
  player_id: number;
  season: number;
  games_played: number;
  games_started: number;
  minutes_per_game: number;
  points_per_game: number;
  rebounds_per_game: number;
  assists_per_game: number;
  steals_per_game: number;
  blocks_per_game: number;
  turnovers_per_game: number;
  field_goal_percentage: number;
  three_point_percentage: number;
  free_throw_percentage: number;
  true_shooting_percentage: number | null;
  effective_field_goal_percentage: number | null;
  player_efficiency_rating: number | null;
  usage_rate: number | null;
  offensive_rating: number | null;
  defensive_rating: number | null;
  box_plus_minus: number | null;
}

export interface PlayerProfile {
  player: Player;
  current_season_stats: PlayerStats | null;
  career_stats: PlayerStats | null;
}

export interface GameLog {
  game_id: number;
  game_date: string;
  opponent: string;
  is_home: boolean;
  result: 'W' | 'L';
  minutes: number;
  points: number;
  rebounds: number;
  assists: number;
  steals: number;
  blocks: number;
  turnovers: number;
  field_goals_made: number;
  field_goals_attempted: number;
  three_pointers_made: number;
  three_pointers_attempted: number;
  free_throws_made: number;
  free_throws_attempted: number;
  plus_minus: number | null;
}

export interface ShotChartData {
  shots: Shot[];
  zone_aggregates: ZoneAggregate[];
}

export interface Shot {
  x: number;
  y: number;
  made: boolean;
  shot_type: string;
  distance: number;
  game_id: number;
  game_date: string;
}

export interface ZoneAggregate {
  zone: string;
  attempts: number;
  makes: number;
  percentage: number;
}

export interface PlayerTrend {
  player_id: number;
  recent_games: number;
  points_trend: string;
  rebounds_trend: string;
  assists_trend: string;
  shooting_trend: string;
  performance_indicators: {
    hot_streaks: string[];
    cold_streaks: string[];
    consistency_score: number;
  };
}

export interface PlayerSplits {
  player_id: number;
  season: number;
  home_stats: Partial<PlayerStats>;
  away_stats: Partial<PlayerStats>;
  vs_top_teams: Partial<PlayerStats>;
  vs_bottom_teams: Partial<PlayerStats>;
  by_month: {
    month: string;
    stats: Partial<PlayerStats>;
  }[];
}

export interface PlayerComparison {
  players: Player[];
  stats: {
    player_id: number;
    stats: PlayerStats;
  }[];
  percentile_ranks: {
    player_id: number;
    percentiles: Record<string, number>;
  }[];
}

// Team Types
export interface Team {
  id: number;
  name: string;
  abbreviation: string;
  city: string;
  conference: 'Eastern' | 'Western';
  division: string;
  is_active: boolean;
  logo_url: string | null;
  primary_color: string | null;
  secondary_color: string | null;
}

export interface TeamStats {
  team_id: number;
  season: number;
  games_played: number;
  wins: number;
  losses: number;
  win_percentage: number;
  points_per_game: number;
  points_allowed_per_game: number;
  point_differential: number;
  offensive_rating: number | null;
  defensive_rating: number | null;
  net_rating: number | null;
  pace: number | null;
}

// Game Types
export interface Game {
  id: number;
  game_date: string;
  home_team_id: number;
  away_team_id: number;
  home_team_name: string;
  away_team_name: string;
  home_score: number | null;
  away_score: number | null;
  status: 'scheduled' | 'in_progress' | 'completed';
  game_type: 'regular' | 'playoff' | 'preseason';
  season: number;
}

export interface GameDetails extends Game {
  box_score: BoxScore;
  play_by_play: PlayByPlay[];
}

export interface BoxScore {
  home_team_stats: Record<string, any>;
  away_team_stats: Record<string, any>;
  player_stats: {
    player_id: number;
    player_name: string;
    team_id: number;
    stats: Record<string, number>;
  }[];
}

export interface PlayByPlay {
  period: number;
  time: string;
  team_id: number | null;
  player_id: number | null;
  event_type: string;
  description: string;
}

// Stats Leaderboard Types
export interface StatLeader {
  player_id: number;
  player_name: string;
  team_abbreviation: string;
  position: string;
  headshot_url: string | null;
  stat_value: number;
  rank: number;
  games_played: number;
  trend: number[]; // Last 10 games
}

export interface AdvancedMetricLeader extends StatLeader {
  metric_name: string;
  percentile: number;
}

// Fantasy Types
export interface FantasyRanking {
  rank: number;
  player_id: number;
  player_name: string;
  team_abbreviation: string;
  position: string;
  fantasy_points_per_game: number;
  projected_total: number;
  tier: number;
}

export interface FantasyProjection {
  player_id: number;
  season: number;
  projected_games: number;
  projected_stats: Partial<PlayerStats>;
  confidence_level: 'high' | 'medium' | 'low';
}

export interface FantasyMatchup {
  game_id: number;
  game_date: string;
  home_team: string;
  away_team: string;
  favorable_matchups: {
    player_id: number;
    player_name: string;
    reason: string;
  }[];
}

export interface TradeAnalysis {
  team_a_value: number;
  team_b_value: number;
  winner: 'team_a' | 'team_b' | 'fair';
  analysis: string;
  team_a_players: Player[];
  team_b_players: Player[];
}

// Betting Types (Premium)
export interface PropPerformance {
  player_id: number;
  stat_type: string;
  line: number;
  hit_rate_overall: number;
  hit_rate_last_10: number;
  hit_rate_home: number;
  hit_rate_away: number;
  vs_teams: {
    team_id: number;
    team_name: string;
    hit_rate: number;
  }[];
  trend_chart: {
    game_date: string;
    actual_value: number;
    line: number;
    hit: boolean;
  }[];
}

export interface BettingMatchupStats {
  game_id: number;
  home_team: string;
  away_team: string;
  key_matchups: {
    description: string;
    advantage: 'home' | 'away' | 'neutral';
  }[];
  recommended_props: {
    player_id: number;
    player_name: string;
    stat_type: string;
    line: number;
    confidence: 'high' | 'medium' | 'low';
  }[];
}

export interface BettingTrend {
  player_id: number;
  player_name: string;
  trend_type: 'hot' | 'cold';
  stat_type: string;
  games_in_streak: number;
  average_value: number;
}

// User-related Types
export interface Favorite {
  player_id: number;
  player: Player;
  added_at: string;
}

export interface ComparisonHistory {
  id: number;
  player_ids: number[];
  comparison_type: string;
  created_at: string;
  players: Player[];
}

export interface Alert {
  id: number;
  player_id: number;
  player: Player;
  alert_type: string;
  stat_type: string;
  threshold_value: number;
  is_active: boolean;
  created_at: string;
}

// Search Types
export interface SearchResult {
  players: Player[];
  teams: Team[];
}

// Subscription Tiers
export type SubscriptionTier = 'free' | 'premium' | 'pro';

export interface SubscriptionFeatures {
  tier: SubscriptionTier;
  price_monthly: number;
  price_yearly: number;
  features: {
    max_comparisons: number;
    export_data: boolean;
    advanced_metrics: boolean;
    betting_props: boolean;
    api_access: boolean;
    ad_free: boolean;
  };
}

// Chart Data Types
export interface ChartDataPoint {
  label: string;
  value: number;
  color?: string;
}

export interface TimeSeriesData {
  date: string;
  value: number;
}

export interface RadarChartData {
  stat: string;
  value: number;
  max: number;
}

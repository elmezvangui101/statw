"""Fantasy and betting schemas."""
from typing import List, Optional
from decimal import Decimal
from pydantic import BaseModel


class FantasyRankingPlayer(BaseModel):
    """Fantasy ranking player entry."""
    rank: int
    player_id: int
    player_name: str
    team_abbreviation: Optional[str] = None
    position: Optional[str] = None
    fantasy_points_per_game: float
    total_fantasy_points: float
    games_played: int


class FantasyRankingsResponse(BaseModel):
    """Fantasy rankings response."""
    season: int
    scoring_format: str = "standard"
    rankings: List[FantasyRankingPlayer]


class PlayerProjection(BaseModel):
    """Player projection schema."""
    stat_type: str
    projected_value: float
    confidence: str  # high, medium, low


class FantasyProjectionsResponse(BaseModel):
    """Fantasy projections response."""
    player_id: int
    player_name: str
    season: int
    rest_of_season_projections: List[PlayerProjection]
    next_game_projections: Optional[List[PlayerProjection]] = None


class MatchupAnalysis(BaseModel):
    """Matchup analysis entry."""
    game_id: int
    game_date: str
    home_team: str
    away_team: str
    pace: Optional[float] = None
    projected_total: Optional[float] = None
    key_matchups: List[dict]


class MatchupAnalysisResponse(BaseModel):
    """Matchup analysis response."""
    date_from: str
    date_to: str
    matchups: List[MatchupAnalysis]


class TradeAnalysisPlayer(BaseModel):
    """Trade analysis player."""
    player_id: int
    player_name: str
    fantasy_value: float


class TradeAnalysisRequest(BaseModel):
    """Trade analysis request."""
    team_a_players: List[int]
    team_b_players: List[int]
    scoring_format: str = "standard"


class TradeAnalysisResponse(BaseModel):
    """Trade analysis response."""
    team_a_value: float
    team_b_value: float
    difference: float
    winner: str  # "team_a", "team_b", "even"
    team_a_players: List[TradeAnalysisPlayer]
    team_b_players: List[TradeAnalysisPlayer]


class PropPerformance(BaseModel):
    """Prop betting performance."""
    stat_type: str
    line: float
    over_count: int
    under_count: int
    over_percentage: float
    avg_value: float
    recent_trend: str  # "over", "under", "neutral"


class PropPerformanceResponse(BaseModel):
    """Prop performance response."""
    player_id: int
    player_name: str
    season: int
    props: List[PropPerformance]


class BettingTrend(BaseModel):
    """Betting trend entry."""
    player_id: int
    player_name: str
    team_abbreviation: Optional[str] = None
    trend_type: str  # "hot", "cold"
    stat_type: str
    last_5_avg: float
    season_avg: float
    difference_pct: float


class BettingTrendsResponse(BaseModel):
    """Betting trends response."""
    hot_streaks: List[BettingTrend]
    cold_streaks: List[BettingTrend]
    season: int


class HeadToHeadStats(BaseModel):
    """Head-to-head matchup stats."""
    player_id: int
    player_name: str
    games_played: int
    avg_points: float
    avg_rebounds: float
    avg_assists: float
    last_game_stats: Optional[dict] = None


class MatchupStatsResponse(BaseModel):
    """Matchup stats response."""
    game_id: int
    home_team: str
    away_team: str
    game_date: str
    home_key_players: List[HeadToHeadStats]
    away_key_players: List[HeadToHeadStats]

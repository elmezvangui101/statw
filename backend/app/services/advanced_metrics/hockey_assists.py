"""Hockey Assists Tracking System.

This module implements advanced hockey assists tracking for 3-pass sequences (A→B→C)
ending in made baskets, with sequence detection, credit assignment, and performance analytics.
"""
from typing import List, Dict, Optional, Tuple, NamedTuple
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum
import asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_
from sqlalchemy.orm import joinedload

from app.models.database import (
    Player, PlayerStats, PlayByPlay, Game, Team, ShotChartData
)


class PlayType(Enum):
    """Play types for hockey assist tracking."""
    PASS = "pass"
    SHOT = "shot"
    MADE_SHOT = "made_shot"
    MISSED_SHOT = "missed_shot"
    TURNOVER = "turnover"
    REBOUND = "rebound"


class SequenceStatus(Enum):
    """Status of hockey assist sequence."""
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    EXPIRED = "expired"


@dataclass
class PassEvent:
    """Represents a pass event in a sequence."""
    player_id: int
    timestamp: float
    period: int
    from_x: float
    from_y: float
    to_x: float
    to_y: float
    play_id: int


@dataclass
class ShotEvent:
    """Represents a shot event."""
    player_id: int
    timestamp: float
    period: int
    x_coord: float
    y_coord: float
    shot_made: bool
    shot_type: str
    play_id: int


@dataclass
class HockeyAssistSequence:
    """Represents a complete hockey assist sequence (A→B→C)."""
    player_a_id: int  # First passer (gets hockey assist)
    player_b_id: int  # Second passer (gets potential assist)
    player_c_id: int  # Shooter
    game_id: int
    period: int
    timestamp: float
    shot_made: bool
    sequence_duration: float
    pass_events: List[PassEvent]
    shot_event: ShotEvent
    total_offensive_creation_value: float


class HockeyAssistsTracker:
    """Advanced hockey assists tracking system."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.sequence_timeout = 15.0  # seconds - max time for sequence completion
        self.max_sequence_distance = 50.0  # feet - max distance between pass locations
        
    async def track_game_hockey_assists(self, game_id: int) -> Dict[str, any]:
        """Track all hockey assists for a specific game.
        
        Args:
            game_id: Game ID to track
            
        Returns:
            Dictionary containing complete hockey assist analytics
        """
        # Get all play-by-play data for the game
        plays = await self._get_game_plays(game_id)
        
        # Process sequences and detect hockey assists
        sequences = await self._detect_hockey_assist_sequences(plays)
        
        # Calculate player statistics
        player_stats = await self._calculate_hockey_assist_stats(sequences, game_id)
        
        # Calculate team statistics
        team_stats = await self._calculate_team_hockey_assist_stats(sequences, game_id)
        
        # Generate comprehensive analytics
        analytics = {
            "game_id": game_id,
            "total_hockey_assists": len([s for s in sequences if s.shot_made]),
            "total_sequences": len(sequences),
            "sequences_with_made_shots": len([s for s in sequences if s.shot_made]),
            "sequences_with_missed_shots": len([s for s in sequences if not s.shot_made]),
            "player_stats": player_stats,
            "team_stats": team_stats,
            "sequences": [self._sequence_to_dict(seq) for seq in sequences],
            "analysis_timestamp": datetime.utcnow().isoformat()
        }
        
        return analytics
    
    async def _get_game_plays(self, game_id: int) -> List[PlayByPlay]:
        """Get all play-by-play data for a game."""
        query = (
            select(PlayByPlay)
            .options(joinedload(PlayByPlay.player), joinedload(PlayByPlay.team))
            .where(PlayByPlay.game_id == game_id)
            .order_by(PlayByPlay.period, func.abs(PlayByPlay.time_remaining.cast(
                type_=func.cast(PlayByPlay.time_remaining, func.REPLACE(
                    PlayByPlay.time_remaining, ':', '.')
                )
            )))
        )
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def _detect_hockey_assist_sequences(
        self, 
        plays: List[PlayByPlay]
    ) -> List[HockeyAssistSequence]:
        """Detect hockey assist sequences from play-by-play data.
        
        A hockey assist sequence is defined as: Pass A→Pass B→Shot C (made)
        where:
        - Player A makes the first pass (gets hockey assist credit)
        - Player B makes the second pass (gets potential assist credit)
        - Player C takes the shot
        - All events occur within sequence_timeout seconds
        """
        sequences = []
        active_sequences = {}  # Store sequences in progress
        
        for play in plays:
            play_data = play.play_data or {}
            
            # Skip plays without valid player data
            if not play.player_id:
                continue
            
            current_timestamp = self._parse_timestamp(play.time_remaining, play.period)
            
            # Process different play types
            if play.play_type == "pass":
                await self._process_pass_event(
                    play, current_timestamp, active_sequences, sequences
                )
            elif play.play_type in ["shot", "made_shot", "missed_shot"]:
                await self._process_shot_event(
                    play, current_timestamp, active_sequences, sequences
                )
            elif play.play_type in ["turnover", "foul"]:
                await self._process_sequence_breaker(play, active_sequences)
        
        # Complete any remaining sequences (treat as failures)
        for seq_key in list(active_sequences.keys()):
            seq = active_sequences.pop(seq_key)
            if seq and seq["pass_count"] >= 2:
                sequences.append(self._create_incomplete_sequence(seq))
        
        return sequences
    
    async def _process_pass_event(
        self,
        play: PlayByPlay,
        timestamp: float,
        active_sequences: Dict,
        completed_sequences: List[HockeyAssistSequence]
    ):
        """Process a pass event and update sequences."""
        play_data = play.play_data or {}
        
        # Extract pass details
        from_coords = play_data.get("from_coordinates", {})
        to_coords = play_data.get("to_coordinates", {})
        
        if not to_coords.get("player_id"):
            return
        
        pass_event = PassEvent(
            player_id=play_data.get("from_player_id", play.player_id),
            timestamp=timestamp,
            period=play.period,
            from_x=from_coords.get("x", 0),
            from_y=from_coords.get("y", 0),
            to_x=to_coords.get("x", 0),
            to_y=to_coords.get("y", 0),
            play_id=play.id
        )
        
        to_player_id = to_coords["player_id"]
        
        # Check if this pass completes a sequence
        sequence_key = f"{play.player_id}_{play.period}"
        
        if sequence_key in active_sequences:
            seq = active_sequences[sequence_key]
            
            # Validate sequence continuation
            if self._is_valid_sequence_continuation(seq, pass_event):
                seq["passes"].append(pass_event)
                seq["pass_count"] += 1
                seq["last_timestamp"] = timestamp
                
                # If we have 2 passes, wait for shot
                if seq["pass_count"] == 2:
                    seq["status"] = "awaiting_shot"
            else:
                # Invalid continuation, remove sequence
                active_sequences.pop(sequence_key, None)
        else:
            # Start new sequence with this pass
            active_sequences[sequence_key] = {
                "first_pass": pass_event,
                "passes": [pass_event],
                "pass_count": 1,
                "first_timestamp": timestamp,
                "last_timestamp": timestamp,
                "period": play.period,
                "game_id": play.game_id,
                "status": "in_progress"
            }
    
    async def _process_shot_event(
        self,
        play: PlayByPlay,
        timestamp: float,
        active_sequences: Dict,
        completed_sequences: List[HockeyAssistSequence]
    ):
        """Process a shot event and complete sequences."""
        play_data = play.play_data or {}
        
        # Check all active sequences to see if this shot completes them
        expired_sequences = []
        
        for seq_key, seq in active_sequences.items():
            # Check if sequence has timed out
            if timestamp - seq["last_timestamp"] > self.sequence_timeout:
                expired_sequences.append(seq_key)
                continue
            
            # Check if shot player matches expected sequence
            if (seq["pass_count"] >= 2 and 
                play.player_id == seq["passes"][1].player_id):  # Second pass recipient
                
                # Complete the sequence
                shot_event = ShotEvent(
                    player_id=play.player_id,
                    timestamp=timestamp,
                    period=play.period,
                    x_coord=play_data.get("x_coord", 0),
                    y_coord=play_data.get("y_coord", 0),
                    shot_made=play.play_type == "made_shot",
                    shot_type=play_data.get("shot_type", "unknown"),
                    play_id=play.id
                )
                
                hockey_assist_seq = HockeyAssistSequence(
                    player_a_id=seq["first_pass"].player_id,
                    player_b_id=seq["passes"][1].player_id,
                    player_c_id=play.player_id,
                    game_id=play.game_id,
                    period=play.period,
                    timestamp=timestamp,
                    shot_made=shot_event.shot_made,
                    sequence_duration=timestamp - seq["first_timestamp"],
                    pass_events=seq["passes"],
                    shot_event=shot_event,
                    total_offensive_creation_value=self._calculate_offensive_creation_value(
                        seq["passes"], shot_event
                    )
                )
                
                completed_sequences.append(hockey_assist_seq)
                expired_sequences.append(seq_key)
        
        # Remove expired sequences
        for seq_key in expired_sequences:
            active_sequences.pop(seq_key, None)
    
    async def _process_sequence_breaker(self, play: PlayByPlay, active_sequences: Dict):
        """Process events that break sequences (turnovers, fouls)."""
        # Remove sequences that involve the player involved in the breaking event
        player_id = play.player_id
        
        expired_sequences = []
        for seq_key, seq in active_sequences.items():
            if any(pass_.player_id == player_id for pass_ in seq["passes"]):
                expired_sequences.append(seq_key)
        
        for seq_key in expired_sequences:
            active_sequences.pop(seq_key, None)
    
    def _is_valid_sequence_continuation(
        self, 
        sequence: Dict, 
        new_pass: PassEvent
    ) -> bool:
        """Check if new pass continues a valid sequence."""
        # Check timing
        time_diff = new_pass.timestamp - sequence["last_timestamp"]
        if time_diff > self.sequence_timeout:
            return False
        
        # Check spatial continuity
        if not self._is_spatially_continuous(sequence, new_pass):
            return False
        
        # Check for excessive complexity (too many passes)
        if sequence["pass_count"] >= 2:
            return False
        
        return True
    
    def _is_spatially_continuous(self, sequence: Dict, new_pass: PassEvent) -> bool:
        """Check if pass maintains spatial continuity."""
        if not sequence["passes"]:
            return True
        
        last_pass = sequence["passes"][-1]
        distance = self._calculate_distance(
            last_pass.to_x, last_pass.to_y,
            new_pass.from_x, new_pass.from_y
        )
        
        return distance <= self.max_sequence_distance
    
    def _calculate_distance(self, x1: float, y1: float, x2: float, y2: float) -> float:
        """Calculate Euclidean distance between two points."""
        return ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
    
    def _calculate_offensive_creation_value(
        self, 
        passes: List[PassEvent], 
        shot: ShotEvent
    ) -> float:
        """Calculate total offensive creation value for the sequence.
        
        This combines hockey assists, potential assists, and shot quality
        to create a comprehensive offensive creation metric.
        """
        base_value = 1.0  # Base value for sequence completion
        
        # Factor in shot quality
        if shot.shot_made:
            if shot.shot_type == "three_point":
                base_value *= 2.5
            elif shot.shot_type == "field_goal":
                base_value *= 1.5
            else:
                base_value *= 1.0
        
        # Factor in sequence efficiency
        if len(passes) == 2:
            base_value *= 1.2  # Bonus for optimal 2-pass sequences
        
        # Factor in time efficiency
        sequence_time = shot.timestamp - passes[0].timestamp
        if sequence_time < 8.0:  # Fast break bonus
            base_value *= 1.3
        
        return round(base_value, 3)
    
    def _parse_timestamp(self, time_remaining: str, period: int) -> float:
        """Parse game time to seconds elapsed in game."""
        if not time_remaining:
            return float(period * 600)  # Default to end of period
        
        try:
            # Parse MM:SS format
            minutes, seconds = map(int, time_remaining.split(":"))
            time_elapsed = (period - 1) * 600 + (600 - (minutes * 60 + seconds))
            return float(time_elapsed)
        except:
            return float(period * 600)
    
    def _create_incomplete_sequence(self, seq_data: Dict) -> HockeyAssistSequence:
        """Create sequence object for incomplete sequences."""
        return HockeyAssistSequence(
            player_a_id=seq_data["first_pass"].player_id,
            player_b_id=seq_data["passes"][1].player_id if len(seq_data["passes"]) > 1 else None,
            player_c_id=None,
            game_id=seq_data["game_id"],
            period=seq_data["period"],
            timestamp=seq_data["last_timestamp"],
            shot_made=False,
            sequence_duration=seq_data["last_timestamp"] - seq_data["first_timestamp"],
            pass_events=seq_data["passes"],
            shot_event=None,
            total_offensive_creation_value=0.0
        )
    
    def _sequence_to_dict(self, sequence: HockeyAssistSequence) -> Dict:
        """Convert sequence to dictionary for JSON serialization."""
        return {
            "player_a_id": sequence.player_a_id,
            "player_b_id": sequence.player_b_id,
            "player_c_id": sequence.player_c_id,
            "game_id": sequence.game_id,
            "period": sequence.period,
            "timestamp": sequence.timestamp,
            "shot_made": sequence.shot_made,
            "sequence_duration": sequence.sequence_duration,
            "total_offensive_creation_value": sequence.total_offensive_creation_value,
            "pass_events": [
                {
                    "player_id": p.player_id,
                    "timestamp": p.timestamp,
                    "from_x": p.from_x,
                    "from_y": p.from_y,
                    "to_x": p.to_x,
                    "to_y": p.to_y
                } for p in sequence.pass_events
            ],
            "shot_event": {
                "player_id": sequence.shot_event.player_id if sequence.shot_event else None,
                "x_coord": sequence.shot_event.x_coord if sequence.shot_event else None,
                "y_coord": sequence.shot_event.y_coord if sequence.shot_event else None,
                "shot_type": sequence.shot_event.shot_type if sequence.shot_event else None
            } if sequence.shot_event else None
        }
    
    async def _calculate_hockey_assist_stats(
        self, 
        sequences: List[HockeyAssistSequence], 
        game_id: int
    ) -> Dict[str, Dict]:
        """Calculate individual player hockey assist statistics."""
        stats = {}
        
        # Get player mappings
        player_map = await self._get_player_map()
        
        for sequence in sequences:
            if sequence.shot_made:
                # Player A (first passer) gets hockey assist
                player_a_id = sequence.player_a_id
                if player_a_id not in stats:
                    stats[player_a_id] = {
                        "player_id": player_a_id,
                        "player_name": player_map.get(player_a_id, "Unknown"),
                        "hockey_assists": 0,
                        "potential_assists": 0,
                        "total_offensive_creation": 0.0,
                        "sequences_attempted": 0,
                        "sequences_completed": 0,
                        "efficiency_pct": 0.0
                    }
                
                stats[player_a_id]["hockey_assists"] += 1
                stats[player_a_id]["total_offensive_creation"] += sequence.total_offensive_creation_value
                stats[player_a_id]["sequences_completed"] += 1
            
            # Player B (second passer) gets potential assist credit
            if sequence.player_b_id:
                player_b_id = sequence.player_b_id
                if player_b_id not in stats:
                    stats[player_b_id] = {
                        "player_id": player_b_id,
                        "player_name": player_map.get(player_b_id, "Unknown"),
                        "hockey_assists": 0,
                        "potential_assists": 0,
                        "total_offensive_creation": 0.0,
                        "sequences_attempted": 0,
                        "sequences_completed": 0,
                        "efficiency_pct": 0.0
                    }
                
                stats[player_b_id]["potential_assists"] += 1
                stats[player_b_id]["total_offensive_creation"] += sequence.total_offensive_creation_value * 0.7  # Weight potential assists lower
            
            # All participants count as sequences attempted
            for player_id in [sequence.player_a_id, sequence.player_b_id]:
                if player_id and player_id in stats:
                    stats[player_id]["sequences_attempted"] += 1
        
        # Calculate efficiency percentages
        for player_stats in stats.values():
            if player_stats["sequences_attempted"] > 0:
                player_stats["efficiency_pct"] = round(
                    (player_stats["sequences_completed"] / player_stats["sequences_attempted"]) * 100, 2
                )
        
        return stats
    
    async def _calculate_team_hockey_assist_stats(
        self, 
        sequences: List[HockeyAssistSequence], 
        game_id: int
    ) -> Dict[str, Dict]:
        """Calculate team-level hockey assist statistics."""
        # Get team mapping for game
        team_map = await self._get_team_map_for_game(game_id)
        player_team_map = await self._get_player_team_map()
        
        team_stats = {}
        
        for sequence in sequences:
            if sequence.player_a_id and sequence.player_a_id in player_team_map:
                team_id = player_team_map[sequence.player_a_id]
                
                if team_id not in team_stats:
                    team_stats[team_id] = {
                        "team_id": team_id,
                        "team_name": team_map.get(team_id, "Unknown Team"),
                        "total_hockey_assists": 0,
                        "total_potential_assists": 0,
                        "total_offensive_creation": 0.0,
                        "sequences_with_made_shots": 0,
                        "sequences_with_missed_shots": 0,
                        "overall_efficiency_pct": 0.0
                    }
                
                if sequence.shot_made:
                    team_stats[team_id]["total_hockey_assists"] += 1
                    team_stats[team_id]["sequences_with_made_shots"] += 1
                else:
                    team_stats[team_id]["sequences_with_missed_shots"] += 1
                
                if sequence.player_b_id:
                    team_stats[team_id]["total_potential_assists"] += 1
                
                team_stats[team_id]["total_offensive_creation"] += sequence.total_offensive_creation_value
        
        # Calculate overall efficiency
        for team_id, team_stat in team_stats.items():
            total_sequences = team_stat["sequences_with_made_shots"] + team_stat["sequences_with_missed_shots"]
            if total_sequences > 0:
                team_stat["overall_efficiency_pct"] = round(
                    (team_stat["sequences_with_made_shots"] / total_sequences) * 100, 2
                )
        
        return team_stats
    
    async def _get_player_map(self) -> Dict[int, str]:
        """Get mapping of player IDs to names."""
        query = select(Player.id, Player.name)
        result = await self.db.execute(query)
        return dict(result.all())
    
    async def _get_team_map_for_game(self, game_id: int) -> Dict[int, str]:
        """Get team mapping for a specific game."""
        query = (
            select(Team.id, Team.name)
            .join(Game, or_(
                Game.home_team_id == Team.id,
                Game.away_team_id == Team.id
            ))
            .where(Game.id == game_id)
        )
        result = await self.db.execute(query)
        return dict(result.all())
    
    async def _get_player_team_map(self) -> Dict[int, int]:
        """Get mapping of player IDs to team IDs."""
        query = select(Player.id, Player.team_id).where(Player.team_id.isnot(None))
        result = await self.db.execute(query)
        return dict(result.all())
    
    async def get_leaderboard(
        self, 
        season: int, 
        stat_type: str = "hockey_assists",
        limit: int = 10
    ) -> List[Dict]:
        """Get hockey assists leaderboard for a season.
        
        Args:
            season: Season year
            stat_type: Type of statistic ('hockey_assists', 'total_offensive_creation', 'efficiency')
            limit: Number of players to return
            
        Returns:
            List of player statistics sorted by requested metric
        """
        # Aggregate statistics across games
        query = (
            select(
                Player.id,
                Player.name,
                Team.abbreviation.label("team_abbreviation"),
                func.sum(PlayerStats.hockey_assists).label("total_hockey_assists"),
                func.sum(PlayerStats.potential_assists).label("total_potential_assists"),
                func.avg(PlayerStats.potential_assists).label("avg_potential_assists"),
                func.count(PlayerStats.id).label("games_played")
            )
            .join(Player, PlayerStats.player_id == Player.id)
            .join(Team, Player.team_id == Team.id)
            .where(PlayerStats.season == season)
            .group_by(Player.id, Player.name, Team.abbreviation)
            .having(func.count(PlayerStats.id) >= 5)  # Minimum games played
        )
        
        result = await self.db.execute(query)
        players = result.all()
        
        # Convert to list of dictionaries and calculate additional metrics
        leaderboard = []
        for player in players:
            total_hockey_assists = player.total_hockey_assists or 0
            total_potential_assists = player.total_potential_assists or 0
            total_possible_assists = total_hockey_assists + total_potential_assists
            
            efficiency_pct = 0.0
            if total_possible_assists > 0:
                efficiency_pct = round((total_hockey_assists / total_possible_assists) * 100, 2)
            
            total_offensive_creation = (total_hockey_assists * 1.0) + (total_potential_assists * 0.7)
            
            leaderboard.append({
                "player_id": player.id,
                "player_name": player.name,
                "team_abbreviation": player.team_abbreviation,
                "hockey_assists": total_hockey_assists,
                "potential_assists": total_potential_assists,
                "total_offensive_creation": round(total_offensive_creation, 2),
                "efficiency_pct": efficiency_pct,
                "games_played": player.games_played
            })
        
        # Sort by requested metric
        sort_key = {
            "hockey_assists": "hockey_assists",
            "total_offensive_creation": "total_offensive_creation",
            "efficiency": "efficiency_pct",
            "potential_assists": "potential_assists"
        }.get(stat_type, "hockey_assists")
        
        leaderboard.sort(key=lambda x: x[sort_key], reverse=True)
        
        return leaderboard[:limit]
    
    async def compare_teams(
        self, 
        season: int, 
        team_ids: List[int]
    ) -> Dict[str, Dict]:
        """Compare hockey assist metrics between teams.
        
        Args:
            season: Season year
            team_ids: List of team IDs to compare
            
        Returns:
            Dictionary with team comparison statistics
        """
        if not team_ids:
            return {}
        
        comparison = {}
        
        for team_id in team_ids:
            # Get team statistics
            query = (
                select(
                    func.sum(PlayerStats.hockey_assists).label("total_hockey_assists"),
                    func.sum(PlayerStats.potential_assists).label("total_potential_assists"),
                    func.sum(PlayerStats.secondary_assists).label("total_secondary_assists"),
                    func.avg(PlayerStats.potential_assists).label("avg_potential_assists"),
                    func.count(func.distinct(PlayerStats.player_id)).label("active_players")
                )
                .join(Player, PlayerStats.player_id == Player.id)
                .where(
                    and_(
                        PlayerStats.season == season,
                        Player.team_id == team_id
                    )
                )
            )
            
            result = await self.db.execute(query)
            stats = result.first()
            
            if stats:
                total_hockey_assists = stats.total_hockey_assists or 0
                total_potential_assists = stats.total_potential_assists or 0
                total_secondary_assists = stats.total_secondary_assists or 0
                
                total_possible = total_hockey_assists + total_potential_assists
                efficiency_pct = 0.0
                if total_possible > 0:
                    efficiency_pct = round((total_hockey_assists / total_possible) * 100, 2)
                
                comparison[team_id] = {
                    "team_id": team_id,
                    "total_hockey_assists": total_hockey_assists,
                    "total_potential_assists": total_potential_assists,
                    "total_secondary_assists": total_secondary_assists,
                    "total_offensive_creation": round(
                        (total_hockey_assists * 1.0) + (total_potential_assists * 0.7), 2
                    ),
                    "avg_potential_assists": round(stats.avg_potential_assists or 0, 2),
                    "efficiency_pct": efficiency_pct,
                    "active_players": stats.active_players or 0,
                    "hockey_assist_rate": round(
                        total_hockey_assists / max(total_possible, 1) * 100, 2
                    )
                }
        
        return comparison
    
    async def update_player_stats(self, game_id: int) -> bool:
        """Update player statistics after hockey assist analysis.
        
        Args:
            game_id: Game ID to update
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Run hockey assist tracking for the game
            analytics = await self.track_game_hockey_assists(game_id)
            
            # Update PlayerStats with calculated hockey assists
            for player_id, stats in analytics["player_stats"].items():
                # Get existing PlayerStats record
                query = select(PlayerStats).where(
                    and_(
                        PlayerStats.player_id == player_id,
                        PlayerStats.game_id == game_id
                    )
                )
                
                result = await self.db.execute(query)
                player_stats = result.scalar_one_or_none()
                
                if player_stats:
                    # Update hockey assist statistics
                    player_stats.hockey_assists = stats["hockey_assists"]
                    player_stats.potential_assists = stats["potential_assists"]
                    
                    # Calculate secondary assists (3+ pass sequences)
                    secondary_assists = max(0, stats["sequences_attempted"] - stats["hockey_assists"] - stats["potential_assists"])
                    player_stats.secondary_assists = secondary_assists
                    
                    self.db.add(player_stats)
            
            await self.db.commit()
            return True
            
        except Exception as e:
            await self.db.rollback()
            print(f"Error updating player stats: {e}")
            return False


# Example usage and testing functions
async def example_usage():
    """Example of how to use the Hockey Assists Tracker."""
    # This would typically be called from within a FastAPI endpoint
    pass


if __name__ == "__main__":
    # Example usage
    import asyncio
    from app.core.database import get_db_session
    
    async def main():
        # This is for testing purposes
        async for db in get_db_session():
            tracker = HockeyAssistsTracker(db)
            
            # Example: Track hockey assists for a specific game
            game_id = 12345  # Replace with actual game ID
            analytics = await tracker.track_game_hockey_assists(game_id)
            
            print(f"Game {game_id} Hockey Assist Analytics:")
            print(f"Total hockey assists: {analytics['total_hockey_assists']}")
            print(f"Total sequences: {analytics['total_sequences']}")
            
            # Example: Get leaderboard
            leaderboard = await tracker.get_leaderboard(2024, "hockey_assists", 10)
            print("\nHockey Assists Leaderboard:")
            for player in leaderboard[:5]:
                print(f"{player['player_name']}: {player['hockey_assists']} hockey assists")
            
            break
    
    asyncio.run(main())
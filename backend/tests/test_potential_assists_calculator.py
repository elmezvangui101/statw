"""Tests for PotentialAssistsCalculator."""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.advanced_metrics.potential_assists import (
    PotentialAssistsCalculator,
    RateLimitError,
    DataValidationError
)
from app.models.data_pipeline import PlayByPlayEntry, ShotData


class TestPotentialAssistsCalculator:
    """Test cases for PotentialAssistsCalculator."""
    
    @pytest.fixture
    def mock_db(self):
        """Create a mock database session."""
        return Mock(spec=AsyncSession)
    
    @pytest.fixture
    def calculator(self, mock_db):
        """Create a calculator instance with mock database."""
        return PotentialAssistsCalculator(mock_db)
    
    def test_init(self, calculator):
        """Test calculator initialization."""
        assert calculator.db is not None
        assert calculator._request_times == []
    
    def test_validate_play_data_valid(self, calculator):
        """Test validation of valid play data."""
        play = Mock()
        play.game_id = 12345
        play.play_number = 1
        play.period = 1
        play.time_remaining = "11:23"
        play.play_type = "shot"
        play.description = "Player shoots a jump shot"
        
        assert calculator._validate_play_data(play) is True
    
    def test_validate_play_data_invalid(self, calculator):
        """Test validation of invalid play data."""
        play = Mock()
        play.game_id = None
        play.play_number = 0
        play.period = 1
        play.time_remaining = "invalid"
        play.play_type = "shot"
        play.description = "Test"
        
        assert calculator._validate_play_data(play) is False
    
    def test_validate_shot_data_valid(self, calculator):
        """Test validation of valid shot data."""
        shot = Mock()
        shot.game_id = 12345
        shot.player_id = 1
        shot.team_id = 1
        shot.shot_id = 1
        shot.shot_distance = 18
        shot.x_coordinate = 5.2
        shot.y_coordinate = 22.8
        shot.shot_type = "jump_shot"
        shot.shot_zone = "mid_range"
        shot.made = True
        shot.shot_value = 2
        shot.contested = False
        
        assert calculator._validate_shot_data(shot) is True
    
    def test_validate_shot_data_invalid(self, calculator):
        """Test validation of invalid shot data."""
        shot = Mock()
        shot.game_id = None
        shot.player_id = 1
        shot.team_id = 1
        shot.shot_id = 1
        shot.shot_distance = 18
        shot.x_coordinate = 5.2
        shot.y_coordinate = 22.8
        
        assert calculator._validate_shot_data(shot) is False
    
    def test_parse_time_to_seconds(self, calculator):
        """Test parsing time string to seconds."""
        assert calculator._parse_time_to_seconds("12:00") == 720.0
        assert calculator._parse_time_to_seconds("1:30") == 90.0
        assert calculator._parse_time_to_seconds("0:00") == 0.0
        assert calculator._parse_time_to_seconds("invalid") == 0.0
    
    def test_calculate_distance(self, calculator):
        """Test distance calculation between two points."""
        assert calculator._calculate_distance(0, 0, 3, 4) == 5.0
        assert calculator._calculate_distance(1, 1, 1, 1) == 0.0
        assert calculator._calculate_distance(-5, 0, 5, 0) == 10.0
    
    def test_is_contested_shot(self, calculator):
        """Test contested shot detection."""
        shot = Mock()
        shot.contested = False
        
        # No defender distance, uncontested shot
        assert calculator._is_contested_shot(shot) is False
        
        # With defender distance
        shot.contested = True
        assert calculator._is_contested_shot(shot, 3.0) is True
        assert calculator._is_contested_shot(shot, 5.0) is False
    
    def test_is_heave(self, calculator):
        """Test heave detection."""
        shot = Mock()
        shot.shot_distance = 25
        assert calculator._is_heave(shot) is False
        
        shot.shot_distance = 32
        assert calculator._is_heave(shot) is True
        
        shot.shot_distance = 30
        assert calculator._is_heave(shot) is False  # Exactly 30 is not a heave
    
    def test_extract_pass_quality(self, calculator):
        """Test pass quality extraction from description."""
        assert calculator._extract_pass_quality("No-look pass") == "excellent"
        assert calculator._extract_pass_quality("Behind-back pass") == "excellent"
        assert calculator._extract_pass_quality("Bounce pass") == "good"
        assert calculator._extract_pass_quality("Chest pass") == "good"
        assert calculator._extract_pass_quality("Off-target pass") == "poor"
        assert calculator._extract_pass_quality("Regular pass") == "average"
    
    def test_get_shot_quality_score(self, calculator):
        """Test shot quality score calculation."""
        shot = Mock()
        shot.shot_distance = 5
        shot.shot_zone = "restricted_area"
        shot.shot_type = "layup"
        shot.contested = False
        
        score = calculator._get_shot_quality_score(shot)
        assert 0.0 <= score <= 1.0
        assert score > 0.5  # High quality shot should have high score
        
        # Contested shot should have lower score
        shot.contested = True
        contested_score = calculator._get_shot_quality_score(shot)
        assert contested_score < score
    
    @pytest.mark.asyncio
    async def test_check_rate_limit(self, calculator):
        """Test rate limiting."""
        # Should not raise on first call
        await calculator._check_rate_limit()
        
        # Simulate multiple rapid requests
        for _ in range(4):  # Already made 1 request above
            await calculator._check_rate_limit()
        
        # The 6th request should raise RateLimitError
        with pytest.raises(RateLimitError):
            for _ in range(10):  # Exceed the limit
                await calculator._check_rate_limit()
    
    @pytest.mark.asyncio
    async def test_calculate_pass_to_shot_time(self, calculator):
        """Test pass-to-shot time calculation."""
        pass_play = Mock()
        pass_play.period = 1
        pass_play.time_remaining = "10:30"
        
        shot_play = Mock()
        shot_play.period = 1
        shot_play.time_remaining = "10:29"
        
        time_diff = calculator._calculate_pass_to_shot_time(pass_play, shot_play)
        assert time_diff == 1.0  # 1 second difference
        
        # Different periods
        pass_play.period = 1
        shot_play.period = 2
        time_diff = calculator._calculate_pass_to_shot_time(pass_play, shot_play)
        assert time_diff > 0  # Should calculate period difference
    
    @pytest.mark.asyncio
    async def test_get_potential_assists_leaders(self, calculator):
        """Test getting potential assists leaders."""
        # Mock the calculate_potential_assists method
        with patch.object(calculator, 'calculate_potential_assists') as mock_calc:
            mock_calc.return_value = {
                'season': 2024,
                'total_players_analyzed': 2,
                'results': [
                    {
                        'player_id': 1,
                        'per_game_potential_assists': 8.5,
                        'per_game_hockey_assists': 2.1,
                        'per_game_total_assists': 6.3,
                        'total_assist_opportunities': 15
                    },
                    {
                        'player_id': 2,
                        'per_game_potential_assists': 7.2,
                        'per_game_hockey_assists': 1.8,
                        'per_game_total_assists': 5.1,
                        'total_assist_opportunities': 12
                    }
                ]
            }
            
            # Mock player and team queries
            mock_player = Mock()
            mock_player.name = "Test Player"
            mock_player.team_id = 1
            
            mock_team = Mock()
            mock_team.abbreviation = "TST"
            
            calculator.db.execute = AsyncMock()
            calculator.db.execute.side_effect = [
                Mock(scalar_one_or_none=lambda: mock_player),  # Player query
                Mock(scalar_one_or_none=lambda: mock_team)     # Team query
            ]
            
            leaders = await calculator.get_potential_assists_leaders(
                season=2024, 
                limit=10
            )
            
            assert len(leaders) == 2
            assert leaders[0].rank == 1
            assert leaders[0].player_name == "Test Player"
            assert leaders[0].potential_assists == 8.5
            assert leaders[1].rank == 2


@pytest.mark.asyncio
async def test_calculator_integration():
    """Integration test for the calculator."""
    # This would be a full integration test with actual database
    # For now, we'll test the basic structure
    mock_db = Mock(spec=AsyncSession)
    
    calculator = PotentialAssistsCalculator(mock_db)
    
    # Test that all methods exist and are callable
    assert callable(calculator._check_rate_limit)
    assert callable(calculator._validate_play_data)
    assert callable(calculator._validate_shot_data)
    assert callable(calculator._find_pass_to_shot_sequences)
    assert callable(calculator.calculate_potential_assists)
    assert callable(calculator.get_potential_assists_leaders)
    
    print("✓ Integration test passed")


if __name__ == "__main__":
    # Run basic tests
    pytest.main([__file__, "-v"])

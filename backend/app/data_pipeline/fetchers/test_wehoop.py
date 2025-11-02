"""
Test file for WehoopFetcher.

This file demonstrates basic usage of the WehoopFetcher and can be run
to test the functionality.

Example usage:
    python test_wehoop.py
"""

import asyncio
import logging

from .wehoop_fetcher import WehoopFetcher, WehoopConfig


async def main():
    """Main test function."""
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Create a custom configuration
    config = WehoopConfig(
        max_retries=3,
        retry_delay=1.0,
        rate_limit_delay=0.5,
        timeout=30,
        max_concurrent_requests=5
    )
    
    # Create fetcher with custom config
    async with WehoopFetcher(config=config) as fetcher:
        print("\n" + "="*80)
        print("WEHOOP FETCHER TEST")
        print("="*80)
        
        # Test 1: Get teams
        print("\n[Test 1] Fetching WNBA Teams...")
        try:
            teams = await fetcher.get_teams()
            print(f"✓ Successfully fetched {len(teams)} teams")
            if teams:
                team = teams[0]
                print(f"  Sample: {team.team_name} ({team.team_abbreviation})")
                print(f"  City: {team.city}, Nickname: {team.team_nickname}")
        except Exception as e:
            print(f"✗ Failed to fetch teams: {e}")
        
        # Test 2: Get seasons
        print("\n[Test 2] Fetching Available Seasons...")
        try:
            seasons = await fetcher.get_seasons()
            print(f"✓ Successfully fetched {len(seasons)} seasons")
            if seasons:
                print(f"  Range: {seasons[0].season} to {seasons[-1].season}")
        except Exception as e:
            print(f"✗ Failed to fetch seasons: {e}")
        
        # Test 3: Get games for a season
        print("\n[Test 3] Fetching Games for 2023 Season...")
        try:
            games = await fetcher.get_games(season="2023")
            print(f"✓ Successfully fetched {len(games)} games for 2023")
            if games:
                game = games[0]
                print(f"  Sample Game ID: {game.game_id}")
                print(f"  Date: {game.game_date}, Status: {game.status}")
        except Exception as e:
            print(f"✗ Failed to fetch games: {e}")
        
        # Test 4: Get players for a season
        print("\n[Test 4] Fetching Players for 2023 Season...")
        try:
            players = await fetcher.get_players(season="2023")
            print(f"✓ Successfully fetched {len(players)} players for 2023")
            if players:
                player = players[0]
                print(f"  Sample: {player.full_name}")
                if player.team_name:
                    print(f"  Team: {player.team_name}")
                if player.position:
                    print(f"  Position: {player.position}")
        except Exception as e:
            print(f"✗ Failed to fetch players: {e}")
        
        # Test 5: Get detailed data for a specific game
        print("\n[Test 5] Fetching Detailed Game Data...")
        try:
            # First get a valid game ID
            if games:
                game_id = games[0].game_id
                
                # Test play-by-play
                print(f"  Fetching play-by-play for game {game_id}...")
                plays = await fetcher.get_play_by_play(game_id)
                print(f"  ✓ Found {len(plays)} play-by-play events")
                
                # Test box scores
                print(f"  Fetching box scores for game {game_id}...")
                box_scores = await fetcher.get_box_scores(game_id)
                print(f"  ✓ Found {len(box_scores)} box score records")
                
                # Test shot charts
                print(f"  Fetching shot charts for game {game_id}...")
                shots = await fetcher.get_shot_charts(game_id)
                print(f"  ✓ Found {len(shots)} shot chart records")
                
                if plays:
                    play = plays[0]
                    print(f"  Sample Play: {play.clock} - {play.description}")
                
                if box_scores:
                    box = box_scores[0]
                    print(f"  Sample Box Score: {box.player_name} - {box.points} pts")
                
                if shots:
                    shot = shots[0]
                    print(f"  Sample Shot: {shot.player_name} - {shot.shot_result}")
                    if shot.x_coordinate is not None and shot.y_coordinate is not None:
                        print(f"    Location: ({shot.x_coordinate}, {shot.y_coordinate})")
        
        except Exception as e:
            print(f"✗ Failed to fetch detailed game data: {e}")
        
        # Test 6: Get team roster
        print("\n[Test 6] Fetching Team Roster...")
        try:
            if teams and games:
                team_id = teams[0].team_id
                season = "2023"
                print(f"  Fetching roster for team {team_id} in {season}...")
                roster = await fetcher.get_team_roster(team_id, season)
                print(f"  ✓ Found {len(roster)} players on roster")
                if roster:
                    player = roster[0]
                    print(f"  Sample: {player.full_name} - {player.position}")
        except Exception as e:
            print(f"✗ Failed to fetch team roster: {e}")
        
        print("\n" + "="*80)
        print("TEST COMPLETED")
        print("="*80 + "\n")


if __name__ == "__main__":
    asyncio.run(main())

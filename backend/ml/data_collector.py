"""
Data Collector Module
Fetches and stores historical match data for ML training
Compatible with football-data.org API
"""

import os
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict
import json

import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api.football_api import FootballAPI
from config import Config


class DataCollector:
    """Collects historical match data for training"""
    
    def __init__(self, api: FootballAPI = None):
        self.api = api or FootballAPI()
        self.data_dir = Config.DATA_DIR
        os.makedirs(self.data_dir, exist_ok=True)
    
    def collect_season_data(self, league_code: str, season: int) -> pd.DataFrame:
        """
        Collect all finished matches for a league season
        
        Args:
            league_code: League code (e.g., 'PL', 'BL1')
            season: Season year
        
        Returns:
            DataFrame with match data
        """
        print(f"Collecting data for league {league_code}, season {season}...")
        
        # Get all finished fixtures (football-data.org uses FINISHED status)
        fixtures = self.api.get_fixtures(league_code, season, status="FINISHED")
        
        if not fixtures:
            print(f"No fixtures found for league {league_code}, season {season}")
            return pd.DataFrame()
        
        matches = []
        for fixture in fixtures:
            match_data = self._extract_match_data(fixture, season)
            if match_data:
                matches.append(match_data)
        
        df = pd.DataFrame(matches)
        print(f"Collected {len(df)} matches")
        return df
    
    def _extract_match_data(self, fixture: Dict, season: int = None) -> Dict:
        """Extract relevant data from a fixture object"""
        try:
            fixture_info = fixture.get("fixture", {})
            teams = fixture.get("teams", {})
            goals = fixture.get("goals", {})
            score = fixture.get("score", {})
            
            home_team = teams.get("home", {})
            away_team = teams.get("away", {})
            
            # Determine result
            home_goals = goals.get("home", 0) or 0
            away_goals = goals.get("away", 0) or 0
            
            if home_goals > away_goals:
                result = "H"  # Home win
            elif away_goals > home_goals:
                result = "A"  # Away win
            else:
                result = "D"  # Draw
            
            halftime = score.get("halftime", {}) or {}
            
            return {
                "fixture_id": fixture_info.get("id"),
                "date": fixture_info.get("date"),
                "league_id": fixture.get("league", {}).get("id"),
                "season": season or Config.CURRENT_SEASON,
                "home_team_id": home_team.get("id"),
                "home_team_name": home_team.get("name"),
                "away_team_id": away_team.get("id"),
                "away_team_name": away_team.get("name"),
                "home_goals": home_goals,
                "away_goals": away_goals,
                "total_goals": home_goals + away_goals,
                "result": result,
                "halftime_home": halftime.get("home", 0) or 0,
                "halftime_away": halftime.get("away", 0) or 0,
            }
        except Exception as e:
            print(f"Error extracting match data: {e}")
            return None
    
    def collect_multiple_seasons(self, league_code: str, seasons: List[int]) -> pd.DataFrame:
        """Collect data for multiple seasons"""
        all_data = []
        
        for season in seasons:
            df = self.collect_season_data(league_code, season)
            if not df.empty:
                all_data.append(df)
        
        if all_data:
            return pd.concat(all_data, ignore_index=True)
        return pd.DataFrame()
    
    def collect_all_leagues(self, seasons: List[int] = None) -> pd.DataFrame:
        """Collect data for all configured leagues"""
        if seasons is None:
            seasons = list(range(2020, Config.CURRENT_SEASON + 1))
        
        all_data = []
        
        for league_key, league_info in Config.LEAGUES.items():
            print(f"\n=== Collecting {league_info['name']} ===")
            df = self.collect_multiple_seasons(league_info['id'], seasons)
            if not df.empty:
                df['league_name'] = league_info['name']
                all_data.append(df)
        
        if all_data:
            return pd.concat(all_data, ignore_index=True)
        return pd.DataFrame()
    
    def save_data(self, df: pd.DataFrame, filename: str = "historical_data.csv"):
        """Save collected data to CSV"""
        filepath = os.path.join(self.data_dir, filename)
        df.to_csv(filepath, index=False)
        print(f"Data saved to {filepath}")
        return filepath
    
    def load_data(self, filename: str = "historical_data.csv") -> pd.DataFrame:
        """Load previously collected data"""
        filepath = os.path.join(self.data_dir, filename)
        if os.path.exists(filepath):
            return pd.read_csv(filepath)
        return pd.DataFrame()
    
    def get_team_form(self, team_id: int, matches_df: pd.DataFrame, 
                      before_date: str, last_n: int = 5) -> Dict:
        """
        Calculate team form based on last N matches
        
        Returns:
            Dict with form statistics
        """
        # Filter matches before the given date
        df = matches_df[matches_df['date'] < before_date].copy()
        
        # Get matches where team played (home or away)
        team_matches = df[
            (df['home_team_id'] == team_id) | (df['away_team_id'] == team_id)
        ].sort_values('date', ascending=False).head(last_n)
        
        if team_matches.empty:
            return {
                'form_points': 0,
                'goals_scored': 0,
                'goals_conceded': 0,
                'wins': 0,
                'draws': 0,
                'losses': 0
            }
        
        points = 0
        goals_scored = 0
        goals_conceded = 0
        wins = draws = losses = 0
        
        for _, match in team_matches.iterrows():
            is_home = match['home_team_id'] == team_id
            
            if is_home:
                scored = match['home_goals']
                conceded = match['away_goals']
                won = match['result'] == 'H'
                drew = match['result'] == 'D'
            else:
                scored = match['away_goals']
                conceded = match['home_goals']
                won = match['result'] == 'A'
                drew = match['result'] == 'D'
            
            goals_scored += scored
            goals_conceded += conceded
            
            if won:
                points += 3
                wins += 1
            elif drew:
                points += 1
                draws += 1
            else:
                losses += 1
        
        return {
            'form_points': points,
            'goals_scored': goals_scored,
            'goals_conceded': goals_conceded,
            'wins': wins,
            'draws': draws,
            'losses': losses,
            'matches_played': len(team_matches)
        }


if __name__ == "__main__":
    # Test data collection
    collector = DataCollector()
    
    # Collect one season of Premier League data
    df = collector.collect_season_data('PL', 2024)
    if not df.empty:
        collector.save_data(df, "test_data.csv")
        print(df.head())

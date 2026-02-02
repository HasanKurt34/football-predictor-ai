"""
Feature Engineering Module
Creates ML features from raw match data
"""

import pandas as pd
import numpy as np
from typing import Dict, Tuple
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import Config


class FeatureEngineer:
    """Creates features for ML model training"""
    
    # Feature columns that will be created
    FEATURE_COLUMNS = [
        'home_form_points',
        'away_form_points',
        'home_goals_scored_avg',
        'away_goals_scored_avg',
        'home_goals_conceded_avg',
        'away_goals_conceded_avg',
        'home_win_rate',
        'away_win_rate',
        'h2h_home_wins',
        'h2h_away_wins',
        'h2h_draws',
        'position_diff',
        'home_home_form',  # Form at home
        'away_away_form',  # Form away
    ]
    
    def __init__(self, matches_df: pd.DataFrame = None):
        self.matches_df = matches_df
        self.standings_cache = {}
    
    def set_data(self, df: pd.DataFrame):
        """Set the matches dataframe"""
        self.matches_df = df.copy()
        self.matches_df['date'] = pd.to_datetime(self.matches_df['date'])
        self.matches_df = self.matches_df.sort_values('date')
    
    def create_training_dataset(self) -> Tuple[pd.DataFrame, pd.Series]:
        """
        Create complete training dataset with features and labels
        
        Returns:
            Tuple of (features DataFrame, labels Series)
        """
        if self.matches_df is None or self.matches_df.empty:
            raise ValueError("No match data available")
        
        print("Creating training dataset...")
        features_list = []
        labels = []
        match_info = []
        
        # Process each match
        total = len(self.matches_df)
        for idx, (_, match) in enumerate(self.matches_df.iterrows()):
            if idx % 100 == 0:
                print(f"Processing match {idx}/{total}...")
            
            features = self._create_features_for_match(match)
            
            if features is not None:
                features_list.append(features)
                labels.append(self._encode_result(match['result']))
                match_info.append({
                    'fixture_id': match['fixture_id'],
                    'date': match['date'],
                    'home_team': match['home_team_name'],
                    'away_team': match['away_team_name'],
                    'result': match['result'],
                    'score': f"{match['home_goals']}-{match['away_goals']}"
                })
        
        features_df = pd.DataFrame(features_list)
        labels_series = pd.Series(labels)
        info_df = pd.DataFrame(match_info)
        
        print(f"Created {len(features_df)} training samples")
        return features_df, labels_series, info_df
    
    def _create_features_for_match(self, match: pd.Series) -> Dict:
        """Create feature vector for a single match"""
        match_date = match['date']
        home_id = match['home_team_id']
        away_id = match['away_team_id']
        league_id = match['league_id']
        
        # Get historical matches before this date
        historical = self.matches_df[self.matches_df['date'] < match_date]
        
        if len(historical) < 5:  # Need at least some history
            return None
        
        # Calculate form features
        home_form = self._calculate_form(home_id, historical, is_home=True)
        away_form = self._calculate_form(away_id, historical, is_home=False)
        
        # General form (home + away combined)
        home_general = self._calculate_form(home_id, historical, is_home=None)
        away_general = self._calculate_form(away_id, historical, is_home=None)
        
        # Head to head
        h2h = self._calculate_h2h(home_id, away_id, historical)
        
        # Position difference (simplified - based on points)
        position_diff = self._calculate_position_diff(home_id, away_id, historical, league_id)
        
        return {
            'home_form_points': home_general['points'],
            'away_form_points': away_general['points'],
            'home_goals_scored_avg': home_general['goals_scored_avg'],
            'away_goals_scored_avg': away_general['goals_scored_avg'],
            'home_goals_conceded_avg': home_general['goals_conceded_avg'],
            'away_goals_conceded_avg': away_general['goals_conceded_avg'],
            'home_win_rate': home_general['win_rate'],
            'away_win_rate': away_general['win_rate'],
            'h2h_home_wins': h2h['home_wins'],
            'h2h_away_wins': h2h['away_wins'],
            'h2h_draws': h2h['draws'],
            'position_diff': position_diff,
            'home_home_form': home_form['points'],
            'away_away_form': away_form['points'],
        }
    
    def _calculate_form(self, team_id: int, df: pd.DataFrame, 
                        is_home: bool = None, last_n: int = 5) -> Dict:
        """Calculate team form statistics"""
        if is_home is True:
            team_df = df[df['home_team_id'] == team_id]
        elif is_home is False:
            team_df = df[df['away_team_id'] == team_id]
        else:
            team_df = df[(df['home_team_id'] == team_id) | (df['away_team_id'] == team_id)]
        
        team_df = team_df.sort_values('date', ascending=False).head(last_n)
        
        if team_df.empty:
            return {
                'points': 0,
                'goals_scored_avg': 0,
                'goals_conceded_avg': 0,
                'win_rate': 0
            }
        
        points = 0
        goals_scored = 0
        goals_conceded = 0
        wins = 0
        
        for _, match in team_df.iterrows():
            is_home_team = match['home_team_id'] == team_id
            
            if is_home_team:
                goals_scored += match['home_goals']
                goals_conceded += match['away_goals']
                if match['result'] == 'H':
                    points += 3
                    wins += 1
                elif match['result'] == 'D':
                    points += 1
            else:
                goals_scored += match['away_goals']
                goals_conceded += match['home_goals']
                if match['result'] == 'A':
                    points += 3
                    wins += 1
                elif match['result'] == 'D':
                    points += 1
        
        n_matches = len(team_df)
        return {
            'points': points,
            'goals_scored_avg': goals_scored / n_matches,
            'goals_conceded_avg': goals_conceded / n_matches,
            'win_rate': wins / n_matches
        }
    
    def _calculate_h2h(self, home_id: int, away_id: int, 
                       df: pd.DataFrame, last_n: int = 5) -> Dict:
        """Calculate head-to-head statistics"""
        h2h_df = df[
            ((df['home_team_id'] == home_id) & (df['away_team_id'] == away_id)) |
            ((df['home_team_id'] == away_id) & (df['away_team_id'] == home_id))
        ].sort_values('date', ascending=False).head(last_n)
        
        home_wins = 0
        away_wins = 0
        draws = 0
        
        for _, match in h2h_df.iterrows():
            if match['home_team_id'] == home_id:
                if match['result'] == 'H':
                    home_wins += 1
                elif match['result'] == 'A':
                    away_wins += 1
                else:
                    draws += 1
            else:
                if match['result'] == 'A':
                    home_wins += 1
                elif match['result'] == 'H':
                    away_wins += 1
                else:
                    draws += 1
        
        return {
            'home_wins': home_wins,
            'away_wins': away_wins,
            'draws': draws
        }
    
    def _calculate_position_diff(self, home_id: int, away_id: int, 
                                  df: pd.DataFrame, league_id: int) -> float:
        """Calculate league position difference based on accumulated points"""
        # Filter same league matches
        league_df = df[df['league_id'] == league_id]
        
        # Calculate points for each team
        home_points = self._get_team_points(home_id, league_df)
        away_points = self._get_team_points(away_id, league_df)
        
        return home_points - away_points
    
    def _get_team_points(self, team_id: int, df: pd.DataFrame) -> int:
        """Calculate total points for a team"""
        points = 0
        
        home_matches = df[df['home_team_id'] == team_id]
        for _, m in home_matches.iterrows():
            if m['result'] == 'H':
                points += 3
            elif m['result'] == 'D':
                points += 1
        
        away_matches = df[df['away_team_id'] == team_id]
        for _, m in away_matches.iterrows():
            if m['result'] == 'A':
                points += 3
            elif m['result'] == 'D':
                points += 1
        
        return points
    
    def _encode_result(self, result: str) -> int:
        """Encode result as numeric label"""
        mapping = {'H': 0, 'D': 1, 'A': 2}
        return mapping.get(result, 1)
    
    def create_features_for_prediction(self, home_team_id: int, away_team_id: int,
                                        league_id: int) -> Dict:
        """Create features for a new match prediction"""
        if self.matches_df is None:
            raise ValueError("No historical data loaded")
        
        # Use all available data
        historical = self.matches_df
        
        home_form = self._calculate_form(home_team_id, historical, is_home=True)
        away_form = self._calculate_form(away_team_id, historical, is_home=False)
        home_general = self._calculate_form(home_team_id, historical, is_home=None)
        away_general = self._calculate_form(away_team_id, historical, is_home=None)
        h2h = self._calculate_h2h(home_team_id, away_team_id, historical)
        position_diff = self._calculate_position_diff(home_team_id, away_team_id, 
                                                       historical, league_id)
        
        return {
            'home_form_points': home_general['points'],
            'away_form_points': away_general['points'],
            'home_goals_scored_avg': home_general['goals_scored_avg'],
            'away_goals_scored_avg': away_general['goals_scored_avg'],
            'home_goals_conceded_avg': home_general['goals_conceded_avg'],
            'away_goals_conceded_avg': away_general['goals_conceded_avg'],
            'home_win_rate': home_general['win_rate'],
            'away_win_rate': away_general['win_rate'],
            'h2h_home_wins': h2h['home_wins'],
            'h2h_away_wins': h2h['away_wins'],
            'h2h_draws': h2h['draws'],
            'position_diff': position_diff,
            'home_home_form': home_form['points'],
            'away_away_form': away_form['points'],
        }
    
    def save_training_data(self, features_df: pd.DataFrame, labels: pd.Series,
                           info_df: pd.DataFrame, filename: str = "training_data.csv"):
        """Save training dataset"""
        combined = features_df.copy()
        combined['label'] = labels
        combined = pd.concat([info_df.reset_index(drop=True), combined], axis=1)
        
        filepath = os.path.join(Config.DATA_DIR, filename)
        combined.to_csv(filepath, index=False)
        print(f"Training data saved to {filepath}")
        return filepath

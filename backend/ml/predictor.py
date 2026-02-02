"""
Predictor Module
Makes predictions for upcoming matches using trained model
"""

import os
import sys
import pandas as pd
import numpy as np
import joblib
from typing import Dict, List, Tuple

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import Config
from ml.feature_engine import FeatureEngineer
from ml.data_collector import DataCollector


class Predictor:
    """Makes match predictions using trained ML model"""
    
    def __init__(self):
        self.model = None
        self.feature_engineer = None
        self.models_dir = Config.MODELS_DIR
        
        # Label mapping
        self.label_names = {0: 'Home Win', 1: 'Draw', 2: 'Away Win'}
        self.label_codes = {0: 'H', 1: 'D', 2: 'A'}
    
    def load(self, model_filename: str = "trained_model.pkl",
             data_filename: str = "historical_data.csv") -> bool:
        """Load model and historical data for feature calculation"""
        try:
            # Load model
            model_path = os.path.join(self.models_dir, model_filename)
            if os.path.exists(model_path):
                self.model = joblib.load(model_path)
                print(f"Model loaded from {model_path}")
            else:
                print(f"Model not found at {model_path}")
                return False
            
            # Load historical data
            collector = DataCollector()
            data = collector.load_data(data_filename)
            
            if not data.empty:
                self.feature_engineer = FeatureEngineer()
                self.feature_engineer.set_data(data)
                print(f"Loaded {len(data)} historical matches for feature calculation")
            else:
                print("Warning: No historical data found. Features may be limited.")
            
            return True
        except Exception as e:
            print(f"Error loading predictor: {e}")
            return False
    
    def predict(self, home_team_id: int, away_team_id: int, 
                league_id: int) -> Dict:
        """
        Predict match outcome
        
        Args:
            home_team_id: Home team ID
            away_team_id: Away team ID
            league_id: League ID
        
        Returns:
            Dict with prediction results
        """
        if self.model is None:
            raise ValueError("Model not loaded. Call load() first.")
        
        # Create features
        if self.feature_engineer:
            features = self.feature_engineer.create_features_for_prediction(
                home_team_id, away_team_id, league_id
            )
        else:
            # Default features if no historical data
            features = {col: 0 for col in FeatureEngineer.FEATURE_COLUMNS}
        
        # Create feature vector in correct order
        feature_vector = [features.get(col, 0) for col in FeatureEngineer.FEATURE_COLUMNS]
        X = np.array([feature_vector])
        
        # Predict
        prediction = self.model.predict(X)[0]
        probabilities = self.model.predict_proba(X)[0]
        
        # Calculate confidence
        confidence = max(probabilities) * 100
        
        result = {
            'prediction': self.label_codes[prediction],
            'prediction_name': self.label_names[prediction],
            'confidence': round(confidence, 2),
            'probabilities': {
                'home_win': round(probabilities[0] * 100, 2),
                'draw': round(probabilities[1] * 100, 2),
                'away_win': round(probabilities[2] * 100, 2)
            },
            'features_used': features
        }
        
        return result
    
    def predict_fixtures(self, fixtures: List[Dict]) -> List[Dict]:
        """
        Predict multiple fixtures
        
        Args:
            fixtures: List of fixture dicts with home/away team IDs
        
        Returns:
            List of predictions
        """
        predictions = []
        
        for fixture in fixtures:
            try:
                home_id = fixture.get('home_team_id')
                away_id = fixture.get('away_team_id')
                league_id = fixture.get('league_id')
                
                if home_id and away_id and league_id:
                    pred = self.predict(home_id, away_id, league_id)
                    pred['fixture'] = fixture
                    predictions.append(pred)
            except Exception as e:
                print(f"Error predicting fixture: {e}")
                continue
        
        return predictions
    
    def get_recommendation(self, prediction: Dict) -> str:
        """Generate betting recommendation based on prediction"""
        prob = prediction['probabilities']
        confidence = prediction['confidence']
        
        # High confidence threshold
        if confidence >= 60:
            if prob['home_win'] >= 60:
                return f"💰 STRONG: Home Win ({prob['home_win']}%)"
            elif prob['away_win'] >= 60:
                return f"💰 STRONG: Away Win ({prob['away_win']}%)"
        
        # Medium confidence
        if confidence >= 45:
            if prob['home_win'] > prob['away_win'] and prob['home_win'] > prob['draw']:
                return f"📊 LEAN: Home Win ({prob['home_win']}%)"
            elif prob['away_win'] > prob['home_win'] and prob['away_win'] > prob['draw']:
                return f"📊 LEAN: Away Win ({prob['away_win']}%)"
            else:
                return f"⚖️ RISKY: Draw possible ({prob['draw']}%)"
        
        return "❓ UNCERTAIN: No clear prediction"
    
    def analyze_value_bet(self, prediction: Dict, odds: Dict) -> Dict:
        """
        Analyze if there's value in the bet based on odds
        
        Args:
            prediction: Our prediction dict
            odds: Dict with 'home', 'draw', 'away' decimal odds
        
        Returns:
            Value analysis dict
        """
        prob = prediction['probabilities']
        
        analysis = {
            'home': {
                'our_prob': prob['home_win'],
                'implied_prob': (1 / odds.get('home', 1)) * 100 if odds.get('home') else 0,
                'value': False
            },
            'draw': {
                'our_prob': prob['draw'],
                'implied_prob': (1 / odds.get('draw', 1)) * 100 if odds.get('draw') else 0,
                'value': False
            },
            'away': {
                'our_prob': prob['away_win'],
                'implied_prob': (1 / odds.get('away', 1)) * 100 if odds.get('away') else 0,
                'value': False
            }
        }
        
        # Check for value (our probability > implied probability)
        for outcome in ['home', 'draw', 'away']:
            if analysis[outcome]['our_prob'] > analysis[outcome]['implied_prob'] + 5:
                analysis[outcome]['value'] = True
                analysis[outcome]['edge'] = analysis[outcome]['our_prob'] - analysis[outcome]['implied_prob']
        
        return analysis


# Singleton predictor
predictor = Predictor()


if __name__ == "__main__":
    # Test prediction
    pred = Predictor()
    if pred.load():
        # Example: Arsenal vs Chelsea in Premier League
        result = pred.predict(
            home_team_id=42,  # Arsenal
            away_team_id=49,  # Chelsea
            league_id=39
        )
        print("\nPrediction Result:")
        print(f"  Prediction: {result['prediction_name']}")
        print(f"  Confidence: {result['confidence']}%")
        print(f"  Probabilities:")
        print(f"    Home Win: {result['probabilities']['home_win']}%")
        print(f"    Draw: {result['probabilities']['draw']}%")
        print(f"    Away Win: {result['probabilities']['away_win']}%")

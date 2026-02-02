"""
Model Trainer Module
Trains and evaluates the ML prediction model
"""

import os
import sys
from typing import Dict
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
import joblib

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import Config
from ml.data_collector import DataCollector
from ml.feature_engine import FeatureEngineer


class ModelTrainer:
    """Trains and manages ML prediction models"""
    
    def __init__(self):
        self.model = None
        self.feature_columns = FeatureEngineer.FEATURE_COLUMNS
        self.models_dir = Config.MODELS_DIR
        os.makedirs(self.models_dir, exist_ok=True)
        
        # Label mapping
        self.label_names = {0: 'Home Win', 1: 'Draw', 2: 'Away Win'}
    
    def train(self, X: pd.DataFrame, y: pd.Series, 
              model_type: str = 'random_forest') -> Dict:
        """
        Train the prediction model
        
        Args:
            X: Feature DataFrame
            y: Labels Series
            model_type: 'random_forest' or 'gradient_boosting'
        
        Returns:
            Dict with training results
        """
        print(f"Training {model_type} model with {len(X)} samples...")
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )
        
        # Create model
        if model_type == 'gradient_boosting':
            self.model = GradientBoostingClassifier(
                n_estimators=100,
                max_depth=5,
                learning_rate=0.1,
                random_state=42
            )
        else:  # random_forest
            self.model = RandomForestClassifier(
                n_estimators=100,
                max_depth=10,
                min_samples_split=5,
                random_state=42,
                n_jobs=-1
            )
        
        # Train
        self.model.fit(X_train, y_train)
        
        # Evaluate
        y_pred = self.model.predict(X_test)
        accuracy = accuracy_score(y_test, y_pred)
        
        # Cross-validation
        cv_scores = cross_val_score(self.model, X, y, cv=5)
        
        # Feature importance
        importance = dict(zip(
            self.feature_columns,
            self.model.feature_importances_
        ))
        importance = dict(sorted(importance.items(), key=lambda x: x[1], reverse=True))
        
        results = {
            'accuracy': accuracy,
            'cv_mean': cv_scores.mean(),
            'cv_std': cv_scores.std(),
            'feature_importance': importance,
            'classification_report': classification_report(
                y_test, y_pred, 
                target_names=list(self.label_names.values())
            ),
            'confusion_matrix': confusion_matrix(y_test, y_pred).tolist()
        }
        
        print(f"\nTraining Results:")
        print(f"  Accuracy: {accuracy:.4f}")
        print(f"  CV Score: {cv_scores.mean():.4f} (+/- {cv_scores.std()*2:.4f})")
        print(f"\nTop 5 Important Features:")
        for i, (feat, imp) in enumerate(list(importance.items())[:5]):
            print(f"  {i+1}. {feat}: {imp:.4f}")
        
        return results
    
    def save_model(self, filename: str = "trained_model.pkl"):
        """Save the trained model"""
        if self.model is None:
            raise ValueError("No trained model to save")
        
        filepath = os.path.join(self.models_dir, filename)
        joblib.dump(self.model, filepath)
        print(f"Model saved to {filepath}")
        return filepath
    
    def load_model(self, filename: str = "trained_model.pkl"):
        """Load a trained model"""
        filepath = os.path.join(self.models_dir, filename)
        if os.path.exists(filepath):
            self.model = joblib.load(filepath)
            print(f"Model loaded from {filepath}")
            return True
        return False
    
    def get_model(self):
        """Get the current model"""
        return self.model


def train_full_pipeline(leagues: list = None, seasons: list = None):
    """
    Full training pipeline:
    1. Collect data
    2. Create features
    3. Train model
    4. Save model
    """
    print("=" * 50)
    print("STARTING FULL TRAINING PIPELINE")
    print("=" * 50)
    
    # Initialize
    collector = DataCollector()
    feature_eng = FeatureEngineer()
    trainer = ModelTrainer()
    
    # Check for existing data
    existing_data = collector.load_data()
    
    if existing_data.empty:
        print("\nNo existing data found. Collecting new data...")
        if leagues is None:
            leagues = ['PL']  # Premier League by default
        if seasons is None:
            seasons = [2023, 2024]
        
        all_data = []
        for league_id in leagues:
            df = collector.collect_multiple_seasons(league_id, seasons)
            if not df.empty:
                all_data.append(df)
        
        if all_data:
            matches_df = pd.concat(all_data, ignore_index=True)
            collector.save_data(matches_df)
        else:
            print("ERROR: Could not collect any data!")
            return None
    else:
        print(f"\nLoaded {len(existing_data)} existing matches")
        matches_df = existing_data
    
    # Create features
    print("\nCreating features...")
    feature_eng.set_data(matches_df)
    X, y, info = feature_eng.create_training_dataset()
    
    if X.empty:
        print("ERROR: Could not create training features!")
        return None
    
    # Save training data
    feature_eng.save_training_data(X, y, info)
    
    # Train model
    print("\nTraining model...")
    results = trainer.train(X, y)
    
    # Save model
    trainer.save_model()
    
    print("\n" + "=" * 50)
    print("TRAINING COMPLETE!")
    print("=" * 50)
    
    return results


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Train football prediction model')
    parser.add_argument('--evaluate', action='store_true', help='Only evaluate existing model')
    args = parser.parse_args()
    
    if args.evaluate:
        trainer = ModelTrainer()
        if trainer.load_model():
            print("Model loaded successfully!")
        else:
            print("No model found. Run training first.")
    else:
        results = train_full_pipeline()

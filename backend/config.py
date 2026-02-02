import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    """Application configuration"""
    
    # API Configuration
    RAPIDAPI_KEY = os.getenv('RAPIDAPI_KEY', '')
    RAPIDAPI_HOST = os.getenv('RAPIDAPI_HOST', 'api-football-v1.p.rapidapi.com')
    
    # Flask Configuration
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key')
    DEBUG = os.getenv('FLASK_DEBUG', '1') == '1'
    
    # Supported Leagues (using football-data.org codes)
    LEAGUES = {
        'premier_league': {'id': 'PL', 'name': 'Premier League', 'country': 'England'},
        'champions_league': {'id': 'CL', 'name': 'Champions League', 'country': 'Europe'},
        'bundesliga': {'id': 'BL1', 'name': 'Bundesliga', 'country': 'Germany'},
        'serie_a': {'id': 'SA', 'name': 'Serie A', 'country': 'Italy'},
        'ligue_1': {'id': 'FL1', 'name': 'Ligue 1', 'country': 'France'},
        'la_liga': {'id': 'PD', 'name': 'La Liga', 'country': 'Spain'},
        # 'super_lig': {'id': 'TR1', 'name': 'Süper Lig', 'country': 'Turkey'}, # Check free tier availability
    }
    
    # Current Season
    CURRENT_SEASON = 2025
    
    # Data paths
    DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')
    MODELS_DIR = os.path.join(os.path.dirname(__file__), 'models')

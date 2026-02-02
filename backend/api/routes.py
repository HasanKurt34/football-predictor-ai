"""
API Routes Module
Defines all REST API endpoints
"""

from flask import Blueprint, jsonify, request
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api.football_api import FootballAPI
from ml.predictor import Predictor
from ml.trainer import train_full_pipeline
from ml.data_collector import DataCollector
from config import Config

# Create blueprint
api_bp = Blueprint('api', __name__, url_prefix='/api')

# Initialize components
football_api = FootballAPI()
predictor = Predictor()

# Try to load model on startup
try:
    predictor.load()
except:
    print("Model not loaded - training may be required")


@api_bp.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'model_loaded': predictor.model is not None
    })


@api_bp.route('/leagues', methods=['GET'])
def get_leagues():
    """Get list of supported leagues"""
    leagues = [
        {
            'key': key,
            'id': info['id'],
            'name': info['name'],
            'country': info['country']
        }
        for key, info in Config.LEAGUES.items()
    ]
    return jsonify({'leagues': leagues})


@api_bp.route('/fixtures', methods=['GET'])
def get_fixtures():
    """
    Get fixtures for a league
    Query params: league_id, status (optional), limit (optional)
    """
    league_id = request.args.get('league_id', type=str)
    status = request.args.get('status', default=None)
    limit = request.args.get('limit', default=20, type=int)
    
    if not league_id:
        return jsonify({'error': 'league_id is required'}), 400
    
    fixtures = football_api.get_fixtures(league_id, Config.CURRENT_SEASON, status)
    
    # Format fixtures
    formatted = []
    for f in fixtures[:limit]:
        fixture_info = f.get('fixture', {})
        teams = f.get('teams', {})
        goals = f.get('goals', {})
        
        formatted.append({
            'id': fixture_info.get('id'),
            'date': fixture_info.get('date'),
            'status': fixture_info.get('status', {}).get('short'),
            'venue': fixture_info.get('venue', {}).get('name'),
            'home_team': {
                'id': teams.get('home', {}).get('id'),
                'name': teams.get('home', {}).get('name'),
                'logo': teams.get('home', {}).get('logo')
            },
            'away_team': {
                'id': teams.get('away', {}).get('id'),
                'name': teams.get('away', {}).get('name'),
                'logo': teams.get('away', {}).get('logo')
            },
            'goals': {
                'home': goals.get('home'),
                'away': goals.get('away')
            },
            'league_id': league_id
        })
    
    return jsonify({'fixtures': formatted})


@api_bp.route('/fixtures/upcoming', methods=['GET'])
def get_upcoming_fixtures():
    """Get upcoming fixtures for a league"""
    league_id = request.args.get('league_id', type=str)
    count = request.args.get('count', default=10, type=int)
    
    if not league_id:
        return jsonify({'error': 'league_id is required'}), 400
    
    fixtures = football_api.get_upcoming_fixtures(league_id, count)
    
    formatted = []
    for f in fixtures:
        fixture_info = f.get('fixture', {})
        teams = f.get('teams', {})
        
        formatted.append({
            'id': fixture_info.get('id'),
            'date': fixture_info.get('date'),
            'venue': fixture_info.get('venue', {}).get('name'),
            'home_team': {
                'id': teams.get('home', {}).get('id'),
                'name': teams.get('home', {}).get('name'),
                'logo': teams.get('home', {}).get('logo')
            },
            'away_team': {
                'id': teams.get('away', {}).get('id'),
                'name': teams.get('away', {}).get('name'),
                'logo': teams.get('away', {}).get('logo')
            },
            'league_id': league_id
        })
    
    return jsonify({'fixtures': formatted})


@api_bp.route('/standings', methods=['GET'])
def get_standings():
    """Get league standings"""
    league_id = request.args.get('league_id', type=str)
    
    if not league_id:
        return jsonify({'error': 'league_id is required'}), 400
    
    standings = football_api.get_standings(league_id, Config.CURRENT_SEASON)
    
    formatted = []
    for team in standings:
        formatted.append({
            'rank': team.get('rank'),
            'team': {
                'id': team.get('team', {}).get('id'),
                'name': team.get('team', {}).get('name'),
                'logo': team.get('team', {}).get('logo')
            },
            'points': team.get('points'),
            'played': team.get('all', {}).get('played'),
            'won': team.get('all', {}).get('win'),
            'draw': team.get('all', {}).get('draw'),
            'lost': team.get('all', {}).get('lose'),
            'goals_for': team.get('all', {}).get('goals', {}).get('for'),
            'goals_against': team.get('all', {}).get('goals', {}).get('against'),
            'goal_diff': team.get('goalsDiff'),
            'form': team.get('form')
        })
    
    return jsonify({'standings': formatted})


@api_bp.route('/h2h', methods=['GET'])
def get_head_to_head():
    """Get head-to-head history"""
    team1_id = request.args.get('team1_id', type=int)
    team2_id = request.args.get('team2_id', type=int)
    
    if not team1_id or not team2_id:
        return jsonify({'error': 'team1_id and team2_id are required'}), 400
    
    h2h = football_api.get_head_to_head(team1_id, team2_id)
    
    formatted = []
    for match in h2h:
        fixture_info = match.get('fixture', {})
        teams = match.get('teams', {})
        goals = match.get('goals', {})
        
        formatted.append({
            'date': fixture_info.get('date'),
            'home_team': teams.get('home', {}).get('name'),
            'away_team': teams.get('away', {}).get('name'),
            'score': f"{goals.get('home', 0)}-{goals.get('away', 0)}",
            'venue': fixture_info.get('venue', {}).get('name')
        })
    
    return jsonify({'matches': formatted})


@api_bp.route('/predict', methods=['POST'])
def predict_match():
    """
    Predict match outcome
    Body: {home_team_id, away_team_id, league_id}
    """
    data = request.get_json()
    
    if not data:
        return jsonify({'error': 'Request body is required'}), 400
    
    home_team_id = data.get('home_team_id')
    away_team_id = data.get('away_team_id')
    league_id = data.get('league_id')
    
    if not all([home_team_id, away_team_id, league_id]):
        return jsonify({'error': 'home_team_id, away_team_id, and league_id are required'}), 400
    
    if predictor.model is None:
        return jsonify({
            'error': 'Model not trained yet. Please train the model first.',
            'action_required': 'POST /api/train'
        }), 503
    
    try:
        prediction = predictor.predict(home_team_id, away_team_id, league_id)
        recommendation = predictor.get_recommendation(prediction)
        prediction['recommendation'] = recommendation
        return jsonify(prediction)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@api_bp.route('/predict/fixture/<int:fixture_id>', methods=['GET'])
def predict_fixture(fixture_id):
    """Predict outcome for a specific fixture"""
    # Get fixture details
    fixture = football_api.get_fixture_by_id(fixture_id)
    
    if not fixture:
        return jsonify({'error': 'Fixture not found'}), 404
    
    teams = fixture.get('teams', {})
    league = fixture.get('league', {})
    
    home_team_id = teams.get('home', {}).get('id')
    away_team_id = teams.get('away', {}).get('id')
    league_id = league.get('id')
    
    if predictor.model is None:
        return jsonify({
            'error': 'Model not trained yet',
            'action_required': 'POST /api/train'
        }), 503
    
    try:
        prediction = predictor.predict(home_team_id, away_team_id, league_id)
        recommendation = predictor.get_recommendation(prediction)
        
        return jsonify({
            'fixture': {
                'id': fixture_id,
                'date': fixture.get('fixture', {}).get('date'),
                'home_team': teams.get('home', {}).get('name'),
                'away_team': teams.get('away', {}).get('name'),
                'venue': fixture.get('fixture', {}).get('venue', {}).get('name')
            },
            'prediction': prediction,
            'recommendation': recommendation
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@api_bp.route('/train', methods=['POST'])
def train_model():
    """
    Train/retrain the prediction model
    Body (optional): {leagues: [list of league IDs], seasons: [list of seasons]}
    """
    data = request.get_json() or {}
    
    leagues = data.get('leagues', ['PL'])  # Default: Premier League
    seasons = data.get('seasons', [2023, 2024])
    
    try:
        results = train_full_pipeline(leagues, seasons)
        
        # Reload predictor with new model
        predictor.load()
        
        return jsonify({
            'status': 'success',
            'results': {
                'accuracy': results['accuracy'],
                'cv_score': results['cv_mean'],
                'feature_importance': dict(list(results['feature_importance'].items())[:5])
            }
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@api_bp.route('/model/status', methods=['GET'])
def model_status():
    """Get model status and info"""
    return jsonify({
        'model_loaded': predictor.model is not None,
        'has_historical_data': predictor.feature_engineer is not None,
        'supported_leagues': list(Config.LEAGUES.keys())
    })


@api_bp.route('/api-key', methods=['POST'])
def set_api_key():
    """Set the RapidAPI key"""
    data = request.get_json()
    
    if not data or 'api_key' not in data:
        return jsonify({'error': 'api_key is required'}), 400
    
    # Update the API key
    global football_api
    football_api = FootballAPI(api_key=data['api_key'])
    
    # Test the key
    try:
        test = football_api.get_standings('PL', 2024)
        return jsonify({
            'status': 'success',
            'message': 'API key set successfully'
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': 'Invalid API key'
        }), 400

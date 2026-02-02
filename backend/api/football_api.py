"""
Football-Data.org Integration Module
Handles all communication with the football-data.org API
"""

import requests
from typing import Dict, List, Optional
import time
from config import Config


class FootballAPI:
    """Client for football-data.org"""
    
    BASE_URL = "https://api.football-data.org/v4"
    
    def __init__(self, api_key: str = None):
        self.api_key = api_key or Config.RAPIDAPI_KEY  # We'll use the same env var name for simplicity
        self.headers = {
            "X-Auth-Token": self.api_key
        }
        self._request_count = 0
        self._last_request_time = 0
    
    def _make_request(self, endpoint: str, params: Dict = None) -> Dict:
        """Make a rate-limited request to the API"""
        # Rate limiting: 10 requests per minute for free tier
        current_time = time.time()
        if current_time - self._last_request_time < 6:
            time.sleep(6 - (current_time - self._last_request_time))
        
        url = f"{self.BASE_URL}/{endpoint}"
        
        try:
            response = requests.get(url, headers=self.headers, params=params)
            
            if response.status_code == 429:
                print("Rate limit reached. Waiting 60 seconds...")
                time.sleep(60)
                return self._make_request(endpoint, params)
                
            response.raise_for_status()
            
            self._last_request_time = time.time()
            self._request_count += 1
            return response.json()
        except requests.RequestException as e:
            print(f"API Error: {e}")
            try:
                if response.status_code == 403:
                    return {"error": "Restricted resource", "matches": []}
            except:
                pass
            return {"matches": [], "standings": []}
    
    def get_fixtures(self, league_code: str, season: int = None, status: str = None) -> List[Dict]:
        """Get fixtures for a league"""
        params = {}
        if season:
            params["season"] = season
        if status:
            params["status"] = status
            
        data = self._make_request(f"competitions/{league_code}/matches", params)
        return self._normalize_fixtures(data.get("matches", []))
    
    def get_upcoming_fixtures(self, league_code: str, next_count: int = 10) -> List[Dict]:
        """Get upcoming fixtures"""
        current_date = time.strftime("%Y-%m-%d")
        next_date = time.strftime("%Y-%m-%d", time.localtime(time.time() + 14*24*3600)) # Next 14 days
        
        params = {
            "dateFrom": current_date,
            "dateTo": next_date
        }
        
        data = self._make_request(f"competitions/{league_code}/matches", params)
        matches = data.get("matches", [])
        return self._normalize_fixtures(matches[:next_count])

    def get_standings(self, league_code: str, season: int = None) -> List[Dict]:
        """Get league standings"""
        params = {}
        if season:
            params["season"] = season
            
        data = self._make_request(f"competitions/{league_code}/standings", params)
        standings = data.get("standings", [])
        
        if not standings:
            return []
            
        # Extract total table (safely check for type)
        table = next((s for s in standings if s.get("type") == "TOTAL"), None)
        if not table:
            # If no TOTAL type, try the first standings entry
            table = standings[0] if standings else None
        if not table:
            return []
            
        return self._normalize_standings(table.get("table", []))

    def _normalize_fixtures(self, matches: List[Dict]) -> List[Dict]:
        """Convert football-data.org format to our internal format"""
        normalized = []
        for m in matches:
            try:
                # Convert status
                status_map = {
                    "SCHEDULED": "NS", "TIMED": "NS", "IN_PLAY": "LIVE", 
                    "PAUSED": "HT", "FINISHED": "FT", "POSTPONED": "PST"
                }
                
                # Safe access for score data
                score = m.get("score") or {}
                full_time = score.get("fullTime") or {}
                half_time = score.get("halfTime") or {}
                
                home_team = m.get("homeTeam") or {}
                away_team = m.get("awayTeam") or {}
                competition = m.get("competition") or {}
                
                normalized.append({
                    "fixture": {
                        "id": m.get("id"),
                        "date": m.get("utcDate"),
                        "status": {"short": status_map.get(m.get("status", ""), m.get("status", "NS"))},
                        "venue": {"name": "Stadium"}
                    },
                    "teams": {
                        "home": {"id": home_team.get("id"), "name": home_team.get("name"), "logo": home_team.get("crest")},
                        "away": {"id": away_team.get("id"), "name": away_team.get("name"), "logo": away_team.get("crest")}
                    },
                    "goals": {
                        "home": full_time.get("home"),
                        "away": full_time.get("away")
                    },
                    "score": {
                        "halftime": {
                            "home": half_time.get("home"),
                            "away": half_time.get("away")
                        }
                    },
                    "league": {"id": competition.get("code")}
                })
            except Exception as e:
                print(f"Error normalizing fixture: {e}")
                continue
        return normalized

    def _normalize_standings(self, table: List[Dict]) -> List[Dict]:
        """Convert standings to internal format"""
        normalized = []
        for t in table:
            normalized.append({
                "rank": t["position"],
                "team": {
                    "id": t["team"]["id"],
                    "name": t["team"]["name"],
                    "logo": t["team"]["crest"]
                },
                "points": t["points"],
                "goalsDiff": t["goalDifference"],
                "form": t.get("form", "").replace(",", ""),
                "all": {
                    "played": t["playedGames"],
                    "win": t["won"],
                    "draw": t["draw"],
                    "lose": t["lost"],
                    "goals": {
                        "for": t["goalsFor"],
                        "against": t["goalsAgainst"]
                    }
                }
            })
        return normalized
    
    # Adapter methods to match old interface
    def get_fixture_by_id(self, fixture_id: int):
        data = self._make_request(f"matches/{fixture_id}")
        if "id" in data:
            return self._normalize_fixtures([data])[0]
        return None

    def get_head_to_head(self, team1_id: int, team2_id: int, last: int = 10):
        # Specific H2H endpoint might not be available in free tier
        # We'll return empty list for now or mock it
        return []

# Singleton instance
football_api = FootballAPI()

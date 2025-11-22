import requests
from flask import current_app
from typing import Dict, Any, Optional
import logging
import json

logger = logging.getLogger(__name__)

class BolnaClient:
    def __init__(self):
        self.api_key = current_app.config['BOLNA_API_KEY']
        self.agent_id = current_app.config['BOLNA_AGENT_ID'] 
        self.base_url = current_app.config['BOLNA_BASE_URL']
        self.headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        }
    
    def make_call(self, phone_number: str, candidate_data: Dict[str, Any]) -> Dict[str, Any]:
        """Make real recruitment call via Bolna API"""
        # Ensure phone number is a string and properly formatted
        phone_str = str(phone_number).strip()
        
        # Format phone number for Bolna API (ensure it starts with + and country code)
        if not phone_str.startswith('+'):
            if phone_str.startswith('91'):
                phone_str = '+' + phone_str
            elif phone_str.startswith('0'):
                phone_str = '+91' + phone_str[1:]
            else:
                phone_str = '+91' + phone_str
        
        payload = {
            "agent_id": self.agent_id,
            "recipient_phone_number": phone_str,
            "user_data": {
                "candidate_name": candidate_data.get('name', 'Candidate'),
                "role_interest": candidate_data.get('role_interest', 'telesales'),
                "language_pref": candidate_data.get('language_pref', 'hi'),
                "city": candidate_data.get('city', 'Mumbai'),
                "conversation_starter": f"नमस्ते {candidate_data.get('name', '')}! मैं {candidate_data.get('role_interest', 'job')} position के लिए कॉल कर रहा हूं।"
            },
            "webhook_url": f"{current_app.config.get('BASE_URL', 'http://localhost:8000')}/api/v1/webhooks/bolna/status"
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/call",
                json=payload,
                headers=self.headers,
                timeout=30
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                raise Exception(f"Bolna API Error: {response.status_code} - {response.text}")
                
        except Exception as e:
            logger.error(f"Bolna API call failed: {str(e)}")
            raise Exception(f"Call failed: {str(e)}")
    
    def get_execution(self, execution_id: str) -> Dict[str, Any]:
        """Get call execution details and transcript"""
        try:
            response = requests.get(
                f"{self.base_url}/executions/{execution_id}",
                headers=self.headers,
                timeout=30
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"Bolna execution fetch failed: {str(e)}")
            raise Exception(f"Failed to fetch execution details: {str(e)}")
    
    def get_transcript(self, execution_id: str) -> str:
        """Extract transcript from execution - tries multiple possible fields"""
        try:
            execution = self.get_execution(execution_id)
            
            # Try different possible transcript fields from Bolna API
            transcript = (
                execution.get('transcript') or
                execution.get('transcript_text') or
                execution.get('conversation_transcript') or
                execution.get('full_transcript') or
                (execution.get('data', {}).get('transcript') if isinstance(execution.get('data'), dict) else None) or
                ''
            )
            
            # If transcript is a list/array, join it
            if isinstance(transcript, list):
                transcript = '\n'.join(str(item) for item in transcript)
            
            return str(transcript) if transcript else ""
        except Exception as e:
            logger.error(f"Failed to get transcript: {str(e)}")
            return ""
    
    def get_transcript_data(self, execution_id: str) -> Dict[str, Any]:
        """Get full transcript data including metadata"""
        try:
            execution = self.get_execution(execution_id)
            transcript_text = self.get_transcript(execution_id)
            
            return {
                'transcript': transcript_text,
                'transcript_url': execution.get('transcript_url') or execution.get('transcript_download_url'),
                'recording_url': execution.get('recording_url') or execution.get('recording_download_url'),
                'duration': execution.get('duration') or execution.get('duration_seconds'),
                'status': execution.get('status'),
                'execution_id': execution_id,
                'full_response': execution  # Include full response for debugging
            }
        except Exception as e:
            logger.error(f"Failed to get transcript data: {str(e)}")
            return {
                'transcript': '',
                'transcript_url': None,
                'recording_url': None,
                'duration': None,
                'status': 'error',
                'error': str(e)
            }
    
    def get_call_status(self, execution_id: str) -> Dict[str, Any]:
        """Get call status and transcript"""
        try:
            response = requests.get(
                f"{self.base_url}/executions/{execution_id}",
                headers=self.headers
            )
            return response.json() if response.status_code == 200 else {}
        except:
            return {}

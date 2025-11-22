import requests
from flask import current_app
from typing import Dict, Any, Optional
import logging
import json

logger = logging.getLogger(__name__)

class WhatsAppClient:
    def __init__(self):
        self.api_key = current_app.config['AI_SENSY_API_KEY']
        self.base_url = current_app.config['AI_SENSY_BASE_URL']
        self.template_id = current_app.config['AI_SENSY_TEMPLATE_ID']
        self.headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        }
    
    def send_interview_selection_message(self, phone_number: str, candidate_data: Dict[str, Any]) -> Dict[str, Any]:
        """Send WhatsApp message to candidate about interview selection"""
        # Ensure phone number is a string and properly formatted
        phone_str = str(phone_number).strip()
        
        # Format phone number for WhatsApp API (ensure it starts with country code without +)
        if phone_str.startswith('+'):
            phone_str = phone_str[1:]
        elif phone_str.startswith('91'):
            pass  # Already has country code
        elif phone_str.startswith('0'):
            phone_str = '91' + phone_str[1:]
        else:
            phone_str = '91' + phone_str
        
        # Create personalized message
        candidate_name = candidate_data.get('name', 'Candidate')
        role_interest = candidate_data.get('role_interest', 'position')
        city = candidate_data.get('city', 'Mumbai')
        
        # Message template for interview selection
        message_text = f"""🎉 Congratulations {candidate_name}!

You have been selected for an interview for the {role_interest} position in {city}.

📅 We will contact you soon to schedule your interview.

Thank you for your interest in joining our team!

Best regards,
HR Team"""

        # Use the correct AI Sensy API format from documentation
        # The selection_confirmation template doesn't need parameters
        payload = {
            "apiKey": self.api_key,
            "campaignName": "selection_confirmation",
            "destination": phone_str,
            "userName": "HR Team",
            "source": "Recruitment Bot",
            "templateParams": []
        }
        
        try:
            # Use the correct AI Sensy API endpoint from documentation
            endpoint = "https://backend.aisensy.com/campaign/t1/api/v2"
            
            logger.info(f"Using AI Sensy endpoint: {endpoint}")
            response = requests.post(
                endpoint,
                json=payload,
                headers=self.headers,
                timeout=30
            )
            
            logger.info(f"WhatsApp API Response: {response.status_code}")
            logger.info(f"WhatsApp API Response Text: {response.text[:500]}")
            
            if response.status_code == 200:
                try:
                    result = response.json()
                    logger.info(f"WhatsApp message sent successfully to {phone_number}")
                    return {
                        'success': True,
                        'message_id': result.get('submitted_message_id', 'unknown'),
                        'status': 'sent',
                        'phone_number': phone_number,
                        'candidate_name': candidate_name
                    }
                except ValueError as e:
                    logger.error(f"Failed to parse JSON response: {e}")
                    logger.error(f"Response text: {response.text}")
                    raise Exception(f"Invalid JSON response from WhatsApp API: {response.text[:200]}")
            else:
                error_msg = f"WhatsApp API Error: {response.status_code} - {response.text}"
                logger.error(error_msg)
                raise Exception(error_msg)
                
        except Exception as e:
            logger.error(f"WhatsApp API call failed: {str(e)}")
            raise Exception(f"WhatsApp message failed: {str(e)}")
    
    def send_custom_message(self, phone_number: str, message: str, candidate_name: str = "Candidate") -> Dict[str, Any]:
        """Send custom WhatsApp message"""
        # Format phone number
        phone_str = str(phone_number).strip()
        if phone_str.startswith('+'):
            phone_str = phone_str[1:]
        elif phone_str.startswith('91'):
            pass
        elif phone_str.startswith('0'):
            phone_str = '91' + phone_str[1:]
        else:
            phone_str = '91' + phone_str
        
        payload = {
            "campaignName": "Custom Message",
            "destination": phone_str,
            "userName": "HR Team",
            "templateParams": [candidate_name],
            "media": {
                "type": "TEXT",
                "caption": message
            },
            "source": "Recruitment Bot"
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/campaign/send",
                json=payload,
                headers=self.headers,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                return {
                    'success': True,
                    'message_id': result.get('id', 'unknown'),
                    'status': 'sent',
                    'phone_number': phone_number,
                    'candidate_name': candidate_name
                }
            else:
                raise Exception(f"WhatsApp API Error: {response.status_code} - {response.text}")
                
        except Exception as e:
            logger.error(f"WhatsApp custom message failed: {str(e)}")
            raise Exception(f"WhatsApp message failed: {str(e)}")
    
    def get_message_status(self, message_id: str) -> Dict[str, Any]:
        """Get WhatsApp message delivery status"""
        try:
            response = requests.get(
                f"{self.base_url}/campaign/status/{message_id}",
                headers=self.headers,
                timeout=30
            )
            if response.status_code == 200:
                return response.json()
            else:
                return {'status': 'unknown', 'error': response.text}
        except Exception as e:
            logger.error(f"Failed to get WhatsApp message status: {str(e)}")
            return {'status': 'error', 'error': str(e)}

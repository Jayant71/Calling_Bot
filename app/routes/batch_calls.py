from flask import Blueprint, jsonify, request, current_app
from ..utils.excel_database import ExcelDatabase
from ..services.bolna_client import BolnaClient
from ..services.whatsapp_client import WhatsAppClient
from uuid import uuid4
import os
import logging

logger = logging.getLogger(__name__)
bp = Blueprint('batch_calls', __name__)

# Initialize Excel database
excel_db = ExcelDatabase()

@bp.route('/excel_stats', methods=['GET'])
def get_excel_stats():
    """Get Excel database statistics"""
    try:
        stats = excel_db.get_stats()
        return jsonify({
            'success': True,
            'data': stats,
            'excel_file': 'data/recruitment_data.xlsx',
            'sheets': [
                'Candidates',
                'Calls', 
                'Screenings',
                'Interviews'
            ]
        })
    except Exception as e:
        logger.error(f"Excel stats error: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e),
            'data': {
                'candidates': {'total': 0, 'pending': 0, 'called': 0, 'qualified': 0},
                'calls': {'total': 0, 'today': 0, 'successful': 0, 'qualified': 0},
                'interviews': {'scheduled': 0}
            }
        }), 500

@bp.route('/add_sample', methods=['POST'])
def add_sample_candidates():
    """Add sample candidates to Excel"""
    try:
        sample_candidates = [
            {
                'name': 'Rahul Sharma',
                'phone': '+919876543210',
                'email': 'rahul@test.com',
                'city': 'Mumbai',
                'language_pref': 'hi',
                'role_interest': 'telesales',
                'priority': 'high'
            },
            {
                'name': 'Priya Singh', 
                'phone': '+919876543211',
                'email': 'priya@test.com',
                'city': 'Delhi',
                'language_pref': 'en',
                'role_interest': 'business_development',
                'priority': 'medium'
            },
            {
                'name': 'Amit Kumar',
                'phone': '+919876543212', 
                'email': 'amit@test.com',
                'city': 'Bangalore',
                'language_pref': 'hi',
                'role_interest': 'telesales',
                'priority': 'high'
            }
        ]
        
        added_candidates = []
        for candidate_data in sample_candidates:
            candidate_id = excel_db.add_candidate(candidate_data)
            added_candidates.append({
                'id': candidate_id,
                'name': candidate_data['name'],
                'phone': candidate_data['phone']
            })
        
        return jsonify({
            'success': True,
            'message': f'Added {len(added_candidates)} sample candidates',
            'candidates': added_candidates
        })
        
    except Exception as e:
        logger.error(f"Add sample error: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@bp.route('/start_batch', methods=['POST'])
def start_batch_calling():
    """Start batch calling (placeholder)"""
    return jsonify({
        'message': 'Batch calling feature coming soon!',
        'status': 'placeholder',
        'note': 'Will integrate with Bolna API'
    })

@bp.route('/health', methods=['GET'])
def batch_health():
    """Health check for batch operations"""
    return jsonify({
        'status': 'healthy',
        'service': 'batch_calls_excel',
        'database': 'Excel file',
        'endpoints': ['excel_stats', 'call_candidate', 'call_from_excel', 'add_sample', 'health']
    })

@bp.route('/call_candidate', methods=['POST'])
def call_single_candidate():
    """Make a call to a single candidate with Excel logging"""
    data = request.get_json()
    phone_number = data.get('phone_number')
    
    if not phone_number:
        return jsonify({'error': 'phone_number required'}), 400
    
    try:
        # Get or create candidate
        candidate_id = data.get('candidate_id')
        if not candidate_id:
            candidate_id = excel_db.add_candidate({
                'name': data.get('name', 'Candidate'),
                'phone': phone_number,
                'email': data.get('email', ''),
                'city': data.get('city', 'Mumbai'),
                'language_pref': data.get('language_pref', 'hi'),
                'role_interest': data.get('role_interest', 'telesales')
            })
        
        # Make the call via Bolna
        bolna_client = BolnaClient()
        candidate_data = {
            'name': data.get('name', 'Candidate'),
            'role_interest': data.get('role_interest', 'telesales'),
            'language_pref': data.get('language_pref', 'hi'),
            'city': data.get('city', 'Mumbai')
        }
        
        result = bolna_client.make_call(phone_number, candidate_data)
        
        # Save call to Excel
        call_id = excel_db.add_call({
            'candidate_id': candidate_id,
            'phone_number': phone_number,
            'direction': 'outbound',
            'status': 'ongoing',
            'bolna_execution_id': result.get('execution_id'),
            'outcome': 'pending'
        })
        
        # Update candidate status
        excel_db.update_candidate_status(candidate_id, 'called')
        
        return jsonify({
            'success': True,
            'call_id': call_id,
            'candidate_id': candidate_id,
            'execution_id': result.get('execution_id'),
            'message': f'Call initiated to {phone_number}',
            'phone_number': phone_number
        })
        
    except Exception as e:
        logger.error(f"Single call error: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@bp.route('/call_from_excel', methods=['POST'])
def call_candidates_from_excel():
    """Start calling pending candidates from Excel"""
    data = request.get_json()
    limit = data.get('limit', 5)
    
    try:
        # Get pending candidates
        pending_candidates = excel_db.get_pending_candidates(limit)
        
        if not pending_candidates:
            return jsonify({
                'success': True,
                'message': 'No pending candidates to call',
                'candidates_called': 0
            })
        
        bolna_client = BolnaClient()
        results = []
        
        for candidate in pending_candidates:
            try:
                # Make the call
                result = bolna_client.make_call(candidate['phone'], {
                    'name': candidate['name'],
                    'role_interest': candidate['role_interest'],
                    'language_pref': candidate['language_pref'],
                    'city': candidate['city']
                })
                
                # Log the call
                call_id = excel_db.add_call({
                    'candidate_id': candidate['id'],
                    'phone_number': candidate['phone'],
                    'direction': 'outbound',
                    'status': 'ongoing',
                    'bolna_execution_id': result.get('execution_id')
                })
                
                # Update candidate status
                excel_db.update_candidate_status(candidate['id'], 'called')
                
                results.append({
                    'name': candidate['name'],
                    'phone': candidate['phone'],
                    'call_id': call_id,
                    'execution_id': result.get('execution_id'),
                    'status': 'success'
                })
                
            except Exception as e:
                results.append({
                    'name': candidate.get('name', 'Unknown'),
                    'phone': candidate.get('phone', 'Unknown'),
                    'error': str(e),
                    'status': 'failed'
                })
        
        successful_calls = len([r for r in results if r['status'] == 'success'])
        
        return jsonify({
            'success': True,
            'candidates_called': successful_calls,
            'results': results,
            'message': f'Called {successful_calls} out of {len(results)} candidates'
        })
        
    except Exception as e:
        logger.error(f"Excel calling error: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@bp.route('/send_whatsapp', methods=['POST'])
def send_whatsapp_message():
    """Send WhatsApp message to candidate about interview selection"""
    data = request.get_json()
    phone_number = data.get('phone_number')
    candidate_id = data.get('candidate_id')
    
    if not phone_number:
        return jsonify({'error': 'phone_number required'}), 400
    
    try:
        # Get candidate data from Excel database
        candidate_data = {}
        if candidate_id:
            candidate = excel_db.get_candidate_by_id(candidate_id)
            if candidate:
                candidate_data = {
                    'name': candidate.get('name', 'Candidate'),
                    'role_interest': candidate.get('role_interest', 'position'),
                    'city': candidate.get('city', 'Mumbai'),
                    'language_pref': candidate.get('language_pref', 'hi')
                }
        
        # If no candidate_id or candidate not found, use provided data
        if not candidate_data:
            candidate_data = {
                'name': data.get('name', 'Candidate'),
                'role_interest': data.get('role_interest', 'position'),
                'city': data.get('city', 'Mumbai'),
                'language_pref': data.get('language_pref', 'hi')
            }
        
        # Send WhatsApp message
        whatsapp_client = WhatsAppClient()
        result = whatsapp_client.send_interview_selection_message(phone_number, candidate_data)
        
        # Log the WhatsApp message in Excel (optional)
        if candidate_id:
            try:
                excel_db.add_whatsapp_message({
                    'candidate_id': candidate_id,
                    'phone_number': phone_number,
                    'message_type': 'interview_selection',
                    'status': 'sent',
                    'message_id': result.get('message_id'),
                    'content': f"Interview selection message sent to {candidate_data['name']}"
                })
            except Exception as log_error:
                logger.warning(f"Failed to log WhatsApp message: {str(log_error)}")
        
        return jsonify({
            'success': True,
            'message_id': result.get('message_id'),
            'candidate_name': candidate_data['name'],
            'phone_number': phone_number,
            'status': 'sent',
            'message': f'WhatsApp message sent to {candidate_data["name"]}'
        })
        
    except Exception as e:
        logger.error(f"WhatsApp message error: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@bp.route('/send_custom_whatsapp', methods=['POST'])
def send_custom_whatsapp_message():
    """Send custom WhatsApp message to candidate"""
    data = request.get_json()
    phone_number = data.get('phone_number')
    message = data.get('message')
    candidate_name = data.get('candidate_name', 'Candidate')
    
    if not phone_number or not message:
        return jsonify({'error': 'phone_number and message required'}), 400
    
    try:
        whatsapp_client = WhatsAppClient()
        result = whatsapp_client.send_custom_message(phone_number, message, candidate_name)
        
        return jsonify({
            'success': True,
            'message_id': result.get('message_id'),
            'candidate_name': candidate_name,
            'phone_number': phone_number,
            'status': 'sent',
            'message': f'Custom WhatsApp message sent to {candidate_name}'
        })
        
    except Exception as e:
        logger.error(f"Custom WhatsApp message error: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
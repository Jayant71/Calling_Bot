from flask import Blueprint, request, jsonify, render_template
from ..utils.excel_database import ExcelDatabase
from ..services.bolna_client import BolnaClient
from uuid import uuid4
import pandas as pd
import os

bp = Blueprint('dashboard', __name__)
excel_db = ExcelDatabase()

def clean_value(value):
    """Clean NaN values from pandas/Excel data for JSON serialization"""
    import pandas as pd
    if pd.isna(value) or value == 'NaN' or str(value).lower() == 'nan':
        return None
    return value

@bp.route('/')
def dashboard():
    """Serve the main dashboard"""
    return render_template('dashboard.html')

@bp.route('/candidates')
def get_candidates():
    """Get all candidates for dashboard"""
    try:
        # Read candidates from Excel
        candidates = excel_db.get_all_candidates()
        
        # Get stats
        stats = excel_db.get_stats()
        
        return jsonify({
            'success': True,
            'candidates': candidates,
            'stats': stats['candidates']
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/call', methods=['POST'])
def make_single_call():
    """Make a call from dashboard - one click calling"""
    data = request.get_json()
    
    try:
        # Initialize Bolna client
        bolna_client = BolnaClient()
        
        # Ensure phone number is a string
        phone_number = str(data.get('phone_number', '')).strip()
        
        # Prepare candidate data
        candidate_data = {
            'name': data.get('name', 'Candidate'),
            'role_interest': data.get('role_interest', 'telesales'),
            'language_pref': data.get('language_pref', 'hi'),
            'city': data.get('city', 'Mumbai')
        }
        
        # Make the call
        result = bolna_client.make_call(phone_number, candidate_data)
        
        # Update candidate status in Excel
        if 'candidate_id' in data:
            excel_db.update_candidate_status(data['candidate_id'], 'called')
        
        # Log the call
        call_id = excel_db.add_call({
            'candidate_id': data.get('candidate_id', str(uuid4())),
            'phone_number': data['phone_number'],
            'direction': 'outbound',
            'status': 'ongoing',
            'bolna_execution_id': result.get('execution_id'),
            'outcome': 'pending'
        })
        
        return jsonify({
            'success': True,
            'execution_id': result.get('execution_id'),
            'call_id': call_id,
            'phone_number': phone_number,
            'candidate_name': candidate_data['name'],
            'message': f'Call initiated to {phone_number}'
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@bp.route('/batch-call', methods=['POST'])
def start_batch_calling():
    """Start batch calling from dashboard"""
    data = request.get_json()
    limit = data.get('limit', 5)
    
    try:
        # Get pending candidates
        candidates = excel_db.get_all_candidates()
        pending_candidates = [c for c in candidates if c.get('status') == 'pending']
        
        # Limit the number of calls
        candidates_to_call = pending_candidates[:limit]
        
        if not candidates_to_call:
            return jsonify({
                'success': False,
                'message': 'No pending candidates found'
            })
            
        # Start calls (this would ideally be async)
        results = []
        bolna_client = BolnaClient()
        
        for candidate in candidates_to_call:
            try:
                # Prepare candidate data
                candidate_data = {
                    'name': candidate.get('name', 'Candidate'),
                    'role_interest': candidate.get('role_interest', 'telesales'),
                    'language_pref': candidate.get('language_pref', 'hi'),
                    'city': candidate.get('city', 'Mumbai')
                }
                
                # Make call
                result = bolna_client.make_call(candidate.get('phone'), candidate_data)
                
                # Update status
                excel_db.update_candidate_status(candidate['id'], 'called')
                
                # Log call
                excel_db.add_call({
                    'candidate_id': candidate['id'],
                    'phone_number': candidate['phone'],
                    'direction': 'outbound',
                    'status': 'ongoing',
                    'bolna_execution_id': result.get('execution_id'),
                    'outcome': 'pending'
                })
                
                results.append({
                    'candidate_id': candidate['id'],
                    'status': 'initiated',
                    'execution_id': result.get('execution_id')
                })
                
            except Exception as e:
                results.append({
                    'candidate_id': candidate['id'],
                    'status': 'failed',
                    'error': str(e)
                })
        
        return jsonify({
            'success': True,
            'message': f'Initiated {len(results)} calls',
            'results': results
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@bp.route('/add-samples', methods=['POST'])
def add_sample_candidates():
    """Add sample candidates for testing"""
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
            },
            {
                'name': 'Sneha Patel',
                'phone': '+919876543213',
                'email': 'sneha@test.com',
                'city': 'Pune',
                'language_pref': 'hi',
                'role_interest': 'customer_service',
                'priority': 'medium'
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
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@bp.route('/calls/<candidate_id>')
def get_candidate_calls(candidate_id):
    """Get all calls with transcripts for a candidate - uses Excel database and Bolna API"""
    try:
        # Find candidate in Excel database
        candidates = excel_db.get_all_candidates()
        candidate = next((c for c in candidates if c.get('id') == candidate_id), None)
        
        if not candidate:
            return jsonify({
                'success': False,
                'error': f'Candidate not found with ID: {candidate_id}'
            }), 404
        
        # Get calls from Excel database
        all_calls = excel_db.get_all_calls()
        candidate_calls = [call for call in all_calls if call.get('candidate_id') == candidate_id]
        
        # Sort by started_at descending
        candidate_calls.sort(key=lambda x: x.get('started_at', ''), reverse=True)
        
        calls_data = []
        bolna_client = BolnaClient()
        
        for call in candidate_calls:
            # Get transcript from Bolna API if we have execution_id
            transcript_data = None
            execution_id = call.get('bolna_execution_id', '')
            
            if execution_id:
                # Fetch transcript from Bolna API
                try:
                    transcript_text = bolna_client.get_transcript(execution_id)
                    transcript_info = bolna_client.get_transcript_data(execution_id)
                    
                    if transcript_text:
                        transcript_data = {
                            "text": transcript_text,
                            "source": "bolna_api"
                        }
                        # Also get additional info from transcript_data
                        if transcript_info.get('recording_url'):
                            call['recording_url'] = transcript_info.get('recording_url')
                        if transcript_info.get('transcript_url'):
                            call['transcript_url'] = transcript_info.get('transcript_url')
                        if transcript_info.get('duration'):
                            call['duration_sec'] = int(transcript_info.get('duration', 0))
                        # Update call status from Bolna if available
                        if transcript_info.get('status'):
                            call['status'] = transcript_info.get('status')
                except Exception as e:
                    # If transcript fetch fails, continue without it
                    pass
            
            # Also check if transcript is already stored in Excel call record
            if not transcript_data and call.get('transcript'):
                transcript_data = {
                    "text": call.get('transcript', ''),
                    "source": "excel_database"
                }
            
            calls_data.append({
                "id": call.get('id', ''),
                "status": clean_value(call.get('status')) or 'unknown',
                "started_at": clean_value(call.get('started_at')),
                "ended_at": clean_value(call.get('ended_at')),
                "duration_sec": clean_value(call.get('duration_sec')) or 0,
                "outcome": clean_value(call.get('outcome')) or 'none',
                "recording_url": clean_value(call.get('recording_url')),
                "transcript_url": clean_value(call.get('transcript_url')),
                "bolna_execution_id": execution_id,
                "transcript": transcript_data
            })
        
        return jsonify({
            'success': True,
            'candidate_id': candidate_id,
            'candidate_name': candidate.get('name', 'Unknown'),
            'phone_number': candidate.get('phone', ''),
            'calls': calls_data,
            'total_calls': len(calls_data)
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@bp.route('/calls-by-phone/<phone_number>')
def get_calls_by_phone(phone_number):
    """Get all calls with transcripts for a phone number - uses Excel database and Bolna API"""
    try:
        # Normalize phone number (remove + and spaces)
        normalized_phone = phone_number.replace('+', '').replace(' ', '').replace('-', '')
        
        # Get calls from Excel database by phone number
        all_calls = excel_db.get_all_calls()
        phone_calls = []
        
        for call in all_calls:
            call_phone = str(call.get('phone_number', '')).replace('+', '').replace(' ', '').replace('-', '')
            if call_phone.endswith(normalized_phone) or normalized_phone.endswith(call_phone):
                phone_calls.append(call)
        
        # Sort by started_at descending
        phone_calls.sort(key=lambda x: x.get('started_at', ''), reverse=True)
        
        calls_data = []
        bolna_client = BolnaClient()
        
        for call in phone_calls:
            # Get transcript from Bolna API if we have execution_id
            transcript_data = None
            execution_id = call.get('bolna_execution_id', '')
            
            if execution_id:
                # Fetch transcript from Bolna API
                try:
                    transcript_text = bolna_client.get_transcript(execution_id)
                    transcript_info = bolna_client.get_transcript_data(execution_id)
                    
                    if transcript_text:
                        transcript_data = {
                            "text": transcript_text,
                            "source": "bolna_api"
                        }
                        # Also get additional info from transcript_data
                        if transcript_info.get('recording_url'):
                            call['recording_url'] = transcript_info.get('recording_url')
                        if transcript_info.get('transcript_url'):
                            call['transcript_url'] = transcript_info.get('transcript_url')
                        if transcript_info.get('duration'):
                            call['duration_sec'] = int(transcript_info.get('duration', 0))
                        if transcript_info.get('status'):
                            call['status'] = transcript_info.get('status')
                except Exception as e:
                    # If transcript fetch fails, continue without it
                    pass
            
            # Also check if transcript is already stored in Excel call record
            if not transcript_data and call.get('transcript'):
                transcript_data = {
                    "text": call.get('transcript', ''),
                    "source": "excel_database"
                }
            
            calls_data.append({
                "id": call.get('id', ''),
                "status": clean_value(call.get('status')) or 'unknown',
                "started_at": clean_value(call.get('started_at')),
                "ended_at": clean_value(call.get('ended_at')),
                "duration_sec": clean_value(call.get('duration_sec')) or 0,
                "outcome": clean_value(call.get('outcome')) or 'none',
                "recording_url": clean_value(call.get('recording_url')),
                "transcript_url": clean_value(call.get('transcript_url')),
                "bolna_execution_id": execution_id,
                "transcript": transcript_data
            })
        
        return jsonify({
            'success': True,
            'phone_number': phone_number,
            'calls': calls_data,
            'total_calls': len(calls_data)
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@bp.route('/call/<call_id>/transcript')
def get_call_transcript(call_id):
    """Get transcript for a specific call - uses Excel database and Bolna API"""
    try:
        # Get call from Excel database
        all_calls = excel_db.get_all_calls()
        call = next((c for c in all_calls if c.get('id') == call_id), None)
        
        if not call:
            return jsonify({
                'success': False,
                'error': 'Call not found'
            }), 404
        
        # Get transcript
        transcript_data = None
        execution_id = call.get('bolna_execution_id', '')
        
        # First check if transcript is stored in Excel
        if clean_value(call.get('transcript')):
            transcript_data = {
                "text": clean_value(call.get('transcript')),
                "source": "excel_database"
            }
        elif execution_id:
            # Fetch from Bolna API
            try:
                bolna_client = BolnaClient()
                transcript_text = bolna_client.get_transcript(execution_id)
                transcript_info = bolna_client.get_transcript_data(execution_id)
                
                if transcript_text or transcript_info.get('transcript_url'):
                    transcript_data = {
                        "text": transcript_text,
                        "transcript_url": transcript_info.get('transcript_url'),
                        "recording_url": transcript_info.get('recording_url'),
                        "source": "bolna_api"
                    }
            except Exception as e:
                return jsonify({
                    'success': False,
                    'error': f'Failed to fetch transcript from Bolna API: {str(e)}'
                }), 500
        
        if not transcript_data:
            return jsonify({
                'success': False,
                'error': 'Transcript not available yet. The call may still be in progress.'
            }), 404
        
        return jsonify({
            'success': True,
            'call_id': call_id,
            'transcript': transcript_data
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@bp.route('/all-calls')
def get_all_calls_history():
    """Get all calls history"""
    try:
        calls = excel_db.get_all_calls()
        # Sort by started_at desc
        calls.sort(key=lambda x: x.get('started_at', ''), reverse=True)
        
        # Enrich with candidate names if possible
        candidates = {c['id']: c for c in excel_db.get_all_candidates()}
        
        enriched_calls = []
        for call in calls:
            candidate = candidates.get(call.get('candidate_id'))
            
            # Create a new dict with cleaned values
            call_data = {k: clean_value(v) for k, v in call.items()}
            
            if candidate:
                call_data['candidate_name'] = candidate.get('name', 'Unknown')
                call_data['candidate_role'] = candidate.get('role_interest', '')
            enriched_calls.append(call_data)
            
        return jsonify({
            'success': True,
            'calls': enriched_calls
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@bp.route('/debug')
def debug_info():
    """Debug endpoint to check Excel database status"""
    try:
        candidates = excel_db.get_all_candidates()
        calls = excel_db.get_all_calls()
        
        return jsonify({
            'success': True,
            'excel_file_exists': os.path.exists(excel_db.excel_file),
            'excel_file_path': excel_db.excel_file,
            'total_candidates': len(candidates),
            'total_calls': len(calls),
            'sample_candidate': candidates[0] if candidates else None,
            'sample_call': calls[0] if calls else None
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@bp.route('/upload', methods=['POST'])
def upload_candidates():
    """Upload candidates from CSV or Excel"""
    if 'file' not in request.files:
        return jsonify({'success': False, 'error': 'No file part'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'success': False, 'error': 'No selected file'}), 400
    
    if file:
        try:
            # Read file
            if file.filename.endswith('.csv'):
                df = pd.read_csv(file)
            elif file.filename.endswith(('.xls', '.xlsx')):
                df = pd.read_excel(file)
            else:
                return jsonify({'success': False, 'error': 'Invalid file format. Please upload .csv or .xlsx'}), 400
            
            # Process candidates
            added_count = 0
            errors = []
            
            for index, row in df.iterrows():
                try:
                    # Basic validation
                    phone = str(row.get('phone', '') or row.get('Phone', '') or row.get('Mobile', '')).strip()
                    if not phone or phone.lower() == 'nan':
                        continue
                        
                    candidate_data = {
                        'name': row.get('name', '') or row.get('Name', 'Candidate'),
                        'phone': phone,
                        'email': row.get('email', '') or row.get('Email', ''),
                        'city': row.get('city', '') or row.get('City', 'Mumbai'),
                        'role_interest': row.get('role', '') or row.get('Role', '') or row.get('role_interest', 'telesales'),
                        'language_pref': row.get('language', '') or row.get('Language', 'hi')
                    }
                    
                    excel_db.add_candidate(candidate_data)
                    added_count += 1
                except Exception as e:
                    errors.append(f"Row {index}: {str(e)}")
            
            return jsonify({
                'success': True, 
                'message': f'Successfully added {added_count} candidates',
                'errors': errors if errors else None
            })
            
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500
import csv
import os
import pandas as pd
from datetime import datetime
from uuid import uuid4
from typing import Dict, List, Any, Optional

class CSVDatabase:
    def __init__(self, data_dir="data"):
        self.data_dir = data_dir
        self.ensure_directories()
        self.init_csv_files()
    
    def ensure_directories(self):
        """Create data directory if it doesn't exist"""
        os.makedirs(self.data_dir, exist_ok=True)
    
    def init_csv_files(self):
        """Initialize all CSV files with headers"""
        
        # Candidates CSV
        candidates_file = os.path.join(self.data_dir, "candidates.csv")
        if not os.path.exists(candidates_file):
            with open(candidates_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([
                    'id', 'name', 'phone', 'email', 'city', 'language_pref', 
                    'role_interest', 'priority', 'status', 'created_at', 'updated_at'
                ])
        
        # Calls CSV
        calls_file = os.path.join(self.data_dir, "calls.csv")
        if not os.path.exists(calls_file):
            with open(calls_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([
                    'id', 'candidate_id', 'phone_number', 'direction', 'status', 
                    'started_at', 'ended_at', 'duration_sec', 'bolna_execution_id',
                    'outcome', 'transcript', 'score', 'qualified'
                ])
        
        # Screenings CSV
        screenings_file = os.path.join(self.data_dir, "screenings.csv")
        if not os.path.exists(screenings_file):
            with open(screenings_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([
                    'id', 'candidate_id', 'call_id', 'role', 'language_skills',
                    'experience', 'availability', 'score', 'status', 'notes', 'created_at'
                ])
        
        # Interviews CSV (for scheduled candidates)
        interviews_file = os.path.join(self.data_dir, "interviews.csv")
        if not os.path.exists(interviews_file):
            with open(interviews_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([
                    'id', 'candidate_id', 'call_id', 'scheduled_at', 'interviewer',
                    'status', 'meeting_link', 'notes', 'created_at'
                ])

    # === CANDIDATES ===
    def add_candidate(self, candidate_data: Dict[str, Any]) -> str:
        """Add a new candidate"""
        candidate_id = str(uuid4())
        now = datetime.now().isoformat()
        
        row = [
            candidate_id,
            candidate_data.get('name', ''),
            candidate_data.get('phone', ''),
            candidate_data.get('email', ''),
            candidate_data.get('city', 'Mumbai'),
            candidate_data.get('language_pref', 'hi'),
            candidate_data.get('role_interest', 'telesales'),
            candidate_data.get('priority', 'medium'),
            'pending',
            now,
            now
        ]
        
        with open(os.path.join(self.data_dir, "candidates.csv"), 'a', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(row)
        
        return candidate_id
    
    def get_pending_candidates(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get candidates pending calls"""
        df = pd.read_csv(os.path.join(self.data_dir, "candidates.csv"))
        pending = df[df['status'] == 'pending'].head(limit)
        return pending.to_dict('records')
    
    def update_candidate_status(self, candidate_id: str, status: str):
        """Update candidate status"""
        file_path = os.path.join(self.data_dir, "candidates.csv")
        df = pd.read_csv(file_path)
        
        mask = df['id'] == candidate_id
        if mask.any():
            df.loc[mask, 'status'] = status
            df.loc[mask, 'updated_at'] = datetime.now().isoformat()
            df.to_csv(file_path, index=False)

    # === CALLS ===
    def add_call(self, call_data: Dict[str, Any]) -> str:
        """Add a new call record"""
        call_id = str(uuid4())
        now = datetime.now().isoformat()
        
        row = [
            call_id,
            call_data.get('candidate_id', ''),
            call_data.get('phone_number', ''),
            call_data.get('direction', 'outbound'),
            call_data.get('status', 'ongoing'),
            now,
            call_data.get('ended_at', ''),
            call_data.get('duration_sec', 0),
            call_data.get('bolna_execution_id', ''),
            call_data.get('outcome', 'pending'),
            call_data.get('transcript', ''),
            call_data.get('score', 0),
            call_data.get('qualified', False)
        ]
        
        with open(os.path.join(self.data_dir, "calls.csv"), 'a', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(row)
        
        return call_id
    
    def update_call(self, call_id: str, updates: Dict[str, Any]):
        """Update call record"""
        file_path = os.path.join(self.data_dir, "calls.csv")
        df = pd.read_csv(file_path)
        
        mask = df['id'] == call_id
        if mask.any():
            for key, value in updates.items():
                if key in df.columns:
                    df.loc[mask, key] = value
            df.to_csv(file_path, index=False)

    # === SCREENINGS ===
    def add_screening(self, screening_data: Dict[str, Any]) -> str:
        """Add screening result"""
        screening_id = str(uuid4())
        now = datetime.now().isoformat()
        
        row = [
            screening_id,
            screening_data.get('candidate_id', ''),
            screening_data.get('call_id', ''),
            screening_data.get('role', 'telesales'),
            screening_data.get('language_skills', ''),
            screening_data.get('experience', ''),
            screening_data.get('availability', ''),
            screening_data.get('score', 0),
            screening_data.get('status', 'pending'),
            screening_data.get('notes', ''),
            now
        ]
        
        with open(os.path.join(self.data_dir, "screenings.csv"), 'a', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(row)
        
        return screening_id

    # === INTERVIEWS ===
    def schedule_interview(self, interview_data: Dict[str, Any]) -> str:
        """Schedule interview for qualified candidate"""
        interview_id = str(uuid4())
        now = datetime.now().isoformat()
        
        row = [
            interview_id,
            interview_data.get('candidate_id', ''),
            interview_data.get('call_id', ''),
            interview_data.get('scheduled_at', ''),
            interview_data.get('interviewer', 'HR Team'),
            'scheduled',
            interview_data.get('meeting_link', ''),
            interview_data.get('notes', ''),
            now
        ]
        
        with open(os.path.join(self.data_dir, "interviews.csv"), 'a', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(row)
        
        return interview_id

    # === STATS ===
    def get_stats(self) -> Dict[str, Any]:
        """Get comprehensive statistics"""
        candidates_df = pd.read_csv(os.path.join(self.data_dir, "candidates.csv"))
        calls_df = pd.read_csv(os.path.join(self.data_dir, "calls.csv"))
        
        try:
            screenings_df = pd.read_csv(os.path.join(self.data_dir, "screenings.csv"))
            interviews_df = pd.read_csv(os.path.join(self.data_dir, "interviews.csv"))
        except:
            screenings_df = pd.DataFrame()
            interviews_df = pd.DataFrame()
        
        return {
            'candidates': {
                'total': len(candidates_df),
                'pending': len(candidates_df[candidates_df['status'] == 'pending']),
                'called': len(candidates_df[candidates_df['status'] == 'called']),
                'qualified': len(candidates_df[candidates_df['status'] == 'qualified'])
            },
            'calls': {
                'total': len(calls_df),
                'today': len(calls_df[calls_df['started_at'].str.contains(datetime.now().strftime('%Y-%m-%d'), na=False)]),
                'successful': len(calls_df[calls_df['status'] == 'completed']),
                'qualified': len(calls_df[calls_df['qualified'] == True])
            },
            'interviews': {
                'scheduled': len(interviews_df[interviews_df['status'] == 'scheduled']) if not interviews_df.empty else 0
            }
        }

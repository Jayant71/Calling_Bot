import os
import pandas as pd
from datetime import datetime
from uuid import uuid4
from typing import Dict, List, Any, Optional
from openpyxl import Workbook, load_workbook
from openpyxl.utils.dataframe import dataframe_to_rows

class ExcelDatabase:
    def __init__(self, data_dir="data"):
        self.data_dir = data_dir
        self.excel_file = os.path.join(data_dir, "recruitment_data_clean.xlsx")
        self.ensure_directories()
        self.init_excel_file()
    
    def ensure_directories(self):
        """Create data directory if it doesn't exist"""
        os.makedirs(self.data_dir, exist_ok=True)
    
    def init_excel_file(self):
        """Initialize Excel file with all sheets and headers"""
        if not os.path.exists(self.excel_file):
            wb = Workbook()
            
            # Remove default sheet
            wb.remove(wb.active)
            
            # Create Candidates sheet
            candidates_ws = wb.create_sheet("Candidates")
            candidates_headers = [
                'id', 'name', 'phone', 'email', 'city', 'language_pref', 
                'role_interest', 'priority', 'status'
            ]
            candidates_ws.append(candidates_headers)
            
            # Create Calls sheet
            calls_ws = wb.create_sheet("Calls")
            calls_headers = [
                'id', 'candidate_id', 'phone_number', 'direction', 'status', 
                'started_at', 'ended_at', 'duration_sec', 'bolna_execution_id',
                'outcome', 'transcript', 'score', 'qualified'
            ]
            calls_ws.append(calls_headers)
            
            # Create Screenings sheet
            screenings_ws = wb.create_sheet("Screenings")
            screenings_headers = [
                'id', 'candidate_id', 'call_id', 'role', 'language_skills',
                'experience', 'availability', 'score', 'status', 'notes', 'created_at'
            ]
            screenings_ws.append(screenings_headers)
            
            # Create Interviews sheet
            interviews_ws = wb.create_sheet("Interviews")
            interviews_headers = [
                'id', 'candidate_id', 'call_id', 'scheduled_at', 'interviewer',
                'status', 'meeting_link', 'notes', 'created_at'
            ]
            interviews_ws.append(interviews_headers)
            
            wb.save(self.excel_file)
    
    def _get_sheet_dataframe(self, sheet_name: str) -> pd.DataFrame:
        """Read a specific sheet as DataFrame"""
        try:
            return pd.read_excel(self.excel_file, sheet_name=sheet_name)
        except Exception as e:
            print(f"Error reading sheet {sheet_name}: {e}")
            return pd.DataFrame()
    
    def _save_sheet_dataframe(self, df: pd.DataFrame, sheet_name: str):
        """Save DataFrame to specific sheet"""
        try:
            with pd.ExcelWriter(self.excel_file, engine='openpyxl', mode='a', if_sheet_exists='replace') as writer:
                df.to_excel(writer, sheet_name=sheet_name, index=False)
        except Exception as e:
            print(f"Error saving to sheet {sheet_name}: {e}")
    
    def _add_row_to_sheet(self, sheet_name: str, row_data: List[Any]):
        """Add a new row to specific sheet"""
        wb = load_workbook(self.excel_file)
        ws = wb[sheet_name]
        ws.append(row_data)
        wb.save(self.excel_file)
        wb.close()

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
            'pending'
        ]
        
        self._add_row_to_sheet("Candidates", row)
        return candidate_id
    
    def get_pending_candidates(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get candidates pending calls"""
        df = self._get_sheet_dataframe("Candidates")
        if df.empty:
            return []
        
        pending = df[df['status'] == 'pending'].head(limit)
        return pending.to_dict('records')
    
    def update_candidate_status(self, candidate_id: str, status: str):
        """Update candidate status"""
        df = self._get_sheet_dataframe("Candidates")
        
        mask = df['id'] == candidate_id
        if mask.any():
            df.loc[mask, 'status'] = status
            self._save_sheet_dataframe(df, "Candidates")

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
        
        self._add_row_to_sheet("Calls", row)
        return call_id
    
    def update_call(self, call_id: str, updates: Dict[str, Any]):
        """Update call record"""
        df = self._get_sheet_dataframe("Calls")
        
        mask = df['id'] == call_id
        if mask.any():
            for key, value in updates.items():
                if key in df.columns:
                    df.loc[mask, key] = value
            self._save_sheet_dataframe(df, "Calls")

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
        
        self._add_row_to_sheet("Screenings", row)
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
        
        self._add_row_to_sheet("Interviews", row)
        return interview_id

    # === STATS ===
    def get_stats(self) -> Dict[str, Any]:
        """Get comprehensive statistics"""
        candidates_df = self._get_sheet_dataframe("Candidates")
        calls_df = self._get_sheet_dataframe("Calls")
        
        try:
            screenings_df = self._get_sheet_dataframe("Screenings")
            interviews_df = self._get_sheet_dataframe("Interviews")
        except:
            screenings_df = pd.DataFrame()
            interviews_df = pd.DataFrame()
        
        return {
            'candidates': {
                'total': len(candidates_df),
                'pending': len(candidates_df[candidates_df['status'] == 'pending']) if not candidates_df.empty else 0,
                'called': len(candidates_df[candidates_df['status'] == 'called']) if not candidates_df.empty else 0,
                'qualified': len(candidates_df[candidates_df['status'] == 'qualified']) if not candidates_df.empty else 0
            },
            'calls': {
                'total': len(calls_df),
                'today': len(calls_df[calls_df['started_at'].str.contains(datetime.now().strftime('%Y-%m-%d'), na=False)]) if not calls_df.empty else 0,
                'successful': len(calls_df[calls_df['status'] == 'completed']) if not calls_df.empty else 0,
                'qualified': len(calls_df[calls_df['qualified'] == True]) if not calls_df.empty else 0
            },
            'interviews': {
                'scheduled': len(interviews_df[interviews_df['status'] == 'scheduled']) if not interviews_df.empty else 0
            }
        }
    
    def get_all_candidates(self) -> List[Dict[str, Any]]:
        """Get all candidates"""
        df = self._get_sheet_dataframe("Candidates")
        return df.to_dict('records') if not df.empty else []
    
    def get_candidate_by_id(self, candidate_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific candidate by ID"""
        df = self._get_sheet_dataframe("Candidates")
        if df.empty:
            return None
        
        candidate = df[df['id'] == candidate_id]
        if candidate.empty:
            return None
        
        return candidate.iloc[0].to_dict()
    
    def get_all_calls(self) -> List[Dict[str, Any]]:
        """Get all calls"""
        df = self._get_sheet_dataframe("Calls")
        return df.to_dict('records') if not df.empty else []
    
    def get_all_screenings(self) -> List[Dict[str, Any]]:
        """Get all screenings"""
        df = self._get_sheet_dataframe("Screenings")
        return df.to_dict('records') if not df.empty else []
    
    def get_all_interviews(self) -> List[Dict[str, Any]]:
        """Get all interviews"""
        df = self._get_sheet_dataframe("Interviews")
        return df.to_dict('records') if not df.empty else []
    
    def add_whatsapp_message(self, message_data: Dict[str, Any]) -> str:
        """Add a WhatsApp message record"""
        message_id = str(uuid4())
        
        # Create WhatsApp messages sheet if it doesn't exist
        wb = load_workbook(self.excel_file)
        if "WhatsApp_Messages" not in wb.sheetnames:
            ws = wb.create_sheet("WhatsApp_Messages")
            headers = [
                'id', 'candidate_id', 'phone_number', 'message_type', 'status',
                'message_id', 'content', 'sent_at', 'created_at'
            ]
            ws.append(headers)
        else:
            ws = wb["WhatsApp_Messages"]
        
        # Add the message record
        row_data = [
            message_id,
            message_data.get('candidate_id', ''),
            message_data.get('phone_number', ''),
            message_data.get('message_type', ''),
            message_data.get('status', 'sent'),
            message_data.get('message_id', ''),
            message_data.get('content', ''),
            datetime.now().isoformat(),
            datetime.now().isoformat()
        ]
        ws.append(row_data)
        
        wb.save(self.excel_file)
        return message_id

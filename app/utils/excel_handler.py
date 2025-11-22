import pandas as pd
from uuid import uuid4
from typing import List, Dict, Any
from flask import current_app
from ..models import Candidate
from ..db import get_db
from sqlalchemy import select
import os
import logging
from openpyxl import Workbook, load_workbook

logger = logging.getLogger(__name__)

class ExcelHandler:
    def __init__(self, excel_path: str = "data/recruitment_data_clean.xlsx"):
        self.excel_path = excel_path
        self.ensure_excel_exists()
    
    def ensure_excel_exists(self):
        """Create Excel file if it doesn't exist"""
        if not os.path.exists(self.excel_path):
            os.makedirs(os.path.dirname(self.excel_path), exist_ok=True)
            
            # Create Excel workbook with Candidates sheet
            wb = Workbook()
            wb.remove(wb.active)  # Remove default sheet
            
            # Create Candidates sheet
            candidates_ws = wb.create_sheet("Candidates")
            headers = [
                'id', 'name', 'phone', 'email', 'city', 
                'language_pref', 'role_interest', 
                'priority', 'status'
            ]
            candidates_ws.append(headers)
            
            wb.save(self.excel_path)
            wb.close()
    
    def read_candidates_sheet(self) -> pd.DataFrame:
        """Read Candidates sheet into DataFrame"""
        try:
            return pd.read_excel(self.excel_path, sheet_name="Candidates")
        except Exception as e:
            logger.error(f"Failed to read Excel Candidates sheet: {str(e)}")
            return pd.DataFrame()
    
    def save_candidates_sheet(self, df: pd.DataFrame):
        """Save DataFrame to Candidates sheet"""
        try:
            with pd.ExcelWriter(self.excel_path, engine='openpyxl', mode='a', if_sheet_exists='replace') as writer:
                df.to_excel(writer, sheet_name="Candidates", index=False)
        except Exception as e:
            logger.error(f"Failed to save Excel Candidates sheet: {str(e)}")
    
    def get_pending_calls(self, limit: int = 50, priority: str = None) -> List[Dict[str, Any]]:
        """Get candidates pending calls"""
        df = self.read_candidates_sheet()
        
        if df.empty:
            return []
        
        # Filter pending candidates
        pending = df[df['status'] == 'pending']
        
        if priority:
            pending = pending[pending['priority'] == priority]
        
        # Sort by priority: high > medium > low
        priority_order = {'high': 3, 'medium': 2, 'low': 1}
        pending['priority_score'] = pending['priority'].map(priority_order)
        pending = pending.sort_values('priority_score', ascending=False)
        
        return pending.head(limit).to_dict('records')
    
    def update_call_status(self, candidate_id: str, status: str, call_count: int = None):
        """Update candidate status after call"""
        df = self.read_candidates_sheet()
        
        if df.empty:
            return
        
        # Find and update candidate
        mask = df['id'] == candidate_id
        if mask.any():
            df.loc[mask, 'status'] = status
        
        # Save back to Excel
        self.save_candidates_sheet(df)
    
    def import_to_database(self) -> int:
        """Import Excel candidates to SQLAlchemy database"""
        df = self.read_candidates_sheet()
        
        if df.empty:
            return 0
        
        db = get_db()
        imported = 0
        
        for _, row in df.iterrows():
            try:
                # Check if candidate already exists
                existing = db.execute(
                    select(Candidate).where(Candidate.phone == row['phone'])
                ).scalar_one_or_none()
                
                if not existing:
                    candidate = Candidate(
                        id=row['id'] if pd.notna(row['id']) else str(uuid4()),
                        name=row['name'],
                        phone=row['phone'],
                        email=row['email'] if pd.notna(row['email']) else None,
                        city=row['city'] if pd.notna(row['city']) else 'Mumbai',
                        language_pref=row['language_pref'] if pd.notna(row['language_pref']) else 'hi',
                        source='excel_import'
                    )
                    
                    db.add(candidate)
                    imported += 1
            except Exception as e:
                logger.error(f"Failed to import candidate {row.get('name', 'Unknown')}: {str(e)}")
        
        db.commit()
        return imported
    
    def add_candidate(self, candidate_data: Dict[str, Any]):
        """Add new candidate to Excel"""
        df = self.read_candidates_sheet()
        
        # Prepare new row
        new_row = {
            'id': candidate_data.get('id', str(uuid4())),
            'name': candidate_data.get('name', ''),
            'phone': candidate_data.get('phone'),
            'email': candidate_data.get('email', ''),
            'city': candidate_data.get('city', 'Mumbai'),
            'language_pref': candidate_data.get('language_pref', 'hi'),
            'role_interest': candidate_data.get('role_interest', 'telesales'),
            'priority': candidate_data.get('priority', 'medium'),
            'status': 'pending'
        }
        
        # Append to DataFrame and save
        df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
        self.save_candidates_sheet(df)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get Excel database statistics"""
        df = self.read_candidates_sheet()
        
        if df.empty:
            return {
                'total_candidates': 0,
                'pending_calls': 0,
                'called_today': 0,
                'by_priority': {},
                'by_status': {},
                'by_city': {}
            }
        
        # Calculate stats
        called_today = 0  # No timestamp tracking needed
        
        stats = {
            'total_candidates': len(df),
            'pending_calls': len(df[df['status'] == 'pending']),
            'called_today': called_today,
            'by_priority': df['priority'].value_counts().to_dict(),
            'by_status': df['status'].value_counts().to_dict(),
            'by_city': df['city'].value_counts().head(5).to_dict()
        }
        
        return stats
    
    def export_to_excel(self, output_path: str = None) -> str:
        """Export all data to a new Excel file"""
        if output_path is None:
            output_path = f"data/export_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        
        try:
            # Read all sheets
            candidates_df = self.read_candidates_sheet()
            
            # Create new workbook
            with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
                candidates_df.to_excel(writer, sheet_name='Candidates', index=False)
                
                # Add other sheets if they exist
                try:
                    calls_df = pd.read_excel(self.excel_path, sheet_name="Calls")
                    calls_df.to_excel(writer, sheet_name='Calls', index=False)
                except:
                    pass
                
                try:
                    screenings_df = pd.read_excel(self.excel_path, sheet_name="Screenings")
                    screenings_df.to_excel(writer, sheet_name='Screenings', index=False)
                except:
                    pass
                
                try:
                    interviews_df = pd.read_excel(self.excel_path, sheet_name="Interviews")
                    interviews_df.to_excel(writer, sheet_name='Interviews', index=False)
                except:
                    pass
            
            return output_path
        except Exception as e:
            logger.error(f"Failed to export to Excel: {str(e)}")
            return None

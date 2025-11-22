import csv
import pandas as pd
from uuid import uuid4
from typing import List, Dict, Any
from flask import current_app
from ..models import Candidate
from ..db import get_db
from sqlalchemy import select
import os
import logging

logger = logging.getLogger(__name__)

class CSVHandler:
    def __init__(self, csv_path: str = "data/candidates.csv"):
        self.csv_path = csv_path
        self.ensure_csv_exists()
    
    def ensure_csv_exists(self):
        """Create CSV file if it doesn't exist"""
        if not os.path.exists(self.csv_path):
            os.makedirs(os.path.dirname(self.csv_path), exist_ok=True)
            
            # Create with headers
            headers = [
                'id', 'name', 'phone', 'email', 'city', 
                'language_pref', 'source', 'role_interest', 
                'priority', 'status', 'last_called', 'call_count'
            ]
            
            with open(self.csv_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(headers)
    
    def read_csv(self) -> pd.DataFrame:
        """Read CSV into DataFrame"""
        try:
            return pd.read_csv(self.csv_path)
        except Exception as e:
            logger.error(f"Failed to read CSV: {str(e)}")
            return pd.DataFrame()
    
    def get_pending_calls(self, limit: int = 50, priority: str = None) -> List[Dict[str, Any]]:
        """Get candidates pending calls"""
        df = self.read_csv()
        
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
        df = self.read_csv()
        
        if df.empty:
            return
        
        # Find and update candidate
        mask = df['id'] == candidate_id
        if mask.any():
            df.loc[mask, 'status'] = status
            df.loc[mask, 'last_called'] = pd.Timestamp.now().isoformat()
            
            if call_count is not None:
                df.loc[mask, 'call_count'] = call_count
            else:
                df.loc[mask, 'call_count'] = df.loc[mask, 'call_count'].fillna(0) + 1
        
        # Save back to CSV
        df.to_csv(self.csv_path, index=False)
    
    def import_to_database(self) -> int:
        """Import CSV candidates to SQLAlchemy database"""
        df = self.read_csv()
        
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
                        source='csv_import'
                    )
                    
                    db.add(candidate)
                    imported += 1
            except Exception as e:
                logger.error(f"Failed to import candidate {row.get('name', 'Unknown')}: {str(e)}")
        
        db.commit()
        return imported
    
    def add_candidate(self, candidate_data: Dict[str, Any]):
        """Add new candidate to CSV"""
        df = self.read_csv()
        
        # Prepare new row
        new_row = {
            'id': candidate_data.get('id', str(uuid4())),
            'name': candidate_data.get('name', ''),
            'phone': candidate_data.get('phone'),
            'email': candidate_data.get('email', ''),
            'city': candidate_data.get('city', 'Mumbai'),
            'language_pref': candidate_data.get('language_pref', 'hi'),
            'source': candidate_data.get('source', 'manual'),
            'role_interest': candidate_data.get('role_interest', 'telesales'),
            'priority': candidate_data.get('priority', 'medium'),
            'status': 'pending',
            'last_called': '',
            'call_count': 0
        }
        
        # Append to DataFrame and save
        df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
        df.to_csv(self.csv_path, index=False)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get CSV database statistics"""
        df = self.read_csv()
        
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
        today = pd.Timestamp.now().strftime('%Y-%m-%d')
        called_today = len(df[df['last_called'].str.contains(today, na=False)])
        
        stats = {
            'total_candidates': len(df),
            'pending_calls': len(df[df['status'] == 'pending']),
            'called_today': called_today,
            'by_priority': df['priority'].value_counts().to_dict(),
            'by_status': df['status'].value_counts().to_dict(),
            'by_city': df['city'].value_counts().head(5).to_dict()
        }
        
        return stats

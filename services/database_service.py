import os
import json
import sqlite3
import logging
from typing import Dict, List, Optional, Any, Tuple
from contextlib import contextmanager
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DatabaseService:
    """Centralized database service for resume screener operations."""
    
    def __init__(self, database_path: str = None):
        self.database_path = database_path or os.getenv('DATABASE_PATH', 'resume_screener.db')
    
    @contextmanager
    def get_db(self):
        """Get database connection with automatic cleanup."""
        conn = sqlite3.connect(self.database_path)
        conn.row_factory = sqlite3.Row  # Enable dict-like access to rows
        try:
            yield conn
        finally:
            conn.close()
    
    def create_project(self, name: str, job_description: str = None, position_type: str = None, 
                      job_description_hash: str = None, position_requirements: Dict = None, 
                      settings: Dict = None) -> int:
        """Create a new project with position classification and return its ID."""
        try:
            with self.get_db() as conn:
                cursor = conn.execute('''
                    INSERT INTO projects (name, job_description, position_type, job_description_hash, 
                                        position_requirements, settings)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (
                    name, 
                    job_description, 
                    position_type,
                    job_description_hash,
                    json.dumps(position_requirements) if position_requirements else None,
                    json.dumps(settings) if settings else None
                ))
                
                project_id = cursor.lastrowid
                conn.commit()
                
                logger.info(f"Created project: {name} (ID: {project_id}, Position: {position_type})")
                return project_id
                
        except Exception as e:
            logger.error(f"Error creating project: {e}")
            raise
    
    def create_batch(self, project_id: int, name: str, total_files: int) -> int:
        """Create a new batch and return its ID."""
        try:
            with self.get_db() as conn:
                cursor = conn.execute('''
                    INSERT INTO batches (project_id, name, total_files, processed_files, status)
                    VALUES (?, ?, ?, 0, 'pending')
                ''', (project_id, name, total_files))
                
                batch_id = cursor.lastrowid
                conn.commit()
                
                logger.info(f"Created batch: {name} (ID: {batch_id})")
                return batch_id
                
        except Exception as e:
            logger.error(f"Error creating batch: {e}")
            raise
    
    def check_duplicate_candidate(self, resume_hash: str) -> Optional[Dict]:
        """Check if a candidate with the same resume hash already exists."""
        try:
            with self.get_db() as conn:
                cursor = conn.execute('''
                    SELECT c.*, cd.resume_hash, cd.email, cd.country
                    FROM candidates c
                    JOIN candidate_details cd ON c.id = cd.candidate_id
                    WHERE cd.resume_hash = ?
                    LIMIT 1
                ''', (resume_hash,))
                
                row = cursor.fetchone()
                if row:
                    logger.info(f"Found duplicate candidate: {row['candidate_name']} (ID: {row['id']})")
                    return dict(row)
                
                return None
                
        except Exception as e:
            logger.error(f"Error checking duplicate candidate: {e}")
            return None
    
    def save_comprehensive_candidate(self, batch_id: int, filename: str, analysis_data: Dict, original_text: str = None) -> int:
        """Save a comprehensive candidate analysis to database."""
        try:
            with self.get_db() as conn:
                # Extract basic candidate info
                candidate_name = analysis_data.get('candidate_name', 'Unknown')
                overall_score = analysis_data.get('overall_score', 0)
                
                # Insert candidate record
                cursor = conn.execute('''
                    INSERT INTO candidates (
                        batch_id, filename, candidate_name, overall_score, analysis_data, original_resume_text
                    ) VALUES (?, ?, ?, ?, ?, ?)
                ''', (
                    batch_id, 
                    filename, 
                    candidate_name, 
                    overall_score,
                    json.dumps(analysis_data),
                    original_text
                ))
                
                candidate_id = cursor.lastrowid
                
                # Save detailed candidate information
                if 'candidate_details' in analysis_data:
                    self._save_candidate_details(conn, candidate_id, analysis_data)
                
                # Save position classifications
                if 'position_classification' in analysis_data:
                    self._save_candidate_positions(conn, candidate_id, analysis_data['position_classification'])
                
                conn.commit()
                
                logger.info(f"Saved comprehensive candidate: {candidate_name} (ID: {candidate_id})")
                return candidate_id
                
        except Exception as e:
            logger.error(f"Error saving comprehensive candidate: {e}")
            raise
    
    def _save_candidate_details(self, conn: sqlite3.Connection, candidate_id: int, analysis_data: Dict):
        """Save detailed candidate information."""
        details = analysis_data.get('candidate_details', {})
        personal_info = details.get('personal_info', {})
        professional_info = details.get('professional_info', {})
        skills = details.get('skills_and_qualifications', {})
        
        conn.execute('''
            INSERT INTO candidate_details (
                candidate_id, email, phone, country, city, years_experience,
                education_level, linkedin_url, github_url, portfolio_url,
                skills_json, languages_json, certifications_json, resume_hash
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            candidate_id,
            personal_info.get('email'),
            personal_info.get('phone'),
            personal_info.get('country'),
            personal_info.get('city'),
            professional_info.get('years_experience'),
            professional_info.get('education_level'),
            personal_info.get('linkedin_url'),
            personal_info.get('github_url'),
            personal_info.get('portfolio_url'),
            json.dumps(skills.get('technical_skills', [])),
            json.dumps(skills.get('languages', [])),
            json.dumps(skills.get('certifications', [])),
            analysis_data.get('resume_hash')
        ))
    
    def _save_candidate_positions(self, conn: sqlite3.Connection, candidate_id: int, position_data: Dict):
        """Save candidate position classifications."""
        primary_position = position_data.get('primary_position')
        secondary_positions = position_data.get('secondary_positions', [])
        confidence_scores = position_data.get('confidence_scores', {})
        
        # Get position IDs
        positions_to_save = [primary_position] + secondary_positions
        
        for position_name in positions_to_save:
            if not position_name:
                continue
                
            # Get position ID
            cursor = conn.execute('SELECT id FROM positions WHERE name = ?', (position_name,))
            position_row = cursor.fetchone()
            
            if position_row:
                position_id = position_row['id']
                relevance_score = confidence_scores.get(position_name, 0)
                is_primary = position_name == primary_position
                
                conn.execute('''
                    INSERT INTO candidate_positions (
                        candidate_id, position_id, relevance_score, is_primary_position
                    ) VALUES (?, ?, ?, ?)
                ''', (candidate_id, position_id, relevance_score, is_primary))
    
    def update_batch_progress(self, batch_id: int, processed_files: int, status: str = None):
        """Update batch processing progress."""
        try:
            with self.get_db() as conn:
                if status:
                    conn.execute('''
                        UPDATE batches 
                        SET processed_files = ?, status = ?, 
                            completed_at = CASE WHEN ? = 'completed' THEN CURRENT_TIMESTAMP ELSE completed_at END
                        WHERE id = ?
                    ''', (processed_files, status, status, batch_id))
                else:
                    conn.execute('''
                        UPDATE batches SET processed_files = ? WHERE id = ?
                    ''', (processed_files, batch_id))
                
                conn.commit()
                
        except Exception as e:
            logger.error(f"Error updating batch progress: {e}")
            raise
    
    def get_candidates_by_position(self, position_name: str, limit: int = 50) -> List[Dict]:
        """Get candidates classified for a specific position."""
        try:
            with self.get_db() as conn:
                cursor = conn.execute('''
                    SELECT c.*, cd.email, cd.country, cd.years_experience,
                           cp.relevance_score, cp.is_primary_position,
                           p.name as position_name
                    FROM candidates c
                    JOIN candidate_positions cp ON c.id = cp.candidate_id
                    JOIN positions p ON cp.position_id = p.id
                    LEFT JOIN candidate_details cd ON c.id = cd.candidate_id
                    WHERE p.name = ?
                    ORDER BY c.overall_score DESC, cp.relevance_score DESC
                    LIMIT ?
                ''', (position_name, limit))
                
                return [dict(row) for row in cursor.fetchall()]
                
        except Exception as e:
            logger.error(f"Error getting candidates by position: {e}")
            return []
    
    def get_all_positions_with_counts(self) -> List[Dict]:
        """Get all positions with candidate counts."""
        try:
            with self.get_db() as conn:
                cursor = conn.execute('''
                    SELECT p.*, COUNT(cp.candidate_id) as candidate_count
                    FROM positions p
                    LEFT JOIN candidate_positions cp ON p.id = cp.position_id
                    GROUP BY p.id, p.name
                    ORDER BY candidate_count DESC
                ''')
                
                return [dict(row) for row in cursor.fetchall()]
                
        except Exception as e:
            logger.error(f"Error getting positions with counts: {e}")
            return []
    
    def mark_candidate_selected(self, candidate_id: int, selected: bool = True, notes: str = None):
        """Mark a candidate as selected/favorite."""
        try:
            with self.get_db() as conn:
                conn.execute('''
                    UPDATE candidates 
                    SET selected = ?, shortlisted = ?, notes = ?
                    WHERE id = ?
                ''', (selected, selected, notes, candidate_id))
                
                conn.commit()
                
                logger.info(f"Updated candidate {candidate_id} selection: {selected}")
                
        except Exception as e:
            logger.error(f"Error updating candidate selection: {e}")
            raise
    
    def get_selected_candidates(self, position_name: str = None) -> List[Dict]:
        """Get all selected/favorite candidates, optionally filtered by position."""
        try:
            with self.get_db() as conn:
                if position_name:
                    cursor = conn.execute('''
                        SELECT c.*, cd.email, cd.country, cd.years_experience,
                               cp.relevance_score, p.name as position_name
                        FROM candidates c
                        JOIN candidate_positions cp ON c.id = cp.candidate_id
                        JOIN positions p ON cp.position_id = p.id
                        LEFT JOIN candidate_details cd ON c.id = cd.candidate_id
                        WHERE c.selected = 1 AND p.name = ?
                        ORDER BY c.overall_score DESC
                    ''', (position_name,))
                else:
                    cursor = conn.execute('''
                        SELECT c.*, cd.email, cd.country, cd.years_experience
                        FROM candidates c
                        LEFT JOIN candidate_details cd ON c.id = cd.candidate_id
                        WHERE c.selected = 1
                        ORDER BY c.overall_score DESC
                    ''')
                
                return [dict(row) for row in cursor.fetchall()]
                
        except Exception as e:
            logger.error(f"Error getting selected candidates: {e}")
            return []
    
    def get_batch_summary(self, batch_id: int) -> Dict:
        """Get comprehensive summary of a batch."""
        try:
            with self.get_db() as conn:
                # Batch info
                cursor = conn.execute('SELECT * FROM batches WHERE id = ?', (batch_id,))
                batch_info = dict(cursor.fetchone() or {})
                
                # Candidate stats
                cursor = conn.execute('''
                    SELECT COUNT(*) as total_candidates,
                           AVG(overall_score) as avg_score,
                           MAX(overall_score) as max_score,
                           MIN(overall_score) as min_score,
                           SUM(CASE WHEN selected = 1 THEN 1 ELSE 0 END) as selected_count
                    FROM candidates WHERE batch_id = ?
                ''', (batch_id,))
                
                candidate_stats = dict(cursor.fetchone() or {})
                
                # Position distribution
                cursor = conn.execute('''
                    SELECT p.name, COUNT(*) as count
                    FROM candidate_positions cp
                    JOIN positions p ON cp.position_id = p.id
                    JOIN candidates c ON cp.candidate_id = c.id
                    WHERE c.batch_id = ? AND cp.is_primary_position = 1
                    GROUP BY p.id, p.name
                    ORDER BY count DESC
                ''', (batch_id,))
                
                position_distribution = [dict(row) for row in cursor.fetchall()]
                
                return {
                    'batch_info': batch_info,
                    'candidate_stats': candidate_stats,
                    'position_distribution': position_distribution
                }
                
        except Exception as e:
            logger.error(f"Error getting batch summary: {e}")
            return {}
    
    # Position-specific favorites methods
    
    def get_favorites_by_position(self, position_type: str = None, project_id: int = None) -> List[Dict]:
        """Get favorites filtered by position type or project."""
        try:
            with self.get_db() as conn:
                if project_id:
                    # Get favorites for specific project/position
                    cursor = conn.execute('''
                        SELECT c.*, cd.email, cd.country, cd.years_experience,
                               p.position_type, p.name as project_name, b.name as batch_name
                        FROM candidates c
                        JOIN batches b ON c.batch_id = b.id
                        JOIN projects p ON b.project_id = p.id
                        LEFT JOIN candidate_details cd ON c.id = cd.candidate_id
                        WHERE c.selected = 1 AND p.id = ?
                        ORDER BY c.overall_score DESC
                    ''', (project_id,))
                elif position_type:
                    # Get favorites for position type across all projects
                    cursor = conn.execute('''
                        SELECT c.*, cd.email, cd.country, cd.years_experience,
                               p.position_type, p.name as project_name, b.name as batch_name
                        FROM candidates c
                        JOIN batches b ON c.batch_id = b.id
                        JOIN projects p ON b.project_id = p.id
                        LEFT JOIN candidate_details cd ON c.id = cd.candidate_id
                        WHERE c.selected = 1 AND p.position_type = ?
                        ORDER BY c.overall_score DESC
                    ''', (position_type,))
                else:
                    # Get all favorites with position info
                    cursor = conn.execute('''
                        SELECT c.*, cd.email, cd.country, cd.years_experience,
                               p.position_type, p.name as project_name, b.name as batch_name
                        FROM candidates c
                        JOIN batches b ON c.batch_id = b.id
                        JOIN projects p ON b.project_id = p.id
                        LEFT JOIN candidate_details cd ON c.id = cd.candidate_id
                        WHERE c.selected = 1
                        ORDER BY p.position_type, c.overall_score DESC
                    ''')
                
                return [dict(row) for row in cursor.fetchall()]
                
        except Exception as e:
            logger.error(f"Error getting position-based favorites: {e}")
            return []
    
    def get_candidate_cross_position_history(self, resume_hash: str) -> List[Dict]:
        """Get candidate's history across different positions/projects."""
        try:
            with self.get_db() as conn:
                cursor = conn.execute('''
                    SELECT c.*, p.position_type, p.name as project_name, 
                           b.name as batch_name, b.created_at as processed_date
                    FROM candidates c
                    JOIN batches b ON c.batch_id = b.id
                    JOIN projects p ON b.project_id = p.id
                    JOIN candidate_details cd ON c.id = cd.candidate_id
                    WHERE cd.resume_hash = ?
                    ORDER BY b.created_at DESC
                ''', (resume_hash,))
                
                history = [dict(row) for row in cursor.fetchall()]
                logger.info(f"Found {len(history)} entries for resume hash: {resume_hash[:8]}...")
                
                return history
                
        except Exception as e:
            logger.error(f"Error getting candidate cross-position history: {e}")
            return []
    
    def get_projects_by_position_type(self, position_type: str = None) -> List[Dict]:
        """Get projects grouped by position type."""
        try:
            with self.get_db() as conn:
                if position_type:
                    cursor = conn.execute('''
                        SELECT p.*, 
                               COUNT(DISTINCT c.id) as total_candidates,
                               COUNT(DISTINCT CASE WHEN c.selected = 1 THEN c.id END) as favorites_count
                        FROM projects p
                        LEFT JOIN batches b ON p.id = b.project_id
                        LEFT JOIN candidates c ON b.id = c.batch_id
                        WHERE p.position_type = ?
                        GROUP BY p.id
                        ORDER BY p.created_at DESC
                    ''', (position_type,))
                else:
                    cursor = conn.execute('''
                        SELECT p.*, 
                               COUNT(DISTINCT c.id) as total_candidates,
                               COUNT(DISTINCT CASE WHEN c.selected = 1 THEN c.id END) as favorites_count
                        FROM projects p
                        LEFT JOIN batches b ON p.id = b.project_id
                        LEFT JOIN candidates c ON b.id = c.batch_id
                        GROUP BY p.id
                        ORDER BY p.position_type, p.created_at DESC
                    ''')
                
                return [dict(row) for row in cursor.fetchall()]
                
        except Exception as e:
            logger.error(f"Error getting projects by position: {e}")
            return []
    
    def get_candidate_by_id(self, candidate_id: int) -> Optional[Dict]:
        """Get comprehensive candidate data by ID for the dedicated candidate page."""
        try:
            with self.get_db() as conn:
                cursor = conn.execute('''
                    SELECT c.*, cd.*, 
                           pr.name as project_name,
                           pr.job_description,
                           pr.position_type as job_position_type,
                           GROUP_CONCAT(p.name) as positions,
                           GROUP_CONCAT(cp.relevance_score) as position_scores
                    FROM candidates c
                    LEFT JOIN candidate_details cd ON c.id = cd.candidate_id
                    LEFT JOIN candidate_positions cp ON c.id = cp.candidate_id
                    LEFT JOIN positions p ON cp.position_id = p.id
                    LEFT JOIN batches b ON c.batch_id = b.id
                    LEFT JOIN projects pr ON b.project_id = pr.id
                    WHERE c.id = ?
                    GROUP BY c.id
                ''', (candidate_id,))
                
                candidate = cursor.fetchone()
                
                if candidate:
                    candidate_dict = dict(candidate)
                    
                    # Parse JSON fields safely
                    try:
                        if candidate_dict.get('analysis_data'):
                            candidate_dict['analysis_data'] = json.loads(candidate_dict['analysis_data'])
                        if candidate_dict.get('skills_json'):
                            candidate_dict['skills_json'] = json.loads(candidate_dict['skills_json'])
                        if candidate_dict.get('languages_json'):
                            candidate_dict['languages_json'] = json.loads(candidate_dict['languages_json'])
                        if candidate_dict.get('certifications_json'):
                            candidate_dict['certifications_json'] = json.loads(candidate_dict['certifications_json'])
                    except (json.JSONDecodeError, TypeError) as e:
                        logger.warning(f"JSON parsing error for candidate {candidate_id}: {e}")
                    
                    return candidate_dict
                
                return None
                
        except Exception as e:
            logger.error(f"Error getting candidate by ID {candidate_id}: {e}")
            return None

    def remove_candidate_from_favorites(self, candidate_id: int) -> bool:
        """Remove a candidate from favorites (unfavorite)."""
        try:
            with self.get_db() as conn:
                conn.execute('''
                    UPDATE candidates 
                    SET selected = 0, shortlisted = 0
                    WHERE id = ?
                ''', (candidate_id,))
                
                conn.commit()
                logger.info(f"Removed candidate {candidate_id} from favorites")
                return True
                
        except Exception as e:
            logger.error(f"Error removing candidate from favorites: {e}")
            return False
    
    def check_duplicate_job_description(self, job_hash: str) -> Optional[Dict]:
        """Check if a job description with the same hash already exists."""
        try:
            with self.get_db() as conn:
                cursor = conn.execute('''
                    SELECT * FROM projects 
                    WHERE job_description_hash = ?
                    ORDER BY created_at DESC
                    LIMIT 1
                ''', (job_hash,))
                
                row = cursor.fetchone()
                if row:
                    logger.info(f"Found duplicate job description: {row['name']} (Position: {row['position_type']})")
                    return dict(row)
                
                return None
                
        except Exception as e:
            logger.error(f"Error checking duplicate job description: {e}")
            return None

    def clear_all_data(self):
        """Clear all analysis data from the database (projects, candidates, batches)."""
        try:
            with self.get_db() as conn:
                # Clear in dependency order
                logger.info("Clearing all analysis data from database...")
                
                # Clear candidate details first (foreign key dependency)
                conn.execute('DELETE FROM candidate_details')
                
                # Clear candidate positions
                conn.execute('DELETE FROM candidate_positions')
                
                # Clear candidates (references batches)
                conn.execute('DELETE FROM candidates')
                
                # Clear batches (references projects)
                conn.execute('DELETE FROM batches')
                
                # Clear positions
                conn.execute('DELETE FROM positions')
                
                # Clear projects (parent table)
                conn.execute('DELETE FROM projects')
                
                # Reset autoincrement sequences
                conn.execute('DELETE FROM sqlite_sequence WHERE name IN ("projects", "batches", "candidates", "candidate_details", "positions", "candidate_positions")')
                
                conn.commit()
                logger.info("Successfully cleared all analysis data from database")
                
                return True
                
        except Exception as e:
            logger.error(f"Error clearing database: {e}")
            return False
    
    def get_database_stats(self):
        """Get statistics about current database contents."""
        try:
            with self.get_db() as conn:
                stats = {}
                
                # Count records in each table
                tables = ['projects', 'batches', 'candidates', 'candidate_details', 'positions', 'candidate_positions']
                
                for table in tables:
                    cursor = conn.execute(f'SELECT COUNT(*) as count FROM {table}')
                    count = cursor.fetchone()['count']
                    stats[table] = count
                
                # Get latest activity
                cursor = conn.execute('''
                    SELECT MAX(created_at) as latest_activity 
                    FROM projects
                ''')
                latest = cursor.fetchone()
                stats['latest_activity'] = latest['latest_activity'] if latest else None
                
                return stats
                
        except Exception as e:
            logger.error(f"Error getting database stats: {e}")
            return {}
    
    def create_template_cache_table(self):
        """Create template cache table if it doesn't exist."""
        try:
            with self.get_db() as conn:
                conn.execute('''
                    CREATE TABLE IF NOT EXISTS template_cache (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        job_hash TEXT UNIQUE NOT NULL,
                        position_type TEXT NOT NULL,
                        dynamic_template TEXT NOT NULL,
                        job_description_preview TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        used_count INTEGER DEFAULT 1,
                        last_used_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                # Create index for faster lookups
                conn.execute('''
                    CREATE INDEX IF NOT EXISTS idx_template_cache_job_hash 
                    ON template_cache(job_hash)
                ''')
                
                conn.commit()
                logger.info("✅ Template cache table created/verified")
                
        except Exception as e:
            logger.error(f"Error creating template cache table: {e}")
            raise
    
    def cache_dynamic_template(self, job_hash: str, position_type: str, dynamic_template: Dict[str, Any], 
                              job_description_preview: str = None):
        """Cache an AI-generated dynamic template."""
        try:
            self.create_template_cache_table()  # Ensure table exists
            
            with self.get_db() as conn:
                # Try to insert new template, or update existing one
                conn.execute('''
                    INSERT OR REPLACE INTO template_cache 
                    (job_hash, position_type, dynamic_template, job_description_preview, 
                     used_count, last_used_at)
                    VALUES (?, ?, ?, ?, 1, CURRENT_TIMESTAMP)
                ''', (
                    job_hash,
                    position_type,
                    json.dumps(dynamic_template),
                    job_description_preview[:200] if job_description_preview else None
                ))
                
                conn.commit()
                logger.info(f"🚀 Cached template for {position_type} (hash: {job_hash[:8]}...)")
                
        except Exception as e:
            logger.error(f"Error caching dynamic template: {e}")
            # Don't raise - caching is optional
    
    def get_cached_template(self, job_hash: str) -> Optional[Dict[str, Any]]:
        """Retrieve a cached dynamic template by job hash."""
        try:
            self.create_template_cache_table()  # Ensure table exists
            
            with self.get_db() as conn:
                cursor = conn.execute('''
                    SELECT dynamic_template, position_type, used_count
                    FROM template_cache 
                    WHERE job_hash = ?
                ''', (job_hash,))
                
                result = cursor.fetchone()
                
                if result:
                    # Update usage statistics
                    conn.execute('''
                        UPDATE template_cache 
                        SET used_count = used_count + 1, last_used_at = CURRENT_TIMESTAMP
                        WHERE job_hash = ?
                    ''', (job_hash,))
                    conn.commit()
                    
                    template_data = json.loads(result['dynamic_template'])
                    logger.info(f"📋 Retrieved cached template for {result['position_type']} (used {result['used_count'] + 1} times)")
                    
                    return template_data
                
                return None
                
        except Exception as e:
            logger.error(f"Error retrieving cached template: {e}")
            return None
    
    def clear_template_cache(self, older_than_days: int = None):
        """Clear template cache, optionally only entries older than specified days."""
        try:
            with self.get_db() as conn:
                if older_than_days:
                    conn.execute('''
                        DELETE FROM template_cache 
                        WHERE created_at < datetime('now', '-{} days')
                    '''.format(older_than_days))
                else:
                    conn.execute('DELETE FROM template_cache')
                
                deleted_count = conn.total_changes
                conn.commit()
                
                logger.info(f"🗑️ Cleared {deleted_count} templates from cache")
                return deleted_count
                
        except Exception as e:
            logger.error(f"Error clearing template cache: {e}")
            return 0
    
    def get_template_cache_stats(self) -> Dict[str, Any]:
        """Get statistics about template cache usage."""
        try:
            self.create_template_cache_table()  # Ensure table exists
            
            with self.get_db() as conn:
                # Get basic stats
                cursor = conn.execute('''
                    SELECT 
                        COUNT(*) as total_templates,
                        SUM(used_count) as total_uses,
                        AVG(used_count) as avg_uses_per_template,
                        MAX(used_count) as max_uses,
                        COUNT(DISTINCT position_type) as unique_positions
                    FROM template_cache
                ''')
                stats = dict(cursor.fetchone())
                
                # Get most used templates
                cursor = conn.execute('''
                    SELECT position_type, used_count, job_description_preview
                    FROM template_cache 
                    ORDER BY used_count DESC 
                    LIMIT 5
                ''')
                stats['top_templates'] = [dict(row) for row in cursor.fetchall()]
                
                # Get recent activity
                cursor = conn.execute('''
                    SELECT position_type, created_at, last_used_at
                    FROM template_cache 
                    ORDER BY last_used_at DESC 
                    LIMIT 5
                ''')
                stats['recent_usage'] = [dict(row) for row in cursor.fetchall()]
                
                return stats
                
        except Exception as e:
            logger.error(f"Error getting template cache stats: {e}")
            return {}
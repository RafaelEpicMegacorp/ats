import os
import json
import logging
from flask import Flask, render_template, request, jsonify, Response, stream_template
from werkzeug.utils import secure_filename
from werkzeug.exceptions import RequestEntityTooLarge
import tempfile
import time
from datetime import datetime
from dotenv import load_dotenv
import sqlite3
from contextlib import contextmanager

from utils.file_processor import FileProcessor
from utils.ai_analyzer import AIAnalyzer
from services.database_service import DatabaseService

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Configuration
app.config['MAX_CONTENT_LENGTH'] = int(os.getenv('MAX_CONTENT_LENGTH', 128 * 1024 * 1024))  # 128MB total
app.config['UPLOAD_FOLDER'] = os.getenv('UPLOAD_FOLDER', 'uploads')
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-key-change-in-production')

# File size limits
MAX_FILE_SIZE = int(os.getenv('MAX_FILE_SIZE', 5 * 1024 * 1024))  # 5MB per file
MAX_FILE_COUNT = 200  # Maximum number of files
CHUNK_SIZE = int(os.getenv('CHUNK_SIZE', 25))  # Process files in chunks for large batches

# Allowed file extensions
ALLOWED_EXTENSIONS = {'pdf', 'docx'}

# Database configuration
DATABASE_PATH = os.getenv('DATABASE_PATH', 'resume_screener.db')

@contextmanager
def get_db():
    """Get database connection with automatic cleanup."""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row  # Enable dict-like access to rows
    try:
        yield conn
    finally:
        conn.close()

def init_database():
    """Initialize database with required tables."""
    with get_db() as conn:
        # Projects/Sessions table
        conn.execute('''
            CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                job_description TEXT,
                position_type TEXT,  -- AI-classified position (Backend Developer, Frontend Developer, etc.)
                job_description_hash TEXT,  -- Hash of job description for duplicate detection
                position_requirements TEXT,  -- JSON string of extracted requirements
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                settings TEXT  -- JSON string for project settings
            )
        ''')
        
        # Batches table
        conn.execute('''
            CREATE TABLE IF NOT EXISTS batches (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER,
                name TEXT NOT NULL,
                total_files INTEGER,
                processed_files INTEGER,
                status TEXT DEFAULT 'pending',  -- pending, processing, completed, failed
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                completed_at TIMESTAMP,
                FOREIGN KEY (project_id) REFERENCES projects (id)
            )
        ''')
        
        # Candidates table
        conn.execute('''
            CREATE TABLE IF NOT EXISTS candidates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                batch_id INTEGER,
                filename TEXT NOT NULL,
                candidate_name TEXT,
                overall_score INTEGER,
                analysis_data TEXT,  -- JSON string with full analysis
                original_resume_text TEXT,  -- Full original CV content
                selected BOOLEAN DEFAULT 0,
                shortlisted BOOLEAN DEFAULT 0,
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (batch_id) REFERENCES batches (id)
            )
        ''')
        
        # Add the original_resume_text column to existing databases
        try:
            conn.execute('ALTER TABLE candidates ADD COLUMN original_resume_text TEXT')
        except sqlite3.OperationalError:
            # Column already exists, ignore
            pass
        
        # Add position classification columns to existing projects table
        position_columns = [
            ('position_type', 'TEXT'),
            ('job_description_hash', 'TEXT'), 
            ('position_requirements', 'TEXT')
        ]
        
        for column_name, column_type in position_columns:
            try:
                conn.execute(f'ALTER TABLE projects ADD COLUMN {column_name} {column_type}')
            except sqlite3.OperationalError:
                # Column already exists, ignore
                pass
        
        # Comparisons table for comparing candidates across batches
        conn.execute('''
            CREATE TABLE IF NOT EXISTS comparisons (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER,
                name TEXT NOT NULL,
                candidate_ids TEXT,  -- JSON array of candidate IDs
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (project_id) REFERENCES projects (id)
            )
        ''')
        
        # Positions table for AI-classified job positions
        conn.execute('''
            CREATE TABLE IF NOT EXISTS positions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                description TEXT,
                requirements TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Enhanced candidate details extracted by AI
        conn.execute('''
            CREATE TABLE IF NOT EXISTS candidate_details (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                candidate_id INTEGER REFERENCES candidates(id),
                email TEXT,
                phone TEXT,
                country TEXT,
                city TEXT,
                years_experience INTEGER,
                education_level TEXT,
                linkedin_url TEXT,
                github_url TEXT,
                portfolio_url TEXT,
                skills_json TEXT,  -- JSON array of technical skills
                languages_json TEXT,  -- JSON array of languages
                certifications_json TEXT,  -- JSON array of certifications
                resume_hash TEXT UNIQUE,  -- For deduplication
                extracted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (candidate_id) REFERENCES candidates (id)
            )
        ''')
        
        # Many-to-many relationship between candidates and positions
        conn.execute('''
            CREATE TABLE IF NOT EXISTS candidate_positions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                candidate_id INTEGER REFERENCES candidates(id),
                position_id INTEGER REFERENCES positions(id),
                relevance_score INTEGER,  -- 0-100 how relevant for this position
                is_primary_position BOOLEAN DEFAULT 0,  -- Main position fit
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (candidate_id) REFERENCES candidates (id),
                FOREIGN KEY (position_id) REFERENCES positions (id)
            )
        ''')
        
        # Add indexes for performance
        conn.execute('CREATE INDEX IF NOT EXISTS idx_candidates_batch_id ON candidates(batch_id)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_candidate_details_candidate_id ON candidate_details(candidate_id)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_candidate_details_resume_hash ON candidate_details(resume_hash)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_candidate_positions_candidate_id ON candidate_positions(candidate_id)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_candidate_positions_position_id ON candidate_positions(position_id)')
        
        # Insert default positions if they don't exist
        default_positions = [
            ('Backend Developer', 'Server-side development with databases and APIs', 'Python, Django, Flask, FastAPI, databases'),
            ('Frontend Developer', 'Client-side development with modern frameworks', 'JavaScript, React, Vue, Angular, CSS, HTML'),
            ('Full Stack Developer', 'Both frontend and backend development', 'JavaScript, Python, React, Django, databases'),
            ('DevOps Engineer', 'Infrastructure and deployment automation', 'Docker, Kubernetes, AWS, CI/CD, monitoring'),
            ('Data Engineer', 'Data pipeline and analytics infrastructure', 'Python, SQL, Spark, Kafka, data warehouses'),
            ('Mobile Developer', 'Mobile application development', 'React Native, Flutter, iOS, Android'),
            ('QA Engineer', 'Quality assurance and testing', 'Automation testing, manual testing, test frameworks')
        ]
        
        for name, description, requirements in default_positions:
            conn.execute('''
                INSERT OR IGNORE INTO positions (name, description, requirements)
                VALUES (?, ?, ?)
            ''', (name, description, requirements))
        
        conn.commit()
        logger.info("Database initialized successfully with enhanced schema")

def allowed_file(filename):
    """Check if file has allowed extension."""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def format_file_size(size_bytes):
    """Format file size in human readable format."""
    if size_bytes == 0:
        return "0 B"
    size_names = ["B", "KB", "MB", "GB"]
    i = 0
    while size_bytes >= 1024.0 and i < len(size_names) - 1:
        size_bytes /= 1024.0
        i += 1
    return f"{size_bytes:.1f} {size_names[i]}"

def validate_uploaded_files(jd_file, resume_files):
    """
    Comprehensive validation of uploaded files.
    Returns (is_valid, error_message, file_info)
    """
    logger.info(f"=== FILE VALIDATION START ===")
    errors = []
    file_info = {
        'total_files': len(resume_files) + 1,  # +1 for job description
        'resume_count': len(resume_files),
        'total_size': 0,
        'valid_resumes': [],
        'invalid_resumes': []
    }
    
    logger.info(f"Validating {len(resume_files)} resume files + 1 job description")
    
    # Validate job description
    logger.info(f"JD File validation - File: {jd_file}, Filename: {jd_file.filename if jd_file else 'None'}")
    if not jd_file or jd_file.filename == '':
        logger.error("Job description validation failed: No file provided")
        errors.append("No job description file provided")
    elif not allowed_file(jd_file.filename):
        logger.error(f"Job description validation failed: Invalid file type '{jd_file.filename}'")
        errors.append(f"Job description file '{jd_file.filename}' must be PDF or DOCX")
    else:
        # Check job description file size
        try:
            current_pos = jd_file.tell()
            jd_file.seek(0, 2)
            jd_size = jd_file.tell()
            jd_file.seek(current_pos)
            
            if jd_size > MAX_FILE_SIZE:
                logger.error(f"Job description validation failed: File too large ({jd_size} bytes)")
                errors.append(f"Job description file '{jd_file.filename}' is too large ({format_file_size(jd_size)}). Maximum {format_file_size(MAX_FILE_SIZE)} per file.")
                
        except Exception as jd_size_error:
            logger.warning(f"Could not determine job description file size: {jd_size_error}")
            # Continue without size check
        
        logger.info(f"Job description validation passed: '{jd_file.filename}'")
    
    # Validate resume files
    logger.info(f"Resume files validation - Count: {len(resume_files) if resume_files else 0}")
    if not resume_files:
        logger.error("Resume validation failed: No files provided")
        errors.append("No resume files provided")
    elif len(resume_files) > MAX_FILE_COUNT:
        logger.error(f"Resume validation failed: Too many files ({len(resume_files)} > {MAX_FILE_COUNT})")
        errors.append(f"Too many resume files ({len(resume_files)}). Maximum {MAX_FILE_COUNT} files allowed.")
    else:
        logger.info(f"Processing {len(resume_files)} resume files for validation")
        for i, resume_file in enumerate(resume_files):
            file_errors = []
            
            if resume_file.filename == '':
                file_errors.append("Empty filename")
            elif not allowed_file(resume_file.filename):
                file_errors.append("Invalid file type (only PDF and DOCX allowed)")
            
            # Check file size using proper Flask method
            try:
                # Save current position
                current_pos = resume_file.tell()
                # Seek to end to get size
                resume_file.seek(0, 2)
                file_size = resume_file.tell()
                # Return to original position
                resume_file.seek(current_pos)
                
                if file_size > MAX_FILE_SIZE:
                    file_errors.append(f"File too large ({format_file_size(file_size)}). Maximum {format_file_size(MAX_FILE_SIZE)} per file.")
                elif file_size == 0:
                    file_errors.append("File is empty")
                else:
                    file_info['total_size'] += file_size
                    
            except Exception as size_error:
                logger.warning(f"Could not determine file size for '{resume_file.filename}': {size_error}")
                # Continue without size check if we can't determine it
            
            if file_errors:
                logger.warning(f"Resume file {i+1}/{len(resume_files)} validation failed: '{resume_file.filename}' - {file_errors}")
                file_info['invalid_resumes'].append({
                    'filename': resume_file.filename,
                    'errors': file_errors
                })
                errors.append(f"'{resume_file.filename}': {', '.join(file_errors)}")
            else:
                logger.debug(f"Resume file {i+1}/{len(resume_files)} validation passed: '{resume_file.filename}'")
                file_info['valid_resumes'].append(resume_file)
    
    # Check total size
    logger.info(f"Checking total size: {format_file_size(file_info['total_size'])} / {format_file_size(app.config['MAX_CONTENT_LENGTH'])}")
    if file_info['total_size'] > app.config['MAX_CONTENT_LENGTH']:
        logger.error(f"Total size validation failed: {file_info['total_size']} > {app.config['MAX_CONTENT_LENGTH']}")
        errors.append(f"Total file size too large ({format_file_size(file_info['total_size'])}). Maximum {format_file_size(app.config['MAX_CONTENT_LENGTH'])} total.")
    
    is_valid = len(errors) == 0 and len(file_info['valid_resumes']) > 0
    error_message = "\n".join(errors) if errors else None
    
    logger.info(f"=== FILE VALIDATION COMPLETE ===")
    logger.info(f"Valid: {is_valid}, Errors: {len(errors)}, Valid resumes: {len(file_info['valid_resumes'])}")
    
    if errors:
        logger.error(f"Validation errors: {errors}")
    
    return is_valid, error_message, file_info

def create_upload_folder():
    """Create upload folder if it doesn't exist."""
    upload_folder = app.config['UPLOAD_FOLDER']
    if not os.path.exists(upload_folder):
        os.makedirs(upload_folder)
        logger.info(f"Created upload folder: {upload_folder}")

@app.route('/')
def index():
    """Main page."""
    return render_template('index.html')

@app.route('/candidate/<int:candidate_id>')
def candidate_detail(candidate_id):
    """Dedicated candidate administration page."""
    # Initialize database service
    db_service = DatabaseService(DATABASE_PATH)
    
    try:
        # Get candidate data from database
        candidate_data = db_service.get_candidate_by_id(candidate_id)
        
        if not candidate_data:
            return render_template('404.html'), 404
            
        return render_template('candidate_detail.html', candidate=candidate_data)
    
    except Exception as e:
        logger.error(f"Error loading candidate {candidate_id}: {str(e)}")
        return render_template('error.html', error="Failed to load candidate details"), 500

@app.route('/favicon.ico')
def favicon():
    """Serve favicon to prevent 404 errors."""
    return app.send_static_file('favicon.ico')

@app.route('/health')
def health_check():
    """Health check endpoint."""
    return jsonify({
        'status': 'healthy',
        'timestamp': time.time(),
        'version': '1.0.0'
    })

@app.route('/analyze', methods=['POST'])
def analyze_resumes():
    """
    Analyze resumes against job description.
    Expects multipart form with 'job_description' file and multiple 'resumes' files.
    Returns streaming response with progress updates.
    """
    try:
        logger.info("=== ANALYZE ENDPOINT CALLED ===")
        
        # Get uploaded files
        jd_file = request.files.get('job_description')
        resume_files = request.files.getlist('resumes')
        
        logger.info(f"Received files - JD: {jd_file.filename if jd_file else 'None'}, Resumes: {len(resume_files) if resume_files else 0}")
        
        # Log request details for debugging
        logger.info(f"Request content length: {request.content_length}")
        logger.info(f"Request content type: {request.content_type}")
        
        # Comprehensive file validation
        logger.info("Starting file validation...")
        is_valid, error_message, file_info = validate_uploaded_files(jd_file, resume_files)
        
        if not is_valid:
            logger.error(f"File validation failed: {error_message}")
            return jsonify({
                'error': 'File validation failed',
                'details': error_message,
                'file_info': file_info
            }), 400
        
        # Use only valid resume files for processing
        valid_resume_files = file_info['valid_resumes']
        logger.info(f"Processing {len(valid_resume_files)} valid resume files out of {file_info['resume_count']} uploaded")
        
        # Initialize analyzer and database service
        analyzer = AIAnalyzer()
        db_service = DatabaseService()
        
        # Save all files before creating generator to avoid Flask file closure issue
        temp_dir = tempfile.mkdtemp()
        try:
            # Save and process job description
            jd_filename = secure_filename(jd_file.filename)
            jd_path = os.path.join(temp_dir, jd_filename)
            jd_file.save(jd_path)
            
            logger.info(f"Processing job description: {jd_filename}")
            jd_text = FileProcessor.extract_text_from_file(jd_path)
            
            if not jd_text:
                return jsonify({
                    'error': 'Failed to extract text from job description',
                    'details': f'Could not read content from {jd_filename}. Please ensure it\'s a valid PDF or DOCX file.'
                }), 400
            
            # Process and classify job description
            from utils.job_classifier import JobDescriptionClassifier
            job_classifier = JobDescriptionClassifier()
            
            jd_classification = job_classifier.classify_job_description(jd_text)
            
            # Check for duplicate job descriptions
            duplicate_jd = db_service.check_duplicate_job_description(jd_classification['job_description_hash'])
            if duplicate_jd:
                logger.info(f"Similar job description found: {duplicate_jd['name']} (Position: {duplicate_jd['position_type']})")
            
            # Create project with position classification
            project_name = f"{jd_classification.get('position_type', 'Analysis')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            project_id = db_service.create_project(
                name=project_name,
                job_description=jd_text,
                position_type=jd_classification.get('position_type'),
                job_description_hash=jd_classification.get('job_description_hash'),
                position_requirements=jd_classification
            )
            
            # Create batch for this analysis
            batch_id = db_service.create_batch(
                project_id=project_id,
                name=f"Batch_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                total_files=len(valid_resume_files)
            )
            
            # Save resume files and extract text (only valid ones)
            resume_data = []
            total_resumes = len(valid_resume_files)
            
            logger.info(f"Processing {total_resumes} valid resume files")
            
            for i, resume_file in enumerate(valid_resume_files):
                filename = secure_filename(resume_file.filename)
                resume_path = os.path.join(temp_dir, filename)
                
                try:
                    resume_file.save(resume_path)
                    
                    # Extract text with better error handling
                    resume_text = FileProcessor.extract_text_from_file(resume_path)
                    
                    if resume_text and resume_text.strip():
                        resume_data.append({
                            'filename': filename,
                            'text': resume_text,
                            'path': resume_path,
                            'file_size': getattr(resume_file, 'content_length', 0)
                        })
                        logger.info(f"Successfully processed resume: {filename}")
                    else:
                        logger.warning(f"No text content extracted from: {filename}")
                        resume_data.append({
                            'filename': filename,
                            'text': '',
                            'path': resume_path,
                            'error': True,
                            'error_message': 'No text content could be extracted from this file'
                        })
                        
                except Exception as file_error:
                    logger.error(f"Error processing file {filename}: {str(file_error)}")
                    resume_data.append({
                        'filename': filename,
                        'text': '',
                        'path': '',
                        'error': True,
                        'error_message': f'File processing error: {str(file_error)}'
                    })
            
            # Check if we have at least some processable files
            valid_resumes = [r for r in resume_data if not r.get('error')]
            if not valid_resumes:
                error_details = []
                for resume in resume_data:
                    if resume.get('error'):
                        error_details.append(f"{resume['filename']}: {resume.get('error_message', 'Unknown error')}")
                
                return jsonify({
                    'error': 'No resume files could be processed successfully',
                    'details': 'All files failed processing:\n' + '\n'.join(error_details)
                }), 400
            
            # Log processing summary
            failed_count = len(resume_data) - len(valid_resumes)
            if failed_count > 0:
                logger.warning(f"{failed_count} out of {len(resume_data)} files failed processing")
            
            # Log batch size and processing strategy
            if len(resume_data) > 50:
                logger.info(f"Large batch detected: {len(resume_data)} files. Will use chunked processing with {CHUNK_SIZE} files per chunk.")

        except Exception as e:
            # Clean up temp directory on error
            import shutil
            shutil.rmtree(temp_dir, ignore_errors=True)
            logger.error(f"Error processing files: {str(e)}")
            return jsonify({'error': f'Error processing files: {str(e)}'}), 500
        
        def _estimate_remaining_time(current, total, start_time):
            """Estimate remaining processing time based on current progress."""
            if current <= 0:
                return "Calculating..."
            
            # Handle completion case
            if current >= total:
                return "0s"
            
            elapsed = time.time() - start_time
            avg_time_per_item = elapsed / current
            remaining_items = total - current
            remaining_seconds = int(avg_time_per_item * remaining_items)
            
            # Handle very small remaining times
            if remaining_seconds <= 0:
                return "< 1s"
            elif remaining_seconds < 60:
                return f"{remaining_seconds}s"
            else:
                minutes = remaining_seconds // 60
                seconds = remaining_seconds % 60
                if seconds > 0:
                    return f"{minutes}m {seconds}s"
                else:
                    return f"{minutes}m"
        
        def generate_analysis():
            """Generator function for streaming analysis results with chunked processing."""
            try:
                # Initialize debug capture system
                from utils.debug_logger import DebugCapture, AIAnalysisDebugger, PositionAnalysisDebugger
                
                debug_capture = DebugCapture()
                ai_debugger = AIAnalysisDebugger()
                position_debugger = PositionAnalysisDebugger()
                
                # Start debug logging
                with debug_capture.capture_logs() as debug_handler:
                    
                    # Send initial debug setup
                    debug_data = {
                        'type': 'debug_init',
                        'message': 'AI Analysis Debug Console Initialized',
                        'job_description_preview': jd_text[:200] + "..." if len(jd_text) > 200 else jd_text,
                        'position_type': jd_classification.get('position_type', 'Unknown'),
                        'total_candidates': len(resume_data)
                    }
                    yield f"data: {json.dumps(debug_data)}\n\n"
                    
                    # Send job classification debug info
                    position_debug_data = {
                        'type': 'position_detection',
                        'position_type': jd_classification.get('position_type', 'Unknown'),
                        'industry_context': jd_classification.get('industry_context', 'Unknown'),
                        'experience_level': jd_classification.get('experience_level', 'Unknown'),
                        'scoring_categories': jd_classification.get('scoring_categories', {}),
                        'confidence': jd_classification.get('confidence', 0),
                        'reasoning': f"AI detected this as a {jd_classification.get('position_type')} role based on job requirements and industry context."
                    }
                    yield f"data: {json.dumps(position_debug_data)}\n\n"
                
                # Analyze resumes with chunked processing for large batches
                results = []
                start_time = time.time()
                total_tokens = 0
                
                # Determine if we need chunked processing
                use_chunked = len(resume_data) > 50
                chunk_size = CHUNK_SIZE if use_chunked else len(resume_data)
                
                if use_chunked:
                    logger.info(f"Using chunked processing: {len(resume_data)} files in chunks of {chunk_size}")
                
                for i, resume in enumerate(resume_data, 1):
                    resume_start_time = time.time()
                    
                    # Memory management for large batches - cleanup after each chunk
                    if use_chunked and i % chunk_size == 0 and i > 0:
                        logger.info(f"Completed chunk: {i}/{len(resume_data)} files processed. Running cleanup...")
                        import gc
                        gc.collect()  # Force garbage collection
                    
                    # Stage 1: File Processing Complete (already done)
                    stage_data = {
                        'type': 'progress',
                        'current': i,
                        'total': len(resume_data),
                        'filename': resume['filename'],
                        'stage': 'file_processed',
                        'stage_description': 'Text extracted successfully',
                        'stage_progress': 100,
                        'overall_progress': ((i-1) / len(resume_data)) * 100,
                        'processing_time': 0,
                        'estimated_time_remaining': _estimate_remaining_time(i-1, len(resume_data), start_time) if i > 1 else 'Calculating...'
                    }
                    yield f"data: {json.dumps(stage_data)}\n\n"
                    
                    # Stage 2: AI Analysis Starting
                    stage_data.update({
                        'stage': 'ai_analysis',
                        'stage_description': 'Sending to AI for analysis...',
                        'stage_progress': 0
                    })
                    yield f"data: {json.dumps(stage_data)}\n\n"
                    
                    # Analyze resume
                    if resume.get('error'):
                        # Stage 3: Error handling
                        stage_data.update({
                            'stage': 'error',
                            'stage_description': 'File processing error',
                            'stage_progress': 100,
                            'error_message': 'Failed to extract text from file'
                        })
                        yield f"data: {json.dumps(stage_data)}\n\n"
                        
                        # Add error entry
                        results.append({
                            'candidate_file': resume['filename'],
                            'overall_score': 0,
                            'candidate_name': 'Processing Error',
                            'summary': 'Failed to extract text from this file',
                            'error': True
                        })
                    else:
                        # Stage 2: AI Analysis in progress
                        stage_data.update({
                            'stage': 'ai_analysis',
                            'stage_description': 'AI analyzing candidate profile...',
                            'stage_progress': 50
                        })
                        yield f"data: {json.dumps(stage_data)}\n\n"
                        
                        # Check for duplicate candidate first
                        from utils.position_classifier import PositionClassifier
                        position_classifier = PositionClassifier()
                        resume_hash = position_classifier.generate_resume_hash(resume['text'])
                        
                        # Define current_position_type at the start for debug logging
                        current_position_type = jd_classification.get('position_type', 'Backend Developer')
                        
                        # Check if candidate already exists in database and get cross-position history
                        duplicate_candidate = db_service.check_duplicate_candidate(resume_hash)
                        candidate_history = db_service.get_candidate_cross_position_history(resume_hash)
                        
                        if duplicate_candidate:
                            # Check if the cached analysis is for the same position type
                            cached_position_compatible = False
                            
                            # Get position information for enhanced messaging
                            position_context = ""
                            if candidate_history:
                                positions_seen = list(set(h.get('position_type') for h in candidate_history if h.get('position_type')))
                                
                                # Check if we have analysis for this exact position type
                                if current_position_type in positions_seen:
                                    cached_position_compatible = True
                                    position_context = f" (Using {current_position_type} analysis from cache)"
                                elif len(positions_seen) > 1:
                                    position_context = f" (Previously seen in: {', '.join(positions_seen)}, re-analyzing for {current_position_type})"
                                elif len(positions_seen) == 1 and positions_seen[0]:
                                    position_context = f" (Re-analyzing: was {positions_seen[0]}, now {current_position_type})"
                            
                            # Only use cached data if it's for the same position type
                            if cached_position_compatible:
                                # Skip analysis, use existing data with enhanced messaging
                                stage_data.update({
                                    'stage': 'duplicate_found',
                                    'stage_description': f'Duplicate found - using cached {current_position_type} analysis from "{duplicate_candidate["candidate_name"]}"{position_context}',
                                    'stage_progress': 100,
                                    'duplicate': True,
                                    'existing_candidate': duplicate_candidate['candidate_name'],
                                    'candidate_name': duplicate_candidate['candidate_name'],
                                    'score': duplicate_candidate['overall_score'],
                                    'cross_position_history': candidate_history,
                                    'position_compatible': True
                                })
                                yield f"data: {json.dumps(stage_data)}\n\n"
                                
                                # Use existing analysis data (position-compatible)
                                try:
                                    existing_analysis = json.loads(duplicate_candidate['analysis_data'])
                                    existing_analysis['duplicate'] = True
                                    existing_analysis['original_candidate_id'] = duplicate_candidate['id']
                                    existing_analysis['id'] = duplicate_candidate['id']  # Add ID for frontend
                                    analysis = existing_analysis
                                    
                                    logger.info(f"Using cached {current_position_type} analysis for {resume['filename']}")
                                    
                                except (json.JSONDecodeError, KeyError):
                                    logger.warning(f"Cached analysis data corrupted for {resume['filename']}, performing fresh analysis")
                                    # Fallback to new analysis if data is corrupted
                                    analysis = analyzer.comprehensive_analysis(
                                        job_description=jd_text,
                                        resume_text=resume['text'],
                                        candidate_name=resume['filename']
                                    )
                            else:
                                # Position type mismatch - perform fresh analysis for this position
                                logger.info(f"Position type changed for {resume['filename']}: performing fresh {current_position_type} analysis")
                                
                                stage_data.update({
                                    'stage': 'position_reanalysis',
                                    'stage_description': f'Known candidate - performing fresh {current_position_type} analysis{position_context}',
                                    'stage_progress': 30,
                                    'duplicate': True,
                                    'existing_candidate': duplicate_candidate['candidate_name'],
                                    'candidate_name': duplicate_candidate['candidate_name'],
                                    'cross_position_history': candidate_history,
                                    'position_compatible': False,
                                    'reanalyzing_for_position': current_position_type
                                })
                                yield f"data: {json.dumps(stage_data)}\n\n"
                                
                                # Perform fresh analysis for the new position type
                                # Capture AI analysis debug data
                                ai_debug_step = ai_debugger.start_step(
                                    f"analyzing_{resume['filename']}", 
                                    f"AI analyzing {resume['filename']} for {current_position_type}"
                                )
                                
                                analysis = analyzer.comprehensive_analysis(
                                    job_description=jd_text,
                                    resume_text=resume['text'],
                                    candidate_name=resume['filename']
                                )
                                
                                ai_debugger.complete_step(ai_debug_step, analysis)
                                
                                # Send debug data for this candidate
                                if analysis:
                                    candidate_debug_data = {
                                        'type': 'candidate_analysis', 
                                        'filename': resume['filename'],
                                        'candidate_name': analysis.get('candidate_name', 'Unknown'),
                                        'overall_score': analysis.get('overall_score', 0),
                                        'detailed_scores': analysis.get('detailed_scores', {}),
                                        'ai_reasoning': analysis.get('summary', ''),
                                        'strengths': analysis.get('strengths', []),
                                        'improvement_areas': analysis.get('improvement_areas', []),
                                        'recommendation': analysis.get('recommendation', 'UNKNOWN')
                                    }
                                    yield f"data: {json.dumps(candidate_debug_data)}\n\n"
                                
                                if analysis:
                                    # Mark as duplicate but with fresh analysis
                                    analysis['duplicate'] = True
                                    analysis['original_candidate_id'] = duplicate_candidate['id']
                                    analysis['cross_position_reanalysis'] = True
                                    analysis['previous_positions'] = positions_seen
                        else:
                            # Perform comprehensive analysis for new candidate
                            stage_data.update({
                                'stage': 'ai_analysis',
                                'stage_description': 'AI analyzing (position + details + matching)...',
                                'stage_progress': 30
                            })
                            yield f"data: {json.dumps(stage_data)}\n\n"
                            
                            # Capture AI analysis debug data for new candidate
                            ai_debug_step = ai_debugger.start_step(
                                f"analyzing_{resume['filename']}", 
                                f"AI analyzing new candidate {resume['filename']} for {current_position_type}"
                            )
                            
                            analysis = analyzer.comprehensive_analysis(
                                job_description=jd_text,
                                resume_text=resume['text'],
                                candidate_name=resume['filename']
                            )
                            
                            ai_debugger.complete_step(ai_debug_step, analysis)
                            
                            # Send debug data for this new candidate
                            if analysis:
                                candidate_debug_data = {
                                    'type': 'candidate_analysis',
                                    'filename': resume['filename'],
                                    'candidate_name': analysis.get('candidate_name', 'Unknown'),
                                    'overall_score': analysis.get('overall_score', 0),
                                    'detailed_scores': analysis.get('detailed_scores', {}),
                                    'ai_reasoning': analysis.get('summary', ''),
                                    'strengths': analysis.get('strengths', []),
                                    'improvement_areas': analysis.get('improvement_areas', []),
                                    'recommendation': analysis.get('recommendation', 'UNKNOWN')
                                }
                                yield f"data: {json.dumps(candidate_debug_data)}\n\n"
                        
                        resume_processing_time = time.time() - resume_start_time
                        
                        if analysis:
                            # Stage 3: Scoring Complete
                            tokens_used = analysis.get('tokens_used', 0)
                            total_tokens += tokens_used
                            candidate_name = analysis.get('candidate_name', 'Unknown')
                            score = analysis.get('overall_score', 0)
                            
                            stage_data.update({
                                'stage': 'completed',
                                'stage_description': f'Analysis complete - Score: {score}',
                                'stage_progress': 100,
                                'overall_progress': (i / len(resume_data)) * 100,
                                'processing_time': round(resume_processing_time, 1),
                                'tokens_used': tokens_used,
                                'total_tokens': total_tokens,
                                'candidate_name': candidate_name,
                                'score': score,
                                'estimated_time_remaining': _estimate_remaining_time(i, len(resume_data), start_time)
                            })
                            yield f"data: {json.dumps(stage_data)}\n\n"
                            
                            # Save comprehensive candidate analysis to database (skip if duplicate)
                            if not analysis.get('duplicate'):
                                try:
                                    candidate_id = db_service.save_comprehensive_candidate(
                                        batch_id=batch_id,
                                        filename=resume['filename'],
                                        analysis_data=analysis,
                                        original_text=resume['text']
                                    )
                                    
                                    # Add candidate ID to analysis result for frontend
                                    analysis['id'] = candidate_id
                                    
                                    # Update batch progress
                                    db_service.update_batch_progress(batch_id, i, 'processing')
                                    
                                    logger.info(f"Saved candidate to database: ID {candidate_id}")
                                except Exception as db_error:
                                    logger.error(f"Failed to save candidate to database: {str(db_error)}")
                                    # Continue processing even if database save fails
                            else:
                                logger.info(f"Skipped database save for duplicate: {resume['filename']}")
                            
                            results.append(analysis)
                        else:
                            # Stage 3: Analysis failed
                            stage_data.update({
                                'stage': 'error',
                                'stage_description': 'AI analysis failed',
                                'stage_progress': 100,
                                'error_message': 'AI analysis returned no results',
                                'processing_time': round(resume_processing_time, 1)
                            })
                            yield f"data: {json.dumps(stage_data)}\n\n"
                            
                            # Analysis failed
                            results.append({
                                'candidate_file': resume['filename'],
                                'overall_score': 0,
                                'candidate_name': 'Analysis Failed',
                                'summary': 'AI analysis failed for this resume',
                                'error': True
                            })
                    
                    # Small delay to make progress visible
                    time.sleep(0.1)
                
                # Generate summary statistics
                statistics = analyzer.get_summary_statistics(results)
                total_processing_time = time.time() - start_time
                
                # Sort results by overall score
                results.sort(key=lambda x: x.get('overall_score', 0), reverse=True)
                
                # Get AI-generated dynamic template for frontend UI adaptation
                dynamic_template = jd_classification.get('dynamic_template', {})
                
                # Send final debug summary
                final_debug_data = {
                    'type': 'debug_summary',
                    'total_candidates_analyzed': len(results),
                    'analysis_steps_completed': len(ai_debugger.analysis_steps),
                    'ai_decisions_made': len(ai_debugger.ai_decisions),
                    'debug_summary': ai_debugger.get_debug_summary(),
                    'captured_logs': debug_handler.get_logs()[-10:] if hasattr(debug_handler, 'get_logs') else [],  # Last 10 logs
                    'processing_time': round(total_processing_time, 2)
                }
                yield f"data: {json.dumps(final_debug_data)}\n\n"
                
                # Send completion data with enhanced metrics and position metadata
                completion_data = {
                    'type': 'complete',
                    'results': results,
                    'statistics': statistics,
                    'total_processed': len(results),
                    'position_metadata': {
                        'position_type': jd_classification.get('position_type', 'Backend Developer'),
                        'position_requirements': jd_classification.get('key_requirements', []),
                        'key_skills': jd_classification.get('technical_skills', []),
                        'scoring_categories': dynamic_template.get('scoring_categories', {}),
                        'system_message': dynamic_template.get('system_message', ''),
                        'experience_level': jd_classification.get('experience_level', 'Mid'),
                        'industry_context': jd_classification.get('industry_context', 'Technology'),
                        'template_source': jd_classification.get('template_source', 'unknown')
                    },
                    'performance_metrics': {
                        'total_processing_time': round(total_processing_time, 1),
                        'average_time_per_resume': round(total_processing_time / len(results), 1),
                        'total_tokens_used': total_tokens,
                        'average_tokens_per_resume': round(total_tokens / len(results)) if results else 0,
                        'processing_speed': f"{round(len(results) / total_processing_time * 60, 1)} resumes/min"
                    }
                }
                
                yield f"data: {json.dumps(completion_data)}\n\n"
                
                logger.info(f"Analysis completed. Processed {len(results)} resumes in {round(total_processing_time, 1)}s using {total_tokens} tokens.")
                
            except Exception as e:
                error_data = {
                    'type': 'error',
                    'message': str(e)
                }
                yield f"data: {json.dumps(error_data)}\n\n"
                logger.error(f"Analysis failed: {str(e)}")
            
            finally:
                # Clean up temporary directory
                import shutil
                try:
                    shutil.rmtree(temp_dir, ignore_errors=True)
                    logger.info(f"Cleaned up temporary directory: {temp_dir}")
                except Exception as cleanup_error:
                    logger.warning(f"Error cleaning up temp directory: {cleanup_error}")
        
        # Return streaming response
        return Response(
            generate_analysis(),
            mimetype='text/plain',
            headers={
                'Cache-Control': 'no-cache',
                'Connection': 'keep-alive',
                'X-Accel-Buffering': 'no'  # Disable nginx buffering
            }
        )
        
    except RequestEntityTooLarge:
        max_size_mb = app.config['MAX_CONTENT_LENGTH'] / (1024 * 1024)
        return jsonify({
            'error': f'Total upload size too large. Maximum {max_size_mb:.0f}MB allowed for all files combined.',
            'details': 'Try reducing the number of files or compress larger files before uploading.',
            'limits': {
                'max_total_size': f'{max_size_mb:.0f}MB',
                'max_file_size': f'{MAX_FILE_SIZE / (1024 * 1024):.0f}MB per file',
                'max_files': MAX_FILE_COUNT
            }
        }), 413
    except Exception as e:
        error_msg = str(e)
        logger.error(f"Unexpected error in analyze_resumes: {error_msg}")
        
        # Provide specific error messages for common large batch issues
        if "memory" in error_msg.lower() or "out of memory" in error_msg.lower():
            return jsonify({
                'error': 'Memory limit exceeded',
                'details': f'The batch is too large for available memory. Try processing fewer files (recommended: 50-75 files per batch).',
                'suggestion': 'Split your files into smaller batches for better performance.'
            }), 500
        elif "timeout" in error_msg.lower():
            return jsonify({
                'error': 'Processing timeout',
                'details': f'The batch took too long to process. Large batches may exceed timeout limits.',
                'suggestion': 'Try smaller batches of 25-50 files for optimal processing time.'
            }), 500
        elif "disk" in error_msg.lower() or "space" in error_msg.lower():
            return jsonify({
                'error': 'Disk space error',
                'details': f'Insufficient disk space for processing this batch size.',
                'suggestion': 'Reduce batch size or contact administrator.'
            }), 500
        else:
            return jsonify({
                'error': 'Processing failed',
                'details': f'An error occurred during batch processing. For large batches (100+ files), try smaller batches.',
                'technical_details': error_msg
            }), 500

# ===== POSITION MANAGEMENT API ENDPOINTS =====

@app.route('/api/positions', methods=['GET'])
def get_positions():
    """Get all positions with candidate counts."""
    try:
        db_service = DatabaseService()
        positions = db_service.get_all_positions_with_counts()
        
        return jsonify({
            'success': True,
            'positions': positions,
            'total_positions': len(positions)
        })
        
    except Exception as e:
        logger.error(f"Error getting positions: {str(e)}")
        return jsonify({'error': f'Failed to get positions: {str(e)}'}), 500

@app.route('/api/positions/<position_name>/candidates', methods=['GET'])
def get_candidates_by_position(position_name):
    """Get candidates classified for a specific position."""
    try:
        limit = request.args.get('limit', 50, type=int)
        selected_only = request.args.get('selected_only', 'false').lower() == 'true'
        
        db_service = DatabaseService()
        
        if selected_only:
            candidates = db_service.get_selected_candidates(position_name)
        else:
            candidates = db_service.get_candidates_by_position(position_name, limit)
        
        return jsonify({
            'success': True,
            'position': position_name,
            'candidates': candidates,
            'total_candidates': len(candidates),
            'showing_selected_only': selected_only
        })
        
    except Exception as e:
        logger.error(f"Error getting candidates for position {position_name}: {str(e)}")
        return jsonify({'error': f'Failed to get candidates: {str(e)}'}), 500

@app.route('/api/candidates/<int:candidate_id>/select', methods=['POST'])
def select_candidate(candidate_id):
    """Mark a candidate as selected/favorite."""
    try:
        data = request.get_json() or {}
        selected = data.get('selected', True)
        notes = data.get('notes', '')
        
        db_service = DatabaseService()
        db_service.mark_candidate_selected(candidate_id, selected, notes)
        
        return jsonify({
            'success': True,
            'candidate_id': candidate_id,
            'selected': selected,
            'message': f'Candidate {"selected" if selected else "deselected"} successfully'
        })
        
    except Exception as e:
        logger.error(f"Error selecting candidate {candidate_id}: {str(e)}")
        return jsonify({'error': f'Failed to select candidate: {str(e)}'}), 500

@app.route('/api/candidates/selected', methods=['GET'])
def get_selected_candidates():
    """Get all selected/favorite candidates."""
    try:
        position_filter = request.args.get('position')
        
        db_service = DatabaseService()
        selected_candidates = db_service.get_selected_candidates(position_filter)
        
        return jsonify({
            'success': True,
            'selected_candidates': selected_candidates,
            'total_selected': len(selected_candidates),
            'position_filter': position_filter
        })
        
    except Exception as e:
        logger.error(f"Error getting selected candidates: {str(e)}")
        return jsonify({'error': f'Failed to get selected candidates: {str(e)}'}), 500

@app.route('/api/batches/<int:batch_id>/summary', methods=['GET'])
def get_batch_summary(batch_id):
    """Get comprehensive summary of a batch."""
    try:
        db_service = DatabaseService()
        summary = db_service.get_batch_summary(batch_id)
        
        if not summary:
            return jsonify({'error': 'Batch not found'}), 404
        
        return jsonify({
            'success': True,
            'batch_summary': summary
        })
        
    except Exception as e:
        logger.error(f"Error getting batch summary for {batch_id}: {str(e)}")
        return jsonify({'error': f'Failed to get batch summary: {str(e)}'}), 500

@app.route('/api/candidates/<int:candidate_id>/resume', methods=['GET'])
def get_candidate_resume(candidate_id):
    """Get the original resume text for a specific candidate."""
    try:
        db_service = DatabaseService()
        
        with db_service.get_db() as conn:
            cursor = conn.execute('''
                SELECT original_resume_text, candidate_name, filename 
                FROM candidates 
                WHERE id = ?
            ''', (candidate_id,))
            
            candidate = cursor.fetchone()
            
            if not candidate:
                return jsonify({'error': 'Candidate not found'}), 404
            
            candidate_dict = dict(candidate)
            
            if not candidate_dict['original_resume_text']:
                return jsonify({'error': 'Resume text not available for this candidate'}), 404
            
            return jsonify({
                'success': True,
                'candidate_id': candidate_id,
                'candidate_name': candidate_dict['candidate_name'],
                'filename': candidate_dict['filename'],
                'resume_text': candidate_dict['original_resume_text']
            })
            
    except Exception as e:
        logger.error(f"Error getting resume for candidate {candidate_id}: {str(e)}")
        return jsonify({'error': f'Failed to get resume: {str(e)}'}), 500

@app.route('/api/candidates/<int:candidate_id>', methods=['GET'])
def get_candidate_details(candidate_id):
    """Get detailed information about a specific candidate."""
    try:
        db_service = DatabaseService()
        
        with db_service.get_db() as conn:
            # Get candidate with full details
            cursor = conn.execute('''
                SELECT c.*, cd.*, 
                       GROUP_CONCAT(p.name) as positions,
                       GROUP_CONCAT(cp.relevance_score) as position_scores
                FROM candidates c
                LEFT JOIN candidate_details cd ON c.id = cd.candidate_id
                LEFT JOIN candidate_positions cp ON c.id = cp.candidate_id
                LEFT JOIN positions p ON cp.position_id = p.id
                WHERE c.id = ?
                GROUP BY c.id
            ''', (candidate_id,))
            
            candidate = cursor.fetchone()
            
            if not candidate:
                return jsonify({'error': 'Candidate not found'}), 404
            
            candidate_dict = dict(candidate)
            
            # Parse JSON fields
            try:
                candidate_dict['analysis_data'] = json.loads(candidate_dict['analysis_data']) if candidate_dict['analysis_data'] else {}
                candidate_dict['skills_json'] = json.loads(candidate_dict['skills_json']) if candidate_dict['skills_json'] else []
                candidate_dict['languages_json'] = json.loads(candidate_dict['languages_json']) if candidate_dict['languages_json'] else []
                candidate_dict['certifications_json'] = json.loads(candidate_dict['certifications_json']) if candidate_dict['certifications_json'] else []
            except (json.JSONDecodeError, TypeError):
                pass
            
            return jsonify({
                'success': True,
                'candidate': candidate_dict
            })
        
    except Exception as e:
        logger.error(f"Error getting candidate details for {candidate_id}: {str(e)}")
        return jsonify({'error': f'Failed to get candidate details: {str(e)}'}), 500

@app.route('/api/candidates/<int:candidate_id>/full-details', methods=['GET'])
def get_candidate_full_details(candidate_id):
    """Get comprehensive candidate details including full CV text for administration page."""
    try:
        db_service = DatabaseService()
        
        with db_service.get_db() as conn:
            # Get candidate with all details including original resume text
            cursor = conn.execute('''
                SELECT c.*, cd.*, 
                       c.original_resume_text as full_cv_text,
                       GROUP_CONCAT(p.name) as positions,
                       GROUP_CONCAT(cp.relevance_score) as position_scores,
                       pr.name as project_name,
                       pr.job_description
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
            
            if not candidate:
                return jsonify({'error': 'Candidate not found'}), 404
            
            candidate_dict = dict(candidate)
            
            # Parse JSON fields
            try:
                candidate_dict['analysis_data'] = json.loads(candidate_dict['analysis_data']) if candidate_dict['analysis_data'] else {}
                candidate_dict['skills_json'] = json.loads(candidate_dict['skills_json']) if candidate_dict['skills_json'] else []
                candidate_dict['languages_json'] = json.loads(candidate_dict['languages_json']) if candidate_dict['languages_json'] else []
                candidate_dict['certifications_json'] = json.loads(candidate_dict['certifications_json']) if candidate_dict['certifications_json'] else []
                
                # Format CV text with proper line breaks for display
                if candidate_dict['full_cv_text']:
                    candidate_dict['formatted_cv_text'] = candidate_dict['full_cv_text'].replace('\\n', '\n')
                
            except (json.JSONDecodeError, TypeError) as e:
                logger.warning(f"JSON parsing error for candidate {candidate_id}: {str(e)}")
            
            return jsonify({
                'success': True,
                'candidate': candidate_dict
            })
        
    except Exception as e:
        logger.error(f"Error getting full candidate details for {candidate_id}: {str(e)}")
        return jsonify({'error': f'Failed to get candidate details: {str(e)}'}), 500

@app.route('/api/analysis/append', methods=['POST'])
def analyze_append():
    """
    Analyze additional resumes and append to existing results.
    Reuses the latest job description from the database.
    """
    try:
        # Get the latest project and its job description
        db_service = DatabaseService()
        
        with db_service.get_db() as conn:
            cursor = conn.execute('''
                SELECT * FROM projects 
                ORDER BY created_at DESC 
                LIMIT 1
            ''')
            latest_project = cursor.fetchone()
            
            if not latest_project:
                return jsonify({'error': 'No previous job description found. Please start with a regular analysis.'}), 400
                
            project_dict = dict(latest_project)
            jd_text = project_dict.get('job_description')
            
            if not jd_text:
                return jsonify({'error': 'Previous job description is missing. Please upload a new job description.'}), 400

        # Validate resume files
        if 'resumes' not in request.files:
            return jsonify({'error': 'No resume files provided'}), 400
        
        resume_files = request.files.getlist('resumes')
        if not resume_files or all(f.filename == '' for f in resume_files):
            return jsonify({'error': 'No resume files selected'}), 400

        # Process files similar to regular analysis
        valid_resume_files = []
        for file in resume_files:
            if file and file.filename != '' and allowed_file(file.filename):
                if file.content_length and file.content_length > MAX_FILE_SIZE:
                    return jsonify({'error': f'File {file.filename} exceeds maximum size of {MAX_FILE_SIZE/1024/1024}MB'}), 400
                valid_resume_files.append(file)
        
        if not valid_resume_files:
            return jsonify({'error': 'No valid resume files found'}), 400
        
        if len(valid_resume_files) > MAX_FILE_COUNT:
            return jsonify({'error': f'Too many files. Maximum {MAX_FILE_COUNT} files allowed.'}), 400

        # Create a new batch for the additional resumes
        batch_id = db_service.create_batch(
            project_id=project_dict['id'],
            name=f"Additional_Batch_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            total_files=len(valid_resume_files)
        )
        
        logger.info(f"Created append batch {batch_id} with {len(valid_resume_files)} files for project {project_dict['id']}")

        # Process resumes using the same logic as regular analysis
        resume_data = []
        for file in valid_resume_files:
            try:
                file_content = file.read()
                file.seek(0)  # Reset file pointer for potential re-reading
                
                if file.filename.lower().endswith('.pdf'):
                    text_content = extract_text_from_pdf(io.BytesIO(file_content))
                elif file.filename.lower().endswith('.docx'):
                    text_content = extract_text_from_docx(io.BytesIO(file_content))
                else:
                    continue
                    
                if text_content and text_content.strip():
                    resume_data.append({
                        'filename': file.filename,
                        'text': text_content.strip()
                    })
                        
            except Exception as e:
                logger.error(f"Error processing file {file.filename}: {str(e)}")
                continue
        
        if not resume_data:
            return jsonify({'error': 'No readable content found in resume files'}), 400

        # Return streaming response with analysis
        def generate_append_analysis():
            try:
                logger.info(f"Starting append analysis for {len(resume_data)} resumes")
                
                # Use the same analysis generator but indicate append mode
                from app import analyze_resumes_generator  # Import the generator function
                
                # Set up context for append mode
                context = {
                    'batch_id': batch_id,
                    'project_id': project_dict['id'],
                    'jd_text': jd_text,
                    'resume_data': resume_data,
                    'append_mode': True
                }
                
                # Generate analysis results
                analyzer = ResumeAnalyzer()
                results = []
                start_time = time.time()
                total_tokens = 0
                
                for i, resume in enumerate(resume_data, 1):
                    resume_start_time = time.time()
                    
                    # Progress update
                    stage_data = {
                        'type': 'progress',
                        'current': i,
                        'total': len(resume_data),
                        'filename': resume['filename'],
                        'stage': 'file_processed',
                        'stage_description': 'Processing additional resume...',
                        'stage_progress': 100,
                        'overall_progress': ((i-1) / len(resume_data)) * 100,
                        'processing_time': 0,
                        'append_mode': True
                    }
                    yield f"data: {json.dumps(stage_data)}\n\n"
                    
                    # Check for duplicates
                    resume_hash = None
                    if hasattr(analyzer, 'position_classifier'):
                        resume_hash = analyzer.position_classifier.generate_resume_hash(resume['text'])
                    
                    duplicate_candidate = None
                    candidate_history = []
                    if resume_hash:
                        duplicate_candidate = db_service.check_duplicate_candidate(resume_hash)
                        candidate_history = db_service.get_candidate_cross_position_history(resume_hash)
                    
                    if duplicate_candidate:
                        # Get position context for enhanced messaging
                        position_context = ""
                        if candidate_history:
                            positions_seen = list(set(h.get('position_type') for h in candidate_history if h.get('position_type')))
                            if len(positions_seen) > 1:
                                position_context = f" (Previously seen in: {', '.join(positions_seen)})"
                            elif len(positions_seen) == 1 and positions_seen[0]:
                                position_context = f" (From {positions_seen[0]} position)"
                        
                        # Handle duplicate
                        stage_data.update({
                            'stage': 'duplicate_found',
                            'stage_description': f'Duplicate found - using cached data from "{duplicate_candidate["candidate_name"]}"{position_context}',
                            'stage_progress': 100,
                            'duplicate': True,
                            'existing_candidate': duplicate_candidate['candidate_name'],
                            'candidate_name': duplicate_candidate['candidate_name'],
                            'score': duplicate_candidate['overall_score'],
                            'cross_position_history': candidate_history
                        })
                        yield f"data: {json.dumps(stage_data)}\n\n"
                        
                        # Use existing analysis data
                        try:
                            existing_analysis = json.loads(duplicate_candidate['analysis_data'])
                            existing_analysis['duplicate'] = True
                            existing_analysis['original_candidate_id'] = duplicate_candidate['id']
                            existing_analysis['id'] = duplicate_candidate['id']
                            analysis = existing_analysis
                        except (json.JSONDecodeError, KeyError):
                            # Fallback to new analysis
                            analysis = analyzer.comprehensive_analysis(
                                job_description=jd_text,
                                resume_text=resume['text'],
                                candidate_name=resume['filename']
                            )
                    else:
                        # New candidate - perform analysis
                        stage_data.update({
                            'stage': 'ai_analysis',
                            'stage_description': 'AI analyzing (position + details + matching)...',
                            'stage_progress': 30
                        })
                        yield f"data: {json.dumps(stage_data)}\n\n"
                        
                        analysis = analyzer.comprehensive_analysis(
                            job_description=jd_text,
                            resume_text=resume['text'],
                            candidate_name=resume['filename']
                        )
                        
                        if analysis and analysis.get('overall_score') is not None:
                            # Save to database
                            try:
                                candidate_id = db_service.save_comprehensive_candidate(
                                    batch_id=batch_id,
                                    filename=resume['filename'],
                                    analysis_data=analysis,
                                    original_text=resume['text']
                                )
                                analysis['id'] = candidate_id
                                db_service.update_batch_progress(batch_id, i, 'processing')
                                logger.info(f"Saved additional candidate to database: ID {candidate_id}")
                            except Exception as db_error:
                                logger.error(f"Failed to save candidate to database: {str(db_error)}")
                    
                    if analysis:
                        results.append(analysis)
                        
                        # Final progress update
                        resume_processing_time = time.time() - resume_start_time
                        stage_data.update({
                            'stage': 'completed',
                            'stage_description': f'Analysis complete - Score: {analysis.get("overall_score", "N/A")}',
                            'stage_progress': 100,
                            'overall_progress': (i / len(resume_data)) * 100,
                            'processing_time': round(resume_processing_time, 1)
                        })
                        yield f"data: {json.dumps(stage_data)}\n\n"
                
                # Complete the append analysis
                total_processing_time = time.time() - start_time
                statistics = analyzer.get_summary_statistics(results)
                results.sort(key=lambda x: x.get('overall_score', 0), reverse=True)
                
                completion_data = {
                    'type': 'append_complete',
                    'batch_id': batch_id,
                    'new_results': results,
                    'new_candidates_count': len(results),
                    'statistics': statistics,
                    'append_mode': True,
                    'performance_metrics': {
                        'total_processing_time': round(total_processing_time, 1),
                        'average_time_per_resume': round(total_processing_time / len(results), 1) if results else 0,
                        'processing_speed': f"{round(len(results) / total_processing_time * 60, 1)} resumes/min"
                    }
                }
                
                yield f"data: {json.dumps(completion_data)}\n\n"
                logger.info(f"Append analysis completed. Added {len(results)} new candidates.")
                
            except Exception as e:
                error_data = {
                    'type': 'error',
                    'message': str(e),
                    'append_mode': True
                }
                yield f"data: {json.dumps(error_data)}\n\n"
                logger.error(f"Append analysis failed: {str(e)}")
        
        return Response(
            generate_append_analysis(),
            mimetype='text/event-stream',
            headers={
                'Cache-Control': 'no-cache',
                'Connection': 'keep-alive',
                'X-Accel-Buffering': 'no'
            }
        )
        
    except Exception as e:
        logger.error(f"Error in append analysis: {str(e)}")
        return jsonify({'error': f'Failed to start append analysis: {str(e)}'}), 500

@app.route('/api/batches', methods=['GET'])
def get_all_batches():
    """Get list of all batches with summary information."""
    try:
        db_service = DatabaseService()
        
        with db_service.get_db() as conn:
            cursor = conn.execute('''
                SELECT b.*, 
                       COUNT(c.id) as total_candidates,
                       AVG(CAST(c.overall_score AS FLOAT)) as avg_score,
                       MAX(c.overall_score) as highest_score,
                       COUNT(CASE WHEN c.selected = 1 THEN 1 END) as favorites_count
                FROM batches b
                LEFT JOIN candidates c ON b.id = c.batch_id
                GROUP BY b.id
                ORDER BY b.created_at DESC
            ''')
            
            batches = []
            for row in cursor.fetchall():
                batch_dict = dict(row)
                # Round average score
                if batch_dict['avg_score']:
                    batch_dict['avg_score'] = round(batch_dict['avg_score'], 1)
                batches.append(batch_dict)
            
            return jsonify({
                'success': True,
                'batches': batches
            })
            
    except Exception as e:
        logger.error(f"Error getting all batches: {str(e)}")
        return jsonify({'error': f'Failed to get batches: {str(e)}'}), 500

@app.route('/api/batches/<int:batch_id>/candidates', methods=['GET'])
def get_batch_candidates(batch_id):
    """Get all candidates from a specific batch."""
    try:
        db_service = DatabaseService()
        
        with db_service.get_db() as conn:
            cursor = conn.execute('''
                SELECT c.*, 
                       b.name as batch_name,
                       b.created_at as batch_created
                FROM candidates c
                JOIN batches b ON c.batch_id = b.id  
                WHERE c.batch_id = ?
                ORDER BY c.overall_score DESC
            ''', (batch_id,))
            
            candidates = []
            for row in cursor.fetchall():
                candidate_dict = dict(row)
                # Parse JSON analysis data if it exists
                if candidate_dict.get('analysis_data'):
                    try:
                        analysis_data = json.loads(candidate_dict['analysis_data'])
                        candidate_dict.update(analysis_data)
                    except json.JSONDecodeError:
                        pass
                candidates.append(candidate_dict)
            
            return jsonify({
                'success': True,
                'batch_id': batch_id,
                'candidates': candidates
            })
            
    except Exception as e:
        logger.error(f"Error getting candidates for batch {batch_id}: {str(e)}")
        return jsonify({'error': f'Failed to get batch candidates: {str(e)}'}), 500

@app.route('/api/candidates/all', methods=['GET'])
def get_all_candidates():
    """Get candidates from all batches with deduplication and batch info."""
    try:
        db_service = DatabaseService()
        
        # Get query parameters
        include_duplicates = request.args.get('include_duplicates', 'false').lower() == 'true'
        batch_ids = request.args.get('batch_ids', '')
        
        with db_service.get_db() as conn:
            # Base query
            base_query = '''
                SELECT c.*, 
                       b.name as batch_name,
                       b.created_at as batch_created,
                       cd.resume_hash
                FROM candidates c
                JOIN batches b ON c.batch_id = b.id
                LEFT JOIN candidate_details cd ON c.id = cd.candidate_id
            '''
            
            conditions = []
            params = []
            
            # Filter by specific batch IDs if provided
            if batch_ids:
                batch_id_list = [int(x.strip()) for x in batch_ids.split(',') if x.strip().isdigit()]
                if batch_id_list:
                    placeholders = ','.join('?' * len(batch_id_list))
                    conditions.append(f'c.batch_id IN ({placeholders})')
                    params.extend(batch_id_list)
            
            # Add WHERE clause if there are conditions
            if conditions:
                base_query += ' WHERE ' + ' AND '.join(conditions)
                
            base_query += ' ORDER BY c.overall_score DESC'
            
            cursor = conn.execute(base_query, params)
            
            candidates = []
            seen_hashes = set()
            
            for row in cursor.fetchall():
                candidate_dict = dict(row)
                
                # Handle deduplication
                resume_hash = candidate_dict.get('resume_hash')
                if not include_duplicates and resume_hash:
                    if resume_hash in seen_hashes:
                        candidate_dict['is_duplicate_in_results'] = True
                        continue
                    seen_hashes.add(resume_hash)
                
                # Parse JSON analysis data if it exists
                if candidate_dict.get('analysis_data'):
                    try:
                        analysis_data = json.loads(candidate_dict['analysis_data'])
                        candidate_dict.update(analysis_data)
                    except json.JSONDecodeError:
                        pass
                        
                candidates.append(candidate_dict)
            
            return jsonify({
                'success': True,
                'total_candidates': len(candidates),
                'candidates': candidates,
                'deduplication_applied': not include_duplicates
            })
            
    except Exception as e:
        logger.error(f"Error getting all candidates: {str(e)}")
        return jsonify({'error': f'Failed to get all candidates: {str(e)}'}), 500

@app.route('/debug-upload', methods=['POST'])
def debug_upload():
    """Debug endpoint to isolate upload issues."""
    try:
        logger.info("=== DEBUG UPLOAD ENDPOINT ===")
        logger.info(f"Request method: {request.method}")
        logger.info(f"Content type: {request.content_type}")
        logger.info(f"Content length: {request.content_length}")
        logger.info(f"Files in request: {list(request.files.keys())}")
        
        # Check each file
        file_details = {}
        for key in request.files.keys():
            files = request.files.getlist(key)
            logger.info(f"Key '{key}': {len(files)} files")
            file_details[key] = len(files)
            
            for i, file in enumerate(files):
                logger.info(f"  File {i}: {file.filename}, type: {file.content_type}")
        
        return jsonify({
            'success': True,
            'message': 'Debug endpoint working',
            'request_info': {
                'content_type': request.content_type,
                'content_length': request.content_length,
                'files': file_details
            }
        })
    except Exception as e:
        logger.error(f"Debug endpoint error: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e),
            'message': 'Debug endpoint failed'
        }), 400

@app.route('/test-analysis')
def test_analysis():
    """Test endpoint to verify AI integration works."""
    try:
        analyzer = AIAnalyzer()
        
        # Simple test
        test_jd = "Looking for a Python developer with Django experience."
        test_resume = "I am a Python developer with 3 years of Django experience. I have worked on web applications and REST APIs."
        
        result = analyzer.analyze_resume(test_jd, test_resume, "test_candidate")
        
        if result:
            return jsonify({
                'status': 'success',
                'test_score': result.get('overall_score', 0),
                'message': 'AI analysis is working correctly'
            })
        else:
            return jsonify({
                'status': 'error',
                'message': 'AI analysis failed'
            }), 500
            
    except Exception as e:
        logger.error(f"Test analysis failed: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'Test failed: {str(e)}'
        }), 500

@app.route('/debug/job-analysis', methods=['POST'])
def debug_job_analysis():
    """
    Debug endpoint that provides detailed AI reasoning for job description analysis.
    Shows step-by-step how the AI determines ranking parameters.
    """
    try:
        logger.info("=== DEBUG JOB ANALYSIS ENDPOINT ===")
        
        # Get job description from request
        data = request.get_json()
        if not data or 'job_description' not in data:
            return jsonify({
                'error': 'Missing job_description in request body',
                'expected_format': {'job_description': 'Your job description text here'}
            }), 400
        
        job_description = data['job_description']
        logger.info(f"📄 Received job description: {len(job_description)} characters")
        
        # Create a debug-enhanced job classifier
        from utils.job_classifier import JobDescriptionClassifier
        from utils.debug_logger import DebugCapture
        
        # Initialize debug capture system
        debug_capture = DebugCapture()
        
        # Create job classifier with debug mode enabled
        job_classifier = JobDescriptionClassifier(enable_debug=True)
        
        # Enable debug mode for detailed logging
        original_level = logging.getLogger().level
        logging.getLogger().setLevel(logging.DEBUG)
        
        debug_info = {
            'timestamp': time.time(),
            'job_description_preview': job_description[:200] + "..." if len(job_description) > 200 else job_description,
            'job_description_length': len(job_description),
            'analysis_steps': [],
            'ai_reasoning': {},
            'final_results': {},
            'debug_logs': []
        }
        
        # Capture the analysis process with detailed debugging
        try:
            with debug_capture.capture_logs() as log_handler:
                # Step 1: Job Classification
                debug_info['analysis_steps'].append({
                    'step': 1,
                    'name': 'Job Description Classification',
                    'status': 'starting',
                    'description': 'AI analyzes job description to detect position type and requirements'
                })
                
                classification_result = job_classifier.classify_job_description(job_description)
                
                debug_info['analysis_steps'][-1]['status'] = 'completed'
                debug_info['analysis_steps'][-1]['results'] = {
                    'position_type': classification_result.get('position_type', 'Unknown'),
                    'confidence': classification_result.get('confidence_score', 'N/A'),
                    'experience_level': classification_result.get('experience_level', 'N/A'),
                    'industry_context': classification_result.get('industry_context', 'N/A')
                }
                
                # Step 2: Template Generation Analysis  
                dynamic_template = classification_result.get('dynamic_template', {})
                if dynamic_template:
                    debug_info['analysis_steps'].append({
                        'step': 2,
                        'name': 'Scoring Template Generation',
                        'status': 'completed',
                        'description': 'AI generates custom scoring categories and weights',
                        'results': {
                            'scoring_categories': dynamic_template.get('scoring_categories', {}),
                            'total_categories': len(dynamic_template.get('scoring_categories', {})),
                            'key_skills': dynamic_template.get('key_skills', []),
                            'template_source': classification_result.get('template_source', 'unknown')
                        }
                    })
                
                # Step 3: AI Reasoning Extraction
                debug_info['ai_reasoning'] = {
                    'position_detection': {
                        'detected_position': classification_result.get('position_type', 'Unknown'),
                        'detection_confidence': classification_result.get('confidence_score', 'N/A'),
                        'reasoning': f"AI analyzed job description and found indicators for {classification_result.get('position_type', 'Unknown')} position based on skill requirements and job responsibilities mentioned."
                    },
                    'scoring_categories_reasoning': _extract_scoring_reasoning(classification_result, job_description),
                    'weight_distribution': _explain_weight_distribution(dynamic_template),
                    'key_requirements_identified': classification_result.get('key_requirements', [])
                }
                
                # Final results summary
                debug_info['final_results'] = {
                    'position_type': classification_result.get('position_type', 'Unknown'),
                    'total_scoring_categories': len(dynamic_template.get('scoring_categories', {})),
                    'template_generation_successful': classification_result.get('template_generation_successful', False),
                    'analysis_approach': classification_result.get('analysis_approach', 'unknown'),
                    'cache_status': 'cached' if classification_result.get('template_source') == 'database_cache' else 'generated'
                }
                
                # Capture debug logs
                debug_info['debug_logs'] = log_handler.get_logs()
        
        finally:
            # Restore original logging level
            logging.getLogger().setLevel(original_level)
        
        return jsonify({
            'success': True,
            'debug_analysis': debug_info,
            'classification_result': classification_result,
            'message': 'Debug analysis completed successfully'
        })
        
    except Exception as e:
        logger.error(f"❌ Debug job analysis failed: {str(e)}")
        return jsonify({
            'error': 'Debug analysis failed',
            'details': str(e),
            'message': 'An error occurred during debug analysis'
        }), 500

def _extract_scoring_reasoning(classification_result: dict, job_description: str) -> dict:
    """Extract and format AI reasoning for scoring categories."""
    dynamic_template = classification_result.get('dynamic_template', {})
    scoring_categories = dynamic_template.get('scoring_categories', {})
    
    reasoning = {
        'total_categories_generated': len(scoring_categories),
        'categories_breakdown': [],
        'ai_explanation': 'AI analyzed job requirements and generated custom scoring categories based on the most important skills and qualifications mentioned in the job description.'
    }
    
    # Analyze each scoring category
    for category_key, category_desc in scoring_categories.items():
        category_reasoning = {
            'category': category_key,
            'description': category_desc,
            'reasoning': f"Category '{category_key}' was generated because the job description emphasizes {category_desc.lower()}",
            'relevance': 'High' if any(keyword in job_description.lower() for keyword in [category_key.lower().replace('_', ' ')]) else 'Contextual'
        }
        reasoning['categories_breakdown'].append(category_reasoning)
    
    return reasoning

def _explain_weight_distribution(dynamic_template: dict) -> dict:
    """Explain how AI determined weight distribution for scoring categories."""
    scoring_categories = dynamic_template.get('scoring_categories', {})
    category_weights = dynamic_template.get('category_weights', {})
    
    weight_explanation = {
        'distribution_method': 'AI-determined based on job requirements emphasis',
        'total_categories': len(scoring_categories),
        'weight_breakdown': []
    }
    
    # If no explicit weights, assume equal distribution
    if not category_weights and scoring_categories:
        equal_weight = round(100 / len(scoring_categories), 1)
        for category in scoring_categories.keys():
            weight_explanation['weight_breakdown'].append({
                'category': category,
                'weight_percentage': equal_weight,
                'reasoning': f'Equal weight distribution applied: {equal_weight}% per category'
            })
    else:
        for category, weight in category_weights.items():
            weight_explanation['weight_breakdown'].append({
                'category': category,
                'weight_percentage': weight,
                'reasoning': f'AI assigned {weight}% weight based on emphasis in job description'
            })
    
    return weight_explanation

@app.errorhandler(413)
def too_large(e):
    """Handle file too large error."""
    max_size_mb = app.config['MAX_CONTENT_LENGTH'] / (1024 * 1024)
    return jsonify({
        'error': f'Upload too large. Maximum {max_size_mb:.0f}MB allowed for all files combined.',
        'details': 'Please reduce the number of files or compress larger files before uploading.',
        'limits': {
            'max_total_size': f'{max_size_mb:.0f}MB',
            'max_file_size': f'{MAX_FILE_SIZE / (1024 * 1024):.0f}MB per file',
            'max_files': MAX_FILE_COUNT
        }
    }), 413

@app.errorhandler(404)
def not_found(e):
    """Handle 404 errors."""
    return jsonify({'error': 'Endpoint not found'}), 404

# Favorites Management Routes

@app.route('/favorites')
def favorites_page():
    """Render the full-screen favorites management page."""
    return render_template('favorites.html')

@app.route('/api/favorites', methods=['GET'])
def get_all_favorites():
    """Get all favorites organized by position."""
    try:
        db_service = DatabaseService()
        position_type = request.args.get('position_type')
        project_id = request.args.get('project_id', type=int)
        
        favorites = db_service.get_favorites_by_position(
            position_type=position_type, 
            project_id=project_id
        )
        
        # Group by position type for easier frontend handling
        grouped_favorites = {}
        for favorite in favorites:
            pos_type = favorite.get('position_type', 'Unknown')
            if pos_type not in grouped_favorites:
                grouped_favorites[pos_type] = []
            grouped_favorites[pos_type].append(favorite)
        
        return jsonify({
            'success': True,
            'favorites': favorites,
            'grouped_favorites': grouped_favorites,
            'total_count': len(favorites)
        })
        
    except Exception as e:
        logger.error(f"Error getting favorites: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/favorites/<int:candidate_id>', methods=['DELETE'])
def remove_favorite(candidate_id):
    """Remove a candidate from favorites (unfavorite)."""
    try:
        db_service = DatabaseService()
        success = db_service.remove_candidate_from_favorites(candidate_id)
        
        if success:
            return jsonify({
                'success': True,
                'message': 'Candidate removed from favorites'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to remove candidate from favorites'
            }), 400
            
    except Exception as e:
        logger.error(f"Error removing favorite: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/positions/projects', methods=['GET'])  
def get_projects_by_position():
    """Get all projects organized by position type."""
    try:
        position_type = request.args.get('position_type')
        projects = db_service.get_projects_by_position_type(position_type)
        
        return jsonify({
            'success': True,
            'projects': projects
        })
        
    except Exception as e:
        logger.error(f"Error getting projects by position: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/candidates/<resume_hash>/history', methods=['GET'])
def get_candidate_history(resume_hash):
    """Get candidate's history across different positions."""
    try:
        history = db_service.get_candidate_cross_position_history(resume_hash)
        
        return jsonify({
            'success': True,
            'history': history,
            'positions_count': len(set(h.get('position_type') for h in history if h.get('position_type')))
        })
        
    except Exception as e:
        logger.error(f"Error getting candidate history: {e}")
        return jsonify({'error': str(e)}), 500

# ===== ADMIN API ENDPOINTS =====

@app.route('/api/admin/database-stats', methods=['GET'])
def get_database_stats():
    """Get database statistics for admin purposes."""
    try:
        db_service = DatabaseService()
        stats = db_service.get_database_stats()
        
        return jsonify({
            'success': True,
            'stats': stats,
            'timestamp': time.time()
        })
        
    except Exception as e:
        logger.error(f"Error getting database stats: {str(e)}")
        return jsonify({'error': f'Failed to get database stats: {str(e)}'}), 500

@app.route('/api/admin/clear-database', methods=['POST'])
def clear_database():
    """Clear all analysis data from the database."""
    try:
        # Security check - require confirmation parameter
        data = request.get_json() or {}
        confirmation = data.get('confirmation')
        
        if confirmation != 'CLEAR_ALL_DATA':
            return jsonify({
                'error': 'Invalid confirmation. Required: CLEAR_ALL_DATA'
            }), 400
        
        db_service = DatabaseService()
        
        # Get stats before clearing
        stats_before = db_service.get_database_stats()
        
        # Clear the database
        success = db_service.clear_all_data()
        
        if success:
            stats_after = db_service.get_database_stats()
            
            logger.info(f"Database cleared successfully. Before: {stats_before}, After: {stats_after}")
            
            return jsonify({
                'success': True,
                'message': 'Database cleared successfully',
                'stats_before': stats_before,
                'stats_after': stats_after,
                'timestamp': time.time()
            })
        else:
            return jsonify({
                'error': 'Failed to clear database',
                'details': 'Check server logs for more information'
            }), 500
            
    except Exception as e:
        logger.error(f"Error clearing database: {str(e)}")
        return jsonify({'error': f'Failed to clear database: {str(e)}'}), 500

@app.errorhandler(500)
def internal_error(e):
    """Handle internal server errors."""
    logger.error(f"Internal server error: {str(e)}")
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    # Initialize database
    init_database()
    
    # Create necessary directories
    create_upload_folder()
    
    # Verify OpenAI API key
    if not os.getenv('OPENAI_API_KEY'):
        logger.error("OPENAI_API_KEY environment variable not set!")
        exit(1)
    
    # Log startup info
    logger.info("Starting Resume Screener Application")
    logger.info(f"Upload folder: {app.config['UPLOAD_FOLDER']}")
    logger.info(f"Max total upload size: {app.config['MAX_CONTENT_LENGTH'] / (1024*1024):.0f}MB")
    logger.info(f"Max file size per file: {MAX_FILE_SIZE / (1024*1024):.0f}MB")
    logger.info(f"Max file count: {MAX_FILE_COUNT} files")
    
    # Run the application
    app.run(
        host='0.0.0.0',
        port=int(os.getenv('PORT', 5000)),
        debug=os.getenv('FLASK_DEBUG', 'False').lower() == 'true'
    )
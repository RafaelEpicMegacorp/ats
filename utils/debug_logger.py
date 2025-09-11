"""
Debug Logger Utility for AI Analysis
Captures and formats debug information for real-time display.
"""

import logging
import io
import sys
from contextlib import contextmanager
from typing import List, Dict, Any
import time

class DebugCapture:
    """Utility to capture and format debug logs for AI analysis."""
    
    def __init__(self):
        self.logs = []
        self.start_time = None
    
    @contextmanager
    def capture_logs(self):
        """Context manager to capture logs during AI analysis."""
        self.logs = []
        self.start_time = time.time()
        
        # Create a custom log handler
        log_handler = DebugLogHandler(self)
        
        # Get the root logger and add our handler
        root_logger = logging.getLogger()
        original_level = root_logger.level
        
        try:
            root_logger.addHandler(log_handler)
            root_logger.setLevel(logging.DEBUG)
            
            yield log_handler
            
        finally:
            root_logger.removeHandler(log_handler)
            root_logger.setLevel(original_level)
    
    def add_log(self, level: str, message: str, logger_name: str = None):
        """Add a log entry with timestamp and formatting."""
        elapsed_time = time.time() - self.start_time if self.start_time else 0
        
        log_entry = {
            'timestamp': time.time(),
            'elapsed_time': round(elapsed_time, 3),
            'level': level,
            'logger': logger_name or 'root',
            'message': message,
            'formatted_message': self._format_message(level, message)
        }
        
        self.logs.append(log_entry)
    
    def _format_message(self, level: str, message: str) -> str:
        """Format log message for display."""
        emoji_map = {
            'DEBUG': '🔍',
            'INFO': 'ℹ️',
            'WARNING': '⚠️',
            'ERROR': '❌',
            'CRITICAL': '🚨'
        }
        
        emoji = emoji_map.get(level, '📝')
        return f"{emoji} {message}"

class DebugLogHandler(logging.Handler):
    """Custom log handler that captures logs for debug display."""
    
    def __init__(self, debug_capture: DebugCapture):
        super().__init__()
        self.debug_capture = debug_capture
        
        # Set format for better log capture
        formatter = logging.Formatter('%(name)s - %(levelname)s - %(message)s')
        self.setFormatter(formatter)
    
    def emit(self, record):
        """Emit a log record to the debug capture system."""
        try:
            message = self.format(record)
            self.debug_capture.add_log(
                level=record.levelname,
                message=record.getMessage(),
                logger_name=record.name
            )
        except Exception:
            # Don't let logging errors break the application
            pass
    
    def get_logs(self) -> List[Dict[str, Any]]:
        """Get all captured logs."""
        return self.debug_capture.logs

class AIAnalysisDebugger:
    """Enhanced debugger specifically for AI analysis processes."""
    
    def __init__(self):
        self.analysis_steps = []
        self.ai_decisions = []
        self.timing_info = {}
        
    def start_step(self, step_name: str, description: str = None):
        """Start tracking an analysis step."""
        step_info = {
            'name': step_name,
            'description': description or step_name,
            'start_time': time.time(),
            'status': 'running',
            'details': {}
        }
        
        self.analysis_steps.append(step_info)
        logging.info(f"🚀 Starting analysis step: {step_name}")
        
        return len(self.analysis_steps) - 1  # Return step index
    
    def complete_step(self, step_index: int, results: Dict[str, Any] = None):
        """Mark an analysis step as completed."""
        if step_index < len(self.analysis_steps):
            step = self.analysis_steps[step_index]
            step['status'] = 'completed'
            step['end_time'] = time.time()
            step['duration'] = round(step['end_time'] - step['start_time'], 3)
            step['results'] = results or {}
            
            logging.info(f"✅ Completed analysis step: {step['name']} ({step['duration']}s)")
    
    def add_ai_decision(self, decision_type: str, reasoning: str, confidence: float = None):
        """Add an AI decision with reasoning."""
        decision = {
            'type': decision_type,
            'reasoning': reasoning,
            'confidence': confidence,
            'timestamp': time.time()
        }
        
        self.ai_decisions.append(decision)
        
        confidence_str = f" (confidence: {confidence}%)" if confidence else ""
        logging.info(f"🧠 AI Decision - {decision_type}: {reasoning}{confidence_str}")
    
    def get_debug_summary(self) -> Dict[str, Any]:
        """Get a complete debug summary."""
        total_time = sum(step.get('duration', 0) for step in self.analysis_steps)
        
        return {
            'analysis_steps': self.analysis_steps,
            'ai_decisions': self.ai_decisions,
            'timing_summary': {
                'total_analysis_time': round(total_time, 3),
                'step_count': len(self.analysis_steps),
                'completed_steps': len([s for s in self.analysis_steps if s.get('status') == 'completed']),
                'ai_decisions_made': len(self.ai_decisions)
            }
        }

class PositionAnalysisDebugger:
    """Specialized debugger for position analysis and template generation."""
    
    def __init__(self):
        self.position_analysis = {}
        self.template_generation = {}
        self.scoring_decisions = []
    
    def set_position_analysis(self, detected_position: str, confidence: float, reasoning: str):
        """Set position detection results."""
        self.position_analysis = {
            'detected_position': detected_position,
            'confidence': confidence,
            'reasoning': reasoning,
            'timestamp': time.time()
        }
        
        logging.info(f"🎯 Position detected: {detected_position} ({confidence}% confidence)")
        logging.info(f"📋 Reasoning: {reasoning}")
    
    def set_template_generation(self, categories: Dict[str, str], source: str):
        """Set template generation results."""
        self.template_generation = {
            'categories': categories,
            'category_count': len(categories),
            'source': source,
            'timestamp': time.time()
        }
        
        logging.info(f"📊 Generated {len(categories)} scoring categories from {source}")
        for category, description in categories.items():
            logging.info(f"   • {category}: {description}")
    
    def add_scoring_decision(self, category: str, weight: float, reasoning: str):
        """Add a scoring weight decision."""
        decision = {
            'category': category,
            'weight': weight,
            'reasoning': reasoning,
            'timestamp': time.time()
        }
        
        self.scoring_decisions.append(decision)
        logging.info(f"⚖️ Scoring weight: {category} = {weight}% ({reasoning})")
    
    def get_position_debug_info(self) -> Dict[str, Any]:
        """Get complete position analysis debug information."""
        return {
            'position_analysis': self.position_analysis,
            'template_generation': self.template_generation,
            'scoring_decisions': self.scoring_decisions,
            'summary': {
                'position_detected': self.position_analysis.get('detected_position', 'Unknown'),
                'template_categories': self.template_generation.get('category_count', 0),
                'scoring_decisions_made': len(self.scoring_decisions)
            }
        }
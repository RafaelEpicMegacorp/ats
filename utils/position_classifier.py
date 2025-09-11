import os
import json
import logging
import hashlib
from typing import Dict, List, Optional, Tuple
from openai import OpenAI
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PositionClassifier:
    """AI-powered position classifier that analyzes resumes to determine suitable positions."""
    
    def __init__(self):
        self.client = OpenAI(
            api_key=os.getenv('OPENAI_API_KEY')
        )
        self.model = "gpt-4o-mini"
        
        # Default position categories
        self.default_positions = [
            "Backend Developer",
            "Frontend Developer", 
            "Full Stack Developer",
            "DevOps Engineer",
            "Data Engineer",
            "Mobile Developer",
            "QA Engineer"
        ]
    
    def generate_resume_hash(self, resume_text: str) -> str:
        """Generate a unique hash for resume content for deduplication."""
        # Clean and normalize text for consistent hashing
        normalized_text = resume_text.strip().lower()
        # Remove extra whitespace
        normalized_text = ' '.join(normalized_text.split())
        
        return hashlib.sha256(normalized_text.encode('utf-8')).hexdigest()
    
    def classify_position(self, resume_text: str) -> Dict:
        """
        Classify a resume into one or more positions based on skills and experience.
        
        Args:
            resume_text: The candidate's resume text
            
        Returns:
            Dict with position classifications and metadata
        """
        try:
            prompt = self._create_classification_prompt(resume_text)
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=1000
            )
            
            raw_content = response.choices[0].message.content
            logger.info(f"Raw AI response for position classification: {raw_content[:200]}...")
            
            # Clean the response - remove markdown code blocks if present
            clean_content = raw_content.strip()
            if clean_content.startswith('```json'):
                clean_content = clean_content[7:]
            if clean_content.endswith('```'):
                clean_content = clean_content[:-3]
            clean_content = clean_content.strip()
            
            result = json.loads(clean_content)
            
            # Add resume hash for deduplication
            result['resume_hash'] = self.generate_resume_hash(resume_text)
            
            logger.info(f"Position classification successful: {result.get('primary_position', 'Unknown')}")
            return result
            
        except json.JSONDecodeError as e:
            logger.error(f"JSON decode error in position classification: {e}")
            return self._create_fallback_classification()
        except Exception as e:
            logger.error(f"Error in position classification: {e}")
            return self._create_fallback_classification()
    
    def extract_candidate_details(self, resume_text: str) -> Dict:
        """
        Extract detailed candidate information from resume text.
        
        Args:
            resume_text: The candidate's resume text
            
        Returns:
            Dict with extracted candidate details
        """
        try:
            prompt = self._create_extraction_prompt(resume_text)
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,  # Lower temperature for more consistent extraction
                max_tokens=1500
            )
            
            result = json.loads(response.choices[0].message.content)
            
            logger.info(f"Candidate details extracted for: {result.get('full_name', 'Unknown')}")
            return result
            
        except json.JSONDecodeError as e:
            logger.error(f"JSON decode error in candidate extraction: {e}")
            return self._create_fallback_details()
        except Exception as e:
            logger.error(f"Error in candidate extraction: {e}")
            return self._create_fallback_details()
    
    def _create_classification_prompt(self, resume_text: str) -> str:
        """Create the AI prompt for position classification."""
        positions_list = ', '.join(self.default_positions)
        
        return f"""
You are an expert technical recruiter. Analyze this resume and classify the candidate into the most suitable positions based on their skills, experience, and background.

RESUME TEXT:
{resume_text}

AVAILABLE POSITIONS:
{positions_list}

Please analyze the resume and provide a JSON response in the following format:

{{
    "primary_position": "<Most suitable position from the list>",
    "secondary_positions": ["<Other suitable positions>"],
    "confidence_scores": {{
        "Backend Developer": <score 0-100>,
        "Frontend Developer": <score 0-100>,
        "Full Stack Developer": <score 0-100>,
        "DevOps Engineer": <score 0-100>,
        "Data Engineer": <score 0-100>,
        "Mobile Developer": <score 0-100>,
        "QA Engineer": <score 0-100>
    }},
    "reasoning": "<Brief explanation of why this classification was chosen>",
    "key_skills_identified": ["<List of relevant technical skills found>"],
    "experience_level": "<Junior/Mid-level/Senior based on experience>",
    "years_of_experience": <estimated number of years or null if unclear>
}}

CLASSIFICATION CRITERIA:
- Backend Developer: Server-side development, APIs, databases, Python/Java/.NET
- Frontend Developer: UI/UX, JavaScript frameworks, HTML/CSS, client-side development
- Full Stack Developer: Both frontend and backend skills, versatile development
- DevOps Engineer: Infrastructure, CI/CD, cloud platforms, automation
- Data Engineer: Data pipelines, analytics, big data technologies, ETL
- Mobile Developer: iOS/Android development, mobile frameworks
- QA Engineer: Testing frameworks, automation, quality assurance

Only respond with the JSON object, no additional text.
"""
    
    def _create_extraction_prompt(self, resume_text: str) -> str:
        """Create the AI prompt for detailed candidate information extraction."""
        return f"""
You are an expert HR data extraction specialist. Extract detailed candidate information from this resume.

RESUME TEXT:
{resume_text}

Please extract information and provide a JSON response in the following format:

{{
    "full_name": "<Candidate's full name or null>",
    "email": "<Email address or null>",
    "phone": "<Phone number or null>",
    "country": "<Country or null>",
    "city": "<City or null>",
    "years_experience": <Total years of professional experience as integer or null>,
    "education_level": "<Highest education: Bachelor's/Master's/PhD/High School/Other or null>",
    "linkedin_url": "<LinkedIn profile URL or null>",
    "github_url": "<GitHub profile URL or null>",
    "portfolio_url": "<Portfolio/personal website URL or null>",
    "technical_skills": [
        "<List of technical skills, frameworks, languages>"
    ],
    "languages": [
        "<Spoken languages mentioned>"
    ],
    "certifications": [
        "<Professional certifications or courses>"
    ],
    "current_position": "<Current job title or null>",
    "current_company": "<Current company name or null>",
    "summary": "<Brief professional summary 1-2 sentences>",
    "education_details": [
        {{
            "degree": "<Degree name>",
            "institution": "<University/School name>",
            "year": "<Graduation year or null>"
        }}
    ],
    "work_experience": [
        {{
            "position": "<Job title>",
            "company": "<Company name>",
            "duration": "<Work duration>",
            "key_responsibilities": ["<Main responsibilities>"]
        }}
    ]
}}

EXTRACTION GUIDELINES:
- Be conservative with null values if information is unclear
- Extract technical skills comprehensively (programming languages, frameworks, tools)
- Parse years of experience from work history timeline
- Look for contact information carefully
- Extract URLs exactly as written
- Summarize work experience concisely

Only respond with the JSON object, no additional text.
"""
    
    def _create_fallback_classification(self) -> Dict:
        """Create a fallback classification when AI fails."""
        return {
            "primary_position": "Backend Developer",  # Default assumption
            "secondary_positions": [],
            "confidence_scores": {pos: 0 for pos in self.default_positions},
            "reasoning": "Classification failed - using fallback",
            "key_skills_identified": [],
            "experience_level": "Unknown",
            "years_of_experience": None,
            "resume_hash": None
        }
    
    def _create_fallback_details(self) -> Dict:
        """Create fallback details when AI extraction fails."""
        return {
            "full_name": None,
            "email": None,
            "phone": None,
            "country": None,
            "city": None,
            "years_experience": None,
            "education_level": None,
            "linkedin_url": None,
            "github_url": None,
            "portfolio_url": None,
            "technical_skills": [],
            "languages": [],
            "certifications": [],
            "current_position": None,
            "current_company": None,
            "summary": None,
            "education_details": [],
            "work_experience": []
        }
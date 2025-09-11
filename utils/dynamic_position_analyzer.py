"""
AI-Powered Dynamic Position Analyzer
Generates custom scoring templates for any job position using OpenAI.
Replaces hardcoded position templates with unlimited AI-driven analysis.
"""

import json
import logging
import hashlib
from typing import Dict, List, Optional, Any
from openai import OpenAI
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)

class DynamicPositionAnalyzer:
    """AI-powered analyzer that generates custom scoring templates for any job position."""
    
    def __init__(self):
        self.client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
        self.model = "gpt-4o-mini"  # Cost-effective model for template generation
    
    def generate_position_template(self, job_description: str, position_title: str = None) -> Dict[str, Any]:
        """
        Generate a custom scoring template for any job position using AI.
        
        Args:
            job_description: The complete job description text
            position_title: Optional explicit position title (will be detected if not provided)
            
        Returns:
            Dict containing custom scoring template with categories, criteria, and weights
        """
        try:
            logger.info(f"🤖 Generating dynamic template for position: {position_title or 'Auto-detect'}")
            
            # Create prompt for AI template generation
            template_prompt = self._create_template_generation_prompt(job_description, position_title)
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert HR consultant and technical recruiter with deep knowledge across all industries and job functions. Generate comprehensive, industry-specific scoring templates for resume evaluation."
                    },
                    {
                        "role": "user",
                        "content": template_prompt
                    }
                ],
                temperature=0.3,  # Lower temperature for consistent, structured output
                max_tokens=2000
            )
            
            # Parse the AI response
            result = response.choices[0].message.content
            template = self._parse_template_response(result)
            
            # Add metadata
            template['generated_by'] = 'ai'
            template['model_used'] = self.model
            template['tokens_used'] = response.usage.total_tokens
            template['job_hash'] = self._generate_job_hash(job_description)
            
            logger.info(f"✅ Generated template for {template.get('position_type', 'Unknown')}")
            logger.info(f"📊 Scoring categories: {list(template.get('scoring_categories', {}).keys())}")
            
            return template
            
        except Exception as e:
            logger.error(f"❌ Error generating position template: {str(e)}")
            return self._get_fallback_template(position_title)
    
    def _create_template_generation_prompt(self, job_description: str, position_title: str = None) -> str:
        """Create a prompt for AI to generate custom scoring template."""
        
        title_hint = f"The position appears to be: {position_title}" if position_title else ""
        
        prompt = f"""
Based on this job description, generate a comprehensive scoring template for resume evaluation.

JOB DESCRIPTION:
{job_description}

{title_hint}

Generate a JSON response with the following structure:

{{
    "position_type": "<exact position title from job description>",
    "experience_level": "<Junior|Mid|Senior|Lead|Director>",
    "industry_context": "<primary industry/domain>",
    "system_message": "<role-specific recruiter persona message>",
    "scoring_categories": {{
        "category_1_key": "Category 1 description",
        "category_2_key": "Category 2 description", 
        "category_3_key": "Category 3 description",
        "category_4_key": "Category 4 description",
        "category_5_key": "Category 5 description",
        "category_6_key": "Category 6 description",
        "years_of_experience": "Overall years of experience in this field"
    }},
    "scoring_criteria": [
        "Category 1 (25%): Detailed criteria and requirements",
        "Category 2 (20%): Detailed criteria and requirements", 
        "Category 3 (20%): Detailed criteria and requirements",
        "Category 4 (15%): Detailed criteria and requirements",
        "Category 5 (10%): Detailed criteria and requirements", 
        "Category 6 (5%): Detailed criteria and requirements",
        "Years of Experience (5%): Minimum experience requirements"
    ],
    "key_skills": ["skill1", "skill2", "skill3", "skill4", "skill5", "skill6", "skill7"],
    "required_technologies": ["tech1", "tech2", "tech3", "tech4", "tech5"],
    "nice_to_have_skills": ["optional1", "optional2", "optional3"],
    "evaluation_focus": ["focus_area_1", "focus_area_2", "focus_area_3"]
}}

REQUIREMENTS:
- Generate 6-7 scoring categories specific to this exact position type
- Categories should be relevant to the actual job requirements  
- Weights should total 100% across all categories
- Include both technical and soft skills evaluation
- Adapt criteria to the specific industry/domain
- Make categories as specific as possible (avoid generic terms)
- Focus on what actually matters for THIS position

EXAMPLES of good category keys:
- "blockchain_development_experience" (for Blockchain Developer)
- "iot_hardware_integration" (for IoT Engineer) 
- "technical_writing_portfolio" (for Technical Writer)
- "mobile_app_security" (for Mobile Security Engineer)
- "cloud_architecture_design" (for Cloud Architect)

Return only the JSON response, no additional text.
"""
        return prompt
    
    def _parse_template_response(self, response_text: str) -> Dict[str, Any]:
        """Parse AI response and clean up the JSON."""
        try:
            # Clean the response - remove markdown code blocks if present
            clean_result = response_text.strip()
            if clean_result.startswith('```json'):
                clean_result = clean_result[7:]
            if clean_result.endswith('```'):
                clean_result = clean_result[:-3]
            clean_result = clean_result.strip()
            
            # Parse JSON
            template = json.loads(clean_result)
            
            # Validate required fields
            required_fields = ['position_type', 'scoring_categories', 'scoring_criteria', 'key_skills']
            for field in required_fields:
                if field not in template:
                    logger.warning(f"Missing required field: {field}")
            
            # Ensure we have at least 5 scoring categories
            if len(template.get('scoring_categories', {})) < 5:
                logger.warning("Generated template has fewer than 5 scoring categories")
            
            return template
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse AI template response: {str(e)}")
            logger.error(f"Raw response: {response_text}")
            raise
    
    def _generate_job_hash(self, job_description: str) -> str:
        """Generate a hash for the job description for template caching."""
        return hashlib.sha256(job_description.encode()).hexdigest()[:16]
    
    def _get_fallback_template(self, position_title: str = None) -> Dict[str, Any]:
        """Provide a fallback template if AI generation fails."""
        logger.warning("Using fallback template due to AI generation failure")
        
        position_title = position_title or "Software Engineer"
        
        return {
            "position_type": position_title,
            "experience_level": "Mid",
            "industry_context": "Technology",
            "system_message": f"You are an expert technical recruiter specializing in {position_title} roles.",
            "scoring_categories": {
                "technical_skills": "Technical skills and expertise",
                "programming_experience": "Programming and development experience",
                "problem_solving": "Problem-solving and analytical abilities",
                "system_design": "System design and architecture knowledge",
                "collaboration_skills": "Team collaboration and communication",
                "learning_adaptability": "Learning ability and adaptability",
                "years_of_experience": f"Overall years of {position_title} experience"
            },
            "scoring_criteria": [
                "Technical Skills (25%): Proficiency in relevant technologies and tools",
                "Programming Experience (20%): Coding ability and software development experience",
                "Problem Solving (20%): Analytical thinking and problem resolution skills",
                "System Design (15%): Architecture and design capabilities",
                "Collaboration (10%): Communication and teamwork abilities",
                "Learning Adaptability (5%): Ability to learn new technologies",
                "Years of Experience (5%): Overall experience in the field"
            ],
            "key_skills": ["Programming", "Problem Solving", "System Design", "Communication", "Adaptability"],
            "required_technologies": ["Programming Languages", "Development Tools"],
            "nice_to_have_skills": ["Leadership", "Mentoring", "Project Management"],
            "evaluation_focus": ["Technical Competency", "Problem-Solving", "Communication"],
            "generated_by": "fallback",
            "job_hash": self._generate_job_hash("fallback")
        }
    
    def detect_similar_positions(self, position_type: str, existing_templates: List[Dict]) -> Optional[Dict]:
        """
        Detect if a similar position template already exists to enable reuse.
        
        Args:
            position_type: The position type to find similar templates for
            existing_templates: List of previously generated templates
            
        Returns:
            Most similar template if found, None otherwise
        """
        if not existing_templates:
            return None
            
        # Simple similarity check - can be enhanced with semantic similarity
        position_lower = position_type.lower()
        
        for template in existing_templates:
            template_position = template.get('position_type', '').lower()
            
            # Direct match
            if position_lower == template_position:
                return template
            
            # Partial match (e.g., "Senior Backend Developer" matches "Backend Developer")
            if any(word in template_position for word in position_lower.split()) and \
               len(position_lower.split()) > 1:
                logger.info(f"Found similar template: {template.get('position_type')} for {position_type}")
                return template
        
        return None
    
    def get_position_summary(self, template: Dict[str, Any]) -> str:
        """Generate a human-readable summary of the position template."""
        position = template.get('position_type', 'Unknown')
        categories = list(template.get('scoring_categories', {}).keys())
        skills = template.get('key_skills', [])
        
        return f"Position: {position} | Categories: {len(categories)} | Key Skills: {', '.join(skills[:3])}..."
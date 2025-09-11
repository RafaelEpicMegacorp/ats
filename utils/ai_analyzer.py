import os
import json
import logging
from typing import Dict, List, Optional, Any
from openai import OpenAI
from dotenv import load_dotenv
# Removed hardcoded templates - now using dynamic AI-generated templates

# Load environment variables
load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AIAnalyzer:
    """Handles AI-powered resume analysis using OpenAI GPT models."""
    
    def __init__(self):
        self.client = OpenAI(
            api_key=os.getenv('OPENAI_API_KEY')
        )
        self.model = "gpt-4o-mini"  # Using cost-effective model
        
        # Import position classifier
        from .position_classifier import PositionClassifier
        self.position_classifier = PositionClassifier()
    
    def create_analysis_prompt(self, job_description: str, resume_text: str, dynamic_template: Dict[str, Any]) -> str:
        """
        Create a dynamic, position-aware prompt for resume analysis using AI-generated templates.
        
        Args:
            job_description: The job description text
            resume_text: The candidate's resume text
            dynamic_template: AI-generated template with scoring categories and criteria
            
        Returns:
            Formatted prompt string adapted to the AI-generated position template
        """
        # Use the AI-generated dynamic template
        template = dynamic_template
        
        # Validate and extract template components with fallbacks
        scoring_categories = template.get("scoring_categories", {})
        scoring_criteria = template.get("scoring_criteria", ["General evaluation criteria"])
        key_skills = template.get("key_skills", ["Relevant skills"])
        system_message = template.get("system_message", "You are an expert recruiter.")
        
        if not scoring_categories:
            logger.warning("⚠️ Dynamic template missing scoring_categories, using fallback")
            scoring_categories = {
                "technical_skills": "Technical skills assessment",
                "experience_match": "Experience relevance to role",
                "qualifications": "Educational and professional qualifications",
                "communication": "Communication and soft skills",
                "years_of_experience": "Overall years of experience"
            }
        
        # Build dynamic detailed_scores JSON structure
        detailed_scores_json = ",\n        ".join([
            f'"{key}": <0-100>'
            for key in scoring_categories.keys()
        ])
        
        # Build dynamic scoring criteria
        criteria_text = "\n".join([f"- {criterion}" for criterion in scoring_criteria])
        
        # Build key skills hint
        key_skills_hint = ", ".join(key_skills)
        
        prompt = f"""
{system_message} Analyze this resume against the job description and provide a comprehensive evaluation.

JOB DESCRIPTION:
{job_description}

CANDIDATE RESUME:
{resume_text}

Please provide a detailed analysis in the following JSON format:

{{
    "overall_score": <integer 0-100>,
    "candidate_name": "<extracted name or 'Not Found'>",
    "experience_years": "<estimated years or 'Not Specified'>",
    "summary": "<brief 2-3 sentence summary of candidate fit>",
    "strengths": [
        "<strength 1>",
        "<strength 2>",
        "<strength 3>"
    ],
    "weaknesses": [
        "<weakness 1>",
        "<weakness 2>",
        "<weakness 3>"
    ],
    "detailed_scores": {{
        {detailed_scores_json}
    }},
    "key_technologies_found": [
        "<technology 1>",
        "<technology 2>"
    ],
    "missing_requirements": [
        "<missing requirement 1>",
        "<missing requirement 2>"
    ],
    "recommendation": "<STRONG_FIT|GOOD_FIT|MODERATE_FIT|WEAK_FIT>",
    "interview_recommendation": "<YES|NO|MAYBE>",
    "detailed_analysis": {{
        "technical_experience": "<detailed analysis of technical background>",
        "domain_expertise": "<analysis of domain-specific experience>",
        "tool_proficiency": "<analysis of relevant tools and technologies>",
        "growth_potential": "<assessment of candidate's growth potential>"
    }}
}}

SCORING CRITERIA:
{criteria_text}

Focus on these key areas: {key_skills_hint}

Provide only the JSON response, no additional text.
"""
        return prompt
    
    def analyze_resume(self, job_description: str, resume_text: str, candidate_name: str = "Unknown", job_classification: Dict[str, Any] = None) -> Optional[Dict[str, Any]]:
        """
        Analyze a single resume against the job description with AI-generated dynamic scoring.
        
        Args:
            job_description: The job description text
            resume_text: The candidate's resume text
            candidate_name: Optional candidate name for context
            job_classification: Pre-classified job with dynamic template (optional, will be classified if not provided)
            
        Returns:
            Analysis results as dictionary or None if failed
        """
        try:
            logger.info("=" * 100)
            logger.info("👤 STARTING RESUME ANALYSIS")
            logger.info("=" * 100)
            
            # Classify job description if not provided
            if job_classification is None:
                from .job_classifier import JobDescriptionClassifier
                classifier = JobDescriptionClassifier()
                job_classification = classifier.classify_job_description(job_description)
                logger.info(f"Auto-classified job as: {job_classification.get('position_type', 'Unknown')}")
            
            position_type = job_classification.get('position_type', 'Unknown Position')
            dynamic_template = job_classification.get('dynamic_template', {})
            template_source = job_classification.get('template_source', 'unknown')
            
            logger.info(f"👤 Candidate: {candidate_name}")
            logger.info(f"🎯 Position Type: {position_type}")
            logger.info(f"📋 Template Source: {template_source}")
            logger.info(f"📄 Resume Length: {len(resume_text)} characters")
            logger.info(f"📄 Job Description Length: {len(job_description)} characters")
            
            # Get scoring categories from AI-generated template
            scoring_categories = list(dynamic_template.get('scoring_categories', {}).keys())
            
            logger.info(f"📊 SCORING TEMPLATE FOR {position_type.upper()}:")
            for i, category in enumerate(scoring_categories, 1):
                category_desc = dynamic_template.get('scoring_categories', {}).get(category, 'No description')
                logger.info(f"   {i}. {category}: {category_desc}")
            
            logger.info(f"🎯 Total Scoring Categories: {len(scoring_categories)}")
            
            prompt = self.create_analysis_prompt(job_description, resume_text, dynamic_template)
            
            logger.info(f"📝 Analysis prompt generated: {len(prompt)} characters")
            logger.info("🔍 Sending resume + job description to AI for scoring analysis...")
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert recruiter with deep knowledge across all industries and job functions. Respond only with valid JSON."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,  # Lower temperature for more consistent results
                max_tokens=2000
            )
            
            result = response.choices[0].message.content
            tokens_used = response.usage.total_tokens if response.usage else 0
            
            logger.info(f"🤖 AI Analysis Response received ({tokens_used} tokens used)")
            logger.info(f"📝 Raw Response Preview: \"{result[:200].replace(chr(10), ' ')}...\"")
            
            # Parse JSON response
            try:
                logger.info("🔧 Parsing AI response JSON...")
                
                # Clean the response - remove markdown code blocks if present
                clean_result = result.strip()
                if clean_result.startswith('```json'):
                    clean_result = clean_result[7:]
                if clean_result.endswith('```'):
                    clean_result = clean_result[:-3]
                clean_result = clean_result.strip()
                
                analysis = json.loads(clean_result)
                logger.info("✅ JSON parsing successful")
                
                # Add metadata
                analysis['candidate_file'] = candidate_name
                analysis['tokens_used'] = response.usage.total_tokens
                analysis['model_used'] = self.model
                analysis['position_analyzed_for'] = position_type
                
                # Enhanced logging for debugging scoring issues
                overall_score = analysis.get('overall_score', 'N/A')
                detailed_scores = analysis.get('detailed_scores', {})
                candidate_name_extracted = analysis.get('candidate_name', 'Not Found')
                experience_years = analysis.get('experience_years', 'Not Specified')
                recommendation = analysis.get('recommendation', 'Not Specified')
                
                logger.info("📊 ANALYSIS RESULTS SUMMARY")
                logger.info(f"✅ Analysis completed for: {candidate_name}")
                logger.info(f"👤 Extracted Name: {candidate_name_extracted}")
                logger.info(f"📈 Overall Score: {overall_score}/100")
                logger.info(f"🎯 Position Analyzed For: {position_type}")
                logger.info(f"📅 Experience Years: {experience_years}")
                logger.info(f"🎯 AI Recommendation: {recommendation}")
                
                if detailed_scores:
                    logger.info(f"📋 DETAILED SCORES ({len(detailed_scores)} categories):")
                    
                    # Sort scores by value for better readability
                    sorted_scores = sorted(detailed_scores.items(), key=lambda x: x[1] if isinstance(x[1], (int, float)) else 0, reverse=True)
                    
                    for category, score in sorted_scores:
                        if isinstance(score, (int, float)):
                            score_emoji = "🟢" if score >= 70 else "🟡" if score >= 50 else "🔴"
                            logger.info(f"  {score_emoji} {category}: {score}/100")
                        else:
                            logger.info(f"  ❓ {category}: {score} (non-numeric)")
                    
                    # Check for zero scores (potential issue)
                    zero_scores = [cat for cat, score in detailed_scores.items() if score == 0]
                    if zero_scores:
                        logger.warning(f"⚠️  ZERO SCORES found in categories: {zero_scores}")
                        logger.warning("   This may indicate the candidate has no experience in these areas")
                        
                    # Verify expected categories are present
                    missing_categories = [cat for cat in scoring_categories if cat not in detailed_scores]
                    if missing_categories:
                        logger.error(f"❌ MISSING expected categories: {missing_categories}")
                        logger.error("   This indicates AI didn't follow the scoring template correctly")
                        
                    extra_categories = [cat for cat in detailed_scores.keys() if cat not in scoring_categories]
                    if extra_categories:
                        logger.warning(f"⚠️  EXTRA categories found: {extra_categories}")
                        logger.warning("   AI added categories not in the template")
                        
                    # Calculate average score
                    numeric_scores = [score for score in detailed_scores.values() if isinstance(score, (int, float))]
                    if numeric_scores:
                        avg_score = sum(numeric_scores) / len(numeric_scores)
                        logger.info(f"📊 Average Category Score: {avg_score:.1f}/100")
                        
                else:
                    logger.error(f"❌ NO DETAILED_SCORES found in analysis for {candidate_name}")
                    logger.error("   This is a critical error - AI didn't provide category scores")
                
                # Log strengths and weaknesses
                strengths = analysis.get('strengths', [])
                weaknesses = analysis.get('weaknesses', [])
                
                if strengths:
                    logger.info(f"💪 STRENGTHS ({len(strengths)}): {', '.join(strengths[:3])}...")
                if weaknesses:
                    logger.info(f"🔄 IMPROVEMENT AREAS ({len(weaknesses)}): {', '.join(weaknesses[:3])}...")
                
                logger.info(f"🔢 Tokens Used: {tokens_used}")
                logger.info("=" * 100)
                
                return analysis
                
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse JSON response for {candidate_name}: {str(e)}")
                logger.error(f"Raw response: {result}")
                return None
                
        except Exception as e:
            logger.error(f"Error analyzing resume for {candidate_name}: {str(e)}")
            return None
    
    def analyze_multiple_resumes(self, job_description: str, resume_data: List[Dict[str, str]]) -> List[Dict[str, Any]]:
        """
        Analyze multiple resumes against the job description using dynamic AI templates.
        
        Args:
            job_description: The job description text
            resume_data: List of dictionaries with 'text' and 'filename' keys
            
        Returns:
            List of analysis results
        """
        results = []
        total_resumes = len(resume_data)
        
        logger.info(f"Starting batch analysis of {total_resumes} resumes")
        
        # Classify job description once for efficiency
        from .job_classifier import JobDescriptionClassifier
        job_classifier = JobDescriptionClassifier()
        job_classification = job_classifier.classify_job_description(job_description)
        position_type = job_classification.get('position_type', 'Unknown Position')
        
        logger.info(f"🎯 Job classified as: {position_type}")
        logger.info(f"📊 Using AI-generated template with {len(job_classification.get('dynamic_template', {}).get('scoring_categories', {}))} categories")
        
        for i, resume in enumerate(resume_data, 1):
            logger.info(f"Processing resume {i}/{total_resumes}: {resume['filename']}")
            
            analysis = self.analyze_resume(
                job_description=job_description,
                resume_text=resume['text'],
                candidate_name=resume['filename'],
                job_classification=job_classification  # Reuse classification for efficiency
            )
            
            if analysis:
                results.append(analysis)
            else:
                # Add error entry for failed analysis
                results.append({
                    'candidate_file': resume['filename'],
                    'overall_score': 0,
                    'candidate_name': 'Analysis Failed',
                    'summary': 'Failed to analyze this resume',
                    'error': True
                })
        
        # Sort by overall score (descending)
        results.sort(key=lambda x: x.get('overall_score', 0), reverse=True)
        
        logger.info(f"Batch analysis completed. {len(results)} results generated")
        
        return results
    
    def comprehensive_analysis(self, job_description: str, resume_text: str, candidate_name: str = "Unknown") -> Optional[Dict[str, Any]]:
        """
        Perform comprehensive analysis including position classification and detail extraction.
        
        Args:
            job_description: The job description text
            resume_text: The candidate's resume text
            candidate_name: Optional candidate name for context
            
        Returns:
            Comprehensive analysis results or None if failed
        """
        try:
            logger.info(f"Starting comprehensive analysis for: {candidate_name}")
            
            # 1. Position Classification
            logger.info("Performing position classification...")
            position_data = self.position_classifier.classify_position(resume_text)
            
            # 2. Detailed Candidate Extraction
            logger.info("Extracting candidate details...")
            candidate_details = self.position_classifier.extract_candidate_details(resume_text)
            
            # 3. Job Match Analysis with Dynamic AI Templates
            logger.info("Performing job match analysis...")
            # Get job classification with dynamic template
            from .job_classifier import JobDescriptionClassifier
            job_classifier = JobDescriptionClassifier()
            job_classification = job_classifier.classify_job_description(job_description)
            position_type = job_classification.get('position_type', 'Unknown Position')
            
            logger.info(f"Analyzing resume against {position_type} position requirements...")
            job_analysis = self.analyze_resume(job_description, resume_text, candidate_name, job_classification)
            
            if not job_analysis:
                logger.error(f"Job analysis failed for {candidate_name}")
                return None
            
            # 4. Combine all analyses
            comprehensive_result = {
                # Job matching results
                **job_analysis,
                
                # Position classification
                'position_classification': {
                    'primary_position': position_data.get('primary_position'),
                    'secondary_positions': position_data.get('secondary_positions', []),
                    'confidence_scores': position_data.get('confidence_scores', {}),
                    'experience_level': position_data.get('experience_level'),
                    'key_skills_identified': position_data.get('key_skills_identified', []),
                    'classification_reasoning': position_data.get('reasoning')
                },
                
                # Detailed candidate information
                'candidate_details': {
                    'personal_info': {
                        'full_name': candidate_details.get('full_name'),
                        'email': candidate_details.get('email'),
                        'phone': candidate_details.get('phone'),
                        'country': candidate_details.get('country'),
                        'city': candidate_details.get('city'),
                        'linkedin_url': candidate_details.get('linkedin_url'),
                        'github_url': candidate_details.get('github_url'),
                        'portfolio_url': candidate_details.get('portfolio_url')
                    },
                    'professional_info': {
                        'years_experience': candidate_details.get('years_experience'),
                        'education_level': candidate_details.get('education_level'),
                        'current_position': candidate_details.get('current_position'),
                        'current_company': candidate_details.get('current_company'),
                        'summary': candidate_details.get('summary')
                    },
                    'skills_and_qualifications': {
                        'technical_skills': candidate_details.get('technical_skills', []),
                        'languages': candidate_details.get('languages', []),
                        'certifications': candidate_details.get('certifications', [])
                    },
                    'education': candidate_details.get('education_details', []),
                    'work_experience': candidate_details.get('work_experience', [])
                },
                
                # Deduplication hash
                'resume_hash': position_data.get('resume_hash'),
                
                # Analysis metadata
                'analysis_metadata': {
                    'analysis_type': 'comprehensive',
                    'position_classified': position_data.get('primary_position') is not None,
                    'details_extracted': candidate_details.get('full_name') is not None,
                    'timestamp': job_analysis.get('timestamp')
                }
            }
            
            logger.info(f"Comprehensive analysis completed for {candidate_name}")
            logger.info(f"Position: {position_data.get('primary_position', 'Unknown')}")
            logger.info(f"Candidate: {candidate_details.get('full_name', 'Unknown')}")
            
            return comprehensive_result
            
        except Exception as e:
            logger.error(f"Error in comprehensive analysis for {candidate_name}: {str(e)}")
            return None
    
    def analyze_multiple_resumes_comprehensive(self, job_description: str, resume_data: List[Dict[str, str]]) -> List[Dict[str, Any]]:
        """
        Perform comprehensive analysis on multiple resumes.
        
        Args:
            job_description: The job description text
            resume_data: List of dictionaries with 'text' and 'filename' keys
            
        Returns:
            List of comprehensive analysis results
        """
        results = []
        total_resumes = len(resume_data)
        
        logger.info(f"Starting comprehensive batch analysis of {total_resumes} resumes")
        
        for i, resume in enumerate(resume_data, 1):
            logger.info(f"Processing resume {i}/{total_resumes}: {resume['filename']}")
            
            analysis = self.comprehensive_analysis(
                job_description=job_description,
                resume_text=resume['text'],
                candidate_name=resume['filename']
            )
            
            if analysis:
                results.append(analysis)
            else:
                # Add error entry for failed analysis
                results.append({
                    'candidate_file': resume['filename'],
                    'overall_score': 0,
                    'candidate_name': 'Analysis Failed',
                    'summary': 'Failed to analyze this resume',
                    'error': True,
                    'position_classification': None,
                    'candidate_details': None,
                    'resume_hash': None
                })
        
        # Sort by overall score (descending)
        results.sort(key=lambda x: x.get('overall_score', 0), reverse=True)
        
        logger.info(f"Comprehensive batch analysis completed. {len(results)} results generated")
        
        return results
    
    def get_summary_statistics(self, analyses: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Generate summary statistics from multiple analyses.
        
        Args:
            analyses: List of analysis results
            
        Returns:
            Summary statistics dictionary
        """
        if not analyses:
            return {}
        
        scores = [a.get('overall_score', 0) for a in analyses if not a.get('error')]
        
        if not scores:
            return {'error': 'No valid analyses found'}
        
        return {
            'total_candidates': len(analyses),
            'valid_analyses': len(scores),
            'average_score': sum(scores) / len(scores),
            'highest_score': max(scores),
            'lowest_score': min(scores),
            'strong_fits': len([s for s in scores if s >= 80]),
            'good_fits': len([s for s in scores if 70 <= s < 80]),
            'moderate_fits': len([s for s in scores if 50 <= s < 70]),
            'weak_fits': len([s for s in scores if s < 50])
        }
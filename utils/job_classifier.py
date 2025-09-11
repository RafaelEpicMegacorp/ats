import hashlib
import json
import logging
from typing import Dict, List, Optional
from openai import OpenAI
import os
import time

# Import debug utilities
from .debug_logger import AIAnalysisDebugger, PositionAnalysisDebugger

logger = logging.getLogger(__name__)

class JobDescriptionClassifier:
    """AI-powered job description classifier with unlimited position type support."""
    
    def __init__(self, enable_debug: bool = False):
        self.client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
        self.model = "gpt-4o-mini"  # Cost-effective model for classification
        
        # Import dynamic position analyzer
        from .dynamic_position_analyzer import DynamicPositionAnalyzer
        self.position_analyzer = DynamicPositionAnalyzer()
        
        # Initialize debug utilities
        self.enable_debug = enable_debug
        self.ai_debugger = AIAnalysisDebugger()
        self.position_debugger = PositionAnalysisDebugger()
    
    def classify_job_description(self, job_description_text: str) -> Dict:
        """
        Classify a job description with unlimited position type support and generate custom template.
        
        Returns:
        - position_type: AI-detected position type (unlimited possibilities)
        - dynamic_template: Custom scoring template generated for this position
        - requirements: Extracted key requirements
        - skills: Required technical skills
        - experience_level: Junior/Mid/Senior level
        - job_hash: Unique hash for duplicate detection
        """
        try:
            # Start debug tracking
            if self.enable_debug:
                step_idx = self.ai_debugger.start_step(
                    "Job Classification Initialization", 
                    "Setting up AI-powered job description analysis"
                )
            
            logger.info("=" * 80)
            logger.info("🔍 STARTING AI-POWERED JOB CLASSIFICATION")
            logger.info("=" * 80)
            
            # Generate hash for duplicate detection
            job_hash = self.generate_job_hash(job_description_text)
            job_preview = job_description_text[:200].replace('\n', ' ').strip()
            
            logger.info(f"📄 Job Description Preview: \"{job_preview}...\"")
            logger.info(f"🔑 Job Hash: {job_hash[:12]}...")
            logger.info(f"📏 Job Description Length: {len(job_description_text)} characters")
            
            # Add debug information about job description analysis
            if self.enable_debug:
                self.ai_debugger.complete_step(step_idx, {
                    'job_hash': job_hash[:12],
                    'preview': job_preview,
                    'length': len(job_description_text)
                })
                
                self.ai_debugger.add_ai_decision(
                    "Job Hash Generation",
                    f"Generated unique hash {job_hash[:12]} for duplicate detection and caching",
                    100
                )
            
            # Check if we have a cached template first
            import sys
            import os
            sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            from services.database_service import DatabaseService
            db_service = DatabaseService()
            cached_template = db_service.get_cached_template(job_hash)
            
            if cached_template:
                if self.enable_debug:
                    cache_step = self.ai_debugger.start_step(
                        "Cached Template Detection",
                        "Found existing analysis template for similar job description"
                    )
                
                logger.info("💾 FOUND CACHED TEMPLATE")
                cached_position = cached_template.get('position_type', 'Unknown')
                cached_categories = list(cached_template.get('scoring_categories', {}).keys())
                
                logger.info(f"⚡ Using cached template for: {cached_position}")
                logger.info(f"📊 Cached scoring categories ({len(cached_categories)}): {cached_categories[:5]}...")
                
                if self.enable_debug:
                    self.ai_debugger.add_ai_decision(
                        "Cache Hit Decision",
                        f"Found matching cached template for {cached_position} position with {len(cached_categories)} scoring categories",
                        100
                    )
                    
                    self.position_debugger.set_position_analysis(
                        cached_position,
                        100,
                        f"Using cached analysis - identical job description hash found in database"
                    )
                    
                    self.position_debugger.set_template_generation(
                        cached_template.get('scoring_categories', {}),
                        "database_cache"
                    )
                
                # Use cached template - just need basic classification for job info
                basic_classification = self._get_basic_classification(job_description_text)
                
                if self.enable_debug:
                    self.ai_debugger.complete_step(cache_step, {
                        'cached_position': cached_position,
                        'cached_categories': len(cached_categories),
                        'template_source': 'database_cache'
                    })
                
                full_classification = {
                    **basic_classification,
                    'dynamic_template': cached_template,
                    'job_description_hash': job_hash,
                    'template_generation_successful': True,
                    'analysis_approach': 'cached_ai_template',
                    'template_source': 'database_cache'
                }
                
                logger.info("✅ CACHED CLASSIFICATION COMPLETE")
                logger.info("=" * 80)
                return full_classification
            
            logger.info("🚀 NO CACHED TEMPLATE - GENERATING NEW AI ANALYSIS")
            
            if self.enable_debug:
                fresh_analysis_step = self.ai_debugger.start_step(
                    "Fresh AI Analysis",
                    "No cached template found - performing complete AI analysis"
                )
            
            # Step 1: Basic position detection and info extraction
            logger.info("🎯 STEP 1: AI POSITION DETECTION")
            
            if self.enable_debug:
                position_step = self.ai_debugger.start_step(
                    "Position Detection",
                    "Using AI to detect exact position type and extract job requirements"
                )
            
            basic_classification = self._get_basic_classification(job_description_text)
            
            detected_position = basic_classification.get('position_type', 'Unknown')
            confidence = basic_classification.get('confidence_score', 0)
            technical_skills = basic_classification.get('technical_skills', [])
            key_requirements = basic_classification.get('key_requirements', [])
            
            logger.info(f"📋 AI Detected Position: \"{detected_position}\"")
            logger.info(f"📈 AI Confidence Score: {confidence}%")
            logger.info(f"🎓 Experience Level: {basic_classification.get('experience_level', 'Not specified')}")
            logger.info(f"🏢 Industry Context: {basic_classification.get('industry_context', 'Not specified')}")
            
            if self.enable_debug:
                # Detailed AI reasoning for position detection
                skill_analysis = f"Detected {len(technical_skills)} technical skills: {', '.join(technical_skills[:3])}..." if len(technical_skills) > 3 else f"Detected technical skills: {', '.join(technical_skills)}"
                requirement_analysis = f"Identified {len(key_requirements)} key requirements: {', '.join(key_requirements[:3])}..." if len(key_requirements) > 3 else f"Identified key requirements: {', '.join(key_requirements)}"
                
                reasoning = f"AI analyzed job description content and detected '{detected_position}' position. {skill_analysis}. {requirement_analysis}. Confidence based on clear position indicators and skill alignment."
                
                self.position_debugger.set_position_analysis(
                    detected_position,
                    confidence,
                    reasoning
                )
                
                self.ai_debugger.add_ai_decision(
                    "Position Type Detection",
                    f"Detected '{detected_position}' with {confidence}% confidence based on job description analysis",
                    confidence
                )
                
                self.ai_debugger.complete_step(position_step, {
                    'detected_position': detected_position,
                    'confidence': confidence,
                    'technical_skills_found': len(technical_skills),
                    'key_requirements_found': len(key_requirements)
                })
            
            # Step 2: Generate dynamic template for this specific position
            logger.info("🛠️ STEP 2: DYNAMIC TEMPLATE GENERATION")
            logger.info(f"🤖 Generating dynamic scoring template for: \"{detected_position}\"")
            
            if self.enable_debug:
                template_step = self.ai_debugger.start_step(
                    "Template Generation",
                    f"Generating custom scoring template for {detected_position} position"
                )
            
            dynamic_template = self.position_analyzer.generate_position_template(
                job_description_text, 
                detected_position
            )
            
            if self.enable_debug:
                scoring_categories = dynamic_template.get('scoring_categories', {})
                template_source = 'ai_generated' if dynamic_template.get('generated_by') == 'ai' else 'fallback'
                
                self.position_debugger.set_template_generation(
                    scoring_categories,
                    template_source
                )
                
                self.ai_debugger.add_ai_decision(
                    "Scoring Categories Generation",
                    f"Generated {len(scoring_categories)} custom scoring categories based on job requirements analysis",
                    95 if template_source == 'ai_generated' else 60
                )
                
                # Add reasoning for each scoring category
                for category, description in scoring_categories.items():
                    self.position_debugger.add_scoring_decision(
                        category,
                        100 / len(scoring_categories),  # Equal weight distribution by default
                        f"Category created based on job requirement analysis: {description}"
                    )
                
                self.ai_debugger.complete_step(template_step, {
                    'categories_generated': len(scoring_categories),
                    'template_source': template_source,
                    'success': len(scoring_categories) > 0
                })
            
            # Cache the generated template for future use
            position_type = basic_classification.get('position_type', 'Unknown')
            db_service.cache_dynamic_template(
                job_hash=job_hash,
                position_type=position_type, 
                dynamic_template=dynamic_template,
                job_description_preview=job_description_text[:500]
            )
            
            # Log template generation results
            template_success = dynamic_template.get('generated_by') != 'fallback'
            generated_categories = list(dynamic_template.get('scoring_categories', {}).keys())
            
            logger.info(f"📊 Generated {len(generated_categories)} scoring categories:")
            for i, category in enumerate(generated_categories, 1):
                logger.info(f"   {i}. {category}: {dynamic_template.get('scoring_categories', {}).get(category, 'No description')}")
            
            logger.info(f"🎯 Template Generation: {'SUCCESS' if template_success else 'FALLBACK'}")
            
            # Step 3: Combine classification and template
            logger.info("🔗 STEP 3: COMBINING CLASSIFICATION & TEMPLATE")
            
            if self.enable_debug:
                final_step = self.ai_debugger.start_step(
                    "Final Classification Assembly",
                    "Combining position detection and template generation results"
                )
            
            full_classification = {
                **basic_classification,
                'dynamic_template': dynamic_template,
                'job_description_hash': job_hash,
                'template_generation_successful': template_success,
                'analysis_approach': 'unlimited_ai_driven',
                'template_source': 'ai_generated'
            }
            
            # Add debug information to classification if enabled
            if self.enable_debug:
                full_classification['debug_info'] = {
                    'ai_analysis_summary': self.ai_debugger.get_debug_summary(),
                    'position_analysis_details': self.position_debugger.get_position_debug_info(),
                    'analysis_timestamp': time.time(),
                    'debug_enabled': True
                }
                
                self.ai_debugger.complete_step(final_step, {
                    'final_position': full_classification.get('position_type', 'Unknown'),
                    'template_categories': len(generated_categories),
                    'analysis_success': template_success,
                    'debug_data_included': True
                })
            
            logger.info("✅ AI-POWERED CLASSIFICATION COMPLETE")
            logger.info(f"🏷️ Final Position Type: \"{full_classification.get('position_type', 'Unknown')}\"")
            logger.info(f"📋 Final Template Categories ({len(generated_categories)}): {generated_categories[:3]}...")
            logger.info("=" * 80)
            
            return full_classification
            
        except Exception as e:
            logger.error(f"❌ Error in unlimited job classification: {e}")
            return self._create_fallback_classification(job_description_text, job_hash)
    
    def _get_basic_classification(self, job_description: str) -> Dict:
        """Get basic position classification without predefined position type restrictions."""
        
        prompt = f"""Analyze this job description and extract key information. DO NOT limit to predefined categories - detect the EXACT position type as stated in the job description.

Job Description:
{job_description}

Return ONLY a JSON object with this structure:

{{
    "position_type": "<EXACT position title from job description - can be any position like 'Blockchain Developer', 'IoT Engineer', 'Technical Writer', etc.>",
    "experience_level": "<Junior|Mid|Senior|Lead|Director>",
    "industry_context": "<primary industry/domain>",
    "key_requirements": ["requirement1", "requirement2", "requirement3", "requirement4", "requirement5"],
    "technical_skills": ["skill1", "skill2", "skill3", "skill4", "skill5", "skill6"],
    "nice_to_have": ["optional1", "optional2", "optional3"],
    "company_type": "<Startup|Enterprise|Agency|Consulting|Product|Unknown>",
    "remote_policy": "<Remote|Hybrid|On-site|Not specified>",
    "confidence_score": 85,
    "key_responsibilities": ["responsibility1", "responsibility2", "responsibility3"],
    "specializations": ["specialization1", "specialization2"]
}}

IMPORTANT: 
- Use the EXACT position title from the job description, don't force it into predefined categories
- Examples: "Senior Blockchain Smart Contract Developer", "IoT Hardware Engineer", "Technical Content Writer", "ML Infrastructure Engineer"
- Be as specific as possible with the position_type
- Extract actual requirements and skills mentioned in the job description
"""
        
        try:
            logger.info("🔍 Sending job description to AI for position detection...")
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert HR analyst. Extract exact position information without forcing into predefined categories. Return only valid JSON."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,
                max_tokens=1200
            )
            
            content = response.choices[0].message.content.strip()
            tokens_used = response.usage.total_tokens if response.usage else 0
            
            logger.info(f"🤖 AI Response received ({tokens_used} tokens used)")
            logger.info(f"📝 Raw AI Response Preview: \"{content[:200].replace(chr(10), ' ')}...\"")
            
            # Log the full raw response for debugging (truncated for readability)
            if len(content) > 500:
                logger.info(f"📋 Full AI Response (first 500 chars): {content[:500]}...")
            else:
                logger.info(f"📋 Full AI Response: {content}")
            
            # Clean markdown code blocks
            if content.startswith('```json'):
                content = content[7:]
            if content.endswith('```'):
                content = content[:-3]
            content = content.strip()
            
            classification = json.loads(content)
            
            # Add metadata
            classification['classification_metadata'] = {
                'tokens_used': response.usage.total_tokens if response.usage else 0,
                'model_used': self.model,
                'approach': 'unlimited_ai_detection'
            }
            
            return classification
            
        except Exception as e:
            logger.error(f"Error in basic classification: {e}")
            # Return minimal fallback
            return {
                "position_type": "Software Engineer",
                "experience_level": "Mid",
                "industry_context": "Technology",
                "key_requirements": ["Programming", "Problem Solving"],
                "technical_skills": ["Software Development"],
                "confidence_score": 30
            }
    
    def _create_fallback_classification(self, job_description: str, job_hash: str) -> Dict:
        """Create fallback classification when AI fails, with dynamic template generation."""
        logger.error("=" * 80)
        logger.error("⚠️ AI CLASSIFICATION FAILED - USING KEYWORD FALLBACK")
        logger.error("=" * 80)
        
        # Basic keyword-based position detection
        text_lower = job_description.lower()
        position_type = "Software Engineer"  # Default
        
        logger.info("🔍 FALLBACK: Analyzing job description with keyword matching...")
        logger.info(f"📄 Text sample for keyword analysis: \"{text_lower[:200]}...\"")
        
        # Track which keywords were found
        found_keywords = []
        
        # Enhanced keyword matching for common positions (prioritized order)
        
        # HIGH PRIORITY: QA/Testing roles (moved to top to prevent conflicts)
        qa_primary_keywords = ['qa engineer', 'qa manager', 'quality assurance', 'test automation', 'selenium', 'cypress', 'test engineer', 'sqa', 'qa lead']
        qa_secondary_keywords = ['qa ', ' qa', 'testing engineer', 'automation tester', 'software tester']
        
        if any(kw in text_lower for kw in qa_primary_keywords):
            position_type = "QA Engineer"
            found_keywords = [kw for kw in qa_primary_keywords if kw in text_lower]
        # Specific testing keywords that shouldn't be confused with other roles
        elif any(kw in text_lower for kw in qa_secondary_keywords):
            position_type = "QA Engineer"
            found_keywords = [kw for kw in qa_secondary_keywords if kw in text_lower]
            
        # SPECIALIZED DOMAINS
        elif any(kw in text_lower for kw in ['blockchain', 'smart contract', 'defi', 'web3', 'solidity']):
            position_type = "Blockchain Developer"
        elif any(kw in text_lower for kw in ['iot', 'embedded', 'hardware', 'firmware', 'microcontroller']):
            position_type = "IoT Engineer"
            
        # INFRASTRUCTURE & OPS
        elif any(kw in text_lower for kw in ['devops', 'infrastructure', 'deployment', 'kubernetes', 'docker', 'ci/cd']):
            position_type = "DevOps Engineer"
        elif any(kw in text_lower for kw in ['data scientist', 'machine learning', 'ml', 'data engineer']):
            position_type = "Data Scientist"
            
        # DEVELOPMENT ROLES
        elif any(kw in text_lower for kw in ['backend', 'api', 'server', 'microservices']):
            position_type = "Backend Developer"
        elif any(kw in text_lower for kw in ['frontend', 'react', 'vue', 'ui', 'javascript']):
            position_type = "Frontend Developer"
        elif any(kw in text_lower for kw in ['mobile', 'ios', 'android', 'react native', 'flutter']):
            position_type = "Mobile Developer"
            
        # CONTENT & DOCUMENTATION (moved down to prevent QA conflicts)
        elif any(kw in text_lower for kw in ['technical writer', 'content writer', 'technical writing', 'documentation specialist']) and not any(qa_kw in text_lower for qa_kw in ['test', 'qa', 'quality']):
            position_type = "Technical Writer"
            found_keywords = [kw for kw in ['technical writer', 'content writer', 'technical writing', 'documentation specialist'] if kw in text_lower]
        
        # Log fallback detection results
        logger.info(f"🎯 FALLBACK: Detected Position Type: \"{position_type}\"")
        if found_keywords:
            logger.info(f"🔑 FALLBACK: Keywords found: {found_keywords}")
        else:
            logger.info("🔑 FALLBACK: No specific keywords found, using default: Software Engineer")
        
        # Try to generate dynamic template even for fallback
        try:
            dynamic_template = self.position_analyzer.generate_position_template(job_description, position_type)
        except Exception as e:
            logger.error(f"Failed to generate fallback dynamic template: {e}")
            dynamic_template = self.position_analyzer._get_fallback_template(position_type)
        
        # Cache the fallback template as well
        try:
            import sys
            import os
            sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            from services.database_service import DatabaseService
            db_service = DatabaseService()
            db_service.cache_dynamic_template(
                job_hash=job_hash,
                position_type=position_type, 
                dynamic_template=dynamic_template,
                job_description_preview=job_description[:500]
            )
        except Exception as e:
            logger.error(f"Failed to cache fallback template: {e}")
        
        return {
            "position_type": position_type,
            "experience_level": "Mid",
            "industry_context": "Technology", 
            "key_requirements": ["Programming", "Problem Solving"],
            "technical_skills": ["Software Development"],
            "confidence_score": 20,
            "job_description_hash": job_hash,
            "dynamic_template": dynamic_template,
            "template_generation_successful": dynamic_template.get('generated_by') != 'fallback',
            "analysis_approach": 'fallback_with_dynamic_template',
            "classification_metadata": {
                "approach": "keyword_fallback",
                "tokens_used": 0,
                "model_used": "keyword_matching"
            }
        }

    def enable_debug_mode(self):
        """Enable debug mode for detailed AI reasoning capture."""
        self.enable_debug = True
        logger.info("🐛 Debug mode ENABLED - Will capture detailed AI reasoning")
    
    def disable_debug_mode(self):
        """Disable debug mode for production performance.""" 
        self.enable_debug = False
        logger.info("🐛 Debug mode DISABLED - Production mode active")
    
    def get_debug_information(self) -> dict:
        """Get comprehensive debug information from the latest analysis."""
        if not self.enable_debug:
            return {'debug_enabled': False, 'message': 'Debug mode is not enabled'}
        
        return {
            'debug_enabled': True,
            'ai_analysis_summary': self.ai_debugger.get_debug_summary(),
            'position_analysis_details': self.position_debugger.get_position_debug_info(),
            'debug_utilities_active': True,
            'timestamp': time.time()
        }
    
    def generate_job_hash(self, job_description: str) -> str:
        """Generate a hash for job description duplicate detection."""
        # Normalize text for better duplicate detection
        normalized_text = job_description.lower().strip()
        # Remove extra whitespace
        normalized_text = ' '.join(normalized_text.split())
        
        return hashlib.sha256(normalized_text.encode('utf-8')).hexdigest()
    
    def find_similar_job_descriptions(self, current_hash: str, all_projects: List[Dict]) -> List[Dict]:
        """Find similar job descriptions based on hash comparison."""
        similar = []
        
        for project in all_projects:
            if project.get('job_description_hash') and project['job_description_hash'] != current_hash:
                # For now, exact hash match only
                # Could be enhanced with similarity scoring
                if project['job_description_hash'] == current_hash:
                    similar.append(project)
        
        return similar
    
    def calculate_job_similarity(self, text1: str, text2: str) -> float:
        """Calculate similarity between two job descriptions (0-100 score)."""
        # Simple implementation - could be enhanced with more sophisticated NLP
        
        if not text1 or not text2:
            return 0.0
            
        # Normalize texts
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())
        
        # Calculate Jaccard similarity
        intersection = words1.intersection(words2)
        union = words1.union(words2)
        
        if not union:
            return 0.0
            
        similarity = len(intersection) / len(union) * 100
        return round(similarity, 2)
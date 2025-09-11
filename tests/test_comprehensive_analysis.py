#!/usr/bin/env python3
"""
Test script for comprehensive analysis functionality
"""

import sys
import os
import json

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils.ai_analyzer import AIAnalyzer
from utils.position_classifier import PositionClassifier
from services.database_service import DatabaseService

def test_position_classifier():
    """Test the position classifier directly"""
    print("=== Testing Position Classifier ===")
    
    # Read test resume
    with open('test_resume.txt', 'r') as f:
        resume_text = f.read()
    
    classifier = PositionClassifier()
    
    # Test position classification
    print("Testing position classification...")
    position_result = classifier.classify_position(resume_text)
    print(f"Primary Position: {position_result.get('primary_position')}")
    print(f"Confidence Scores: {position_result.get('confidence_scores', {})}")
    print(f"Resume Hash: {position_result.get('resume_hash')}")
    
    # Test candidate details extraction
    print("\nTesting candidate details extraction...")
    details_result = classifier.extract_candidate_details(resume_text)
    print(f"Name: {details_result.get('full_name')}")
    print(f"Email: {details_result.get('email')}")
    print(f"Country: {details_result.get('country')}")
    print(f"Years Experience: {details_result.get('years_experience')}")
    print(f"Technical Skills: {details_result.get('technical_skills', [])[:5]}")  # First 5 skills
    
    return position_result, details_result

def test_comprehensive_analysis():
    """Test the comprehensive analysis function"""
    print("\n=== Testing Comprehensive Analysis ===")
    
    # Read test files
    with open('test_resume.txt', 'r') as f:
        resume_text = f.read()
    
    with open('test_job_description.txt', 'r') as f:
        job_description = f.read()
    
    analyzer = AIAnalyzer()
    
    print("Running comprehensive analysis...")
    result = analyzer.comprehensive_analysis(
        job_description=job_description,
        resume_text=resume_text,
        candidate_name="test_john_smith.txt"
    )
    
    if result:
        print(f"Analysis successful!")
        print(f"Overall Score: {result.get('overall_score')}")
        print(f"Candidate Name: {result.get('candidate_name')}")
        
        # Position classification results
        pos_class = result.get('position_classification', {})
        print(f"Primary Position: {pos_class.get('primary_position')}")
        
        # Candidate details
        details = result.get('candidate_details', {})
        personal = details.get('personal_info', {})
        print(f"Email: {personal.get('email')}")
        print(f"Country: {personal.get('country')}")
        
        return result
    else:
        print("Analysis failed!")
        return None

def test_database_operations():
    """Test database operations"""
    print("\n=== Testing Database Operations ===")
    
    db_service = DatabaseService()
    
    # Test creating project and batch
    project_id = db_service.create_project(
        name="Test Project",
        job_description="Test job description"
    )
    print(f"Created project ID: {project_id}")
    
    batch_id = db_service.create_batch(
        project_id=project_id,
        name="Test Batch",
        total_files=1
    )
    print(f"Created batch ID: {batch_id}")
    
    return project_id, batch_id

def main():
    """Run all tests"""
    print("Starting Comprehensive Analysis Testing...")
    
    try:
        # Test 1: Position Classifier
        position_result, details_result = test_position_classifier()
        
        # Test 2: Comprehensive Analysis
        comprehensive_result = test_comprehensive_analysis()
        
        # Test 3: Database Operations
        project_id, batch_id = test_database_operations()
        
        # Test 4: Database Saving (if comprehensive analysis worked)
        if comprehensive_result:
            print("\n=== Testing Database Saving ===")
            db_service = DatabaseService()
            
            # Test duplicate check first
            resume_hash = comprehensive_result.get('resume_hash')
            if resume_hash:
                duplicate = db_service.check_duplicate_candidate(resume_hash)
                print(f"Duplicate check result: {duplicate}")
                
                if not duplicate:
                    candidate_id = db_service.save_comprehensive_candidate(
                        batch_id=batch_id,
                        filename="test_john_smith.txt",
                        analysis_data=comprehensive_result
                    )
                    print(f"Saved candidate ID: {candidate_id}")
                else:
                    print("Duplicate found - skipping save")
        
        print("\n✅ All tests completed successfully!")
        
    except Exception as e:
        print(f"\n❌ Test failed with error: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
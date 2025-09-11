#!/usr/bin/env python3
"""
Test script to validate file upload functionality after the fix.
This script tests the /analyze endpoint with actual resume files.
"""

import requests
import os
import sys

def test_file_upload():
    """Test the file upload functionality with actual files."""
    
    # Server URL
    server_url = "http://localhost:5001"
    
    # Test server availability
    try:
        health_response = requests.get(f"{server_url}/health")
        if health_response.status_code != 200:
            print("❌ Server is not responding properly")
            return False
        print("✅ Server is healthy")
    except Exception as e:
        print(f"❌ Cannot connect to server: {e}")
        return False
    
    # File paths
    jd_path = "/Users/rafael/Windsurf/resumes_django/JD - Django Backend Developer-2025090714182860.pdf"
    resume_paths = [
        "/Users/rafael/Windsurf/resumes_django/django/Ahmad Ibrahim Python Developer.pdf",
        "/Users/rafael/Windsurf/resumes_django/django/BrandonWang.pdf",
        "/Users/rafael/Windsurf/resumes_django/django/CV_Yessey_Melis.pdf",
        "/Users/rafael/Windsurf/resumes_django/django/KristineBernardo2025v2.pdf",
        "/Users/rafael/Windsurf/resumes_django/django/Muhammad Haris Resume.pdf",
    ]
    
    # Check if files exist
    if not os.path.exists(jd_path):
        print(f"❌ Job description file not found: {jd_path}")
        return False
    
    existing_resumes = []
    for resume_path in resume_paths:
        if os.path.exists(resume_path):
            existing_resumes.append(resume_path)
        else:
            print(f"⚠️  Resume file not found (skipping): {resume_path}")
    
    if not existing_resumes:
        print("❌ No resume files found")
        return False
    
    print(f"✅ Found {len(existing_resumes)} resume files to test")
    
    # Prepare files for upload
    try:
        files = []
        
        # Add job description
        with open(jd_path, 'rb') as jd_file:
            files.append(('job_description', ('JD.pdf', jd_file.read(), 'application/pdf')))
        
        # Add resumes
        for resume_path in existing_resumes:
            with open(resume_path, 'rb') as resume_file:
                filename = os.path.basename(resume_path)
                files.append(('resumes', (filename, resume_file.read(), 'application/pdf')))
        
        print(f"📁 Uploading job description and {len(existing_resumes)} resumes...")
        
        # Make the request
        response = requests.post(f"{server_url}/analyze", files=files, stream=True)
        
        if response.status_code != 200:
            print(f"❌ Upload failed with status {response.status_code}")
            print(f"Response: {response.text}")
            return False
        
        print("✅ File upload successful! Streaming analysis results:")
        print("-" * 50)
        
        # Stream the response
        for line in response.iter_lines(decode_unicode=True):
            if line.startswith('data: '):
                import json
                try:
                    data = json.loads(line[6:])  # Remove 'data: ' prefix
                    if data.get('type') == 'progress':
                        print(f"📊 Progress: {data['current']}/{data['total']} - {data['filename']}")
                    elif data.get('type') == 'complete':
                        results = data.get('results', [])
                        stats = data.get('statistics', {})
                        print("🎉 Analysis complete!")
                        print(f"📈 Statistics: {stats.get('total_candidates', 0)} candidates, avg score: {stats.get('average_score', 0):.1f}")
                        
                        # Show top 3 candidates
                        print("\n🏆 Top candidates:")
                        for i, candidate in enumerate(results[:3], 1):
                            if not candidate.get('error'):
                                print(f"  {i}. {candidate.get('candidate_name', 'Unknown')} - Score: {candidate.get('overall_score', 0)}")
                        return True
                    elif data.get('type') == 'error':
                        print(f"❌ Analysis error: {data.get('message')}")
                        return False
                except json.JSONDecodeError as e:
                    print(f"⚠️  Could not parse response line: {line}")
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False

if __name__ == "__main__":
    print("🧪 Testing Resume Screener File Upload")
    print("=" * 40)
    
    success = test_file_upload()
    
    if success:
        print("\n✅ File upload test PASSED! The fix is working correctly.")
        sys.exit(0)
    else:
        print("\n❌ File upload test FAILED!")
        sys.exit(1)
# 🧪 Tests

This directory contains all test files for the AI Resume Screener.

## Test Files

- `test_comprehensive_analysis.py`: Tests for AI analysis functionality
- `test_upload.py`: Tests for file upload and processing
- `test_job_description.txt`: Sample job description for testing
- `test_resume.txt`: Sample resume for testing

## Running Tests

### All Tests
```bash
pytest tests/ -v
```

### Specific Test File
```bash
pytest tests/test_comprehensive_analysis.py -v
```

### With Coverage
```bash
pytest tests/ -v --cov=. --cov-report=html
```

## Test Configuration

Make sure you have a valid OpenAI API key in your `.env` file before running tests:

```env
OPENAI_API_KEY=your_test_api_key
```

## Writing New Tests

When adding new tests:

1. Follow the naming convention: `test_*.py`
2. Use descriptive test names
3. Include docstrings for complex tests
4. Mock external API calls when possible
5. Test both success and error cases
# Contributing to AI Resume Screener

Thank you for your interest in contributing to the AI Resume Screener! This document provides guidelines and information for contributors.

## 🤝 Code of Conduct

We are committed to providing a welcoming and inclusive environment for all contributors. Please be respectful and professional in all interactions.

## 🚀 Getting Started

### Prerequisites

- Python 3.8+
- OpenAI API key
- Git knowledge
- Basic understanding of Flask and web development

### Development Setup

1. **Fork and clone the repository:**
   ```bash
   git clone https://github.com/yourusername/ai-resume-screener.git
   cd ai-resume-screener
   ```

2. **Create a virtual environment:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables:**
   ```bash
   cp .env.example .env
   # Edit .env with your API keys and configuration
   ```

5. **Run the application:**
   ```bash
   ./start_app.sh
   ```

## 📋 How to Contribute

### Reporting Bugs

1. **Search existing issues** first to avoid duplicates
2. **Create a detailed issue** with:
   - Clear title and description
   - Steps to reproduce
   - Expected vs actual behavior
   - Environment details (OS, Python version, etc.)
   - Screenshots if applicable

### Suggesting Features

1. **Check existing feature requests** to avoid duplicates
2. **Create a feature request issue** with:
   - Clear description of the feature
   - Use case and benefits
   - Possible implementation approach
   - Mockups or examples if applicable

### Submitting Code Changes

1. **Create a feature branch:**
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. **Make your changes:**
   - Follow the existing code style
   - Add tests for new functionality
   - Update documentation as needed

3. **Test your changes:**
   ```bash
   python test_upload.py
   python test_comprehensive_analysis.py
   ```

4. **Commit with clear messages:**
   ```bash
   git commit -m "Add feature: description of what was added"
   ```

5. **Push and create a pull request:**
   ```bash
   git push origin feature/your-feature-name
   ```

## 🎯 Development Guidelines

### Code Style

- **Python**: Follow PEP 8 guidelines
- **JavaScript**: Use consistent indentation and naming
- **HTML/CSS**: Follow semantic HTML practices
- **Comments**: Add clear comments for complex logic

### File Organization

```
ai-resume-screener/
├── app.py                 # Main Flask application
├── utils/                 # Utility modules
├── services/             # Business logic services
├── templates/            # HTML templates
├── static/               # CSS, JS, images
├── tests/                # Test files
└── docs/                 # Documentation
```

### Testing

- Write tests for new features
- Ensure all tests pass before submitting PR
- Test with different file types (PDF, DOCX)
- Test with various job descriptions and resumes

### Documentation

- Update README.md for user-facing changes
- Add docstrings to new functions
- Update API documentation if applicable
- Include examples in documentation

## 🔧 Common Development Tasks

### Adding a New Utility Function

1. Create or modify files in `utils/` directory
2. Add appropriate imports in `__init__.py`
3. Write tests for the new functionality
4. Update documentation

### Modifying the Web Interface

1. Update templates in `templates/`
2. Modify CSS in `static/css/`
3. Update JavaScript in `static/js/`
4. Test responsive design

### Adding New AI Features

1. Extend AI analysis in `utils/ai_analyzer.py`
2. Update scoring templates in `utils/position_scoring_templates.py`
3. Test with various job types and resumes
4. Document the new capabilities

## 🚀 Release Process

1. **Version Bump**: Update version in relevant files
2. **Changelog**: Update CHANGELOG.md with new features/fixes
3. **Testing**: Comprehensive testing of all features
4. **Documentation**: Ensure all docs are up to date
5. **Release**: Create GitHub release with notes

## 📝 Pull Request Guidelines

### PR Title Format
- `feat: add new AI scoring algorithm`
- `fix: resolve duplicate candidate detection`
- `docs: update installation instructions`
- `test: add unit tests for file processor`

### PR Description Template
```markdown
## Description
Brief description of changes

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Documentation update
- [ ] Refactoring
- [ ] Performance improvement

## Testing
- [ ] All existing tests pass
- [ ] New tests added for new functionality
- [ ] Manual testing completed

## Screenshots (if applicable)
Add screenshots of UI changes

## Checklist
- [ ] Code follows project style guidelines
- [ ] Self-review completed
- [ ] Documentation updated
- [ ] No sensitive information exposed
```

## 🛠️ Technical Architecture

### Key Components

- **Flask App** (`app.py`): Main web application
- **AI Analysis** (`utils/ai_analyzer.py`): Core AI functionality
- **File Processing** (`utils/file_processor.py`): Resume parsing
- **Database** (`services/database_service.py`): Data persistence
- **Web Interface** (`templates/`, `static/`): User interface

### Data Flow

1. User uploads job description + resumes
2. Files are processed and validated
3. AI analyzes job requirements
4. Resumes are scored against requirements
5. Results displayed in web interface
6. Data stored in SQLite database

## 🤔 Questions?

- **General Questions**: Open a discussion in the repository
- **Bug Reports**: Create an issue with the bug template
- **Feature Requests**: Create an issue with the feature template
- **Security Issues**: Email maintainers directly

Thank you for contributing to make AI Resume Screener better! 🎉
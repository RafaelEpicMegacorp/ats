# Changelog

All notable changes to the AI Resume Screener project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Initial repository setup with comprehensive documentation
- GitHub templates for issues and pull requests
- Automated CI/CD pipeline with GitHub Actions
- Deployment scripts and documentation
- Project organization with docs, scripts, tests, and config folders

## [1.2.0] - 2025-09-11

### Added
- **Enhanced Total ETA Display**: Prominent visual indicator showing total remaining time for all jobs
- **Improved Progress UI**: Better visual hierarchy with clock icon and gradient styling
- **Enhanced JavaScript**: Better ETA formatting with "X remaining" display
- **Backend Improvements**: Better edge case handling in time estimation

### Changed
- **Progress Statistics Layout**: Separated progress info from ETA display for clarity
- **Time Display Format**: Removed redundant "ETA:" prefix from total time display
- **CSS Styling**: Added gradient background and professional styling for ETA display

### Fixed
- **JavaScript Syntax Error**: Resolved "Uncaught SyntaxError: Unexpected token '<'" at line 941
- **Orphaned HTML Code**: Removed leftover modal HTML code from JavaScript functions
- **Function Completion**: Fixed missing closing braces in JavaScript functions

## [1.1.0] - 2025-09-10

### Added
- **Interactive Candidate Detail Pages**: Dedicated pages for comprehensive candidate profiles
- **Favorites Management System**: Add/remove candidates with persistent storage
- **Resume Download Integration**: One-click download of original resumes in text format
- **Enhanced Database Schema**: Additional fields for candidate management
- **Improved Navigation**: Seamless navigation between candidate list and detail views

### Changed
- **Modal to Page Conversion**: Transformed modal popups to dedicated candidate pages
- **URL Structure**: Added `/candidates/<id>` route for direct candidate access
- **Database Queries**: Optimized queries for candidate detail retrieval

### Fixed
- **Database Column Issues**: Resolved missing column errors in candidate queries
- **Navigation Flow**: Fixed back navigation from candidate detail pages

## [1.0.0] - 2025-09-09

### Added
- **AI-Powered Resume Analysis**: Dynamic job description analysis with custom scoring templates
- **Multi-Format Support**: PDF and DOCX file processing for resumes and job descriptions
- **Real-Time Progress Tracking**: WebSocket-based progress updates with performance metrics
- **Smart Deduplication**: Hash-based resume identification to avoid re-analysis
- **Batch Processing**: Upload and analyze multiple resumes simultaneously
- **Database Persistence**: SQLite database for storing projects, candidates, and templates
- **Template Caching**: AI-generated position templates cached for efficiency
- **Debug Transparency**: Real-time AI decision-making visibility
- **Export Capabilities**: CSV export of analysis results
- **Responsive Web Interface**: Modern, mobile-friendly design

### Technical Features
- **Flask Backend**: RESTful API with server-sent events
- **AI Integration**: OpenAI GPT-4 for intelligent analysis
- **File Processing**: Advanced text extraction from various document formats
- **Position Classification**: Automatic job position detection and categorization
- **Performance Optimization**: Efficient token usage and API call management

### Security
- **Input Validation**: Comprehensive file validation and sanitization
- **API Key Management**: Secure environment variable handling
- **File Size Limits**: Configurable upload limits for security

## [0.1.0] - 2025-09-01

### Added
- Initial project setup and basic file structure
- Core Flask application framework
- Basic file upload functionality
- Simple AI integration proof of concept

---

## Release Notes

### Version 1.2.0 Highlights
This release focuses on **user experience improvements** with a prominent Total ETA display that gives users immediate visibility into how long their entire batch analysis will take. The enhanced progress UI makes it much easier to understand the analysis timeline.

### Version 1.1.0 Highlights
This major release introduces **dedicated candidate management** with interactive detail pages, favorites system, and resume download capabilities. The transition from modal popups to full pages provides a much better user experience for reviewing candidates.

### Version 1.0.0 Highlights
The initial stable release provides a **complete AI-powered resume screening solution** with dynamic job analysis, smart candidate scoring, and comprehensive web interface. The system adapts to any job position automatically without manual configuration.

---

## Migration Guide

### Upgrading to 1.2.0
No database migrations required. The enhanced UI will be automatically available after updating.

### Upgrading to 1.1.0
Database schema will be automatically updated on first run. No manual intervention required.

### Upgrading from 0.x to 1.0.0
Complete database recreation recommended. Delete `resume_screener.db` to start fresh with the new schema.

---

## Contributors

- **AI Resume Screener Team**: Initial development and ongoing maintenance
- **Community Contributors**: Bug reports, feature requests, and improvements

Thank you to all contributors who helped make this project better! 🎉
# 🤖 AI Resume Screener

[![MIT License](https://img.shields.io/badge/License-MIT-green.svg)](https://choosealicense.com/licenses/mit/)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![Flask](https://img.shields.io/badge/Flask-2.0+-lightgrey.svg)](https://flask.palletsprojects.com/)
[![OpenAI](https://img.shields.io/badge/OpenAI-GPT--4-orange.svg)](https://openai.com/)
[![CI/CD](https://github.com/yourusername/ai-resume-screener/workflows/CI/CD%20Pipeline/badge.svg)](https://github.com/yourusername/ai-resume-screener/actions)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

> 🚀 A fully AI-powered resume screening tool that dynamically adapts to any job position. The system reads job descriptions, creates custom scoring templates using AI, and intelligently ranks candidates while providing complete transparency into the decision-making process.

---

## 📋 Table of Contents

- [Features](#-features)
- [Quick Start](#-quick-start)
- [Usage](#-usage)
- [Screenshots](#-screenshots)
- [Architecture](#-architecture)
- [API Documentation](#-api-documentation)
- [Contributing](#-contributing)
- [License](#-license)
- [Support](#-support)

## 🌟 Features

### 🧠 **AI-Driven Architecture**
- **Dynamic Position Templates**: AI automatically analyzes job descriptions and creates custom scoring criteria for any position
- **Intelligent Resume Caching**: Never re-scan the same resume twice - smart deduplication with hash-based identification
- **Position Entity Management**: Automatically creates position entities from job descriptions and stores analysis results
- **Real-Time Debug Transparency**: Complete visibility into AI decision-making process with step-by-step explanations

### 📊 **Smart Analysis Capabilities**
- **Fully Dynamic Scoring**: No hardcoded criteria - AI generates position-specific evaluation categories and weights
- **Multi-Position Support**: Handle unlimited position types - from Backend Developer to Data Scientist to Marketing Manager
- **Batch Processing**: Upload and analyze multiple PDF/DOCX resumes simultaneously with progress tracking
- **Comprehensive Candidate Profiling**: Extract detailed information, skills, experience, and contact details

### 🎯 **User Experience**
- **Beautiful Web Interface**: Responsive design with real-time progress updates
- **Interactive Candidate Details**: Click any candidate to view comprehensive profile with complete analysis breakdown
- **Favorites Management**: Add/remove candidates to favorites with instant visual feedback and persistent storage
- **Resume Download**: Direct download of original candidate resumes in text format from detail view
- **Debug Dashboard**: Watch AI create scoring templates, classify positions, and rank candidates in real-time
- **Export Capabilities**: Download results as CSV for further analysis
- **Resume Deduplication Alerts**: Visual indicators when candidates have been previously analyzed

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- OpenAI API key

### Installation

1. **Clone or navigate to the project directory:**
   ```bash
   cd /Users/rafael/Windsurf/resumes_django/resume_screener
   ```

2. **Create and activate virtual environment:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment:**
   - Copy `.env.example` to `.env`
   - Add your OpenAI API key to `.env`:
     ```
     OPENAI_API_KEY=your_openai_api_key_here
     ```

5. **Start the application (recommended):**
   ```bash
   ./start_app.sh
   ```
   *This script automatically handles port conflicts and ensures a fresh start*

   **Alternative manual start:**
   ```bash
   python run.py
   ```

6. **Open your browser:**
   Navigate to `http://localhost:5002` (or PORT specified in .env)

## 📖 Usage

### 🎯 **Dynamic AI Analysis Workflow**

1. **Upload Job Description**: Select any job description (PDF/DOCX) - the AI will automatically:
   - Detect the position type (e.g., "Senior Frontend Developer", "Marketing Manager")
   - Generate custom scoring categories specific to that role
   - Create position-specific evaluation criteria with appropriate weights

2. **Upload Resumes**: Select multiple candidate resumes (PDF/DOCX) - the system will:
   - Check for previously analyzed candidates (deduplication)
   - Extract comprehensive candidate details and technical skills
   - Classify candidates into suitable position categories

3. **Watch AI in Action**: Real-time debug dashboard shows:
   - How AI analyzes the job description
   - Custom scoring template generation process
   - Individual candidate evaluation reasoning
   - Ranking decisions with confidence scores

4. **Review Intelligent Results**: 
   - AI-generated position-specific candidate rankings
   - Detailed scoring breakdowns per custom criteria
   - Candidate deduplication alerts and previous analysis links
   - Comprehensive candidate profiles with extracted details
   - Export capabilities for further analysis

### API Endpoints

#### **Core Application**
- `GET /` - Main web interface
- `GET /health` - Health check endpoint
- `POST /analyze` - Submit files for analysis (multipart form)
- `GET /test-analysis` - Test AI integration

#### **Candidate Detail & Management**
- `GET /api/candidates/{id}` - Get comprehensive candidate details with full analysis data
- `POST /api/candidates/{id}/select` - Toggle candidate favorite status
- `GET /api/candidates/{id}/resume` - Download original candidate resume content
- `GET /api/favorites` - Get all favorited candidates organized by position
- `DELETE /api/favorites/{id}` - Remove candidate from favorites

## 🏗️ AI-First Architecture

### 🧠 **Core AI Components**

- **DynamicPositionAnalyzer** (`utils/dynamic_position_analyzer.py`): AI-powered custom template generation for unlimited position types
- **PositionClassifier** (`utils/position_classifier.py`): Intelligent resume classification and candidate detail extraction
- **AIAnalyzer** (`utils/ai_analyzer.py`): Dynamic resume evaluation using AI-generated scoring criteria
- **DatabaseService** (`services/database_service.py`): Position entity management with resume deduplication and caching

### 🔍 **Transparency & Debug System**

- **DebugLogger** (`utils/debug_logger.py`): Real-time capture of AI decision-making processes
- **AIAnalysisDebugger**: Step-by-step analysis tracking with reasoning explanations
- **PositionAnalysisDebugger**: Template generation and scoring decision transparency

### 🌐 **Application Layer**

- **Flask Application** (`app.py`): RESTful API with streaming responses for real-time updates
- **Startup Script** (`start_app.sh`): Automated port management and fresh application starts
- **File Processor** (`utils/file_processor.py`): Secure PDF/DOCX text extraction with validation

### 🎨 **User Interface**

- **Responsive Web Interface**: Modern design with real-time progress tracking
- **Debug Dashboard**: Live visualization of AI analysis processes
- **Position Template Display**: Show AI-generated scoring criteria and weights

### 👤 **Interactive Candidate Detail View** ✅ **IMPLEMENTED & WORKING**

Professional candidate profile system with comprehensive information display:

#### **Candidate Detail Modal Features**
- **Complete Profile Display**: Name, contact information, years of experience, location
- **Visual Score Presentation**: Large, color-coded overall score with category breakdowns
- **Skills & Technologies**: Organized tags showing technical skills and technologies found
- **AI Analysis Results**: Detailed breakdown of strengths, weaknesses, and improvement areas
- **Interview Recommendations**: AI-generated hire/no-hire/maybe decisions with reasoning
- **Position Classification**: Primary and secondary position matches with confidence scores

#### **Interactive Controls**
- **Favorites Management**: Heart icon to add/remove candidates from favorites with instant feedback
- **Resume Download**: One-click download of original resume content as formatted text file
- **Responsive Design**: Mobile-friendly layout that adapts to screen size
- **Keyboard Navigation**: ESC key support and click-outside-to-close functionality

#### **Real-Time Integration**
- **Live Updates**: Favorite status syncs immediately between detail view and candidate grid
- **Dynamic Loading**: Smooth loading states while fetching comprehensive candidate data
- **Error Handling**: User-friendly error messages for failed operations
- **Performance Optimized**: Efficient API calls with proper caching and state management

#### **Usage**
- **Click any candidate card** in the results grid to open detailed view
- **Toggle favorites** using the heart icon in the modal header
- **Download resumes** using the download button next to candidate name
- **Navigate easily** with intuitive close controls and keyboard shortcuts

## 🔧 Configuration

### Environment Variables

```env
OPENAI_API_KEY=your_openai_api_key_here
PORT=5002                                  # Fixed application port (no hardcoding)
FLASK_ENV=development
FLASK_DEBUG=True
UPLOAD_FOLDER=uploads
MAX_CONTENT_LENGTH=134217728               # 128MB for large batch uploads
DATABASE_PATH=resume_screener.db           # SQLite database for position entities
```

### 🎯 **AI-Powered Position Detection**

The system automatically detects and adapts to any position type:
- **Software Engineering**: Backend, Frontend, Full-Stack, DevOps, Mobile, QA
- **Data & Analytics**: Data Engineer, Data Scientist, ML Engineer, Business Analyst  
- **Product & Design**: Product Manager, UX/UI Designer, Technical Writer
- **Marketing & Sales**: Digital Marketer, Sales Engineer, Growth Hacker
- **Management**: Engineering Manager, Technical Lead, Director of Engineering

### 🧬 **Dynamic Scoring Generation**

For each unique job description, AI creates:

**Position-Specific Categories** (e.g., for a "Senior React Developer"):
- **React/Frontend Expertise** (25%): Component architecture, hooks, state management
- **JavaScript Proficiency** (20%): ES6+, TypeScript, modern JS patterns  
- **UI/UX Implementation** (20%): CSS, responsive design, accessibility
- **Development Tools** (15%): Webpack, testing frameworks, CI/CD
- **Collaboration Skills** (10%): Code reviews, mentoring, agile practices
- **Performance Optimization** (10%): Bundle optimization, rendering performance

**Adaptive Criteria**: AI generates role-specific requirements, technologies, and evaluation focus areas based on the actual job posting, not predefined templates.

### 🏆 **Intelligent Ranking System**

- **Dynamic Scoring**: 0-100 points across AI-generated categories
- **Confidence Indicators**: AI provides reasoning confidence for each evaluation
- **Ranking Transparency**: Detailed explanations for why candidates are ranked in specific order
- **Position Fit Analysis**: Multi-dimensional compatibility assessment beyond just scores

## 🎯 AI Analysis Results

### 📊 **Comprehensive Candidate Profiles**

Each analyzed candidate receives:

- **AI-Generated Overall Score** (0-100) based on position-specific criteria
- **Dynamic Category Breakdown** with scores for each AI-created evaluation area
- **Extracted Candidate Details**: Name, contact info, years of experience, technical skills
- **Position Classification**: Primary and secondary role suitability with confidence scores
- **Strengths & Gaps Analysis**: What the candidate excels at vs. what they're missing
- **Interview Recommendation**: AI reasoning for hire/no-hire/maybe decisions

### 🔍 **Real-Time Debug Dashboard** ✅ **IMPLEMENTED & WORKING**

The AI Analysis Debug Console provides **complete transparency** into every AI decision:

#### **Live Debug Tabs**
- **🎯 Overview**: Real-time metrics (candidates analyzed, AI decisions made, processing time)
- **📍 Position Detection**: Watch AI classify job roles with confidence scores and reasoning
- **⚖️ Scoring Categories**: See AI-generated evaluation criteria as they're created
- **🧠 AI Reasoning**: Step-by-step candidate analysis with detailed explanations
- **📋 Raw Logs**: Complete AI decision-making process logs

#### **Real-Time Data Streaming** 
- **Position Classification**: "AI detected this as a QA Engineer/Manager role based on job requirements"
- **Template Generation**: Live display of AI-created scoring categories with weights
- **Candidate Analysis**: Individual evaluation reasoning, strengths/weaknesses, recommendations
- **Ranking Decisions**: Detailed explanations for why candidates are scored and ranked

#### **Debug Console Controls**
- **Auto-Display**: Debug dashboard automatically appears during analysis
- **Tab Navigation**: Switch between different debug views in real-time
- **Focus Input**: Quick access to debug test functionality
- **Clear/Hide**: Clean up debug display when needed

### 💾 **Smart Caching & Reuse**

- **Position Templates**: AI-generated templates are cached for similar job postings
- **Resume Analysis**: Never re-analyze the same candidate twice
- **Historical Data**: Access to previous analysis sessions and candidate comparisons

## 🔒 Security

- Environment variables for sensitive data
- File type validation and size limits
- Secure file handling with temporary directories
- Input sanitization and error handling

## 🐛 Troubleshooting

### 🔧 **Application Startup**

1. **Port conflicts**: Use `./start_app.sh` - it automatically kills existing processes
2. **Fresh runs**: The startup script ensures clean application restarts every time
3. **Environment issues**: Script validates OpenAI API key and creates required directories
4. **Manual port cleanup**: `lsof -ti:5002 | xargs kill -9` (replace 5002 with your PORT)

### 🤖 **AI-Specific Issues**

1. **Template generation failures**: Check OpenAI API key and rate limits
2. **Job description parsing errors**: Ensure PDF/DOCX files contain readable text
3. **Resume deduplication issues**: Database corruption - delete `resume_screener.db` to reset
4. **Position classification errors**: AI falls back to generic templates automatically

### 🔍 **Debug & Transparency**

- **Real-time debugging**: Watch AI decisions in the browser debug console
- **Analysis logging**: All AI reasoning is captured and displayed
- **Database inspection**: Use SQLite browser to examine position entities and cached results
- **Template validation**: AI-generated templates are validated for required fields

## 📈 Performance & Cost Optimization

### ⚡ **Smart AI Usage**
- **GPT-4 Mini Model**: Cost-effective while maintaining high analysis quality
- **Template Caching**: Reuse AI-generated position templates to minimize API calls
- **Resume Deduplication**: Never analyze the same candidate twice
- **Batch Processing**: Efficient handling of multiple resumes with real-time progress

### 🎯 **Processing Metrics**
- **Template Generation**: ~3-5 seconds per unique job description
- **Resume Analysis**: ~5-10 seconds per candidate
- **Candidate Detail Loading**: ~200-500ms per candidate (cached database lookup)
- **Favorites Toggle**: ~100-200ms response time with instant UI feedback
- **Resume Download**: ~50-100ms for text file generation and download
- **Deduplication Check**: ~100ms per resume (database lookup)
- **Batch Uploads**: Support for 200+ files with chunked processing

### 💾 **Resource Management**
- **Memory Efficient**: Temporary file handling with automatic cleanup
- **Database Storage**: SQLite for position entities and candidate caching
- **Token Optimization**: Smart prompting to minimize OpenAI API costs

## 🚀 Development & Extension

### 🎯 **No Position Limits**
This tool is designed to work with **any position type** automatically. The AI handles:
- Job description analysis for unknown positions
- Custom scoring criteria generation  
- Dynamic template creation and caching
- Position-specific candidate evaluation

### 🔧 **Customization Points**

**AI Behavior Tuning**:
- Modify prompts in `DynamicPositionAnalyzer` for different template generation styles
- Adjust temperature settings for more/less creative AI responses  
- Configure scoring category counts and weight distributions

**Database Schema Extension**:
- Add custom fields to candidate profiles
- Implement additional position entity attributes
- Create custom analysis result storage

**UI/UX Enhancement**:
- ✅ **Interactive Candidate Detail Modal**: Comprehensive candidate profiles with click-to-view functionality (IMPLEMENTED)
- ✅ **Favorites Management System**: Add/remove candidates with persistent storage and visual feedback (IMPLEMENTED)  
- ✅ **Resume Download Integration**: One-click resume download from candidate detail view (IMPLEMENTED)
- Add debug dashboard visualizations
- Implement template comparison interfaces
- Create candidate deduplication management tools

## 📸 Screenshots

### Main Dashboard
![Main Dashboard](docs/screenshots/main-dashboard.png)
*Upload job descriptions and resumes with real-time progress tracking*

### AI Analysis in Progress
![Analysis Progress](docs/screenshots/analysis-progress.png)
*Watch AI analyze candidates with total ETA and performance metrics*

### Candidate Details
![Candidate Details](docs/screenshots/candidate-details.png)
*Comprehensive candidate profiles with AI reasoning and scoring breakdown*

## 🏗️ Architecture

### System Overview
```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Web Interface │    │   Flask Backend  │    │   AI Services   │
│                 │◄──►│                  │◄──►│                 │
│  • File Upload  │    │  • File Process  │    │  • OpenAI GPT-4 │
│  • Progress UI  │    │  • Analysis API  │    │  • Job Analysis │
│  • Results View │    │  • Database ORM  │    │  • Resume Score │
└─────────────────┘    └──────────────────┘    └─────────────────┘
                                │
                                ▼
                       ┌─────────────────┐
                       │   SQLite DB     │
                       │                 │
                       │  • Candidates   │
                       │  • Projects     │
                       │  • Templates    │
                       └─────────────────┘
```

### Key Components
- **Flask Application** (`app.py`): Main web server and API endpoints
- **AI Analysis Engine** (`utils/ai_analyzer.py`): OpenAI integration and scoring logic
- **File Processor** (`utils/file_processor.py`): PDF/DOCX parsing and text extraction
- **Database Service** (`services/database_service.py`): Data persistence and caching
- **Web Interface** (`templates/`, `static/`): Responsive UI with real-time updates

## 📚 API Documentation

### Core Endpoints

#### POST /analyze
Analyze resumes against a job description
- **Input**: Multipart form with job description and resume files
- **Output**: Server-sent events stream with real-time progress
- **Features**: Batch processing, duplicate detection, progress tracking

#### GET /api/candidates
Get list of analyzed candidates
- **Query Parameters**: `project_id`, `limit`, `offset`
- **Output**: JSON array of candidate summaries

#### GET /api/candidates/{id}/full-details
Get comprehensive candidate details
- **Output**: Complete analysis results, scores, and AI reasoning

### WebSocket Events
- `progress`: Real-time analysis progress updates
- `candidate_complete`: Individual candidate analysis completion
- `batch_complete`: Full batch analysis completion

## 🤝 Contributing

We welcome contributions! Please see our [Contributing Guide](CONTRIBUTING.md) for details.

### Quick Start for Contributors

1. **Fork the repository**
2. **Create a feature branch**: `git checkout -b feature/amazing-feature`
3. **Make your changes** and add tests
4. **Run tests**: `pytest tests/`
5. **Submit a pull request**

### Development Guidelines

- Follow PEP 8 for Python code style
- Add tests for new features
- Update documentation for user-facing changes
- Use conventional commit messages

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🆘 Support

### Getting Help

- 📖 **Documentation**: Check the [docs/](docs/) folder for detailed guides
- 🐛 **Bug Reports**: [Create an issue](https://github.com/yourusername/ai-resume-screener/issues/new?template=bug_report.md)
- 💡 **Feature Requests**: [Request a feature](https://github.com/yourusername/ai-resume-screener/issues/new?template=feature_request.md)
- 💬 **Discussions**: [GitHub Discussions](https://github.com/yourusername/ai-resume-screener/discussions)

### Common Issues

- **API Key Issues**: Ensure your OpenAI API key is valid and has credits
- **File Processing Errors**: Check file formats (PDF/DOCX only) and sizes
- **Port Conflicts**: Use `./start_app.sh` for automatic port management
- **Database Issues**: Delete `resume_screener.db` to reset if corrupted

---

## 🎯 **Ready to Screen Any Position?**

**Start the AI Resume Screener and let artificial intelligence handle:**
- ✅ **Dynamic position detection** from any job description
- ✅ **Custom scoring template generation** for unlimited role types  
- ✅ **Intelligent candidate ranking** with transparent AI reasoning
- ✅ **Smart resume deduplication** to avoid re-analyzing candidates
- ✅ **Real-time debug transparency** showing every AI decision

```bash
git clone https://github.com/yourusername/ai-resume-screener.git
cd ai-resume-screener
./start_app.sh
```

**The AI adapts to you - no manual configuration required! 🤖✨**

---

<div align="center">
  <strong>Made with ❤️ for better hiring decisions</strong><br>
  <sub>Powered by OpenAI GPT-4 and modern web technologies</sub>
</div>
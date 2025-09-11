# 🚀 Deployment Guide

This guide covers various deployment options for the AI Resume Screener.

## 📋 Table of Contents

- [Local Development](#local-development)
- [Production Deployment](#production-deployment)
- [Cloud Platforms](#cloud-platforms)
- [Environment Configuration](#environment-configuration)
- [Performance Optimization](#performance-optimization)

## 🏠 Local Development

### Quick Start
```bash
git clone https://github.com/yourusername/ai-resume-screener.git
cd ai-resume-screener
./start_app.sh
```

### Manual Setup
```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your OpenAI API key

# Run application
python app.py
```

## 🌐 Production Deployment

### Prerequisites
- Python 3.8+
- OpenAI API key with credits
- Web server (nginx recommended)
- Process manager (PM2 or systemd)

### Using Gunicorn (Recommended)

1. **Install production dependencies:**
```bash
pip install gunicorn
```

2. **Create Gunicorn configuration:**
```python
# gunicorn.conf.py
bind = "0.0.0.0:5000"
workers = 4
worker_class = "gevent"
worker_connections = 1000
max_requests = 1000
max_requests_jitter = 100
timeout = 300
keepalive = 2
```

3. **Start with Gunicorn:**
```bash
gunicorn -c gunicorn.conf.py app:app
```

### Using Docker

1. **Create Dockerfile:**
```dockerfile
FROM python:3.10-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 5000

CMD ["gunicorn", "-c", "gunicorn.conf.py", "app:app"]
```

2. **Build and run:**
```bash
docker build -t ai-resume-screener .
docker run -p 5000:5000 --env-file .env ai-resume-screener
```

## ☁️ Cloud Platforms

### Heroku

1. **Create `Procfile`:**
```
web: gunicorn app:app
```

2. **Deploy:**
```bash
heroku create your-app-name
heroku config:set OPENAI_API_KEY=your_api_key
git push heroku main
```

### AWS EC2

1. **Launch EC2 instance** (Ubuntu 20.04 LTS recommended)
2. **Install dependencies:**
```bash
sudo apt update
sudo apt install python3-pip nginx
```

3. **Deploy application:**
```bash
git clone https://github.com/yourusername/ai-resume-screener.git
cd ai-resume-screener
sudo pip3 install -r requirements.txt
```

4. **Configure nginx:**
```nginx
server {
    listen 80;
    server_name your-domain.com;
    
    location / {
        proxy_pass http://localhost:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### DigitalOcean App Platform

1. **Create `app.yaml`:**
```yaml
name: ai-resume-screener
services:
- name: web
  source_dir: /
  github:
    repo: yourusername/ai-resume-screener
    branch: main
  run_command: gunicorn app:app
  environment_slug: python
  instance_count: 1
  instance_size_slug: basic-xxs
  envs:
  - key: OPENAI_API_KEY
    value: your_api_key
```

## ⚙️ Environment Configuration

### Required Variables
```env
# OpenAI Configuration
OPENAI_API_KEY=your_openai_api_key_here

# Flask Configuration
FLASK_ENV=production
SECRET_KEY=your_secret_key_here

# Database
DATABASE_URL=sqlite:///resume_screener.db

# File Upload Limits
MAX_CONTENT_LENGTH=134217728  # 128MB
MAX_FILE_SIZE=5242880        # 5MB per file
MAX_FILE_COUNT=200

# Application Settings
DEBUG=False
PORT=5000
HOST=0.0.0.0
```

### Optional Variables
```env
# Logging
LOG_LEVEL=INFO
LOG_FILE=logs/app.log

# Performance
WORKER_PROCESSES=4
WORKER_TIMEOUT=300

# Security
FORCE_HTTPS=true
SECURE_COOKIES=true
```

## ⚡ Performance Optimization

### Application Level
- **Gunicorn workers**: Scale based on CPU cores (2 × cores + 1)
- **Database indexing**: Ensure proper indexes on frequently queried fields
- **File handling**: Use streaming for large file uploads
- **Caching**: Implement Redis for session storage and caching

### Server Level
- **Reverse proxy**: Use nginx for static file serving and load balancing
- **SSL termination**: Handle SSL at nginx level
- **Compression**: Enable gzip compression for responses
- **Static files**: Serve CSS/JS/images through CDN

### Monitoring
```bash
# Process monitoring with PM2
pm2 start ecosystem.config.js
pm2 save
pm2 startup

# Log monitoring
tail -f logs/app.log
pm2 logs
```

## 🔒 Security Considerations

### Application Security
- Keep OpenAI API key secure and rotated regularly
- Use environment variables for all secrets
- Implement rate limiting for API endpoints
- Validate all file uploads thoroughly

### Server Security
- Keep system packages updated
- Configure firewall (UFW on Ubuntu)
- Use fail2ban for intrusion prevention
- Regular security audits with `bandit` and `safety`

### SSL/TLS
```bash
# Get Let's Encrypt certificate
sudo certbot --nginx -d your-domain.com
```

## 📊 Monitoring and Logging

### Application Metrics
- Request/response times
- File processing times
- OpenAI API usage and costs
- Database query performance

### Health Checks
```python
# Health check endpoint
@app.route('/health')
def health():
    return {'status': 'healthy', 'timestamp': datetime.now().isoformat()}
```

### Log Configuration
```python
import logging
from logging.handlers import RotatingFileHandler

if not app.debug:
    file_handler = RotatingFileHandler('logs/app.log', maxBytes=10240, backupCount=10)
    file_handler.setFormatter(logging.Formatter(
        '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
    ))
    file_handler.setLevel(logging.INFO)
    app.logger.addHandler(file_handler)
```

## 🚨 Troubleshooting

### Common Issues
- **Port conflicts**: Check with `lsof -i :5000`
- **Memory issues**: Monitor with `htop` and adjust worker count
- **File upload errors**: Check disk space and permissions
- **OpenAI API errors**: Verify API key and billing status

### Performance Tuning
- Adjust Gunicorn worker count based on load
- Monitor database performance and optimize queries
- Use profiling tools to identify bottlenecks
- Implement caching for frequently accessed data

---

For more detailed deployment scenarios, check the specific cloud provider documentation in the `docs/` folder.
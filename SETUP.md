# LinkedIn Auto-Apply App - Setup Guide

## 🚀 Quick Start

This guide will help you set up and run the LinkedIn Job Auto-Apply App locally.

## 📋 Prerequisites

- Python 3.8+ 
- Node.js 16+
- PostgreSQL 12+
- Redis (optional, for caching)
- LinkedIn Developer Account
- OpenAI API Key (optional, for AI features)

## 🛠️ Installation Steps

### 1. Clone and Setup Environment

```bash
cd "c:\Users\2407244\autojobs apply"
```

### 2. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
venv\Scripts\activate  # On Windows
# source venv/bin/activate  # On macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Copy environment file
copy .env.example .env
# Edit .env with your configuration
```

### 3. Database Setup

```bash
# Create PostgreSQL database
createdb linkedin_autoapply

# Run database migrations (if using Alembic)
# alembic upgrade head
```

### 4. Frontend Setup

```bash
cd ../frontend

# Install dependencies
npm install

# Copy environment file
copy .env.example .env
# Edit .env with your configuration
```

### 5. Environment Configuration

#### Backend (.env)
```env
# Database
DATABASE_URL=postgresql://postgres:password@localhost:5432/linkedin_autoapply

# Redis (optional)
REDIS_URL=redis://localhost:6379

# JWT Secret
SECRET_KEY=your-super-secret-jwt-key-change-this-in-production

# LinkedIn OAuth
LINKEDIN_CLIENT_ID=your-linkedin-client-id
LINKEDIN_CLIENT_SECRET=your-linkedin-client-secret
LINKEDIN_REDIRECT_URI=http://localhost:3000/auth/callback

# OpenAI API (optional)
OPENAI_API_KEY=your-openai-api-key

# Selenium
SELENIUM_HUB_URL=http://localhost:4444/wd/hub

# Rate Limiting
MAX_APPLICATIONS_PER_DAY=50
MAX_APPLICATIONS_PER_HOUR=10
```

#### Frontend (.env)
```env
REACT_APP_API_URL=http://localhost:8000
REACT_APP_LINKEDIN_CLIENT_ID=your-linkedin-client-id
```

## 🏃‍♂️ Running the Application

### Development Mode

#### Terminal 1: Backend
```bash
cd backend
venv\Scripts\activate
uvicorn main:app --reload --port 8000
```

#### Terminal 2: Frontend
```bash
cd frontend
npm start
```

#### Terminal 3: Selenium (optional)
```bash
# Using Docker
docker run -d -p 4444:4444 --shm-size=2g selenium/standalone-chrome:latest
```

### Production Mode (Docker)

```bash
# Build and run all services
docker-compose up --build

# Run in background
docker-compose up -d
```

## 🔧 LinkedIn Developer Setup

1. Go to [LinkedIn Developer Portal](https://developer.linkedin.com/)
2. Create a new app
3. Add these redirect URLs:
   - `http://localhost:3000/auth/callback` (development)
   - `https://yourdomain.com/auth/callback` (production)
4. Request access to the following products:
   - Sign In with LinkedIn
   - Share on LinkedIn (if needed)
5. Copy Client ID and Client Secret to your `.env` files

## 🤖 OpenAI Setup (Optional)

1. Go to [OpenAI Platform](https://platform.openai.com/)
2. Create an API key
3. Add it to your backend `.env` file
4. This enables AI-powered cover letter generation and job matching

## 📊 Features Overview

### ✅ Implemented Core Features

1. **User Authentication & LinkedIn OAuth 2.0**
   - Secure login with LinkedIn
   - JWT token management
   - User profile management

2. **Job Search & Monitoring**
   - Real-time LinkedIn job scraping
   - Advanced search filters
   - Job recommendations based on preferences

3. **Resume Management**
   - Upload and parse PDF/DOC/DOCX files
   - Extract structured data (skills, experience, education)
   - AI-powered resume analysis

4. **Auto-Apply Engine**
   - Automated Easy Apply job applications
   - Form filling with user data
   - Rate limiting and safety measures

5. **AI-Powered Features**
   - Job-resume matching with relevance scores
   - Automated cover letter generation
   - Skill gap analysis

6. **Dashboard & Analytics**
   - Application tracking and status updates
   - Success rate analytics
   - Interview and offer tracking

7. **Safety & Compliance**
   - Rate limiting (daily/hourly application limits)
   - LinkedIn ToS compliance measures
   - Manual override options

### 🎯 API Endpoints

#### Authentication
- `POST /api/v1/auth/login` - Email/password login
- `POST /api/v1/auth/register` - User registration
- `GET /api/v1/auth/linkedin/auth-url` - Get LinkedIn OAuth URL
- `POST /api/v1/auth/linkedin/callback` - Handle LinkedIn callback

#### Users
- `GET /api/v1/users/me` - Get current user profile
- `PUT /api/v1/users/me` - Update user profile
- `GET /api/v1/users/me/stats` - Get user statistics

#### Jobs
- `GET /api/v1/jobs/search` - Search jobs
- `GET /api/v1/jobs/recommendations` - Get personalized recommendations
- `GET /api/v1/jobs/trending` - Get trending jobs
- `GET /api/v1/jobs/{id}/match-score` - Get job match score

#### Applications
- `POST /api/v1/applications/` - Create application
- `GET /api/v1/applications/` - Get user applications
- `GET /api/v1/applications/stats` - Get application statistics
- `POST /api/v1/applications/bulk-apply` - Bulk apply to jobs

#### Resumes
- `POST /api/v1/resumes/upload` - Upload resume
- `GET /api/v1/resumes/` - Get user resumes
- `GET /api/v1/resumes/primary` - Get primary resume
- `GET /api/v1/resumes/{id}/analysis` - Get resume analysis

#### Automation
- `POST /api/v1/automation/start-monitoring` - Start job monitoring
- `POST /api/v1/automation/stop-monitoring` - Stop job monitoring
- `GET /api/v1/automation/monitoring-status` - Get monitoring status
- `PUT /api/v1/automation/settings` - Update auto-apply settings

## 🔒 Security Features

- JWT-based authentication
- Encrypted storage of LinkedIn tokens
- Rate limiting to prevent abuse
- CORS protection
- Input validation and sanitization
- SQL injection prevention with SQLAlchemy ORM

## 📈 Monitoring & Logging

- Comprehensive logging throughout the application
- Application performance monitoring
- Error tracking and reporting
- Rate limit monitoring
- Job application success/failure tracking

## 🚨 Important Disclaimers

1. **LinkedIn Terms of Service**: This application is designed to respect LinkedIn's ToS. Users are responsible for ensuring compliance.

2. **Rate Limiting**: Built-in rate limiting prevents excessive requests that could trigger LinkedIn's anti-bot measures.

3. **Manual Oversight**: Always review applications before they are submitted. The app includes manual override options.

4. **Data Privacy**: User data is encrypted and stored securely. LinkedIn tokens are encrypted at rest.

## 🐛 Troubleshooting

### Common Issues

1. **LinkedIn OAuth Fails**
   - Check Client ID and Secret
   - Verify redirect URLs match exactly
   - Ensure LinkedIn app is approved

2. **Database Connection Issues**
   - Verify PostgreSQL is running
   - Check database URL in .env
   - Ensure database exists

3. **Selenium Issues**
   - Check if Selenium Hub is running
   - Verify Chrome/ChromeDriver compatibility
   - Check firewall settings

4. **Rate Limiting**
   - Check Redis connection
   - Verify rate limit settings
   - Monitor application logs

## 📞 Support

For issues and questions:
1. Check the logs in `backend/logs/`
2. Review the API documentation at `http://localhost:8000/docs`
3. Check the troubleshooting section above

## 🔄 Updates and Maintenance

- Regularly update dependencies for security
- Monitor LinkedIn's API changes
- Update Selenium drivers as needed
- Review and adjust rate limits based on usage

---

**Happy Job Hunting! 🎯**

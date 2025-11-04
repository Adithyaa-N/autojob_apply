# LinkedIn Job Auto-Apply App

A secure, intelligent application that automatically applies to relevant job postings on LinkedIn based on user-defined preferences and AI-powered matching.

## 🚀 Features

### Core Features
- **Secure Authentication**: LinkedIn OAuth 2.0 integration
- **Smart Job Matching**: AI-powered resume and job description matching
- **Automated Applications**: Intelligent auto-apply with Easy Apply support
- **Comprehensive Dashboard**: Track applications, success rates, and analytics
- **Safety First**: Rate limiting and LinkedIn ToS compliance
- **Customizable Preferences**: Job titles, locations, experience levels, keywords

### AI-Powered Features
- **Cover Letter Generation**: GPT-powered personalized cover letters
- **Resume Matching**: NLP-based relevance scoring using BERT embeddings
- **Interview Tracking**: Manage interview stages and notes
- **Analytics Dashboard**: Visualize application trends and success rates

## 🛠️ Tech Stack

- **Frontend**: React.js with Material-UI
- **Backend**: FastAPI (Python)
- **Database**: PostgreSQL with SQLAlchemy
- **Authentication**: OAuth 2.0 with LinkedIn
- **Automation**: Selenium WebDriver
- **AI/NLP**: OpenAI GPT API, Sentence Transformers
- **Security**: JWT tokens, encrypted storage
- **Deployment**: Docker, AWS/Vercel ready

## 📦 Installation

### Prerequisites
- Python 3.8+
- Node.js 16+
- PostgreSQL
- LinkedIn Developer Account (for OAuth)
- OpenAI API Key (optional, for AI features)

### Backend Setup
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### Frontend Setup
```bash
cd frontend
npm install
```

### Environment Configuration
Create `.env` files in both backend and frontend directories with the required environment variables (see `.env.example` files).

### Database Setup
```bash
# Create PostgreSQL database
createdb linkedin_autoapply

# Run migrations
cd backend
alembic upgrade head
```

## 🚀 Running the Application

### Development Mode
```bash
# Terminal 1: Backend
cd backend
uvicorn main:app --reload --port 8000

# Terminal 2: Frontend
cd frontend
npm start
```

### Production Mode
```bash
docker-compose up --build
```

## 🔐 Security & Compliance

- **LinkedIn ToS Compliance**: Includes rate limiting and respectful automation
- **Data Security**: Encrypted storage of sensitive information
- **User Control**: Manual override options and application limits
- **Transparency**: Full logging and audit trails

## 📊 Usage

1. **Setup Profile**: Login with LinkedIn and configure your preferences
2. **Upload Resume**: Upload and parse your resume for matching
3. **Set Criteria**: Define job search parameters and filters
4. **Start Auto-Apply**: Begin automated job applications with safety limits
5. **Monitor Progress**: Track applications and success rates in the dashboard

## ⚠️ Disclaimer

This application is designed to assist with job applications while respecting LinkedIn's terms of service. Users are responsible for ensuring compliance with all applicable terms and conditions. The application includes safety measures and rate limiting to prevent abuse.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📄 License

MIT License - see LICENSE file for details.

## 🆘 Support

For issues and questions, please create an issue in the GitHub repository or contact support.

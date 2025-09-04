# WhatsApp AI Assistant for Doctors

A web-based prototype that enables doctors to manage patient queries via WhatsApp using AI automation. The system intelligently processes patient messages about prescriptions, medication timing, and health concerns, automatically answering routine queries while escalating complex medical cases to doctors for review.

## Features

- **AI-Powered Query Processing**: Configurable AI providers (OpenAI GPT-4o and Google Gemini 2.5 Flash)
- **Intelligent Triage**: Automatic classification of routine vs complex medical queries
- **Doctor Dashboard**: Web interface for managing patient queries and responses
- **Mobile Verification**: Secure OTP-based mobile number verification via Twilio
- **Patient Chat Interface**: Simulated WhatsApp interface for patient interactions
- **Real-time Updates**: Live dashboard updates and chat functionality

## Architecture

### Backend
- **Flask**: Web framework with SQLAlchemy ORM
- **PostgreSQL**: Primary database with comprehensive data model
- **AI Services**: Configurable OpenAI and Google Gemini integration
- **SMS Integration**: Twilio for OTP delivery with fallback simulation

### Frontend
- **Bootstrap**: Responsive UI with dark theme
- **JavaScript**: Real-time chat, dashboard updates, and form validation
- **Font Awesome**: Icon library for UI elements

## Installation

### Prerequisites
- Python 3.8+
- PostgreSQL database
- API Keys (optional but recommended):
  - OpenAI API Key
  - Google Gemini API Key
  - Twilio credentials (for SMS)

### Setup

1. **Clone the repository**
   ```bash
   git clone <your-repo-url>
   cd whatsapp-ai-assistant
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Environment Variables**
   Create a `.env` file or set the following environment variables:
   ```bash
   # Database
   DATABASE_URL=postgresql://username:password@localhost:5432/database_name
   
   # Flask
   SESSION_SECRET=your-secret-key-here
   
   # AI Providers (at least one required)
   OPENAI_API_KEY=your-openai-api-key
   GEMINI_API_KEY=your-gemini-api-key
   AI_PROVIDER=openai  # or 'gemini'
   
   # Twilio (optional - falls back to simulation mode)
   TWILIO_ACCOUNT_SID=your-twilio-sid
   TWILIO_AUTH_TOKEN=your-twilio-token
   TWILIO_PHONE_NUMBER=your-twilio-phone
   ```

4. **Initialize Database**
   ```bash
   python main.py
   ```
   The database tables will be created automatically on first run.

5. **Run the Application**
   ```bash
   # Development
   python main.py
   
   # Production with Gunicorn
   gunicorn --bind 0.0.0.0:5000 --reuse-port --reload main:app
   ```

## Usage

### Doctor Registration
1. Visit the application homepage
2. Register as a doctor with clinic details
3. Verify your mobile number via OTP
4. Access the doctor dashboard

### Patient Interaction
1. Navigate to the patient chat interface
2. Send medical queries as a patient would
3. View AI responses or escalations in real-time

### AI Provider Management
- Switch between OpenAI and Gemini from the dashboard
- View current provider status and availability
- Automatic fallback handling for API issues

## Configuration

### AI Provider Settings
The system supports dynamic switching between AI providers:

- **OpenAI GPT-4o**: Primary provider for medical query analysis
- **Google Gemini 2.5 Flash**: Alternative provider with multimodal capabilities
- **Demo Service**: Fallback service for testing when API keys are unavailable

### Query Classification
AI automatically categorizes queries as:
- **Auto-answerable**: Medication timing, basic prescription questions
- **Escalation required**: Severe symptoms, side effects, complex medical issues

## Database Schema

### Core Models
- **Doctor**: Clinic information, mobile verification, WhatsApp Business numbers
- **Patient**: Contact information and relationships
- **Query**: Patient queries, AI responses, escalation status, feedback
- **OTPVerification**: Mobile verification with security features

## Development

### Project Structure
```
├── app.py              # Flask application setup
├── main.py             # Application entry point
├── models.py           # Database models
├── routes.py           # Flask routes and API endpoints
├── ai_service.py       # AI provider management
├── otp_service.py      # Mobile verification service
├── whatsapp_service.py # WhatsApp integration
├── static/             # CSS and JavaScript files
├── templates/          # HTML templates
└── requirements.txt    # Python dependencies
```

### Key Features
- **Mobile Verification**: Secure OTP system with attempt limits
- **AI Switching**: Real-time provider switching with dashboard controls
- **Error Handling**: Comprehensive fallback mechanisms
- **Security**: Session management and input validation

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For support and questions:
- Create an issue in the GitHub repository
- Review the documentation in `replit.md` for detailed technical architecture

---

**Note**: This is a prototype application designed for demonstration purposes. For production use, ensure proper security reviews, API rate limiting, and compliance with healthcare regulations.
# Overview

WhatsApp AI Assistant for Doctors is a web-based prototype that enables doctors to manage patient queries via WhatsApp using AI automation. The system intelligently processes patient messages about prescriptions, medication timing, and health concerns, automatically answering routine queries while escalating complex medical cases to doctors for review. The application features a Flask web interface for doctor registration and dashboard management, along with a simulated WhatsApp chat interface for patient interactions.

# User Preferences

Preferred communication style: Simple, everyday language.

# System Architecture

## Backend Architecture
The application uses Flask as the web framework with SQLAlchemy ORM for database operations. The architecture follows a modular pattern with separate files for routes, models, and AI services. The main application (`app.py`) initializes the Flask app with SQLite database configuration and handles the application context setup.

## Database Design
Uses PostgreSQL as the primary database with SQLAlchemy ORM. The data model includes four main entities:
- **Doctor**: Stores doctor information, mobile number (with verification status), clinic details, and WhatsApp Business numbers
- **Patient**: Manages patient contact information and relationships
- **Query**: Central entity tracking all patient queries, AI responses, doctor responses, and escalation status
- **OTPVerification**: Handles mobile number verification with OTP codes, expiration times, and attempt tracking

The schema supports query categorization (routine vs escalation), status tracking (open, ai_resolved, doctor_review, closed), feedback collection for AI improvement, and secure mobile verification with OTP.

## AI Processing Architecture
The `AIService` class provides configurable medical query analysis supporting both OpenAI GPT-4o and Google Gemini 2.5 Flash models. The system can dynamically switch between AI providers based on API key availability and user preference. The service implements intelligent query classification to determine whether patient questions should be auto-answered or escalated based on medical complexity and severity. Auto-answerable queries include medication timing and basic prescription clarifications, while escalations cover severe symptoms, side effects, and complex medical questions.

### AI Provider Configuration
- **Configurable Providers**: OpenAI (GPT-4o) and Google Gemini (2.5 Flash)
- **Dynamic Switching**: Dashboard interface for switching between available providers
- **Fallback Handling**: Automatic escalation when AI processing fails
- **Provider Detection**: Real-time checking of API key availability

## Frontend Architecture
Uses Bootstrap with a dark theme for responsive UI design. The template system extends a base layout with specific pages for doctor signup, dashboard management, and patient chat interfaces. JavaScript provides real-time chat functionality, auto-refresh for dashboard updates, and form validation.

## Workflow Management
Implements a multi-stage query processing workflow:
1. **Doctor Registration**: Two-step process with mobile verification via OTP
2. Patient submits query through simulated WhatsApp interface
3. AI service analyzes and categorizes the query
4. Routine queries receive immediate AI responses
5. Complex queries are flagged for doctor review with AI-drafted suggested responses
6. Doctors can approve, edit, or provide custom responses
7. Patient feedback collection improves future AI responses

## Mobile Verification System
- **OTP Generation**: 6-digit codes with 10-minute expiration
- **SMS Delivery**: Twilio integration for SMS sending (with fallback simulation mode)
- **Security Features**: Maximum 5 attempts, secure session handling, automatic cleanup
- **Validation**: Phone number format validation and duplicate prevention

# External Dependencies

## AI Services
- **Configurable AI Providers**: System supports both OpenAI and Google Gemini
- **OpenAI API**: GPT-4o model for medical query analysis (requires OPENAI_API_KEY)
- **Google Gemini**: Gemini 2.5 Flash model for medical query analysis (requires GEMINI_API_KEY)
- **Provider Selection**: Controlled by AI_PROVIDER environment variable ("openai" or "gemini", defaults to "openai")
- **Dynamic Switching**: Dashboard interface allows switching between configured providers

## SMS Services
- **Twilio**: Handles OTP delivery via SMS for mobile verification
- Requires TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, and TWILIO_PHONE_NUMBER
- Includes fallback simulation mode for development environments
- **Graceful error handling**: When Twilio configuration issues occur, system automatically falls back to development mode and displays OTP directly to user

## Web Framework Stack
- **Flask**: Core web framework for routing and request handling
- **SQLAlchemy**: ORM for database operations and model definitions
- **Bootstrap**: Frontend CSS framework with custom dark theme
- **Font Awesome**: Icon library for UI elements

## Database
- **SQLite**: Default database for development and prototyping
- Configurable via DATABASE_URL environment variable
- Connection pooling and engine optimization configured for production readiness

## Frontend Libraries
- **Bootstrap JavaScript**: UI component functionality and responsive behavior
- **Custom JavaScript**: Real-time chat features, dashboard auto-refresh, and form validation
- **CSS Animations**: Typing indicators and smooth scrolling for chat interface

## Development Tools
- **Werkzeug ProxyFix**: Middleware for handling proxy headers in deployment environments
- **Python Logging**: Comprehensive logging system for debugging and monitoring
- **UUID Generation**: Unique identifier creation for database records
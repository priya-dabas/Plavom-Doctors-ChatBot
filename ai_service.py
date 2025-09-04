import json
import os
import logging
from openai import OpenAI
from google import genai
from google.genai import types

def get_current_ai_provider():
    """Get current AI provider from environment or default"""
    return os.environ.get("AI_PROVIDER", "openai").lower()

def get_openai_client():
    """Get OpenAI client with fresh API key from environment"""
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY environment variable not set")
    return OpenAI(api_key=api_key)

def get_gemini_client():
    """Get Gemini client with fresh API key from environment"""
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY environment variable not set")
    return genai.Client(api_key=api_key)

logger = logging.getLogger(__name__)

class AIService:
    """Service for handling AI-powered medical query processing"""
    
    @staticmethod
    def get_provider_info():
        """Get current AI provider information"""
        provider = get_current_ai_provider()
        has_openai_key = bool(os.environ.get("OPENAI_API_KEY"))
        has_gemini_key = bool(os.environ.get("GEMINI_API_KEY"))
        
        return {
            'current_provider': provider,
            'available_providers': {
                'openai': has_openai_key,
                'gemini': has_gemini_key
            },
            'models': {
                'openai': 'gpt-4o',
                'gemini': 'gemini-2.5-flash'
            }
        }
    
    def analyze_query(self, query_text, context=None):
        """
        Analyze a query to determine if it should be escalated or auto-answered.
        This is an instance method wrapper for the static process_medical_query method.
        """
        return AIService.process_medical_query(query_text, context)
    
    @staticmethod
    def process_medical_query(query_text, prescription_content=None):
        """
        Process a medical query and determine if it should be escalated or auto-answered
        
        Args:
            query_text (str): The patient's query
            prescription_content (str, optional): Content from uploaded prescription
            
        Returns:
            dict: {
                'should_escalate': bool,
                'response': str,
                'reasoning': str,
                'confidence': float
            }
        """
        try:
            # Construct the system prompt for medical query analysis
            system_prompt = """You are a medical AI assistant helping doctors manage patient queries via WhatsApp. 
            
Your task is to:
1. Analyze the patient query and determine if it should be auto-answered or escalated to the doctor
2. Provide appropriate responses for routine queries
3. Flag complex cases for doctor review

AUTO-ANSWER these types of queries:
- Medicine timing questions (when to take, how often)
- Basic prescription clarifications (dosage, duration)
- General follow-up questions about prescribed treatments
- Simple questions about medication side effects that are common and mild

ESCALATE these types of queries:
- Reports of severe or unexpected side effects
- New or worsening symptoms
- Allergic reactions
- Complex medical questions requiring clinical judgment
- Emergency situations
- Requests for diagnosis or new prescriptions

Respond in JSON format with:
{
    "should_escalate": boolean,
    "response": "your response text",
    "reasoning": "explanation of your decision",
    "confidence": float between 0 and 1
}
"""
            
            # Prepare the user message
            user_message = f"Patient Query: {query_text}"
            if prescription_content:
                user_message += f"\n\nPrescription Content: {prescription_content}"
            
            current_provider = get_current_ai_provider()
            if current_provider == "gemini":
                return AIService._process_with_gemini(system_prompt, user_message)
            else:
                return AIService._process_with_openai(system_prompt, user_message)
            
        except Exception as e:
            logger.error(f"Error processing medical query: {e}")
            # Return a safe fallback response that escalates the query
            return {
                'should_escalate': True,
                'response': "I apologize, but I need to escalate this query to the doctor for a proper review. They will respond shortly.",
                'suggested_response': "I apologize, but I need to escalate this query to the doctor for a proper review. They will respond shortly.",
                'reasoning': f"AI service error ({get_current_ai_provider()}): {str(e)}",
                'confidence': 0.0
            }
    
    @staticmethod
    def _process_with_openai(system_prompt, user_message):
        """Process query using OpenAI GPT-4o"""
        client = get_openai_client()
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ],
            response_format={"type": "json_object"},
            temperature=0.3
        )
        
        result = json.loads(response.choices[0].message.content or "{}")
        
        # Validate the response structure
        required_keys = ['should_escalate', 'response', 'reasoning', 'confidence']
        if not all(key in result for key in required_keys):
            raise ValueError("Invalid AI response structure")
        
        # Add suggested_response field for consistency
        if 'suggested_response' not in result:
            result['suggested_response'] = result['response']
        
        return result
    
    @staticmethod
    def _process_with_gemini(system_prompt, user_message):
        """Process query using Google Gemini"""
        client = get_gemini_client()
        
        # Combine system prompt and user message for Gemini
        combined_prompt = f"{system_prompt}\n\nUser Query: {user_message}"
        
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=combined_prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.3
            )
        )
        
        result = json.loads(response.text or "{}")
        
        # Validate the response structure
        required_keys = ['should_escalate', 'response', 'reasoning', 'confidence']
        if not all(key in result for key in required_keys):
            raise ValueError("Invalid AI response structure")
        
        # Add suggested_response field for consistency
        if 'suggested_response' not in result:
            result['suggested_response'] = result['response']
        
        return result
    
    @staticmethod
    def generate_doctor_draft_response(query_text, prescription_content=None):
        """
        Generate a draft response for the doctor to review and edit
        
        Args:
            query_text (str): The patient's query
            prescription_content (str, optional): Content from uploaded prescription
            
        Returns:
            str: Draft response for doctor review
        """
        try:
            system_prompt = """You are helping a doctor draft a response to a patient query that has been escalated for review. 
            
Generate a professional, empathetic, and medically appropriate draft response that the doctor can review and modify before sending.

Guidelines:
- Be professional but warm and reassuring
- Acknowledge the patient's concern
- Provide helpful information while being careful not to diagnose
- Suggest appropriate next steps if needed
- Keep responses concise but thorough
- Always recommend consulting with the doctor for serious concerns
"""
            
            user_message = f"Patient Query requiring doctor review: {query_text}"
            if prescription_content:
                user_message += f"\n\nPrescription Context: {prescription_content}"
            
            current_provider = get_current_ai_provider()
            if current_provider == "gemini":
                client = get_gemini_client()
                combined_prompt = f"{system_prompt}\n\nUser Query: {user_message}"
                response = client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=combined_prompt,
                    config=types.GenerateContentConfig(temperature=0.4)
                )
                return response.text
            else:
                client = get_openai_client()
                response = client.chat.completions.create(
                    model="gpt-4o",
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_message}
                    ],
                    temperature=0.4
                )
            
            return response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"Error generating doctor draft response: {e}")
            return "Thank you for your message. I will review your query and provide a detailed response shortly."
    
    @staticmethod
    def extract_prescription_info(prescription_content):
        """
        Extract key information from prescription content
        
        Args:
            prescription_content (str): Text content from prescription
            
        Returns:
            dict: Extracted prescription information
        """
        try:
            system_prompt = """Extract key medical information from the prescription text provided.
            
Return a JSON object with:
{
    "medications": ["list of medications mentioned"],
    "dosages": ["list of dosages"],
    "instructions": ["list of special instructions"],
    "duration": "treatment duration if mentioned",
    "doctor_name": "prescribing doctor name if visible",
    "date": "prescription date if visible"
}
"""
            
            current_provider = get_current_ai_provider()
            if current_provider == "gemini":
                client = get_gemini_client()
                combined_prompt = f"{system_prompt}\n\nPrescription content: {prescription_content}"
                response = client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=combined_prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        temperature=0.2
                    )
                )
                return json.loads(response.text or "{}")
            else:
                client = get_openai_client()
                response = client.chat.completions.create(
                    model="gpt-4o",
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": f"Prescription content: {prescription_content}"}
                    ],
                    response_format={"type": "json_object"},
                    temperature=0.2
                )
            
            return json.loads(response.choices[0].message.content or "{}")
            
        except Exception as e:
            logger.error(f"Error extracting prescription info: {e}")
            return {
                "medications": [],
                "dosages": [],
                "instructions": [],
                "duration": "",
                "doctor_name": "",
                "date": ""
            }

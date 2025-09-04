"""
Demo AI service for testing provider switching functionality
when API keys have authentication issues
"""
import json
import os

def get_current_ai_provider():
    """Get current AI provider from environment or default"""
    return os.environ.get("AI_PROVIDER", "openai").lower()

class DemoAIService:
    """Demo service for AI provider switching functionality"""
    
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
        """Demo AI analysis with simulated responses"""
        provider = get_current_ai_provider()
        
        # Simulate different responses based on provider
        if provider == "gemini":
            response = {
                'should_escalate': False,
                'response': f"[Gemini AI] Based on your question about '{query_text}', I recommend taking your medication as prescribed by your doctor. For blood pressure medication, it's typically best taken at the same time each day, often in the morning. Please consult your prescription label or contact your doctor if you need specific timing guidance.",
                'reasoning': "This is a routine medication timing query that can be safely answered with general guidance.",
                'confidence': 0.85,
                'suggested_response': f"[Gemini AI] Based on your question about '{query_text}', I recommend taking your medication as prescribed by your doctor. For blood pressure medication, it's typically best taken at the same time each day, often in the morning."
            }
        else:
            response = {
                'should_escalate': False,
                'response': f"[OpenAI GPT-4o] Regarding your question '{query_text}', please follow your doctor's prescription instructions. Most blood pressure medications work best when taken consistently at the same time daily, commonly in the morning. Check your prescription bottle for specific instructions or contact your healthcare provider.",
                'reasoning': "This appears to be a routine medication timing question that can be answered safely with general guidance.",
                'confidence': 0.87,
                'suggested_response': f"[OpenAI GPT-4o] Regarding your question '{query_text}', please follow your doctor's prescription instructions. Most blood pressure medications work best when taken consistently at the same time daily."
            }
        
        # Escalate complex queries
        complex_keywords = ['chest pain', 'emergency', 'severe', 'allergic reaction', 'stop medication', 'side effects']
        if any(keyword in query_text.lower() for keyword in complex_keywords):
            response['should_escalate'] = True
            response['response'] = "This query requires immediate medical attention. Please contact your doctor or emergency services."
            response['reasoning'] = f"Query contains medical urgency indicators - escalating for professional review."
            response['confidence'] = 0.95
        
        return response

# Create a demo instance for testing
demo_ai = DemoAIService()
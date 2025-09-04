import hashlib
import uuid
import logging
from typing import Dict, Optional

logger = logging.getLogger(__name__)

class WhatsAppBusinessService:
    """Service for managing WhatsApp Business accounts"""
    
    def __init__(self):
        # Note: This is a prototype service that simulates WhatsApp Business API integration
        # In production, this would use the official WhatsApp Business Platform API
        # For now, we provide simulated business numbers and setup instructions
        self.is_simulation = True
    
    def create_business_account(self, doctor_name: str, clinic_name: str, mobile_number: str) -> Dict[str, str]:
        """
        Create a WhatsApp Business account for the doctor
        
        Args:
            doctor_name: Name of the doctor
            clinic_name: Name of the clinic
            mobile_number: Verified mobile number
            
        Returns:
            Dict containing business account details
        """
        try:
            # PROTOTYPE MODE: In a real implementation, this would:
            # 1. Call WhatsApp Business Platform API
            # 2. Register the business with Meta/Facebook
            # 3. Get approval for business verification
            # 4. Return actual business phone number credentials
            
            # For prototype, generate simulated business number
            business_number = mobile_number  # Use doctor's actual number for prototype
            
            # Create business profile (simulated)
            business_profile = {
                'business_number': business_number,
                'display_name': f"Dr. {doctor_name}",
                'business_name': clinic_name or f"Dr. {doctor_name}'s Clinic",
                'category': 'Health & Medical',
                'description': f"WhatsApp Business account for Dr. {doctor_name}. Send your medical queries and get quick responses.",
                'website': '',
                'email': '',
                'status': 'simulated',
                'is_prototype': True
            }
            
            logger.info(f"Created WhatsApp Business account: {business_number} for Dr. {doctor_name}")
            return business_profile
            
        except Exception as e:
            logger.error(f"Failed to create WhatsApp Business account: {e}")
            raise Exception(f"Failed to create WhatsApp Business account: {e}")
    
    def _generate_business_number(self, doctor_name: str, clinic_name: str) -> str:
        """Generate a unique WhatsApp Business number"""
        # Create a unique identifier based on doctor and clinic info
        unique_string = f"{doctor_name}-{clinic_name}-{uuid.uuid4().hex[:8]}"
        hash_object = hashlib.md5(unique_string.encode())
        hash_hex = hash_object.hexdigest()[:8]
        
        # Format as Indian mobile number with business prefix
        business_number = f"+91-{hash_hex}"
        return business_number
    
    def get_signup_instructions(self, business_profile: Dict[str, str]) -> Dict[str, str]:
        """
        Generate signup instructions for the doctor
        
        Args:
            business_profile: WhatsApp Business account details
            
        Returns:
            Dict containing step-by-step instructions
        """
        instructions = {
            'step_1': 'Download WhatsApp Business app from App Store or Google Play Store',
            'step_2': f'Register using your verified mobile number: {business_profile["business_number"]}',
            'step_3': f'Set your business name as: {business_profile["business_name"]}',
            'step_4': f'Add business description: {business_profile["description"]}',
            'step_5': 'Set up business hours and automated greeting messages',
            'step_6': 'Configure quick replies for common medical queries',
            'step_7': 'Share your WhatsApp Business number with patients for medical consultations',
            'note': 'PROTOTYPE: This system currently simulates WhatsApp Business integration. In production, this would use official WhatsApp Business Platform APIs.'
        }
        
        return instructions
    
    def update_business_profile(self, business_number: str, updates: Dict[str, str]) -> bool:
        """
        Update WhatsApp Business profile
        
        Args:
            business_number: WhatsApp Business number
            updates: Dictionary of fields to update
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # In real implementation, this would call WhatsApp Business API
            logger.info(f"Updated WhatsApp Business profile for {business_number}")
            return True
        except Exception as e:
            logger.error(f"Failed to update business profile: {e}")
            return False
    
    def get_business_profile(self, business_number: str) -> Optional[Dict[str, str]]:
        """
        Get WhatsApp Business profile details
        
        Args:
            business_number: WhatsApp Business number
            
        Returns:
            Business profile dict or None if not found
        """
        try:
            # In real implementation, this would fetch from WhatsApp Business API
            # For prototype, return simulated profile
            return {
                'business_number': business_number,
                'status': 'active',
                'verified': 'true'
            }
        except Exception as e:
            logger.error(f"Failed to get business profile: {e}")
            return None
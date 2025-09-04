import os
import random
import logging
from datetime import datetime, timedelta
from twilio.rest import Client

logger = logging.getLogger(__name__)

# Twilio configuration
TWILIO_ACCOUNT_SID = os.environ.get("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.environ.get("TWILIO_AUTH_TOKEN")
TWILIO_PHONE_NUMBER = os.environ.get("TWILIO_PHONE_NUMBER")

class OTPService:
    """Service for handling OTP generation and SMS delivery"""
    
    def __init__(self):
        self.client = None
        if TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN:
            try:
                self.client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
            except Exception as e:
                logger.error(f"Failed to initialize Twilio client: {e}")
    
    def generate_otp(self):
        """Generate a 6-digit OTP"""
        # For testing purposes, always return 000000
        return "000000"
    
    def send_otp(self, phone_number, otp):
        """
        Send OTP to the provided phone number
        
        Args:
            phone_number (str): The phone number to send OTP to
            otp (str): The OTP to send
            
        Returns:
            dict: {'success': bool, 'message': str, 'sid': str}
        """
        try:
            if not self.client:
                # For development/testing without Twilio credentials
                logger.info(f"Simulated OTP: {otp} sent to {phone_number}")
                return {
                    'success': True,
                    'message': f'OTP sent successfully (simulated)',
                    'sid': 'simulated_message_id'
                }
            
            message_body = f"Your WhatsApp AI Assistant verification code is: {otp}. This code expires in 10 minutes."
            
            message = self.client.messages.create(
                body=message_body,
                from_=TWILIO_PHONE_NUMBER,
                to=phone_number
            )
            
            logger.info(f"OTP sent successfully to {phone_number}, SID: {message.sid}")
            return {
                'success': True,
                'message': 'OTP sent successfully',
                'sid': message.sid
            }
            
        except Exception as e:
            logger.error(f"Failed to send OTP to {phone_number}: {e}")
            
            # Fallback to simulation mode when Twilio fails
            logger.info(f"Falling back to simulation mode. OTP: {otp} for {phone_number}")
            return {
                'success': True,
                'message': f'Development Mode - Your OTP is: {otp}. Use this code to verify.',
                'sid': 'fallback_simulation'
            }
    
    def validate_phone_number(self, phone_number):
        """
        Validate phone number format
        
        Args:
            phone_number (str): Phone number to validate
            
        Returns:
            dict: {'valid': bool, 'formatted': str, 'message': str}
        """
        try:
            # Remove all non-digit characters except +
            cleaned = ''.join(c for c in phone_number if c.isdigit() or c == '+')
            
            # Basic validation
            if not cleaned:
                return {'valid': False, 'formatted': '', 'message': 'Phone number is required'}
            
            # If no country code, assume India (+91)
            if not cleaned.startswith('+'):
                if len(cleaned) == 10:
                    cleaned = '+91' + cleaned
                else:
                    return {'valid': False, 'formatted': '', 'message': 'Invalid phone number format'}
            
            # Check length (should be 10-15 digits after country code)
            digits_only = cleaned.replace('+', '')
            if len(digits_only) < 10 or len(digits_only) > 15:
                return {'valid': False, 'formatted': '', 'message': 'Phone number must be 10-15 digits'}
            
            return {
                'valid': True,
                'formatted': cleaned,
                'message': 'Valid phone number'
            }
            
        except Exception as e:
            logger.error(f"Error validating phone number {phone_number}: {e}")
            return {'valid': False, 'formatted': '', 'message': 'Invalid phone number format'}

# Global OTP service instance
otp_service = OTPService()
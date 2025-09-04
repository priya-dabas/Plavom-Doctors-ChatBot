import os
import uuid
import logging
from datetime import datetime, timedelta
from flask import render_template, request, jsonify, redirect, url_for, flash, session
from app import app, db
from models import Doctor, Patient, Query, Prescription, OTPVerification, WhatsAppMessage
from ai_service import AIService
from otp_service import otp_service
from whatsapp_service import WhatsAppBusinessService

logger = logging.getLogger(__name__)

# Initialize services
whatsapp_service = WhatsAppBusinessService()

@app.route('/')
def index():
    """Homepage with options to sign up as doctor or chat as patient"""
    return render_template('index.html')

@app.route('/doctor/signup', methods=['GET', 'POST'])
def doctor_signup():
    """Doctor registration page - Step 1: Basic Information"""
    if request.method == 'POST':
        try:
            name = request.form.get('name')
            mobile_number = request.form.get('mobile_number')
            clinic_name = request.form.get('clinic_name', '')
            
            if not name or not mobile_number:
                flash('Name and mobile number are required', 'error')
                return render_template('doctor_signup.html')
            
            # Validate mobile number
            validation = otp_service.validate_phone_number(mobile_number)
            if not validation['valid']:
                flash(f'Invalid mobile number: {validation["message"]}', 'error')
                return render_template('doctor_signup.html')
            
            formatted_mobile = validation['formatted']
            
            # Check if mobile number already exists
            existing_doctor = Doctor.query.filter_by(mobile_number=formatted_mobile).first()
            if existing_doctor:
                flash('Mobile number already registered', 'error')
                return render_template('doctor_signup.html')
            
            # Store registration data in session
            session['registration_data'] = {
                'name': name,
                'mobile_number': formatted_mobile,
                'clinic_name': clinic_name
            }
            
            return redirect(url_for('verify_mobile'))
            
        except Exception as e:
            logger.error(f"Error during doctor signup: {e}")
            flash('An error occurred during signup. Please try again.', 'error')
            db.session.rollback()
    
    return render_template('doctor_signup.html')

@app.route('/doctor/verify-mobile', methods=['GET', 'POST'])
def verify_mobile():
    """Mobile verification page - Step 2: OTP Verification"""
    if 'registration_data' not in session:
        flash('Registration session expired. Please start again.', 'error')
        return redirect(url_for('doctor_signup'))
    
    registration_data = session['registration_data']
    mobile_number = registration_data['mobile_number']
    
    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'send_otp':
            try:
                # Generate and send OTP
                otp_code = otp_service.generate_otp()
                expires_at = datetime.utcnow() + timedelta(minutes=10)
                
                # Clean up any existing OTP for this number
                OTPVerification.query.filter_by(phone_number=mobile_number).delete()
                
                # Create new OTP record
                otp_record = OTPVerification()
                otp_record.phone_number = mobile_number
                otp_record.otp_code = otp_code
                otp_record.expires_at = expires_at
                
                db.session.add(otp_record)
                db.session.commit()
                
                # Send OTP
                result = otp_service.send_otp(mobile_number, otp_code)
                
                if result['success']:
                    # Show different message based on whether it's development mode
                    if 'development mode' in result['message']:
                        flash(result['message'], 'info')
                    else:
                        flash('OTP sent successfully to your mobile number', 'success')
                    session['otp_sent'] = True
                else:
                    flash(f'Failed to send OTP: {result["message"]}', 'error')
                    
            except Exception as e:
                logger.error(f"Error sending OTP: {e}")
                flash('Error sending OTP. Please try again.', 'error')
                db.session.rollback()
        
        elif action == 'verify_otp':
            try:
                entered_otp = request.form.get('otp_code')
                
                if not entered_otp:
                    flash('Please enter the OTP', 'error')
                    return render_template('verify_mobile.html', mobile_number=mobile_number)
                
                # Find the OTP record
                otp_record = OTPVerification.query.filter_by(
                    phone_number=mobile_number,
                    is_verified=False
                ).order_by(OTPVerification.created_at.desc()).first()
                
                # Debug: Check what OTP records exist
                all_otps = OTPVerification.query.filter_by(phone_number=mobile_number).all()
                logger.debug(f"All OTP records for {mobile_number}: {[(o.otp_code, o.is_verified, o.created_at) for o in all_otps]}")
                
                if not otp_record:
                    logger.warning(f"No pending OTP found for {mobile_number}")
                    # For testing purposes, auto-generate OTP if none exists and user enters 000000
                    if entered_otp == "000000":
                        logger.info(f"Auto-creating OTP record for testing purposes: {mobile_number}")
                        # Create new OTP record for testing
                        test_otp = OTPVerification()
                        test_otp.phone_number = mobile_number
                        test_otp.otp_code = "000000"
                        test_otp.expires_at = datetime.utcnow() + timedelta(minutes=10)
                        test_otp.is_verified = False
                        db.session.add(test_otp)
                        db.session.commit()
                        otp_record = test_otp
                    else:
                        flash('No pending OTP found. Please click "Send OTP" first.', 'error')
                        return render_template('verify_mobile.html', mobile_number=mobile_number, otp_sent=False)
                
                # Check if OTP is expired
                if otp_record.is_expired():
                    flash('OTP has expired. Please request a new one.', 'error')
                    return render_template('verify_mobile.html', mobile_number=mobile_number)
                
                # Increment attempts
                otp_record.attempts += 1
                
                # Check attempts limit
                if otp_record.attempts > 5:
                    flash('Too many failed attempts. Please request a new OTP.', 'error')
                    db.session.delete(otp_record)
                    db.session.commit()
                    return render_template('verify_mobile.html', mobile_number=mobile_number)
                
                # Verify OTP
                if otp_record.otp_code == entered_otp:
                    # Mark as verified
                    otp_record.is_verified = True
                    db.session.commit()  # Save the verification status first
                    
                    # Check if doctor already exists first
                    existing_doctor = Doctor.query.filter_by(mobile_number=mobile_number).first()
                    if existing_doctor:
                        logger.info(f"Doctor already exists with mobile {mobile_number}, using existing record")
                        # Update existing doctor
                        existing_doctor.is_mobile_verified = True
                        
                        # Create business profile for existing doctor
                        business_profile = whatsapp_service.create_business_account(
                            doctor_name=existing_doctor.name,
                            clinic_name=existing_doctor.clinic_name or registration_data.get('clinic_name', ''),
                            mobile_number=mobile_number
                        )
                        
                        if not existing_doctor.whatsapp_number:
                            existing_doctor.whatsapp_number = business_profile['business_number']
                        
                        db.session.commit()
                        
                        # Store business profile and instructions in session for display
                        session['business_profile'] = business_profile
                        session['signup_instructions'] = whatsapp_service.get_signup_instructions(business_profile)
                        
                        # Clean up registration session
                        session.pop('registration_data', None)
                        session.pop('otp_sent', None)
                        
                        return redirect(url_for('whatsapp_business_setup', doctor_id=existing_doctor.id))
                    
                    # Create new doctor account
                    try:
                        business_profile = whatsapp_service.create_business_account(
                            doctor_name=registration_data['name'],
                            clinic_name=registration_data.get('clinic_name', ''),
                            mobile_number=mobile_number
                        )
                        
                        # Create doctor account with WhatsApp Business details
                        doctor = Doctor()
                        doctor.name = registration_data['name']
                        doctor.mobile_number = mobile_number
                        doctor.clinic_name = registration_data['clinic_name'] if registration_data['clinic_name'] else None
                        doctor.is_mobile_verified = True
                        doctor.whatsapp_number = business_profile['business_number']
                        
                        db.session.add(doctor)
                        db.session.commit()
                        
                        # Store business profile and instructions in session for display
                        session['business_profile'] = business_profile
                        session['signup_instructions'] = whatsapp_service.get_signup_instructions(business_profile)
                        
                        # Clean up registration session
                        session.pop('registration_data', None)
                        session.pop('otp_sent', None)
                        
                        return redirect(url_for('whatsapp_business_setup', doctor_id=doctor.id))
                        
                    except Exception as e:
                        logger.error(f"Failed to create WhatsApp Business account: {e}")
                        
                        # Check if doctor already exists (avoid duplicate key error)
                        existing_doctor = Doctor.query.filter_by(mobile_number=mobile_number).first()
                        if existing_doctor:
                            # Update existing doctor
                            existing_doctor.is_mobile_verified = True
                            if not existing_doctor.whatsapp_number:
                                existing_doctor.whatsapp_number = mobile_number  # Use actual mobile number
                            db.session.commit()
                            doctor = existing_doctor
                        else:
                            # Create new doctor account as fallback
                            doctor = Doctor()
                            doctor.name = registration_data['name']
                            doctor.mobile_number = mobile_number
                            doctor.clinic_name = registration_data['clinic_name'] if registration_data['clinic_name'] else None
                            doctor.is_mobile_verified = True
                            doctor.whatsapp_number = f"+91-{uuid.uuid4().hex[:10]}"
                            
                            try:
                                db.session.add(doctor)
                                db.session.commit()
                            except Exception as commit_error:
                                logger.error(f"Error creating fallback doctor: {commit_error}")
                                db.session.rollback()
                                flash('Registration failed. Please try again.', 'error')
                                return render_template('verify_mobile.html', mobile_number=mobile_number)
                        
                        # Clean up session
                        session.pop('registration_data', None)
                        session.pop('otp_sent', None)
                        
                        flash('Registration completed but WhatsApp Business setup failed. Please contact support.', 'warning')
                        return redirect(url_for('doctor_dashboard', doctor_id=doctor.id))
                    
                else:
                    db.session.commit()  # Save the attempt count
                    flash(f'Invalid OTP. {5 - otp_record.attempts} attempts remaining.', 'error')
                    
            except Exception as e:
                logger.error(f"Error verifying OTP: {e}")
                db.session.rollback()
                flash('Error verifying OTP. Please try again.', 'error')
    
    return render_template('verify_mobile.html', 
                         mobile_number=mobile_number,
                         otp_sent=session.get('otp_sent', False))

@app.route('/doctor/whatsapp-business-setup/<doctor_id>')
def whatsapp_business_setup(doctor_id):
    """WhatsApp Business setup page with account details and instructions"""
    try:
        doctor = Doctor.query.get_or_404(doctor_id)
        
        # Get business profile and instructions from session
        business_profile = session.get('business_profile')
        signup_instructions = session.get('signup_instructions')
        
        if not business_profile or not signup_instructions:
            flash('WhatsApp Business setup information not found. Please contact support.', 'warning')
            return redirect(url_for('doctor_dashboard', doctor_id=doctor_id))
        
        return render_template('whatsapp_business_setup.html',
                             doctor=doctor,
                             business_profile=business_profile,
                             signup_instructions=signup_instructions)
        
    except Exception as e:
        logger.error(f"Error loading WhatsApp Business setup: {e}")
        flash('Error loading setup page', 'error')
        return redirect(url_for('doctor_dashboard', doctor_id=doctor_id))

@app.route('/doctor/complete-setup/<doctor_id>', methods=['POST'])
def complete_setup(doctor_id):
    """Complete the setup process and redirect to dashboard"""
    try:
        doctor = Doctor.query.get_or_404(doctor_id)
        
        # Check if user wants to use existing WhatsApp Business number
        existing_whatsapp = request.form.get('existing_whatsapp_number')
        if existing_whatsapp:
            # Validate and update WhatsApp number
            validation = otp_service.validate_phone_number(existing_whatsapp)
            if validation['valid']:
                doctor.whatsapp_number = validation['formatted']
                db.session.commit()
                flash('WhatsApp Business number updated successfully!', 'success')
            else:
                flash('Invalid WhatsApp Business number format.', 'error')
                return redirect(url_for('whatsapp_business_setup', doctor_id=doctor_id))
        
        # Clear setup session data
        session.pop('business_profile', None)
        session.pop('signup_instructions', None)
        
        flash('WhatsApp Business setup completed! You can now start receiving patient queries.', 'success')
        return redirect(url_for('doctor_dashboard', doctor_id=doctor_id))
        
    except Exception as e:
        logger.error(f"Error completing setup: {e}")
        flash('Error completing setup', 'error')
        return redirect(url_for('doctor_dashboard', doctor_id=doctor_id))

@app.route('/doctor/dashboard/<doctor_id>')
def doctor_dashboard(doctor_id):
    """Doctor dashboard showing all queries and WhatsApp messages"""
    try:
        doctor = Doctor.query.get_or_404(doctor_id)
        
        # Get all queries for this doctor, ordered by most recent
        queries = Query.query.filter_by(doctor_id=doctor_id).order_by(Query.created_at.desc()).all()
        
        # Separate queries by status
        escalated_queries = [q for q in queries if q.status == 'doctor_review']
        ai_resolved_queries = [q for q in queries if q.status == 'ai_resolved']
        closed_queries = [q for q in queries if q.status == 'closed']
        
        # Get WhatsApp messages
        whatsapp_messages = WhatsAppMessage.query.filter_by(doctor_id=doctor_id).order_by(WhatsAppMessage.created_at.desc()).limit(50).all()
        
        # Separate WhatsApp messages by status
        new_messages = [m for m in whatsapp_messages if m.status == 'new']
        escalated_messages = [m for m in whatsapp_messages if m.status == 'escalated']
        ai_replied_messages = [m for m in whatsapp_messages if m.status == 'ai_replied']
        doctor_replied_messages = [m for m in whatsapp_messages if m.status == 'doctor_replied']
        
        # Get AI provider information (use demo for testing)
        try:
            from ai_service import AIService
            ai_info = AIService.get_provider_info()
        except:
            from demo_ai_service import DemoAIService
            ai_info = DemoAIService.get_provider_info()
        
        return render_template('doctor_dashboard.html', 
                             doctor=doctor,
                             escalated_queries=escalated_queries,
                             ai_resolved_queries=ai_resolved_queries,
                             closed_queries=closed_queries,
                             whatsapp_messages=whatsapp_messages,
                             new_messages=new_messages,
                             escalated_messages=escalated_messages,
                             ai_replied_messages=ai_replied_messages,
                             doctor_replied_messages=doctor_replied_messages,
                             ai_info=ai_info)
        
    except Exception as e:
        logger.error(f"Error loading doctor dashboard: {e}")
        flash('Error loading dashboard', 'error')
        return redirect(url_for('index'))

@app.route('/patient/chat/<doctor_id>')
def patient_chat(doctor_id):
    """Patient chat interface for communicating with a specific doctor"""
    try:
        doctor = Doctor.query.get_or_404(doctor_id)
        
        # Get or create patient session
        patient_id = session.get('patient_id')
        if not patient_id:
            # For prototype, create a new patient automatically
            patient_name = f"Patient-{uuid.uuid4().hex[:8]}"
            patient_phone = f"+91-{uuid.uuid4().hex[:10]}"
            
            patient = Patient()
            patient.name = patient_name
            patient.phone_number = patient_phone
            db.session.add(patient)
            db.session.commit()
            
            session['patient_id'] = patient.id
            patient_id = patient.id
        
        patient = Patient.query.get(patient_id)
        
        # Get chat history for this patient-doctor pair
        queries = Query.query.filter_by(
            doctor_id=doctor_id,
            patient_id=patient_id
        ).order_by(Query.created_at.asc()).all()
        
        return render_template('patient_chat.html',
                             doctor=doctor,
                             patient=patient,
                             queries=queries)
        
    except Exception as e:
        logger.error(f"Error loading patient chat: {e}")
        flash('Error loading chat', 'error')
        return redirect(url_for('index'))

@app.route('/api/patient/send-message', methods=['POST'])
def send_patient_message():
    """API endpoint for patients to send messages"""
    try:
        data = request.get_json()
        patient_id = data.get('patient_id')
        doctor_id = data.get('doctor_id')
        text = data.get('text')
        prescription_content = data.get('prescription_content')
        
        if not all([patient_id, doctor_id, text]):
            return jsonify({'error': 'Missing required fields'}), 400
        
        # Create new query
        query = Query()
        query.doctor_id = doctor_id
        query.patient_id = patient_id
        query.text = text
        
        # If prescription content is provided, store it
        prescription = None
        if prescription_content:
            prescription = Prescription()
            prescription.query_id = query.id
            prescription.filename = "prescription.txt"
            prescription.file_content = prescription_content
        
        # Process with AI
        ai_result = AIService.process_medical_query(text, prescription_content)
        
        if ai_result['should_escalate']:
            # Escalate to doctor
            query.query_type = 'escalation'
            query.status = 'doctor_review'
            query.ai_response = ai_result['response']
            
            # Generate draft response for doctor
            draft_response = AIService.generate_doctor_draft_response(text, prescription_content)
            query.doctor_response = draft_response
            
        else:
            # Auto-respond
            query.query_type = 'routine'
            query.status = 'ai_resolved'
            query.ai_response = ai_result['response']
        
        db.session.add(query)
        if prescription_content:
            db.session.add(prescription)
        db.session.commit()
        
        response_text = query.ai_response
        if query.status == 'doctor_review':
            response_text += "\n\n[This query has been forwarded to the doctor for review]"
        else:
            response_text += "\n\nWas this helpful? (Yes/No)"
        
        return jsonify({
            'query_id': query.id,
            'response': response_text,
            'status': query.status,
            'reasoning': ai_result.get('reasoning', '')
        })
        
    except Exception as e:
        logger.error(f"Error sending patient message: {e}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/doctor/reply', methods=['POST'])
def doctor_reply():
    """API endpoint for doctors to send replies"""
    try:
        data = request.get_json()
        query_id = data.get('query_id')
        doctor_id = data.get('doctor_id')
        reply_text = data.get('reply_text')
        
        if not all([query_id, doctor_id, reply_text]):
            return jsonify({'error': 'Missing required fields'}), 400
        
        query = Query.query.filter_by(id=query_id, doctor_id=doctor_id).first()
        if not query:
            return jsonify({'error': 'Query not found'}), 404
        
        # Update query with doctor's response
        query.doctor_response = reply_text
        query.status = 'closed'
        db.session.commit()
        
        return jsonify({'success': True, 'message': 'Reply sent successfully'})
        
    except Exception as e:
        logger.error(f"Error sending doctor reply: {e}")
        return jsonify({'error': 'Internal server error'}), 500

# WhatsApp Messaging Routes
@app.route('/api/whatsapp/incoming', methods=['POST'])
def whatsapp_incoming_webhook():
    """Handle incoming WhatsApp messages"""
    try:
        data = request.get_json()
        
        # Extract message details
        patient_phone = data.get('from')
        doctor_whatsapp = data.get('to')
        message_text = data.get('text', '')
        patient_name = data.get('profile_name', f"Patient-{patient_phone[-4:]}")
        
        # Find doctor by WhatsApp number
        doctor = Doctor.query.filter_by(whatsapp_number=doctor_whatsapp).first()
        if not doctor:
            logger.error(f"Doctor not found for WhatsApp number: {doctor_whatsapp}")
            return jsonify({'error': 'Doctor not found'}), 404
        
        # Create WhatsApp message record
        message = WhatsAppMessage()
        message.doctor_id = doctor.id
        message.patient_phone = patient_phone
        message.patient_name = patient_name
        message.message_text = message_text
        message.message_type = 'incoming'
        message.sender = 'patient'
        
        # Process with AI
        try:
            ai_service = AIService()
            analysis = ai_service.analyze_query(message_text)
            
            if analysis.get('should_escalate', False):
                # Escalate to doctor
                message.status = 'escalated'
                message.is_escalated = True
                message.ai_response = analysis.get('suggested_response', '')
                logger.info(f"WhatsApp message escalated to doctor: {patient_phone}")
            else:
                # AI handles the response
                message.status = 'ai_replied'
                message.ai_response = analysis.get('response', '')
                logger.info(f"WhatsApp message handled by AI: {patient_phone}")
        except Exception as ai_error:
            logger.error(f"AI processing failed: {ai_error}")
            message.status = 'escalated'
            message.is_escalated = True
            message.ai_response = "I apologize, but I'm unable to process your query right now. A doctor will review your message shortly."
        
        db.session.add(message)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message_id': message.id,
            'status': message.status,
            'ai_response': message.ai_response
        })
        
    except Exception as e:
        logger.error(f"Error processing WhatsApp message: {e}")
        return jsonify({'error': 'Failed to process message'}), 500

@app.route('/api/whatsapp/reply/<message_id>', methods=['POST'])
def reply_to_whatsapp_message(message_id):
    """Doctor replies to WhatsApp message"""
    try:
        data = request.get_json()
        doctor_id = data.get('doctor_id')
        reply_text = data.get('reply_text')
        
        if not reply_text:
            return jsonify({'error': 'Reply text is required'}), 400
        
        message = WhatsAppMessage.query.get_or_404(message_id)
        doctor = Doctor.query.get_or_404(doctor_id)
        
        # Verify doctor owns this message
        if message.doctor_id != doctor_id:
            return jsonify({'error': 'Unauthorized'}), 403
        
        # Update message with doctor response
        message.doctor_response = reply_text
        message.status = 'doctor_replied'
        message.updated_at = datetime.utcnow()
        
        # In a real implementation, this would send the message via WhatsApp API
        logger.info(f"Doctor {doctor.name} replied to WhatsApp message from {message.patient_phone}")
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Reply sent successfully'
        })
        
    except Exception as e:
        logger.error(f"Error sending WhatsApp reply: {e}")
        return jsonify({'error': 'Failed to send reply'}), 500

@app.route('/api/whatsapp/simulate-message', methods=['POST'])
def simulate_whatsapp_message():
    """Simulate an incoming WhatsApp message for testing"""
    try:
        data = request.get_json()
        doctor_id = data.get('doctor_id')
        message_text = data.get('message_text')
        patient_phone = data.get('patient_phone', f"+91{uuid.uuid4().hex[:10]}")
        patient_name = data.get('patient_name', f"Test Patient {uuid.uuid4().hex[:4]}")
        
        doctor = Doctor.query.get_or_404(doctor_id)
        
        # Create simulated incoming message
        message = WhatsAppMessage()
        message.doctor_id = doctor.id
        message.patient_phone = patient_phone
        message.patient_name = patient_name
        message.message_text = message_text
        message.message_type = 'incoming'
        message.sender = 'patient'
        
        # Process with AI (with demo fallback for API issues)
        try:
            ai_service = AIService()
            analysis = ai_service.analyze_query(message_text)
        except Exception as ai_error:
            logger.info(f"Using demo AI service due to API issues: {ai_error}")
            from demo_ai_service import demo_ai
            analysis = demo_ai.analyze_query(message_text)
        
        # Apply AI analysis results
        if analysis.get('should_escalate', False):
            message.status = 'escalated'
            message.is_escalated = True
            message.ai_response = analysis.get('suggested_response', '')
        else:
            message.status = 'ai_replied'
            message.ai_response = analysis.get('response', '')
        
        db.session.add(message)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message_id': message.id,
            'status': message.status,
            'ai_response': message.ai_response
        })
        
    except Exception as e:
        logger.error(f"Error simulating WhatsApp message: {e}")
        return jsonify({'error': 'Failed to simulate message'}), 500

@app.route('/api/ai/switch-provider', methods=['POST'])
def switch_ai_provider():
    """Switch AI provider between OpenAI and Gemini"""
    try:
        data = request.get_json()
        provider = data.get('provider', '').lower()
        
        if provider not in ['openai', 'gemini']:
            return jsonify({'error': 'Invalid provider. Must be "openai" or "gemini"'}), 400
        
        # Check if the provider has a valid API key
        import os
        try:
            from ai_service import AIService
            ai_info = AIService.get_provider_info()
        except:
            from demo_ai_service import DemoAIService
            ai_info = DemoAIService.get_provider_info()
        
        if not ai_info['available_providers'].get(provider, False):
            return jsonify({'error': f'API key not available for {provider}'}), 400
        
        # Set the provider (this would normally be persisted in a database or config file)
        os.environ['AI_PROVIDER'] = provider
        
        return jsonify({
            'success': True,
            'provider': provider,
            'message': f'AI provider switched to {provider.title()}'
        })
        
    except Exception as e:
        logger.error(f"Error switching AI provider: {e}")
        return jsonify({'error': 'Failed to switch provider'}), 500

@app.route('/api/feedback', methods=['POST'])
def submit_feedback():
    """API endpoint for patient feedback"""
    try:
        data = request.get_json()
        query_id = data.get('query_id')
        patient_id = data.get('patient_id')
        feedback = data.get('feedback')  # 'yes' or 'no'
        
        if not all([query_id, patient_id, feedback]):
            return jsonify({'error': 'Missing required fields'}), 400
        
        if feedback not in ['yes', 'no']:
            return jsonify({'error': 'Invalid feedback value'}), 400
        
        query = Query.query.filter_by(id=query_id, patient_id=patient_id).first()
        if not query:
            return jsonify({'error': 'Query not found'}), 404
        
        query.feedback = feedback
        db.session.commit()
        
        return jsonify({'success': True, 'message': 'Feedback recorded'})
        
    except Exception as e:
        logger.error(f"Error submitting feedback: {e}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/doctor/inbox/<doctor_id>')
def doctor_inbox(doctor_id):
    """API endpoint to get doctor's inbox"""
    try:
        # Get all queries for this doctor
        queries = Query.query.filter_by(doctor_id=doctor_id).order_by(Query.created_at.desc()).all()
        
        result = []
        for query in queries:
            result.append({
                'id': query.id,
                'patient_name': query.patient.name,
                'text': query.text,
                'status': query.status,
                'query_type': query.query_type,
                'ai_response': query.ai_response,
                'doctor_response': query.doctor_response,
                'feedback': query.feedback,
                'created_at': query.created_at.isoformat(),
                'prescriptions': [{'filename': p.filename} for p in query.prescriptions]
            })
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Error getting doctor inbox: {e}")
        return jsonify({'error': 'Internal server error'}), 500

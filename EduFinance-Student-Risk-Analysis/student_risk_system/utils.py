import os
import requests
from twilio.rest import Client

def send_alert_sms(student, recommendation_links="", manual_number=None, twilio_sid=None, twilio_token=None, twilio_sender=None):
    # Priority defaults to the manual demo number if provided
    target_number = manual_number if manual_number and manual_number.strip() else student.parent_mobile
    msg_body = f"RiskDetect Alert: Student {student.student_name} flagged for {student.problem_type} difficulties. Resources: {recommendation_links}"
    
    # 1) If the user explicitly provided Twilio custom keys through the UI, force Twilio routing
    if twilio_sid and twilio_token and twilio_sender:
        try:
            client = Client(twilio_sid.strip(), twilio_token.strip())
            message = client.messages.create(
                body=msg_body,
                from_=twilio_sender.strip(),
                to=target_number
            )
            print(f"TWILIO SMS Successfully Sent. SID: {message.sid}")
            return {"success": True, "simulated": False, "body": msg_body}
        except Exception as e:
            print(f"Failed to send via custom Twilio: {e}")
            return {"success": False, "error": f"Twilio API Error. Check your explicit keys. Details: {str(e)}"}
            
    # 2) Let's attempt to send a REAL SMS using Textbelt free tier (1-per-day restriction)
    try:
        resp = requests.post('https://textbelt.com/text', data={
            'phone': target_number,
            'message': msg_body,
            'key': 'textbelt',
        })
        data = resp.json()
        
        if data.get('success'):
            print(f"REAL SMS Successfully Sent to {target_number} via Textbelt.")
            return {"success": True, "simulated": False, "body": msg_body}
        else:
            print(f"Textbelt error: {data.get('error')}")
            # If the 1-per-day quota is exceeded (or region restricted), gracefully fallback to the simulated toast.
            return {"success": True, "simulated": True, "body": msg_body, "quota_error": data.get('error')}
            
    except Exception as e:
        print(f"Failed to send SMS via Textbelt: {e}")
        return {"success": False, "error": str(e)}

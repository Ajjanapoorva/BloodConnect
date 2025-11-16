# app.py
import uuid
from urllib.parse import quote_plus, unquote_plus
from flask import render_template_string, redirect
from flask import Flask, request, jsonify
from flask_cors import CORS
from twilio.rest import Client
import os
from dotenv import load_dotenv
from geopy.distance import geodesic

load_dotenv()  # Load .env file for Twilio credentials
PUBLIC_URL = os.getenv('PUBLIC_URL', 'http://127.0.0.1:5000')
TWILIO_SID = os.getenv('TWILIO_ACCOUNT_SID')
TWILIO_TOKEN = os.getenv('TWILIO_AUTH_TOKEN')
TWILIO_NUMBER = os.getenv('TWILIO_PHONE_NUMBER')

twilio_client = Client(TWILIO_SID, TWILIO_TOKEN)
print("Twilio SID:", TWILIO_SID)
print("Twilio Token:", TWILIO_TOKEN)
print("Twilio Number:", TWILIO_NUMBER)


app = Flask(__name__)
CORS(app)

# In-memory storage
donors = []
requests_log = []
donor_responses = {}  # key: (request_id, donor_id) -> 'willing' or 'not_willing'


@app.route("/register_donor", methods=["POST"])
def register_donor():
    data = request.get_json()
    data['id'] = data.get('id') or str(uuid.uuid4())
    donors.append(data)
    return jsonify({"status": "ok", "donor": data})

@app.route("/list_donors", methods=["GET"])
def list_donors():
    return jsonify({"donors": donors})

@app.route("/sent_messages", methods=["GET"])
def sent_messages():
    return jsonify({"messages": requests_log})

@app.route("/create_request", methods=["POST"])
def create_request():
    data = request.get_json()
    print("\n🔹 Incoming request:", data) 

    # Get values safely
    radius_km = data.get("radius_km", 10)  # default 10 km
    blood_group = data.get("blood_group")
    hospital_name = data.get("hospital_name")
    hospital_phone = data.get("hospital_phone")
    hospital_address = data.get("hospital_address")
    latitude = data.get("latitude")
    longitude = data.get("longitude")
    message = data.get("message") or f"Emergency! {blood_group} blood needed at {hospital_name}"
    request_id = str(uuid.uuid4())[:8]
    # Find matching donors based on blood group and radius
    matched_donors = []
    hospital_location = (latitude, longitude)

    for donor in donors:
        donor_location = (donor.get("latitude"), donor.get("longitude"))
        try:
            distance = geodesic(hospital_location, donor_location).km
        except Exception:
            continue
        if donor.get("blood_group") == blood_group and distance <= radius_km:
            matched_donors.append(donor)
            donor_id = donor.get("id") or donor.get("phone")
            encoded_id = quote_plus(str(donor_id))
            donor_link = f"{PUBLIC_URL}/confirm/{request_id}/{encoded_id}"
            full_message = f"{message}\n\nConfirm here: {donor_link}"
            donor_phone = donor.get("phone")
            if donor_phone:
                try:
                    twilio_client.messages.create(
                        body=message,
                        from_=TWILIO_NUMBER,
                        to=donor_phone
                    )
                    print(f"✅ SMS sent to {donor_phone} with link {donor_link}")
                except Exception as e:
                    print(f"Failed to send SMS to {donor_phone}: {e}")
    print("🧭 Matched donors:", matched_donors)
    # Log the request
    alert_info = {
        "request_id":request_id,
        "hospital_name": hospital_name,
        "blood_group": blood_group,
        "radius_km": radius_km,
        "matched_donors_count": len(matched_donors),
        "message": message,
        "donors": matched_donors
    }
    requests_log.append(alert_info)

    return jsonify({
        "status": "ok",
        "request_id":request_id,
        "matched_count": len(matched_donors),
        "matched": matched_donors
    })
# ... your existing routes like /create_request, /list_donors, etc. ...
# End of create_request()
@app.route("/confirm/<request_id>/<encoded_donor_id>")
def confirm_page(request_id, encoded_donor_id):
    # decode donor id
    donor_id = unquote_plus(encoded_donor_id)
    donor = next((d for d in donors if str(d.get("id")) == donor_id or str(d.get("phone")) == donor_id), None)
    donor_name = donor.get("name") if donor else donor_id

    html = f"""
    <html>
      <head><meta name="viewport" content="width=device-width, initial-scale=1"/></head>
      <body style="font-family:Arial;text-align:center;margin-top:60px;">
        <h2>Hi {donor_name}, can you donate now?</h2>
        <p>Request ID: <b>{request_id}</b></p>
        <a href="/confirm_response/{request_id}/{quote_plus(donor_id)}/willing">
          <button style="font-size:20px;padding:12px 24px;margin:10px;">✅ Willing</button>
        </a>
        <a href="/confirm_response/{request_id}/{quote_plus(donor_id)}/not_willing">
          <button style="font-size:20px;padding:12px 24px;margin:10px;">❌ Not Willing</button>
        </a>
      </body>
    </html>
    """
    return render_template_string(html)


@app.route("/confirm_response/<request_id>/<encoded_donor_id>/<response>")
def confirm_response(request_id, encoded_donor_id, response):
    donor_id = unquote_plus(encoded_donor_id)
    donor_responses[(request_id, donor_id)] = response
    msg = "Thanks — your response has been recorded." if response == "willing" else "Thanks — we recorded your response."
    return f"<div style='font-family:Arial;text-align:center;margin-top:80px;'><h3>{msg}</h3></div>"


@app.route("/get_responses/<request_id>")
def get_responses(request_id):
    results = []
    for (req, donor_id), resp in donor_responses.items():
        if req == request_id:
            donor = next((d for d in donors if str(d.get("id")) == donor_id or str(d.get("phone")) == donor_id), None)
            results.append({
                "donor_id": donor_id,
                "name": donor.get("name") if donor else None,
                "phone": donor.get("phone") if donor else None,
                "response": resp
            })
    return jsonify({"request_id": request_id, "responses": results})


if __name__ == "__main__":
    app.run(debug=True)


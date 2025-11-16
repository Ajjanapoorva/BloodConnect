# hospital_dashboard.py
import streamlit as st
import requests

st.set_page_config(page_title='Rural BloodBridge - Dashboard')
st.title('Rural BloodBridge - Hospital Dashboard (Prototype)')

BASE_URL = st.text_input('Backend base URL', value='http://127.0.0.1:5000')

page = st.sidebar.selectbox('Choose', ['Send Alert','Register Donor','View Sent Messages','List Donors','View Donor Responses'])

if page == 'Register Donor':
    st.header('Register Donor (for testing)')
    with st.form('reg'):
        name = st.text_input('Name')
        phone = st.text_input('Phone (with country code, e.g. +91...)')
        blood = st.selectbox('Blood Group', ['O+','A+','B+','AB+','O-','A-','B-','AB-'])
        lat = st.number_input('Latitude', value=17.4399)
        lon = st.number_input('Longitude', value=78.4983)
        last = st.text_input('Last donation date (optional YYYY-MM-DD)')
        verified = st.checkbox('Mark as verified donor', value=True)
        submitted = st.form_submit_button('Register')
    if submitted:
        payload = {
            'name': name, 'phone': phone, 'blood_group': blood, 'latitude': lat, 'longitude': lon,
            'last_donation_date': last or None, 'verified': 1 if verified else 0
        }
        r = requests.post(f'{BASE_URL}/register_donor', json=payload)
        st.write(r.json())

elif page == 'Send Alert':
    st.header('Create Emergency Alert')
    with st.form('alert'):
        hospital_name = st.text_input('Hospital Name', value='Village Health Centre')
        hospital_phone = st.text_input('Hospital Phone', value='+919876543210')
        hospital_address = st.text_input('Address', value='Near Market')
        blood = st.selectbox('Required Blood Group', ['O+','A+','B+','AB+','O-','A-','B-','AB-'])
        lat = st.number_input('Hospital Latitude', value=17.4399)
        lon = st.number_input('Hospital Longitude', value=78.4983)
        radius = st.number_input('Search radius (km)', value=10)
        message = st.text_area('Custom message (optional)')
        submitted = st.form_submit_button('Send Alert')
    if submitted:
        payload = {
            'blood_group': blood, 'hospital_name': hospital_name, 'hospital_phone': hospital_phone,
            'hospital_address': hospital_address, 'latitude': lat, 'longitude': lon, 'radius_km': radius,
            'message': message or None
        }
        r = requests.post(f'{BASE_URL}/create_request', json=payload)
        st.json(r.json())

elif page == 'View Sent Messages':
    st.header('Sent (simulated) Messages')
    r = requests.get(f'{BASE_URL}/sent_messages')
    data = r.json()
    msgs = data.get('messages', [])
    for m in msgs[:50]:
        st.write(m)

elif page == 'List Donors':
    st.header('Registered Donors')
    r = requests.get(f'{BASE_URL}/list_donors')
    data = r.json()
    for d in data.get('donors', []):
        st.write(d)
elif page == 'View Donor Responses':
    st.header('Donor Responses (per request)')
    # Fetch sent messages / requests to populate dropdown
    r = requests.get(f'{BASE_URL}/sent_messages')
    data = r.json()
    requests_list = data.get('messages', [])  # each item has request_id
    if not requests_list:
        st.info("No requests found. Send an alert first.")
    else:
        # build labels for dropdown
        options = [f"{item.get('request_id')} | {item.get('hospital_name')} | {item.get('blood_group')}" for item in requests_list]
        selected = st.selectbox("Choose request", options)
        if selected:
            request_id = selected.split("|")[0].strip()
            res = requests.get(f'{BASE_URL}/get_responses/{request_id}')
            res_json = res.json()
            st.subheader(f"Responses for: {request_id}")
            rows = res_json.get('responses', [])
            if not rows:
                st.write("No responses yet.")
            else:
                for r in rows:
                    st.write(f"**{r.get('name') or r.get('phone') or r.get('donor_id')}** — {r.get('response').upper()}")
            if st.button("Refresh"):
                st.experimental_rerun()


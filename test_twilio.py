from twilio.rest import Client

account_sid ='xxxxxxxxxxxxx'
auth_token ='xxxxxxxxxx'
client = Client(account_sid, auth_token)

message = client.messages.create(
    body="Test message from Twilio!",
    from_='+xxxxxxxxxx',  # Your Twilio number
    to='+xxxxxxxx'    # Your mobile number
)

print("Message SID:", message.sid)

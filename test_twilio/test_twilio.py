from twilio.rest import Client

account_sid ='xxxxxxxxxxx'
auth_token ='xxxxxxxxxxx'
client = Client(account_sid, auth_token)

message = client.messages.create(
    body="Test message from Twilio!",
    from_='xxxxxxxxx',  # Your Twilio number
    to='xxxxxxx'    # Your mobile number
)

print("Message SID:", message.sid)

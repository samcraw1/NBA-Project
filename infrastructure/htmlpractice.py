import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText


SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
SENDER_EMAIL = "your_email@gmail.com"
RECEIVER_EMAIL = "recipient@example.com"

message = MIMEMultipart("alternative")
message["Subject"] = "Welcome"
message["from"] = SENDER_EMAIL
message["to"] = RECEIVER_EMAIL


text_content = "dddddd"



html = """\
<!DOCTYPE html>
<html>
  <body style="font-family: Arial, sans-serif; color: #333; line-height: 1.6;">
    <div style="max-width: 600px; margin: auto; padding: 20px; border: 1px solid #ddd; border-radius: 8px;">
      <h2 style="color: #0056b3;">Welcome!</h2>
      <p>Hi there,</p>
      <p>Thanks for signing up. Click the button below to get started:</p>
      <a href="https://example.com" 
         style="display: inline-block; padding: 10px 20px; background-color: #0056b3; color: #ffffff; text-decoration: none; border-radius: 5px;">
         Get Started
      </a>
    </div>
  </body>
</html>
"""



message.attach(MIMEText(text_content, "plain"))
message.attach(MIMEText(html, "html"))


try:
    with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
        server.starttls()
        server.login(SENDER_EMAIL, os.environ["GMAIL_APP_PASSWORD"])
        server.sendmail(SENDER_EMAIL,RECEIVER_EMAIL, message.as_string())
    print("success")
except Exception as e:
    print("failed")




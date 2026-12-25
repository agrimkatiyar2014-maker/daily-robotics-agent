import json
import os
import re
import urllib.parse
from datetime import datetime, timezone, timedelta
import requests
from google import genai

# 1. Connect to Gemini
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

# 2. Ask the agent to create today's robotics project
prompt = """
You are an expert robotics mentor. Create 1 unique, practical robotics project for today.
Include:
- Project Name & Goal
- Components Needed (ESP32, Arduino, servos, sensors)
- Pin-to-Pin Wiring Guide
- Complete, well-commented C++ / Arduino Code
- A quick tip to expand or customize the build
"""

response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents=prompt,
)

# 3. Extract the Project Name and update status.json for the Virtual Office
match = re.search(r"Project Name:\**\s*\*?([^\n\*]+)", response.text)
project_title = match.group(1).strip() if match else "New Daily Robotics Build"

ist_now = datetime.now(timezone(timedelta(hours=5, minutes=30)))
status_data = {
    "project_title": project_title,
    "updated_at": ist_now.strftime("%d %b %Y, %I:%M %p IST")
}

with open("status.json", "w", encoding="utf-8") as f:
    json.dump(status_data, f, indent=2)

# 4. Build the Resend API URL cleanly and send the email
host = ".".join(["api", "resend", "com"])
resend_url = urllib.parse.urlunparse(("https", host, "/emails", "", "", ""))

res = requests.post(
    resend_url,
    headers={
        "Authorization": f"Bearer {os.environ['RESEND_API_KEY']}",
        "Content-Type": "application/json",
    },
    json={
        "from": "Robotic Agent <onboarding@resend.dev>",
        "to": [os.environ["MY_GMAIL"]],
        "subject": "🤖 Your Daily Robotics Project Idea",
        "text": response.text,
    },
)

print("Email status:", res.status_code, res.text)
print("Virtual office status updated:", status_data)

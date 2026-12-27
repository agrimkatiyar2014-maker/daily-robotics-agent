from datetime import datetime, timedelta, timezone
import json
import os
import re
import urllib.parse
import requests

# 1. Load Keys & Trigger Inputs from GitHub Secrets / Workflow
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"].strip()
RESEND_API_KEY = os.environ["RESEND_API_KEY"].strip()
MY_GMAIL = os.environ["MY_GMAIL"].strip()

user_question = os.environ.get("USER_QUESTION", "").strip()
thread_context = os.environ.get("THREAD_CONTEXT", "").strip()
reply_subject = os.environ.get("REPLY_SUBJECT", "").strip()

# 2. Load Past Project Memory (history.json) so projects never repeat
history_file = "history.json"
if os.path.exists(history_file):
  try:
    with open(history_file, "r", encoding="utf-8") as f:
      past_projects = json.load(f)
  except Exception:
    past_projects = []
else:
  past_projects = []

# 3. Build Prompt (Reply Mode vs. Daily Robotics Architect Mode)
if user_question:
  prompt = f"""
    You are Robotic Agent, a friendly and expert robotics mentor replying to a student's question about a robotics project you previously sent them.

    STUDENT'S QUESTION:
    {user_question}

    ORIGINAL PROJECT EMAIL CONTEXT:
    {thread_context[:12000]}

    Give a clear, friendly, practical answer directly addressing their question about this specific project.
    Format your reply in clean, valid HTML (no ```html fences) using inline CSS with clear headings, bullet points, or updated C++ code blocks if needed.
    """
  email_subject = (
      reply_subject
      if reply_subject.lower().startswith("re:")
      else f"Re: {reply_subject}"
  )
else:
  avoid_list = (
      ", ".join(past_projects[-25:]) if past_projects else "None yet"
  )
  prompt = f"""
    You are an expert robotics architect and mentor. Design 1 unique, practical robotics project for today.
    Do NOT repeat any of these previously built projects: [{avoid_list}]

    Select parts from the COMPLETE range of robotics hardware (not just basic ultrasonic/servo builds):
    - Controllers: ESP32, ESP32-CAM, Arduino Uno/Nano/Mega, Raspberry Pi Pico, STM32
    - Motors & Drivers: DC gear motors, N20 micro metal motors, NEMA 17 stepper motors, A4988/DRV8825 stepper drivers, L298N / TB6612FNG dual H-bridge motor drivers, SG90/MG996R servos, linear actuators, brushless motors + ESC
    - Advanced Sensors: MPU6050 / BNO055 IMU (gyro + accelerometer), VL53L0X / TF-Luna LiDAR, rotary encoders, 5-channel IR line sensor arrays, BME280 environmental sensor, TCS3200 color sensor, ACS712 current sensor, Hall effect sensors, ultrasonic HC-SR04, capacitive touch, joystick modules
    - Vision, Comms, Displays & Power: OV2640 camera, 0.96" I2C OLED display, 16x2 I2C LCD, HC-05 Bluetooth, NRF24L01 wireless transceiver, RFID-RC522, NEO-6M GPS, 5V relay modules, buzzers, LiPo batteries, 18650 cells, LM2596 / MP1584 buck converters, logic level shifters

    Return ONLY clean, valid HTML (no ```html markdown fences). Structure the email in this exact order using clean inline CSS for Gmail:

    <div style="font-family: Arial, sans-serif; color: #1e293b; max-width: 750px; line-height: 1.6;">
      <h2 style="color: #0f172a; border-bottom: 2px solid #3b82f6; padding-bottom: 8px;">Project Name: [Creative Robotics Project Name]</h2>
      <p><strong>Goal:</strong> [Clear 2-sentence explanation of what the robot does]</p>

      <h3 style="color: #1d4ed8; margin-top: 24px;">1. Components List</h3>
      <ul>
        <li><strong>[Quantity]x [Exact Component Name]</strong> — [Role in this robot]</li>
      </ul>

      <h3 style="color: #1d4ed8; margin-top: 24px;">2. Circuit &amp; Component Connection Diagram</h3>
      <p style="font-size: 13px; color: #475569;">How power, drivers, sensors, and controller wire together:</p>
      <pre style="background: #0f172a; color: #38bdf8; padding: 16px; border-radius: 8px; font-family: 'Courier New', monospace; font-size: 13px; line-height: 1.4; overflow-x: auto;">
    [Draw a neat, clear ASCII circuit diagram showing every component block, power rails (Battery/VIN/5V/3.3V/GND), driver connections, and exact GPIO signal lines]
      </pre>

      <h3 style="color: #1d4ed8; margin-top: 24px;">3. Pin-to-Pin Connections Table</h3>
      <table style="width: 100%; border-collapse: collapse; margin-top: 10px; font-size: 14px;">
        <thead>
          <tr style="background-color: #1e293b; color: #ffffff; text-align: left;">
            <th style="padding: 10px; border: 1px solid #cbd5e1;">Component</th>
            <th style="padding: 10px; border: 1px solid #cbd5e1;">Component Pin</th>
            <th style="padding: 10px; border: 1px solid #cbd5e1;">Controller / Driver Pin</th>
            <th style="padding: 10px; border: 1px solid #cbd5e1;">Wire &amp; Notes</th>
          </tr>
        </thead>
        <tbody>
          <!-- Add every single wire connection as a <tr> row with alternating #ffffff and #f8fafc backgrounds and 1px solid #cbd5e1 borders -->
        </tbody>
      </table>

      <h3 style="color: #1d4ed8; margin-top: 24px;">4. Complete C++ / Arduino Code</h3>
      <pre style="background: #f1f5f9; color: #0f172a; padding: 16px; border-radius: 8px; border: 1px solid #cbd5e1; font-family: 'Courier New', monospace; font-size: 13px; line-height: 1.4; overflow-x: auto;">
    [Complete, well-commented, ready-to-upload code]
      </pre>

      <h3 style="color: #1d4ed8; margin-top: 24px;">5. Pro Upgrade Idea</h3>
      <p>[One practical way to expand this build with extra robotics hardware]</p>
    </div>
    """
  email_subject = None

# 4. Call Gemini API cleanly via requests (using separate params dict so URL never breaks)
gemini_host = ".".join(["generativelanguage", "googleapis", "com"])
gemini_url = urllib.parse.urlunparse((
    "https",
    gemini_host,
    "/v1beta/models/gemini-3.5-flash-lite:generateContent",
    "",
    "",
    "",
))

gemini_res = requests.post(
    gemini_url,
    params={"key": GEMINI_API_KEY},
    headers={"Content-Type": "application/json"},
    json={"contents": [{"parts": [{"text": prompt}]}]},
    timeout=60,
)
gemini_res.raise_for_status()
data = gemini_res.json()

raw_text = data["candidates"][0]["content"]["parts"][0]["text"]
html_body = re.sub(r"^```html\s*|\s*```$", "", raw_text.strip())

# 5. Update history.json & status.json on daily/manual runs
if not user_question:
  match = re.search(r"Project Name:\s*([^<]+)", html_body)
  project_title = match.group(1).strip() if match else "New Daily Robotics Build"
  email_subject = f"🤖 [AgentChat] {project_title}"

  if project_title not in past_projects:
    past_projects.append(project_title)
  with open(history_file, "w", encoding="utf-8") as f:
    json.dump(past_projects, f, indent=2)

  ist_now = datetime.now(timezone(timedelta(hours=5, minutes=30)))
  status_data = {
      "project_title": project_title,
      "updated_at": ist_now.strftime("%d %b %Y, %I:%M %p IST"),
  }
  with open("status.json", "w", encoding="utf-8") as f:
    json.dump(status_data, f, indent=2)

# 6. Send Formatted HTML Email via Resend
resend_host = ".".join(["api", "resend", "com"])
resend_url = urllib.parse.urlunparse(("https", resend_host, "/emails", "", "", ""))

res = requests.post(
    resend_url,
    headers={
        "Authorization": f"Bearer {RESEND_API_KEY}",
        "Content-Type": "application/json",
    },
    json={
        "from": "Robotic Agent <onboarding@resend.dev>",
        "to": [MY_GMAIL],
        "reply_to": MY_GMAIL,
        "subject": email_subject,
        "html": html_body,
    },
    timeout=30,
)

print("Email status:", res.status_code, res.text)

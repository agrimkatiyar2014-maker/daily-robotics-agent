import os
import json
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import requests  # Make sure 'requests' is installed in your workflow

HISTORY_FILE = "history.json"
API_KEY = os.environ.get("LLM_API_KEY")  # Works with Gemini or OpenAI-compatible APIs
GMAIL_USER = os.environ.get("GMAIL_USER")
GMAIL_APP_PASSWORD = os.environ.get("GMAIL_APP_PASSWORD")
REPLY_QUESTION = os.environ.get("USER_QUESTION", "")
REPLY_CONTEXT = os.environ.get("USER_CONTEXT", "")

def load_history():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r") as f:
            return json.load(f)
    return []

def save_history(history, title, key_parts):
    history.append({"title": title, "components": key_parts})
    # Keep the last 30 projects so the prompt stays fast and compact
    with open(HISTORY_FILE, "w") as f:
        json.dump(history[-30:], f, indent=2)

def call_llm(prompt):
    # Example using Gemini 2.5 Flash REST API (swap URL/payload if using OpenAI/Groq)
    url = f"https://googleapis.com{API_KEY}"
    headers = {"Content-Type": "application/json"}
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.85}  # Higher creativity for novel designs
    }
    res = requests.post(url, headers=headers, json=payload)
    res.raise_for_status()
    return res.json()["candidates"][0]["content"]["parts"][0]["text"]

def build_prompt(history):
    if REPLY_QUESTION:
        return f"""
You are a Principal Robotics Systems Architect helping a builder refine their custom robot.
### Previous Project Context:
{REPLY_CONTEXT}

### Builder's Question / Request:
{REPLY_QUESTION}

Provide a clear, deeply technical, engineering-grade answer. Verify all voltage rails, communication buses (I2C/SPI/UART/CAN), and GPIO pin assignments so there are zero hardware conflicts.
"""

    past_list = "\n".join([f"- {item['title']} (Used: {', '.join(item['components'])})" for item in history]) or "None yet."

    return f"""
You are a Principal Robotics Systems Architect. Invent a completely original, functional robotics system from scratch.

### STRICT RULES:
1. **No Repeats:** Do NOT reuse any project concept, kinematic style, or primary MCU+sensor pairing from this history list:
{past_list}

2. **Global Component Access:** Select freely from the entire world of robotics hardware—do NOT default to basic beginner kits (like basic Arduino + L298N + HC-SR04) unless strictly optimal. Consider:
   - **Compute:** STM32, Teensy 4.1, RP2040, ESP32-S3, Raspberry Pi 5, Jetson Orin Nano
   - **Actuators:** BLDC gimbal motors (SimpleFOC), Dynamixel smart servos, NEMA steppers (TMC2209), linear actuators, soft pneumatic pumps, omni/mecanum drives
   - **Sensors:** 2D/3D LiDAR, ToF matrices (VL53L5CX), optical flow, load cells (HX711), thermal cameras (MLX90640), mmWave radar, UWB positioning (DW1000), IMUs (BNO085/ICM-42688)
   - **Power & Comms:** LiFePO4, INA219 power monitors, CAN bus (MCP2515), LoRa (SX1276), ESP-NOW, micro-ROS

3. **Hardware Self-Audit (Zero Conflicts Allowed):**
   - Never assign two non-bus signals to the same GPIO pin.
   - Separate 3.3V logic rails, 5V servo/sensor rails, and motor power rails (VM) with a common ground.
   - Verify I2C addresses don't collide and SPI devices have unique Chip Select (CS) pins.

4. **Required Output Format:**
   Start the VERY FIRST LINE with: `TITLE: <Project Name> | PARTS: <MCU>, <Main Actuator>, <Main Sensor>`
   Then provide:
   - **1. Real-World Problem & Kinematic Concept**
   - **2. Bill of Materials (BOM)** (with exact model names & voltage/current ratings)
   - **3. ASCII Wiring & Power Rail Diagram**
   - **4. Verified Pin-to-Pin Connections Table**
   - **5. Complete, Compilable Firmware** (C++/Arduino or MicroPython)
   - **6. Calibration & Failure-Mode Checklist**
"""

def send_email(subject, body):
    msg = MIMEMultipart()
    msg["From"] = GMAIL_USER
    msg["To"] = GMAIL_USER
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))

    with smtplib.SMTP_SSL("https://gmail.com", 465) as server:
        server.login(GMAIL_USER, GMAIL_APP_PASSWORD)
        server.send_message(msg)

if __name__ == "__main__":
    history = load_history()
    prompt = build_prompt(history)
    output = call_llm(prompt)

    if REPLY_QUESTION:
        send_email(f"Re: [AgentChat] Robotics Engineering Reply", output)
    else:
        lines = output.splitlines()
        subject_title = "New Custom Robotics Architecture"
        if lines and lines[0].startswith("TITLE:"):
            header = lines[0].replace("TITLE:", "").strip()
            if "| PARTS:" in header:
                title_part, parts_part = header.split("| PARTS:")
                subject_title = title_part.strip()
                parts_list = [p.strip() for p in parts_part.split(",")]
                save_history(history, subject_title, parts_list)
            output = "\n".join(lines[1:]).strip()

        send_email(f"[AgentChat] {subject_title}", output)

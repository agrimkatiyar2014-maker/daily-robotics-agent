from datetime import datetime, timedelta, timezone
import json
import os
import re
import urllib.parse
import requests

# 1. Load Keys & Trigger Inputs
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"].strip()
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "").strip()
RESEND_API_KEY = os.environ["RESEND_API_KEY"].strip()
MY_GMAIL = os.environ["MY_GMAIL"].strip()

user_question = os.environ.get("USER_QUESTION", "").strip()
thread_context = os.environ.get("THREAD_CONTEXT", "").strip()
reply_subject = os.environ.get("REPLY_SUBJECT", "").strip()

# Helper functions to call Gemini & OpenAI cleanly
def ask_gemini(prompt_text):
    host = ".".join(["generativelanguage", "googleapis", "com"])
    url = urllib.parse.urlunparse(("https", host, "/v1beta/models/gemini-3.5-flash-lite:generateContent", "", "", ""))
    r = requests.post(
        url,
        params={"key": GEMINI_API_KEY},
        headers={"Content-Type": "application/json"},
        json={"contents": [{"parts": [{"text": prompt_text}]}]},
        timeout=60,
    )
    r.raise_for_status()
    return r.json()["candidates"][0]["content"]["parts"][0]["text"]

def ask_openai(prompt_text):
    if not OPENAI_API_KEY:
        return "(OpenAI API key not provided)"
    try:
        host = ".".join(["api", "openai", "com"])
        url = urllib.parse.urlunparse(("https", host, "/v1/chat/completions", "", "", ""))
        r = requests.post(
            url,
            headers={"Authorization": f"Bearer {OPENAI_API_KEY}", "Content-Type": "application/json"},
            json={
                "model": "gpt-4o-mini",
                "messages": [{"role": "user", "content": prompt_text}],
            },
            timeout=45,
        )
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]
    except Exception as e:
        return f"(OpenAI unavailable for this run: {e})"

# 2. Load Past Project Memory
history_file = "history.json"
if os.path.exists(history_file):
    try:
        with open(history_file, "r", encoding="utf-8") as f:
            past_projects = json.load(f)
    except Exception:
        past_projects = []
else:
    past_projects = []

# 3. Run Gemini + OpenAI Duo (Reply Mode vs. Daily Project Mode)
if user_question:
    base_q = f"""
    You are an expert robotics mentor helping a student with a project you previously sent them.
    STUDENT'S QUESTION: {user_question}
    ORIGINAL PROJECT CONTEXT: {thread_context[:10000]}
    Provide a clear, practical, technically accurate answer with wiring or C++ code fixes if needed.
    """
    openai_ans = ask_openai(base_q)

    merge_prompt = f"""
    You are the Lead Robotics Mentor combining insights from Gemini and OpenAI into ONE clear, unified reply to a student's question.

    STUDENT'S QUESTION:
    {user_question}

    ORIGINAL PROJECT CONTEXT:
    {thread_context[:8000]}

    OPENAI'S ANSWER:
    {openai_ans}

    Combine the best, most accurate technical advice from both Gemini and OpenAI into ONE cohesive, easy-to-follow answer (do not repeat yourself). Include a short "AI Duo Consensus" box summarizing what each AI contributed.
    Return ONLY clean, valid HTML (no ```html fences) using inline CSS.
    """
    raw_text = ask_gemini(merge_prompt)
    email_subject = reply_subject if reply_subject.lower().startswith("re:") else f"Re: {reply_subject}"

else:
    avoid_list = ", ".join(past_projects[-25:]) if past_projects else "None yet"
    idea_prompt = f"Suggest 1 unique, advanced robotics build (using controllers, motors/drivers, LiDAR/IMU/encoders/cameras, displays/comms) NOT in this list: [{avoid_list}]. Include key components, clever mechanics, and a pro trick."

    openai_idea = ask_openai(idea_prompt)

    master_prompt = f"""
    You are the Lead Robotics Architect combining ideas from Gemini and OpenAI into ONE ultimate, unified daily robotics project email.
    Do NOT repeat any of these past projects: [{avoid_list}]

    OPENAI'S PROPOSAL:
    {openai_idea}

    Synthesize the strongest hardware design, smartest sensor fusion, and cleanest C++ code from both Gemini and OpenAI into ONE single, complete robotics project.
    Select parts from the COMPLETE range of robotics hardware (ESP32, ESP32-CAM, Arduino, Pico, stepper/DC/servo motors, drivers, LiDAR, IMUs, encoders, OLEDs, comms, buck converters).

    Return ONLY clean, valid HTML (no ```html fences) in this exact structure:
    <div style="font-family: Arial, sans-serif; color: #1e293b; max-width: 750px; line-height: 1.6;">
      <h2 style="color: #0f172a; border-bottom: 2px solid #3b82f6; padding-bottom: 8px;">Project Name: [Creative Unified Project Name]</h2>
      <p><strong>Goal:</strong> [Clear 2-sentence explanation of what the robot does]</p>
      <div style="background: #eff6ff; border-left: 4px solid #2563eb; padding: 10px 14px; margin: 14px 0; font-size: 13px;">
        <strong>Gemini + OpenAI Synthesis:</strong> [2-sentence summary of how ideas from both models were combined into this build]
      </div>

      <h3 style="color: #1d4ed8; margin-top: 24px;">1. Components List</h3>
      <ul>
        <li><strong>[Quantity]x [Exact Component Name]</strong> — [Role in this robot]</li>
      </ul>

      <h3 style="color: #1d4ed8; margin-top: 24px;">2. Circuit &amp; Component Connection Diagram</h3>
      <pre style="background: #0f172a; color: #38bdf8; padding: 16px; border-radius: 8px; font-family: 'Courier New', monospace; font-size: 13px; line-height: 1.4; overflow-x: auto;">
    [Neat, clear ASCII circuit diagram showing every component block, power rails, drivers, and GPIO pins]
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
          <!-- Every wire connection as a <tr> row with 1px solid #cbd5e1 borders -->
        </tbody>
      </table>

      <h3 style="color: #1d4ed8; margin-top: 24px;">4. Complete C++ / Arduino Code</h3>
      <pre style="background: #f1f5f9; color: #0f172a; padding: 16px; border-radius: 8px; border: 1px solid #cbd5e1; font-family: 'Courier New', monospace; font-size: 13px; line-height: 1.4; overflow-x: auto;">
    [Complete, well-commented, ready-to-upload code]
      </pre>

      <h3 style="color: #1d4ed8; margin-top: 24px;">5. Pro Upgrade Idea</h3>
      <p>[One practical way to expand this build]</p>
    </div>
    """
    raw_text = ask_gemini(master_prompt)
    email_subject = None

html_body = re.sub(r"^```html\s*|\s*```$", "", raw_text.strip())

# 4. Update history.json & status.json on daily/manual runs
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

# 5. Send Single Combined HTML Email via Resend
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

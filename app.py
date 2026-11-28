import os
from flask import Flask, request, jsonify, render_template_string

app = Flask(__name__)

# Built-in offline farming knowledge base so the prototype works out-of-the-box without API keys
FARMING_KNOWLEDGE = [
    {
        "keywords": ["paddy", "rice", "water", "irrigation"],
        "crop": "Paddy (Rice)",
        "advice": (
            "Maintain 2 to 5 cm of standing water during the transplanting and tillering stages. "
            "Drain excess water 10 to 15 days before harvesting to help grains mature evenly."
        ),
        "tip": "Avoid continuous deep flooding during early growth to encourage strong root development."
    },
    {
        "keywords": ["tomato", "leaf", "curl", "pest", "yellow", "blight"],
        "crop": "Tomato",
        "advice": (
            "Yellowing or curling leaves often indicate whitefly-transmitted leaf curl virus or early blight. "
            "Remove infected leaves immediately, use yellow sticky traps, and spray neem oil (3 ml per liter of water)."
        ),
        "tip": "Water at the base of the plant rather than overhead to reduce fungal spread."
    },
    {
        "keywords": ["wheat", "fertilizer", "urea", "npk", "nitrogen"],
        "crop": "Wheat",
        "advice": (
            "Apply recommended NPK (120:60:40 kg/ha). Split nitrogen into three doses: half at sowing, "
            "one-fourth at first irrigation (CRI stage, 21 days), and one-fourth at second irrigation."
        ),
        "tip": "Always irrigate lightly right after top-dressing urea to prevent nitrogen loss."
    },
    {
        "keywords": ["soil", "ph", "testing", "compost", "organic"],
        "crop": "General Soil Health",
        "advice": (
            "Collect soil samples from 6 inches deep across 5 spots in your field before sowing. "
            "Ideal soil pH for most crops is 6.5 to 7.5. Add well-decomposed farmyard manure (FYM) to boost organic carbon."
        ),
        "tip": "Use your local Soil Health Card recommendations to save up to 20% on fertilizer costs."
    },
    {
        "keywords": ["mandi", "price", "market", "sell", "rate"],
        "crop": "Market & Mandi Guidance",
        "advice": (
            "Check e-NAM or local APMC mandi arrivals early in the morning before transporting produce. "
            "Grade and dry grains to below 12% moisture to fetch Grade-A mandi rates."
        ),
        "tip": "Storing produce in clean, moisture-proof bags prevents post-harvest weight loss."
    }
]

HTML_PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Kisan Voice — Farming Voice Assistant</title>
  <style>
    :root {
      --green-dark: #1b4332;
      --green-mid: #2d6a4f;
      --green-light: #d8f3dc;
      --amber: #d97706;
      --bg: #f4f7f5;
      --card: #ffffff;
      --text: #1f2937;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; font-family: system-ui, -apple-system, sans-serif; }
    body { background: var(--bg); color: var(--text); padding: 24px 16px; }
    .container { max-width: 760px; margin: 0 auto; }
    header {
      background: linear-gradient(135deg, var(--green-dark), var(--green-mid));
      color: white;
      padding: 24px;
      border-radius: 16px;
      margin-bottom: 20px;
      box-shadow: 0 6px 18px rgba(27, 67, 50, 0.15);
    }
    header h1 { font-size: 1.75rem; margin-bottom: 6px; }
    header p { opacity: 0.92; font-size: 0.98rem; }
    .badge {
      display: inline-block;
      margin-top: 10px;
      background: rgba(255, 255, 255, 0.18);
      padding: 4px 12px;
      border-radius: 999px;
      font-size: 0.82rem;
    }
    .card {
      background: var(--card);
      border-radius: 16px;
      padding: 22px;
      margin-bottom: 18px;
      box-shadow: 0 2px 10px rgba(0, 0, 0, 0.05);
    }
    .controls { display: flex; gap: 10px; flex-wrap: wrap; margin-bottom: 14px; align-items: center; }
    select, input[type="text"] {
      padding: 12px 14px;
      border: 1.5px solid #d1d5db;
      border-radius: 10px;
      font-size: 1rem;
    }
    input[type="text"] { flex: 1; min-width: 220px; }
    button {
      padding: 12px 18px;
      border: none;
      border-radius: 10px;
      font-size: 0.98rem;
      font-weight: 600;
      cursor: pointer;
      transition: transform 0.1s ease, opacity 0.15s ease;
    }
    button:active { transform: scale(0.98); }
    .btn-voice { background: #dc2626; color: white; }
    .btn-voice.listening { background: #991b1b; animation: pulse 1.2s infinite; }
    .btn-ask { background: var(--green-mid); color: white; }
    .btn-speak { background: #0284c7; color: white; margin-top: 12px; }
    @keyframes pulse { 0% { opacity: 1; } 50% { opacity: 0.65; } 100% { opacity: 1; } }
    .chips { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 10px; }
    .chip {
      background: var(--green-light);
      color: var(--green-dark);
      padding: 6px 12px;
      border-radius: 999px;
      font-size: 0.85rem;
      cursor: pointer;
      border: 1px solid #b7e4c7;
    }
    .status { font-size: 0.88rem; color: #4b5563; margin-top: 8px; min-height: 20px; }
    .result-box {
      border-left: 5px solid var(--green-mid);
      background: #f9fafb;
      padding: 16px;
      border-radius: 10px;
      margin-top: 12px;
    }
    .result-box h3 { color: var(--green-dark); margin-bottom: 8px; }
    .tip-box {
      margin-top: 10px;
      padding: 10px 12px;
      background: #fef3c7;
      border-radius: 8px;
      color: #92400e;
      font-size: 0.92rem;
    }
    .key-warning {
      margin-top: 10px;
      padding: 8px 12px;
      background: #fee2e2;
      color: #991b1b;
      border-radius: 8px;
      font-size: 0.86rem;
    }
  </style>
</head>
<body>
  <div class="container">
    <header>
      <h1>🌾 Kisan Voice</h1>
      <p>Voice-first farming assistant for crop care, irrigation, soil health, and mandi guidance.</p>
      <span class="badge">Prototype Mode • Offline Advisory + Browser Speech Ready</span>
    </header>

    <div class="card">
      <div class="controls">
        <select id="language">
          <option value="en-IN">English (India)</option>
          <option value="hi-IN">Hindi (हिन्दी)</option>
          <option value="kn-IN">Kannada (ಕನ್ನಡ)</option>
        </select>
        <select id="mode">
          <option value="offline">Built-in Crop Advisor (No Key Needed)</option>
          <option value="cloud_ai">Cloud AI Whisper/LLM Mode</option>
        </select>
      </div>

      <div class="controls">
        <button id="micBtn" class="btn-voice" onclick="startVoice()">🎙️ Speak Question</button>
        <input id="questionInput" type="text" placeholder="Ask about paddy water, tomato leaf curl, wheat fertilizer..." />
        <button class="btn-ask" onclick="askAssistant()">Ask</button>
      </div>

      <div class="status" id="statusText">Click the mic to speak or pick a sample question below:</div>

      <div class="chips">
        <span class="chip" onclick="setSample('How much water does paddy need?')">💧 Paddy irrigation</span>
        <span class="chip" onclick="setSample('Tomato leaves are curling and turning yellow')">🍅 Tomato leaf curl</span>
        <span class="chip" onclick="setSample('How much urea and NPK fertilizer for wheat?')">🌱 Wheat fertilizer</span>
        <span class="chip" onclick="setSample('How to check mandi market price before selling?')">🏪 Mandi rates</span>
      </div>
    </div>

    <div class="card" id="responseCard" style="display:none;">
      <div class="result-box">
        <h3 id="cropTitle">Advisory</h3>
        <p id="adviceText"></p>
        <div class="tip-box" id="tipText"></div>
        <div class="key-warning" id="keyNotice" style="display:none;"></div>
      </div>
      <button class="btn-speak" onclick="readAloud()">🔊 Listen to Answer</button>
    </div>
  </div>

  <script>
    let latestAnswer = "";

    function setSample(text) {
      document.getElementById("questionInput").value = text;
      askAssistant();
    }

    function startVoice() {
      const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
      const status = document.getElementById("statusText");
      const micBtn = document.getElementById("micBtn");

      if (!SpeechRecognition) {
        status.textContent = "Browser speech input is not supported here—please type your question or click a sample chip.";
        return;
      }

      const recognition = new SpeechRecognition();
      recognition.lang = document.getElementById("language").value;
      recognition.interimResults = false;

      micBtn.classList.add("listening");
      status.textContent = "Listening... speak your farming question now.";

      recognition.onresult = (event) => {
        const transcript = event.results[0][0].transcript;
        document.getElementById("questionInput").value = transcript;
        status.textContent = "Heard: " + transcript;
        askAssistant();
      };

      recognition.onerror = (event) => {
        status.textContent = "Mic notice (" + event.error + "). You can type your question directly.";
      };

      recognition.onend = () => {
        micBtn.classList.remove("listening");
      };

      recognition.start();
    }

    async function askAssistant() {
      const question = document.getElementById("questionInput").value.trim();
      const mode = document.getElementById("mode").value;
      const language = document.getElementById("language").value;
      const status = document.getElementById("statusText");

      if (!question) {
        status.textContent = "Please speak or type a farming question first.";
        return;
      }

      status.textContent = "Processing your farming query...";

      const res = await fetch("/api/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question, mode, language })
      });
      const data = await res.json();

      document.getElementById("responseCard").style.display = "block";
      document.getElementById("cropTitle").textContent = data.crop;
      document.getElementById("adviceText").textContent = data.advice;
      document.getElementById("tipText").textContent = "Field Tip: " + data.tip;

      const keyNotice = document.getElementById("keyNotice");
      if (data.key_status) {
        keyNotice.style.display = "block";
        keyNotice.textContent = data.key_status;
      } else {
        keyNotice.style.display = "none";
      }

      latestAnswer = data.advice + ". " + data.tip;
      status.textContent = "Done.";
    }

    function readAloud() {
      if (!latestAnswer || !("speechSynthesis" in window)) return;
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(latestAnswer);
      utterance.lang = document.getElementById("language").value;
      window.speechSynthesis.speak(utterance);
    }
  </script>
</body>
</html>
"""


def find_best_advice(query: str) -> dict:
    q_lower = query.lower()
    best_match = None
    best_score = 0

    for entry in FARMING_KNOWLEDGE:
        score = sum(1 for kw in entry["keywords"] if kw in q_lower)
        if score > best_score:
            best_score = score
            best_match = entry

    if best_match:
        return {
            "crop": best_match["crop"],
            "advice": best_match["advice"],
            "tip": best_match["tip"],
        }

    return {
        "crop": "General Farming Advisory",
        "advice": (
            f"For your query '{query}': inspect crop leaves for early pest signs, ensure proper drainage, "
            "and avoid over-applying nitrogen fertilizer during humid weather."
        ),
        "tip": "Try asking about paddy water, tomato leaf curl, wheat fertilizer, soil testing, or mandi prices."
    }


@app.route("/")
def home():
    return render_template_string(HTML_PAGE)


@app.route("/health")
def health():
    return jsonify({"status": "ok", "app": "Kisan Voice"})


@app.route("/api/ask", methods=["POST"])
def ask():
    payload = request.get_json(silent=True) or {}
    question = str(payload.get("question", "")).strip()
    mode = str(payload.get("mode", "offline")).strip()

    if not question:
        return jsonify({"error": "Question is required"}), 400

    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    result = find_best_advice(question)

    if mode == "cloud_ai" and not api_key:
        result["key_status"] = "key not set — OPENAI_API_KEY is not configured; showing built-in offline advisory."
    else:
        result["key_status"] = ""

    return jsonify(result)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 3000))
    app.run(host="0.0.0.0", port=port)
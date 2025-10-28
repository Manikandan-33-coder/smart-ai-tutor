import React, { useState, useEffect, useRef } from "react";

/*
  AI Mascot Tutor:
  - Uses Web Speech API for Speech-to-Text
  - Sends each question independently to backend /chat
  - Receives {text, emotion}
  - Uses browser SpeechSynthesis for TTS
*/

const BACKEND_URL = "http://127.0.0.1:8000"; // ✅ backend port

function MascotSVG({ emotion, speaking }) {
  const mouthY = speaking ? 30 : 36;
  const eyeColor =
    emotion === "happy"
      ? "#2e8b57"
      : emotion === "sad"
      ? "#1f4e79"
      : "#333";
  const brow = emotion === "thinking" ? -6 : 0;

  return (
    <svg width="220" height="220" viewBox="0 0 200 200">
      <circle
        cx="90"
        cy="90"
        r="70"
        fill="#ffefcc"
        stroke="#e6c77a"
        strokeWidth="2"
      />
      {/* Eyes */}
      <circle cx="60" cy={70 + brow} r="8" fill={eyeColor} />
      <circle cx="120" cy={70 + brow} r="8" fill={eyeColor} />
      {/* Mouth */}
      <ellipse
        cx="90"
        cy={mouthY + 50}
        rx="28"
        ry={speaking ? 14 : 8}
        fill="#552a2a"
      />
      {/* Blush */}
      {emotion === "happy" && (
        <>
          <circle cx="45" cy="95" r="8" fill="#ffd0cb" opacity="0.9" />
          <circle cx="135" cy="95" r="8" fill="#ffd0cb" opacity="0.9" />
        </>
      )}
    </svg>
  );
}

export default function App() {
  const [listening, setListening] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [emotion, setEmotion] = useState("neutral");
  const [responseText, setResponseText] = useState("");
  const [queryText, setQueryText] = useState("");
  const [messages, setMessages] = useState([]); // just for display
  const recognitionRef = useRef(null);

  // -------------------- Speech Recognition --------------------
  useEffect(() => {
    const SpeechRecognition =
      window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      console.warn("SpeechRecognition not supported in this browser.");
      recognitionRef.current = null;
      return;
    }

    const recog = new SpeechRecognition();
    recog.lang = "en-US";
    recog.interimResults = false;
    recog.maxAlternatives = 1;

    recog.onresult = (event) => {
      const text = event.results[0][0].transcript;
      handleSendQuery(text);
    };
    recog.onend = () => setListening(false);
    recog.onerror = (e) => {
      console.error("Speech recognition error:", e);
      setListening(false);
    };

    recognitionRef.current = recog;
  }, []);

  function startListening() {
    if (!recognitionRef.current)
      return alert("SpeechRecognition not supported in your browser.");
    recognitionRef.current.start();
    setListening(true);
  }

  function stopListening() {
    if (recognitionRef.current) recognitionRef.current.stop();
    setListening(false);
  }

  // -------------------- Chat Send --------------------
  async function handleSendQuery(q) {
    if (!q.trim()) return;
    setResponseText("...thinking");
    setEmotion("thinking");

    // ✅ Each question is sent independently (no chat history)
    const singleMessage = [{ role: "user", content: q }];
    setMessages((prev) => [...prev, { role: "user", content: q }]);

    try {
      const resp = await fetch(`${BACKEND_URL}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ messages: singleMessage, top_k: 3 }),
      });
      const data = await resp.json();
      const text = data.text || "Sorry, I couldn't find an answer.";
      const emo = data.emotion || "neutral";

      setMessages((prev) => [...prev, { role: "assistant", content: text }]);
      setResponseText(text);
      setEmotion(emo);
      speakText(text);
    } catch (e) {
      console.error("Error contacting backend:", e);
      setResponseText("Error contacting backend.");
      setEmotion("sad");
    }
  }

  // -------------------- Speech Synthesis --------------------
  function speakText(text) {
    if (!("speechSynthesis" in window)) return;
    const utter = new SpeechSynthesisUtterance(text);
    utter.lang = "en-US";
    utter.rate = 1;
    utter.onstart = () => setSpeaking(true);
    utter.onend = () => {
      setSpeaking(false);
      setEmotion("neutral");
    };
    speechSynthesis.cancel();
    speechSynthesis.speak(utter);
  }

  async function onSendClick() {
    if (!queryText.trim()) return;
    handleSendQuery(queryText);
    setQueryText("");
  }

  // -------------------- UI --------------------
  return (
    <div style={styles.container}>
      <h1 style={{ textAlign: "center" }}>AI Mascot Tutor</h1>

      <div style={styles.main}>
        {/* Left side (Mascot) */}
        <div style={styles.left}>
          <MascotSVG emotion={emotion} speaking={speaking} />
          <button
            onMouseDown={startListening}
            onMouseUp={stopListening}
            style={styles.micBtn}
          >
            {listening ? "Listening... (release)" : "Hold to Speak"}
          </button>
        </div>

        {/* Right side (Chat) */}
        <div style={styles.right}>
          <div style={styles.card}>
            <h3>Chat History</h3>
            <div style={styles.box}>
              {messages.length === 0 ? (
                <i>No messages yet</i>
              ) : (
                messages.map((m, i) => (
                  <div key={i}>
                    <b>{m.role}:</b> {m.content}
                  </div>
                ))
              )}
            </div>
          </div>

          <div style={styles.card}>
            <h3>Response</h3>
            <div style={styles.box}>{responseText}</div>
            <div style={{ marginTop: 8 }}>
              <strong>Emotion:</strong> {emotion}
            </div>
          </div>

          <div style={{ marginTop: 12 }}>
            <input
              style={styles.input}
              value={queryText}
              onChange={(e) => setQueryText(e.target.value)}
              placeholder="Type a question and press Send"
            />
            <button style={styles.sendBtn} onClick={onSendClick}>
              Send
            </button>
          </div>
        </div>
      </div>

      <div
        style={{
          fontSize: 12,
          opacity: 0.7,
          marginTop: 12,
          textAlign: "center",
        }}
      >
        Backend running at {BACKEND_URL}
      </div>
    </div>
  );
}

const styles = {
  container: { padding: 20, fontFamily: "Arial, sans-serif" },
  main: { display: "flex", gap: 20 },
  left: { flex: 1, textAlign: "center" },
  right: { flex: 1.5 },
  card: {
    marginBottom: 12,
    padding: 12,
    borderRadius: 8,
    border: "1px solid #ddd",
    background: "#fff",
  },
  box: {
    minHeight: 60,
    padding: 8,
    borderRadius: 6,
    border: "1px solid #eee",
    background: "#f9f9f9",
  },
  micBtn: {
    padding: "10px 18px",
    borderRadius: 8,
    background: "#4a90e2",
    color: "#fff",
    border: "none",
    cursor: "pointer",
  },
  input: {
    padding: 8,
    width: "70%",
    marginRight: 8,
    borderRadius: 6,
    border: "1px solid #ccc",
  },
  sendBtn: {
    padding: "8px 12px",
    borderRadius: 6,
    background: "#2ecc71",
    color: "#fff",
    border: "none",
    cursor: "pointer",
  },
};

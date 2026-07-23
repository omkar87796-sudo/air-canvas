# ✍️ Air Canvas Pro

Draw in the air with your finger — AI-powered gesture canvas.

**Live demo:** [your-app.onrender.com](https://your-app.onrender.com)

Built by **Omkar Pawar** | Python · Flask · MediaPipe · OpenCV · WebRTC (browser-side)

---

## How it works

```
Browser webcam → sends JPEG frames to Flask (Render)
Flask + MediaPipe → detects hand landmarks → returns JSON
Browser → draws strokes, skeleton, UI on HTML5 Canvas
```

No Streamlit. No UI framework. Pure HTML/CSS/JS frontend + Flask backend.

## Deploy on Render (free)

1. Fork this repo
2. Go to [render.com](https://render.com) → New → Web Service
3. Connect your GitHub repo
4. Settings:
   - **Build:** `pip install -r requirements.txt`
   - **Start:** `gunicorn server:app --workers 2 --bind 0.0.0.0:$PORT --timeout 120`
   - **Python version:** 3.11
5. Deploy → get your live URL

## Run locally

```bash
pip install -r requirements.txt
python server.py
# Open http://localhost:5000
```

## Gestures

| Gesture | Action |
|---|---|
| ☝️ Index finger | Draw |
| ✌️ Index + Middle | Hover / Pause |
| ✊ Fist | Erase |
| 🖐 5 fingers | Toolbar |
| 👍 Thumb | Undo |
| 3 fingers | Clear |

## Keyboard

`Z` undo · `C` clear · `S` save PNG · `G` guide · `N` shape snap · `I` immersive mode

# ai/interview_server.py
from flask import Flask, render_template_string
from dotenv import load_dotenv
import os, webbrowser, threading

load_dotenv()
app = Flask(__name__)

@app.route("/")
def interview():
    with open("ai/robot_interview.html", "r", encoding="utf-8") as f:
        html = f.read()
    groq_key = os.getenv("GROQ_API_KEY", "")
    html = html.replace("__GROQ_API_KEY__", groq_key)
    return html

def open_browser():
    webbrowser.open("http://localhost:5050")

if __name__ == "__main__":
    threading.Timer(1.5, open_browser).start()
    print("Opening interview at http://localhost:5050")
    app.run(port=5050, debug=False)
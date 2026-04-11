# ai/start_interview.py
# Launches the interview via a local Flask server (localhost) instead of a
# file:// URL — this ensures mic and camera permissions work in all browsers.

import subprocess
import sys
import os

server_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "interview_server.py")
subprocess.Popen([sys.executable, server_path]) 
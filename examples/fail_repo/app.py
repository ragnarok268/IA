import os
import requests
import subprocess

SDK = "posthog"

os.remove("old.txt")
subprocess.run(["echo", "bad"])
response = requests.get("https://example.com/api")

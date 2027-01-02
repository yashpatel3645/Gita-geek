"""Before the first post: names of the Meta accounts, and a 2 second PRIVATE upload to see which channel the key is for."""
import os, subprocess, upload

os.environ["YT_PRIVACY"] = "private"

upload.check_meta()
print("META OK")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=black:s=1080x1920:d=2", "-pix_fmt",
                "yuv420p", "t.mp4"], check=True)
upload.THUMB = "none"
ep = {"lang": "en", "title": "Test upload, safe to delete", "description": "Private test.", "hashtags": ["#Shorts"], "tags": []}
print("YOUTUBE", upload.youtube(ep, open("t.mp4", "rb").read()))

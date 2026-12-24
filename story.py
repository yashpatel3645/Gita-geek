"""Make out/story.mp4 (Instagram/Facebook story) from out/video.mp4 by adding the banners."""
import subprocess

subprocess.run([
    "ffmpeg", "-v", "error", "-y", "-i", "out/video.mp4", "-i", "art/story_banner.png",
    "-filter_complex", "[0:v][1:v]overlay=0:0,format=yuv420p", "-t", "59",
    "-r", "24", "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-g", "48", "-flags", "+cgop",
    "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", "out/story.mp4",
], check=True)

import os
import subprocess
import sys
from datetime import datetime
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

CHANNEL_HANDLE = "Grand Line Hub"
OUTPUT_MP4 = "daily_short.mp4"


def pick_topic() -> tuple[str, list[str]]:
    day = datetime.now().strftime("%Y-%m-%d")
    title = f"Grand Line Hub Daily Breakdown ({day}) #Shorts"
    lines = [
        "GRAND LINE HUB",
        f"Daily Short - {day}",
        "1. Manga & Chapter Highlights",
        "2. Top Character Rankings",
        "3. Gameplay & Lore Notes",
    ]
    return title, lines


def render_short(lines: list[str], output_path: str) -> None:
    escaped = [
        line.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
        for line in lines
    ]
    drawtext = (
        f"drawtext=text='{escaped[0]}':fontcolor=white:fontsize=68:x=(w-text_w)/2:y=320,"
        f"drawtext=text='{escaped[1]}':fontcolor=gold:fontsize=42:x=(w-text_w)/2:y=430,"
        f"drawtext=text='{escaped[2]}':fontcolor=white:fontsize=44:x=90:y=720,"
        f"drawtext=text='{escaped[3]}':fontcolor=white:fontsize=44:x=90:y=830,"
        f"drawtext=text='{escaped[4]}':fontcolor=white:fontsize=44:x=90:y=940"
    )
    cmd = [
        "ffmpeg",
        "-y",
        "-f", "lavfi",
        "-i", "color=c=#0f172a:s=1080x1920:d=15",
        "-f", "lavfi",
        "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
        "-shortest",
        "-vf", drawtext,
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "128k",
        output_path,
    ]
    subprocess.run(cmd, check=True)


def upload_youtube(title: str, file_path: str) -> str:
    creds = Credentials(
        token=None,
        refresh_token=os.environ["YT_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["YT_CLIENT_ID"],
        client_secret=os.environ["YT_CLIENT_SECRET"],
        scopes=["https://www.googleapis.com/auth/youtube.upload"],
    )
    youtube = build("youtube", "v3", credentials=creds)
    body = {
        "snippet": {
            "title": title[:100],
            "description": (
                f"Automated daily Short for {CHANNEL_HANDLE}.\n"
                "Review in YouTube Studio before publishing."
            ),
            "categoryId": "20",  # Gaming (change to "24" for Entertainment if preferred)
        },
        "status": {
            "privacyStatus": "private",
            "selfDeclaredMadeForKids": False,
        },
    }
    media = MediaFileUpload(file_path, mimetype="video/mp4", resumable=True)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    response = None
    while response is None:
        _, response = request.next_chunk()
    return response["id"]


def main() -> None:
    title, lines = pick_topic()
    render_short(lines, OUTPUT_MP4)
    video_id = upload_youtube(title, OUTPUT_MP4)
    print(f"Uploaded video ID: {video_id}")
    print(f"Watch URL: https://www.youtube.com/watch?v={video_id}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

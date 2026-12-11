import argparse
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from imageio_ffmpeg import get_ffmpeg_exe


MEDIA_DIR = Path(__file__).resolve().parent / "media"


def timestamp(value):
    match = re.fullmatch(r"([0-9]{2}):([0-5][0-9]):([0-5][0-9])", value)
    if match is None:
        raise argparse.ArgumentTypeError("Zeitangabe im Format hh:mm:ss erwartet.")
    hours, minutes, seconds = map(int, match.groups())
    return hours * 3600 + minutes * 60 + seconds


def video_name(value):
    if not value.strip() or value in {".", ".."} or any(
        char in value for char in '/\\:'
    ):
        raise argparse.ArgumentTypeError("Bitte einen Dateinamen ohne Pfad angeben.")
    return value


def main():
    parser = argparse.ArgumentParser(description="Schneidet MP4- und MOV-Videos und exportiert als MP4.")
    parser.add_argument("filename", type=video_name)
    parser.add_argument("startpoint", type=timestamp, metavar="hh:mm:ss")
    parser.add_argument("endpoint", type=timestamp, metavar="hh:mm:ss")
    parser.add_argument("targetname", type=video_name)
    args = parser.parse_args()

    if not args.filename.lower().endswith((".mp4", ".mov")):
        args.filename += ".mp4"
    if not args.targetname.lower().endswith(".mp4"):
        args.targetname += ".mp4"
    source = MEDIA_DIR / args.filename
    target = MEDIA_DIR / args.targetname
    if args.endpoint <= args.startpoint:
        parser.error("Die Endzeit muss nach der Startzeit liegen.")
    if not source.is_file():
        parser.error(f"Eingabedatei fehlt: {source}")
    if target.exists():
        parser.error(f"Zieldatei existiert bereits: {target}")

    try:
        with TemporaryDirectory(dir=MEDIA_DIR) as temporary_dir:
            output = Path(temporary_dir) / "snippet.mp4"
            command = [
                get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-nostdin",
                "-ss", str(args.startpoint), "-i", str(source),
                "-t", str(args.endpoint - args.startpoint),
                "-map", "0:V:0", "-map", "0:a?",
                "-c:v", "libx264", "-c:a", "aac",
                "-movflags", "+faststart", "-abort_on", "empty_output",
                str(output),
            ]
            subprocess.run(command, check=True)
            output.rename(target)
    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Zuschnitt fehlgeschlagen: {error}\n")

    print(f"Gespeichert: {target}")


if __name__ == "__main__":
    main()

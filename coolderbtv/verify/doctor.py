from pathlib import Path
import json
import urllib.request

from coolderbtv.config import load_config, project_root


def check_url(url, timeout=5):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            return 200 <= response.status < 400
    except Exception:
        return False


def run_doctor():
    cfg = load_config()

    output = project_root() / cfg.get("output_dir", "output")
    report = output / "build_report.json"

    dvr = cfg.get("channels_dvr", {})
    dvr_url = f"http://{dvr.get('host','127.0.0.1')}:{dvr.get('port',8089)}"

    checks = [
        ("Channels DVR reachable", check_url(dvr_url)),
        ("Split playlists present", any(output.glob("CoolDerb_Master_Part*.m3u"))),
        ("Build report present", report.exists()),
    ]

    print("CoolDerbTV Doctor")
    print("=================")

    for label, status in checks:
        print(f"{'✓' if status else '✗'} {label}")

    if report.exists():
        data = json.loads(report.read_text())
        print()
        print(f"Master Channels : {data.get('master_channels',0)}")
        print(f"Playlist Parts  : {len(data.get('playlist_parts',[]))}")

    healthy = all(status for _, status in checks)

    print()
    if healthy:
        print("System Healthy")
        return 0
    else:
        print("Attention Required")
        return 1

import argparse,json
from coolderbtv import __version__
from coolderbtv.builder import build
from coolderbtv.verify.doctor import run_doctor
from coolderbtv.dashboard.server import serve
def main():
    p=argparse.ArgumentParser(prog="coolderbtv"); sub=p.add_subparsers(dest="command",required=True); b=sub.add_parser("build"); b.add_argument("--config"); sub.add_parser("doctor"); sub.add_parser("dashboard"); sub.add_parser("version"); a=p.parse_args()
    if a.command=="build":print(json.dumps(build(a.config),indent=2))
    elif a.command=="doctor":raise SystemExit(run_doctor())
    elif a.command=="dashboard":serve()
    else:print(__version__)

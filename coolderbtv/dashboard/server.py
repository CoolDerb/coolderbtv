import http.server,socketserver,os
from coolderbtv.config import load_config,project_root
def serve():
    cfg=load_config(); port=int(cfg.get("server",{}).get("port",8188)); os.chdir(project_root())
    print(f"Dashboard: http://0.0.0.0:{port}/output/build_report.html")
    with socketserver.TCPServer(("",port),http.server.SimpleHTTPRequestHandler) as s:s.serve_forever()

import argparse
import os
import socket
import threading
import time
import webbrowser
import uvicorn
from openpresence.app import app

def main():
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8765);p.add_argument('--no-browser',action='store_true');args=p.parse_args()
    with socket.socket() as sock:
        try:sock.bind(('127.0.0.1',args.port))
        except OSError:raise SystemExit('OpenPresence port is busy. Close the existing instance or use --port 8766.')
    server=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=args.port,access_log=False))
    if not args.no_browser:
        def launch():
            for _ in range(200):
                if server.started:
                    webbrowser.open(f'http://127.0.0.1:{args.port}');return
                if server.should_exit:return
                time.sleep(.05)
        threading.Thread(target=launch,daemon=True).start()
    server.run()

if __name__=='__main__':main()

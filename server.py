import argparse
import socket
import threading
import webbrowser

import uvicorn

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--lan", action="store_true")
    parser.add_argument("--port", type=int, default=3000)
    parser.add_argument("--open", action="store_true")
    args = parser.parse_args()
    url = f"http://127.0.0.1:{args.port}"
    print(
        "Faculty dashboard:",
        url,
        "• Device Registration → Generate code → approve each PC",
        flush=True,
    )
    if args.lan:
        print(
            "Private LAN only. Choose the Wi-Fi IP:",
            [
                f"http://{ip}:{args.port}"
                for ip in socket.gethostbyname_ex(socket.gethostname())[2]
            ],
            flush=True,
        )
    if args.open:
        threading.Timer(2, lambda: webbrowser.open(url)).start()
    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0" if args.lan else "127.0.0.1",
        port=args.port,
        access_log=False,
    )

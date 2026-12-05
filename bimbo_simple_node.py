# Bimbo Chain - Simple Community Node (Max 10,000 Blocks + Stratum Relay)
import os
import json
import time
import threading
import socket
import requests
from flask import Flask, jsonify

MAIN_SEED_NODE = "https://bimbochain.com"
MAIN_RPC_HOST = "bimborpc.com"
MAIN_RPC_PORT = 50002
LOCAL_WEB_PORT = 15497
LOCAL_RPC_PORT = 50002
LOCAL_BLOCKS_FILE = "user_node_blocks.json"

app = Flask(__name__)
LOCAL_BLOCKS = []
NETWORK_STATS = {}
KNOWN_PEERS = []
NODE_LOCK = threading.Lock()

def sync_with_network():
    global LOCAL_BLOCKS, NETWORK_STATS, KNOWN_PEERS
    if os.path.exists(LOCAL_BLOCKS_FILE):
        try:
            with open(LOCAL_BLOCKS_FILE, "r", encoding="utf-8") as f:
                LOCAL_BLOCKS = json.load(f)
        except Exception:
            LOCAL_BLOCKS = []

    while True:
        seeds = [MAIN_SEED_NODE] + [p.get("http_url") for p in KNOWN_PEERS if p.get("http_url")]
        for seed in seeds:
            try:
                rs = requests.get(f"{seed}/api/stats", timeout=6)
                if rs.status_code == 200:
                    NETWORK_STATS = rs.json()

                rp = requests.get(f"{seed}/api/peers", timeout=6)
                if rp.status_code == 200:
                    KNOWN_PEERS = rp.json().get("peers", [])

                rb = requests.get(f"{seed}/api/latest-blocks", timeout=6)
                if rb.status_code == 200:
                    with NODE_LOCK:
                        known = {b["height"] for b in LOCAL_BLOCKS}
                        for b in reversed(rb.json()):
                            if b["height"] not in known:
                                LOCAL_BLOCKS.append(b)
                        LOCAL_BLOCKS.sort(key=lambda x: x["height"])
                        if len(LOCAL_BLOCKS) > 10000:
                            LOCAL_BLOCKS = LOCAL_BLOCKS[-10000:]
                        with open(LOCAL_BLOCKS_FILE, "w", encoding="utf-8") as f:
                            json.dump(LOCAL_BLOCKS, f)
                    break
            except Exception:
                continue
        time.sleep(3.0)

def handle_stratum_client(conn):
    conn.settimeout(15.0)
    try:
        data = conn.recv(4096)
        if not data:
            return
        targets = [(MAIN_RPC_HOST, MAIN_RPC_PORT)] + [
            (p["rpc_host"], int(p.get("rpc_port", 50002)))
            for p in KNOWN_PEERS if p.get("role") == "supernode"
        ]
        for host, port in targets:
            try:
                with socket.create_connection((host, port), timeout=5) as remote:
                    remote.sendall(data)
                    resp = remote.recv(8192)
                    if resp:
                        conn.sendall(resp)
                        return
            except Exception:
                continue
    except Exception:
        pass
    finally:
        conn.close()

def user_stratum_relay():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", LOCAL_RPC_PORT))
    srv.listen(20)
    while True:
        conn, _ = srv.accept()
        threading.Thread(target=handle_stratum_client, args=(conn,), daemon=True).start()

@app.route('/api/node-status')
def status():
    return jsonify({
        "node_type": "Bimbo Simple Node (Max 10,000 Blocks)",
        "cached_blocks": len(LOCAL_BLOCKS),
        "known_peers": len(KNOWN_PEERS),
        "stats": NETWORK_STATS
    })

if __name__ == "__main__":
    print("Pornire Nod Simplu Bimbo Chain...", flush=True)
    threading.Thread(target=sync_with_network, daemon=True).start()
    threading.Thread(target=user_stratum_relay, daemon=True).start()
    app.run(host="0.0.0.0", port=LOCAL_WEB_PORT)

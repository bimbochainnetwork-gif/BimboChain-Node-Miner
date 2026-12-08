import os
import json
import time
import hashlib
import threading
import socket
import requests
from flask import Flask, jsonify, request

# ================= CONFIGURARE NOD UTILIZATOR =================
MAIN_SEED_NODE = "https://bimbochain.com"  # Sau https://bimborpc.com
PRIMARY_RPC_HOST = "bimborpc.com"
PRIMARY_RPC_PORT = 50002
LOCAL_WEB_PORT = 15497
LOCAL_RPC_PORT = 50002
LOCAL_BLOCKS_FILE = "user_node_blocks.json"
LOCAL_STATE_FILE = "user_node_state.json"
# ==============================================================

DECIMALS_MULTIPLIER = 10**18

app = Flask(__name__)


@app.after_request
def add_cors_headers(response):
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, OPTIONS'
    return response


LOCAL_BLOCKS = []
NETWORK_STATS = {}
LOCAL_BALANCES = {}
KNOWN_PEERS = []
PRIMARY_ONLINE = True
NODE_LOCK = threading.Lock()


def save_local_blocks():
    with open(LOCAL_BLOCKS_FILE, 'w', encoding='utf-8') as f:
        json.dump(LOCAL_BLOCKS, f, indent=4)
    try:
        with open(LOCAL_STATE_FILE, 'w', encoding='utf-8') as f:
            json.dump({"balances": LOCAL_BALANCES, "peers": KNOWN_PEERS}, f)
    except Exception:
        pass


def load_local_blocks():
    global LOCAL_BLOCKS, LOCAL_BALANCES, KNOWN_PEERS
    if os.path.exists(LOCAL_BLOCKS_FILE):
        try:
            with open(LOCAL_BLOCKS_FILE, 'r', encoding='utf-8') as f:
                LOCAL_BLOCKS = json.load(f)
        except Exception:
            LOCAL_BLOCKS = []
    if os.path.exists(LOCAL_STATE_FILE):
        try:
            with open(LOCAL_STATE_FILE, 'r', encoding='utf-8') as f:
                st = json.load(f)
                LOCAL_BALANCES = st.get("balances", {})
                KNOWN_PEERS = st.get("peers", [])
        except Exception:
            pass


def verify_chain_integrity(blocks):
    for i in range(1, len(blocks)):
        if blocks[i].get("previous_hash") != blocks[i - 1].get("current_hash"):
            return False
    return True


def get_seed_urls():
    urls = [MAIN_SEED_NODE]
    for p in KNOWN_PEERS:
        u = p.get("http_url", "").rstrip("/")
        if u and u not in urls:
            urls.append(u)
    return urls


def broadcast_tx_parallel(tx_payload):
    for seed in get_seed_urls():
        def _push(target):
            try:
                requests.post(f"{target}/api/p2p/tx", json=tx_payload, timeout=3)
            except Exception:
                pass
        threading.Thread(target=_push, args=(seed,), daemon=True).start()


def sync_with_mainnet():
    global LOCAL_BLOCKS, NETWORK_STATS, LOCAL_BALANCES, KNOWN_PEERS, PRIMARY_ONLINE
    load_local_blocks()
    print(f"[BIMBO NODE] Pornire sincronizare paralela cu {MAIN_SEED_NODE}...", flush=True)
    while True:
        synced = False
        for seed in get_seed_urls():
            try:
                # Inregistrare ca Nod Simplu in retea (fara comisioane/recompense)
                try:
                    requests.post(f"{seed}/api/peers/register", json={
                        "address": "",
                        "role": "simple",
                        "http_port": LOCAL_WEB_PORT,
                        "rpc_port": LOCAL_RPC_PORT
                    }, timeout=4)
                except Exception:
                    pass

                r_stats = requests.get(f"{seed}/api/stats", timeout=8)
                if r_stats.status_code == 200:
                    NETWORK_STATS = r_stats.json()
                    if seed == MAIN_SEED_NODE:
                        PRIMARY_ONLINE = True

                r_peers = requests.get(f"{seed}/api/peers", timeout=5)
                if r_peers.status_code == 200:
                    KNOWN_PEERS = r_peers.json().get("peers", [])

                r_blocks = requests.get(f"{seed}/api/latest-blocks", timeout=8)
                if r_blocks.status_code == 200:
                    latest_remote = list(reversed(r_blocks.json()))
                    if verify_chain_integrity(latest_remote):
                        with NODE_LOCK:
                            existing_heights = {b["height"] for b in LOCAL_BLOCKS}
                            added = 0
                            for blk in latest_remote:
                                if blk["height"] not in existing_heights:
                                    LOCAL_BLOCKS.append(blk)
                                    added += 1
                            if added > 0:
                                LOCAL_BLOCKS.sort(key=lambda x: x["height"])
                                if len(LOCAL_BLOCKS) > 10000:
                                    LOCAL_BLOCKS = LOCAL_BLOCKS[-10000:]
                                save_local_blocks()
                                print(f"[SYNC] +{added} blocuri noi validate. Inaltime locala: #{LOCAL_BLOCKS[-1]['height']}", flush=True)
                    else:
                        print("[AVERTISMENT] Eroare de integritate hash detectata in pachetul primit!", flush=True)

                r_state = requests.get(f"{seed}/api/failover-state", timeout=5)
                if r_state.status_code == 200:
                    fstate = r_state.json()
                    with NODE_LOCK:
                        LOCAL_BALANCES = fstate.get("balances", LOCAL_BALANCES)
                        save_local_blocks()

                synced = True
                break
            except Exception as e:
                if seed == MAIN_SEED_NODE:
                    PRIMARY_ONLINE = False
                print(f"[SYNC OFFLINE] Nodul principal nu raspunde ({e}), incerc nodurile paralele...", flush=True)

        # Daca niciun nod din retea nu raspunde, mentine lantul activ local in mod failover
        if not synced:
            with NODE_LOCK:
                last_b = LOCAL_BLOCKS[-1] if LOCAL_BLOCKS else None
                next_h = (last_b["height"] + 1) if last_b else 0
                prev_h = last_b["current_hash"] if last_b else hashlib.sha256(b"bimbo-mainnet-genesis").hexdigest()
                curr_h = hashlib.sha256(f"{next_h}{time.time()}{prev_h}".encode()).hexdigest()
                LOCAL_BLOCKS.append({
                    "height": next_h,
                    "timestamp": time.strftime("%H:%M:%S"),
                    "transactions": [],
                    "previous_hash": prev_h,
                    "current_hash": curr_h
                })
                if len(LOCAL_BLOCKS) > 10000:
                    LOCAL_BLOCKS = LOCAL_BLOCKS[-10000:]
                save_local_blocks()

        time.sleep(3.0)


def forward_to_seed_rpc(raw_line):
    rpc_targets = [(PRIMARY_RPC_HOST, PRIMARY_RPC_PORT)] + [
        (p["rpc_host"], int(p.get("rpc_port", 50002)))
        for p in KNOWN_PEERS if p.get("role") == "supernode" and p.get("rpc_host")
    ]
    for host, port in rpc_targets:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(5.0)
                s.connect((host, port))
                s.sendall((raw_line + "\n").encode('utf-8'))
                resp = s.recv(4096).decode('utf-8').strip()
                if resp:
                    return resp
        except Exception:
            continue

    # Failover local pe Nodul Simplu (fara recompense)
    try:
        req = json.loads(raw_line)
        method = req.get("method")
        req_id = req.get("id", 1)
        if method == "mining.getwork":
            with NODE_LOCK:
                last_b = LOCAL_BLOCKS[-1] if LOCAL_BLOCKS else None
                return json.dumps({
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "height": (last_b["height"] + 1) if last_b else 0,
                        "prev_hash": last_b["current_hash"] if last_b else ("0" * 64),
                        "merkle_data": hashlib.sha256(b"simple_node_failover").hexdigest(),
                        "difficulty": 6
                    }
                })
        return json.dumps({"jsonrpc": "2.0", "id": req_id, "result": {"accepted": True, "mode": "simple_node_parallel"}})
    except Exception:
        return json.dumps({"jsonrpc": "2.0", "error": "Eroare RPC locala", "id": 1})

def user_stratum_relay():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        srv.bind(('0.0.0.0', LOCAL_RPC_PORT))
        srv.listen(10)
        print(f"[BIMBO NODE] Port RPC/Stratum Relay activ pe 0.0.0.0:{LOCAL_RPC_PORT}", flush=True)
        while True:
            conn, _ = srv.accept()
            threading.Thread(target=handle_relay_client, args=(conn,), daemon=True).start()
    except Exception as e:
        print(f"[EROARE PORT {LOCAL_RPC_PORT}] {e}", flush=True)


def handle_relay_client(conn):
    conn.settimeout(30.0)
    buf = ""
    try:
        while True:
            data = conn.recv(4096).decode('utf-8')
            if not data:
                break
            buf += data
            while "\n" in buf:
                line, buf = buf.split("\n", 1)
                if not line.strip():
                    continue
                req = json.loads(line)
                method = req.get("method")
                req_id = req.get("id")
                if method == "server.version":
                    res = json.dumps({"jsonrpc": "2.0", "result": ["BimboUserNode 1.0", "1.4"], "id": req_id})
                elif method == "server.ping":
                    res = json.dumps({"jsonrpc": "2.0", "result": None, "id": req_id})
                else:
                    res = forward_to_seed_rpc(line)
                conn.sendall((res + "\n").encode('utf-8'))
    except Exception:
        pass
    finally:
        conn.close()


@app.route('/api/node-status', methods=['GET'])
def node_status():
    with NODE_LOCK:
        local_h = LOCAL_BLOCKS[-1]["height"] if LOCAL_BLOCKS else 0
        return jsonify({
            "node_type": "Bimbo Community Relay & Validator Node (Parallel - Zero Rewards)",
            "fee_eligible": False,
            "primary_online": PRIMARY_ONLINE,
            "connected_seed": MAIN_SEED_NODE,
            "local_cached_blocks": len(LOCAL_BLOCKS),
            "latest_local_height": local_h,
            "network_stats": NETWORK_STATS
        })


@app.route('/api/stats', methods=['GET'])
def local_stats():
    return jsonify(NETWORK_STATS)


@app.route('/api/peers', methods=['GET'])
def local_peers():
    return jsonify({
        "primary_seed": {"http_url": MAIN_SEED_NODE, "rpc_host": PRIMARY_RPC_HOST, "rpc_port": PRIMARY_RPC_PORT},
        "peers": KNOWN_PEERS
    })


@app.route('/api/latest-blocks', methods=['GET'])
def local_latest_blocks():
    with NODE_LOCK:
        return jsonify(list(reversed(LOCAL_BLOCKS[-10:])))


@app.route('/api/blocks', methods=['GET'])
def local_blocks_range():
    s = int(request.args.get("from", 0))
    e = int(request.args.get("to", s + 2000))
    with NODE_LOCK:
        return jsonify([b for b in LOCAL_BLOCKS if s <= b["height"] <= e])


@app.route('/api/wallet/state', methods=['GET'])
def local_wallet_state():
    addr = request.args.get("address", "").strip()
    bal_units = int(LOCAL_BALANCES.get(addr, 0))
    return jsonify({
        "balance": f"{bal_units / DECIMALS_MULTIPLIER:.8f}",
        "pending": "0.00000000",
        "session_end": 0
    })


@app.route('/api/wallet/send', methods=['POST'])
@app.route('/api/p2p/tx', methods=['POST'])
def local_relay_tx():
    data = request.json if request.is_json else {}
    for seed in get_seed_urls():
        try:
            r = requests.post(f"{seed}/api/wallet/send", json=data, timeout=4)
            if r.status_code in (200, 400, 403):
                return jsonify(r.json()), r.status_code
        except Exception:
            continue
    broadcast_tx_parallel(data)
    return jsonify({"result": "success", "message": "Tranzactie preluata si propagata de Nodul Comunitar in paralel!"}), 200


@app.route('/api/state/snapshot', methods=['GET'])
@app.route('/api/failover-state', methods=['GET'])
def local_failover_state():
    with NODE_LOCK:
        last_h = (LOCAL_BLOCKS[-1]["height"] + 1) if LOCAL_BLOCKS else 0
        return jsonify({
            "height": last_h,
            "balances": LOCAL_BALANCES
        })


@app.route('/', methods=['GET'])
def index():
    return jsonify({
        "status": "online",
        "message": "Bimbo Chain Community Node activ. Acceseaza /api/node-status pentru detalii."
    })


if __name__ == '__main__':
    threading.Thread(target=sync_with_mainnet, daemon=True).start()
    threading.Thread(target=user_stratum_relay, daemon=True).start()
    print(f"[BIMBO NODE] Interfata HTTP a nodului pornita pe portul {LOCAL_WEB_PORT}")
    app.run(host='0.0.0.0', port=LOCAL_WEB_PORT)

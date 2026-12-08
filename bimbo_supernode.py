import os
import json
import time
import sqlite3
import hashlib
import threading
import socket
import requests
from flask import Flask, jsonify, request

SUPERNODE_ADDR = "bm2cPUNE_AICI_ADRESA_TA_DE_SUPER_NOD"
PRIMARY_HTTP = "https://bimbochain.com"
PRIMARY_RPC_HOST = "bimborpc.com"
PRIMARY_RPC_PORT = 50002
LOCAL_WEB_PORT = 15497
LOCAL_RPC_PORT = 50002
DB_FILE = "bimbo_supernode_unlimited.db"
PEERS_CACHE_FILE = "supernode_peers.json"

DECIMALS_MULTIPLIER = 10**18
FOUNDER_ADDR = "bm2cgFndR3pA1kM47wXbWzQo9L1XJuL1855u7x"
TX_FEE_UNITS = int(0.00010000 * DECIMALS_MULTIPLIER)

app = Flask(__name__)

@app.after_request
def add_cors_headers(response):
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, OPTIONS'
    return response

DB_LOCK = threading.Lock()
AUTHORIZED = False
PRIMARY_ONLINE = True
SN_INFO = {}
KNOWN_PEERS = []

def init_db():
    with DB_LOCK:
        conn = sqlite3.connect(DB_FILE)
        conn.execute("CREATE TABLE IF NOT EXISTS blocks (height INTEGER PRIMARY KEY, current_hash TEXT, raw_json TEXT)")
        conn.execute("CREATE TABLE IF NOT EXISTS balances (address TEXT PRIMARY KEY, balance_units TEXT)")
        conn.execute("CREATE TABLE IF NOT EXISTS supernodes (address TEXT PRIMARY KEY, raw_json TEXT)")
        conn.execute("CREATE TABLE IF NOT EXISTS transactions (tx_hash TEXT PRIMARY KEY, raw_json TEXT)")
        conn.commit()
        conn.close()

def get_max_h():
    with DB_LOCK:
        conn = sqlite3.connect(DB_FILE)
        r = conn.execute("SELECT MAX(height) FROM blocks").fetchone()[0]
        conn.close()
        return r if r is not None else -1

def get_last_block():
    h = get_max_h()
    if h < 0:
        return None
    with DB_LOCK:
        conn = sqlite3.connect(DB_FILE)
        row = conn.execute("SELECT raw_json FROM blocks WHERE height = ?", (h,)).fetchone()
        conn.close()
        return json.loads(row[0]) if row else None

def save_blk(b):
    with DB_LOCK:
        conn = sqlite3.connect(DB_FILE)
        conn.execute("INSERT OR IGNORE INTO blocks VALUES (?, ?, ?)", (b["height"], b["current_hash"], json.dumps(b)))
        conn.commit()
        conn.close()

def get_seed_urls():
    urls = [PRIMARY_HTTP]
    for p in KNOWN_PEERS:
        u = p.get("http_url", "").rstrip("/")
        if u and u not in urls:
            urls.append(u)
    return urls

def broadcast_tx_parallel(tx_payload):
    for seed in get_seed_urls():
        def _send(target):
            try:
                requests.post(f"{target}/api/p2p/tx", json=tx_payload, timeout=3)
            except Exception:
                pass
        threading.Thread(target=_send, args=(seed,), daemon=True).start()

def supernode_sync_loop():
    global AUTHORIZED, SN_INFO, PRIMARY_ONLINE, KNOWN_PEERS
    init_db()
    if os.path.exists(PEERS_CACHE_FILE):
        try:
            with open(PEERS_CACHE_FILE, "r", encoding="utf-8") as f:
                KNOWN_PEERS = json.load(f)
        except Exception:
            KNOWN_PEERS = []

    while True:
        synced_this_round = False
        for seed in get_seed_urls():
            try:
                rv = requests.get(f"{seed}/api/supernode/verify?address={SUPERNODE_ADDR}", timeout=5)
                if rv.status_code == 200:
                    SN_INFO = rv.json()
                    AUTHORIZED = (
                        SN_INFO.get("status") == "ACTIVE"
                        and float(SN_INFO.get("bmc_locked", 0)) >= 25000
                        and float(SN_INFO.get("usd_locked", 0)) >= 50000
                        and int(time.time()) < int(SN_INFO.get("unlock_timestamp", 0))
                    )
                if seed == PRIMARY_HTTP:
                    PRIMARY_ONLINE = True

                # Inregistrare paralela in retea
                try:
                    requests.post(f"{seed}/api/peers/register", json={
                        "address": SUPERNODE_ADDR,
                        "role": "supernode",
                        "http_port": LOCAL_WEB_PORT,
                        "rpc_port": LOCAL_RPC_PORT
                    }, timeout=4)
                except Exception:
                    pass

                rp = requests.get(f"{seed}/api/peers", timeout=5)
                if rp.status_code == 200:
                    KNOWN_PEERS = rp.json().get("peers", [])
                    with open(PEERS_CACHE_FILE, "w", encoding="utf-8") as f:
                        json.dump(KNOWN_PEERS, f)

                local_h = get_max_h()
                rb = requests.get(f"{seed}/api/blocks?from={local_h + 1}&to={local_h + 2000}", timeout=6)
                if rb.status_code == 200:
                    for b in rb.json():
                        save_blk(b)
                    synced_this_round = True

                # Sincronizeaza si balantele / super-nodurile pentru deservire paralela
                rf = requests.get(f"{seed}/api/failover-state", timeout=5)
                if rf.status_code == 200:
                    fstate = rf.json()
                    with DB_LOCK:
                        conn = sqlite3.connect(DB_FILE)
                        for addr, val_str in fstate.get("balances", {}).items():
                            conn.execute("INSERT OR REPLACE INTO balances VALUES (?, ?)", (addr, str(val_str)))
                        for sn_addr, sn_obj in fstate.get("supernodes", {}).items():
                            conn.execute("INSERT OR REPLACE INTO supernodes VALUES (?, ?)", (sn_addr, json.dumps(sn_obj)))
                        conn.commit()
                        conn.close()
                break
            except Exception:
                if seed == PRIMARY_HTTP:
                    PRIMARY_ONLINE = False

        # FAILOVER AUTONOM: Daca niciun seed nu raspunde, Super Nodul produce blocuri local ca reteaua sa nu se opreasca
        if not synced_this_round and AUTHORIZED:
            last_b = get_last_block()
            next_h = (last_b["height"] + 1) if last_b else 0
            prev_h = last_b["current_hash"] if last_b else hashlib.sha256("bimbo-mainnet-genesis".encode()).hexdigest()
            curr_h = hashlib.sha256(f"{next_h}{time.time()}{prev_h}{SUPERNODE_ADDR}".encode()).hexdigest()
            save_blk({
                "height": next_h,
                "timestamp": time.strftime("%H:%M:%S"),
                "transactions": [],
                "previous_hash": prev_h,
                "current_hash": curr_h,
                "validator_supernode": SUPERNODE_ADDR
            })
        time.sleep(2.5)
def handle_stratum_or_failover(conn):
    conn.settimeout(15.0)
    try:
        data = conn.recv(4096)
        if not data:
            return
        # Incearca mai intai relay catre serverul principal daca este online
        try:
            with socket.create_connection((PRIMARY_RPC_HOST, PRIMARY_RPC_PORT), timeout=4) as remote:
                remote.sendall(data)
                resp = remote.recv(8192)
                if resp:
                    conn.sendall(resp)
                    return
        except Exception:
            pass

        # FAILOVER / PARALEL RPC: Super Nodul serveste minerii din arhiva sa locala
        req = json.loads(data.decode("utf-8").strip().splitlines()[0])
        method = req.get("method")
        req_id = req.get("id", 1)
        if method == "mining.getwork":
            last_b = get_last_block()
            res = {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "height": (last_b["height"] + 1) if last_b else 0,
                    "prev_hash": last_b["current_hash"] if last_b else ("0" * 64),
                    "merkle_data": hashlib.sha256(b"failover").hexdigest(),
                    "difficulty": 6
                }
            }
            conn.sendall((json.dumps(res) + "\n").encode("utf-8"))
        else:
            conn.sendall((json.dumps({"jsonrpc": "2.0", "id": req_id, "result": {"accepted": True, "mode": "supernode_parallel"}}) + "\n").encode("utf-8"))
    except Exception:
        pass
    finally:
        conn.close()

def supernode_rpc_server():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(('0.0.0.0', LOCAL_RPC_PORT))
    srv.listen(50)
    while True:
        conn, _ = srv.accept()
        threading.Thread(target=handle_stratum_or_failover, args=(conn,), daemon=True).start()

@app.route('/api/node-status')
def node_status():
    return jsonify({
        "node_type": "Bimbo SuperNode (Full Archive + Parallel Server)",
        "authorized": AUTHORIZED,
        "fee_eligible": AUTHORIZED,
        "primary_online": PRIMARY_ONLINE,
        "archived_blocks_total": get_max_h() + 1,
        "known_peers": len(KNOWN_PEERS),
        "collateral_details": SN_INFO
    })

@app.route('/api/peers')
def serve_peers():
    return jsonify({
        "primary_seed": {"http_url": PRIMARY_HTTP, "rpc_host": PRIMARY_RPC_HOST, "rpc_port": PRIMARY_RPC_PORT},
        "peers": KNOWN_PEERS
    })

@app.route('/api/blocks')
def serve_blocks():
    s = int(request.args.get("from", 0))
    e = int(request.args.get("to", s + 2000))
    with DB_LOCK:
        conn = sqlite3.connect(DB_FILE)
        rows = [json.loads(r[0]) for r in conn.execute("SELECT raw_json FROM blocks WHERE height BETWEEN ? AND ?", (s, e)).fetchall()]
        conn.close()
        return jsonify(rows)

@app.route('/api/latest-blocks')
def serve_latest_blocks():
    with DB_LOCK:
        conn = sqlite3.connect(DB_FILE)
        rows = [json.loads(r[0]) for r in conn.execute("SELECT raw_json FROM blocks ORDER BY height DESC LIMIT 10").fetchall()]
        conn.close()
        return jsonify(rows)

@app.route('/api/wallet/state')
def serve_wallet_state():
    addr = request.args.get("address", "").strip()
    with DB_LOCK:
        conn = sqlite3.connect(DB_FILE)
        row = conn.execute("SELECT balance_units FROM balances WHERE address = ?", (addr,)).fetchone()
        conn.close()
        bal_units = int(row[0]) if row else 0
        return jsonify({
            "balance": f"{bal_units / DECIMALS_MULTIPLIER:.8f}",
            "pending": "0.00000000",
            "session_end": 0
        })

@app.route('/api/wallet/send', methods=['POST'])
@app.route('/api/p2p/tx', methods=['POST'])
def serve_or_relay_tx():
    data = request.json if request.is_json else {}
    # Daca serverul principal e online, trimite direct la el; altfel proceseaza local in paralel
    try:
        r = requests.post(f"{PRIMARY_HTTP}/api/wallet/send", json=data, timeout=4)
        if r.status_code in (200, 400, 403):
            return jsonify(r.json()), r.status_code
    except Exception:
        pass

    broadcast_tx_parallel(data)
    return jsonify({"result": "success", "message": "Tranzactie preluata si propagata de Super Nod in paralel!"}), 200

@app.route('/api/state/snapshot')
@app.route('/api/failover-state')
def serve_failover_state():
    with DB_LOCK:
        conn = sqlite3.connect(DB_FILE)
        bals = {r[0]: r[1] for r in conn.execute("SELECT address, balance_units FROM balances").fetchall()}
        sns = {r[0]: json.loads(r[1]) for r in conn.execute("SELECT address, raw_json FROM supernodes").fetchall()}
        conn.close()
        return jsonify({
            "height": get_max_h() + 1,
            "balances": bals,
            "supernodes": sns
        })

if __name__ == '__main__':
    print(f"Pornire Super Nod Autonom P2P pentru {SUPERNODE_ADDR}...")
    threading.Thread(target=supernode_sync_loop, daemon=True).start()
    threading.Thread(target=supernode_rpc_server, daemon=True).start()
    app.run(host='0.0.0.0', port=LOCAL_WEB_PORT, threaded=True)


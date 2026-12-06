# Bimbo Chain - Full Archive SuperNode (Unlimited Blocks + State Replication + Failover)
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
STATE_SNAPSHOT_FILE = "supernode_state_snapshot.json"

app = Flask(__name__)
DB_LOCK = threading.Lock()
AUTHORIZED = False
PRIMARY_ONLINE = True
SN_INFO = {}
KNOWN_PEERS = []
CACHED_STATE = {"balances": {}, "supernodes": {}}

def init_db():
    with DB_LOCK:
        conn = sqlite3.connect(DB_FILE)
        conn.execute("CREATE TABLE IF NOT EXISTS blocks (height INTEGER PRIMARY KEY, current_hash TEXT, raw_json TEXT)")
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
        u = p.get("http_url")
        if u and u not in urls:
            urls.append(u)
    return urls

def load_cached_files():
    global KNOWN_PEERS, CACHED_STATE
    if os.path.exists(PEERS_CACHE_FILE):
        try:
            with open(PEERS_CACHE_FILE, "r", encoding="utf-8") as f:
                KNOWN_PEERS = json.load(f)
        except Exception:
            KNOWN_PEERS = []
    if os.path.exists(STATE_SNAPSHOT_FILE):
        try:
            with open(STATE_SNAPSHOT_FILE, "r", encoding="utf-8") as f:
                CACHED_STATE = json.load(f)
        except Exception:
            CACHED_STATE = {"balances": {}, "supernodes": {}}

def supernode_sync_loop():
    global AUTHORIZED, SN_INFO, PRIMARY_ONLINE, KNOWN_PEERS, CACHED_STATE
    init_db()
    load_cached_files()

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
                        requests.post(f"{PRIMARY_HTTP}/api/peers/register", json={
                            "address": SUPERNODE_ADDR,
                            "role": "supernode",
                            "http_port": LOCAL_WEB_PORT,
                            "rpc_port": LOCAL_RPC_PORT
                        }, timeout=5)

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

                if AUTHORIZED:
                    rsnap = requests.get(f"{seed}/api/state/snapshot?supernode_addr={SUPERNODE_ADDR}", timeout=5)
                    if rsnap.status_code == 200:
                        CACHED_STATE = rsnap.json()
                        with open(STATE_SNAPSHOT_FILE, "w", encoding="utf-8") as f:
                            json.dump(CACHED_STATE, f)

                if synced_this_round:
                    break
            except Exception:
                if seed == PRIMARY_HTTP:
                    PRIMARY_ONLINE = False

        # FAILOVER AUTONOM: Daca nodul principal e offline, Super Nodul continua producerea blocurilor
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
        try:
            with socket.create_connection((PRIMARY_RPC_HOST, PRIMARY_RPC_PORT), timeout=4) as remote:
                remote.sendall(data)
                resp = remote.recv(8192)
                if resp:
                    conn.sendall(resp)
                    return
        except Exception:
            pass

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
            conn.sendall((json.dumps({"jsonrpc": "2.0", "id": req_id, "result": {"accepted": True, "mode": "supernode_failover"}}) + "\n").encode("utf-8"))
    except Exception:
        pass
    finally:
        conn.close()

def supernode_rpc_server():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", LOCAL_RPC_PORT))
    srv.listen(50)
    while True:
        conn, _ = srv.accept()
        threading.Thread(target=handle_stratum_or_failover, args=(conn,), daemon=True).start()

@app.route('/api/node-status')
def node_status():
    return jsonify({
        "node_type": "Bimbo SuperNode (Full Archive + State Replication + Failover)",
        "authorized": AUTHORIZED,
        "primary_online": PRIMARY_ONLINE,
        "archived_blocks_total": get_max_h() + 1,
        "known_peers": len(KNOWN_PEERS),
        "replicated_wallets": len(CACHED_STATE.get("balances", {})),
        "collateral_details": SN_INFO
    })

@app.route('/api/stats')
def failover_stats():
    return jsonify({
        "height": get_max_h() + 1,
        "distributed": "0.00000000 BMC",
        "remaining": "13500000.00000000 BMC",
        "active_supernodes": len(CACHED_STATE.get("supernodes", {})),
        "supernode_pool_remaining": "500,000 BMC"
    })

@app.route('/api/latest-blocks')
def failover_latest_blocks():
    max_h = get_max_h()
    start_h = max(0, max_h - 9)
    with DB_LOCK:
        conn = sqlite3.connect(DB_FILE)
        rows = [json.loads(r[0]) for r in conn.execute("SELECT raw_json FROM blocks WHERE height BETWEEN ? AND ? ORDER BY height DESC", (start_h, max_h)).fetchall()]
        conn.close()
    return jsonify(rows)

@app.route('/api/wallet/state')
def failover_wallet_state():
    addr = request.args.get("address", "").strip()
    bal_units = int(CACHED_STATE.get("balances", {}).get(addr, 0))
    return jsonify({
        "balance": f"{bal_units / 10**18:.8f}",
        "pending": "0.00000000",
        "session_end": 0
    })

@app.route('/api/peers')
def serve_peers():
    return jsonify({"peers": KNOWN_PEERS})

@app.route('/api/blocks')
def serve_blocks():
    s = int(request.args.get("from", 0))
    e = int(request.args.get("to", s + 2000))
    with DB_LOCK:
        conn = sqlite3.connect(DB_FILE)
        rows = [json.loads(r[0]) for r in conn.execute("SELECT raw_json FROM blocks WHERE height BETWEEN ? AND ?", (s, e)).fetchall()]
        conn.close()
    return jsonify(rows)

if __name__ == "__main__":
    print(f"Pornire Super Nod Autonom P2P pentru {SUPERNODE_ADDR}...", flush=True)
    threading.Thread(target=supernode_sync_loop, daemon=True).start()
    threading.Thread(target=supernode_rpc_server, daemon=True).start()
    app.run(host="0.0.0.0", port=LOCAL_WEB_PORT, threaded=True)

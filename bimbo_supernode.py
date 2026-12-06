# Bimbo Chain - Full Autonomous SuperNode (Archive + Full TX/Mining Failover)
import os
import json
import time
import sqlite3
import hashlib
import threading
import socket
import requests
import ecdsa
import base58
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
FAILOVER_TXS_FILE = "supernode_failover_txs.json"

DECIMALS = 10**18
FOUNDER_ADDR = "bm2cgFndR3pA1kM47wXbWzQo9L1XJuL1855u7x"
MINING_POOL_ADDR = "bm2cgTidRkaeV8K66w1pXkGqGv2A7v1942m8zx"
TX_FEE_UNITS = int(0.00010000 * DECIMALS)
GPU_BLOCK_REWARD = int(0.00002000 * DECIMALS)
GPU_DIFFICULTY = 6

app = Flask(__name__)
DB_LOCK = threading.Lock()
STATE_LOCK = threading.Lock()

AUTHORIZED = False
PRIMARY_ONLINE = True
SN_INFO = {}
KNOWN_PEERS = []
CACHED_STATE = {"balances": {}, "supernodes": {}, "pending_stats": {}}
FAILOVER_MEMPOOL = []
FAILOVER_TXS = []

def derive_addr(priv_hex):
    try:
        sk = ecdsa.SigningKey.from_string(bytes.fromhex(priv_hex.strip()), curve=ecdsa.SECP256k1)
        vk = sk.get_verifying_key()
        h160 = hashlib.new('ripemd160', hashlib.sha256(b'\x04' + vk.to_string()).digest()).digest()
        payload = b'\x19' + h160
        chk = hashlib.sha256(hashlib.sha256(payload).digest()).digest()[:4]
        return "bm2c" + base58.b58encode(payload + chk).decode('utf-8')
    except Exception:
        return None

def bimbo_hash(height, prev_hash, merkle_data, miner_addr, nonce):
    payload = f"{height}:{prev_hash}:{merkle_data}:{miner_addr}:{nonce}".encode("utf-8")
    r1 = hashlib.sha256(payload).digest()
    mixed = bytes([b ^ 0x5A for b in r1]) + str(nonce).encode("utf-8")
    return hashlib.sha256(mixed).hexdigest()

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

def save_local_state():
    with open(STATE_SNAPSHOT_FILE, "w", encoding="utf-8") as f:
        json.dump(CACHED_STATE, f)
    with open(FAILOVER_TXS_FILE, "w", encoding="utf-8") as f:
        json.dump(FAILOVER_TXS, f)

def load_cached_files():
    global KNOWN_PEERS, CACHED_STATE, FAILOVER_TXS
    for path, target in [(PEERS_CACHE_FILE, "peers"), (STATE_SNAPSHOT_FILE, "state"), (FAILOVER_TXS_FILE, "txs")]:
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if target == "peers":
                    KNOWN_PEERS = data
                elif target == "state":
                    CACHED_STATE = data
                elif target == "txs":
                    FAILOVER_TXS = data
            except Exception:
                pass
def get_seed_urls():
    urls = [PRIMARY_HTTP]
    for p in KNOWN_PEERS:
        u = p.get("http_url")
        if u and u not in urls:
            urls.append(u)
    return urls

def supernode_sync_loop():
    global AUTHORIZED, SN_INFO, PRIMARY_ONLINE, KNOWN_PEERS, CACHED_STATE, FAILOVER_MEMPOOL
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
                        with STATE_LOCK:
                            snap = rsnap.json()
                            CACHED_STATE["balances"] = snap.get("balances", {})
                            CACHED_STATE["supernodes"] = snap.get("supernodes", {})
                            save_local_state()

                if synced_this_round:
                    break
            except Exception:
                if seed == PRIMARY_HTTP:
                    PRIMARY_ONLINE = False

        if not synced_this_round and AUTHORIZED:
            with STATE_LOCK:
                last_b = get_last_block()
                next_h = (last_b["height"] + 1) if last_b else 0
                prev_h = last_b["current_hash"] if last_b else hashlib.sha256("bimbo-mainnet-genesis".encode()).hexdigest()
                txs_to_mine = list(FAILOVER_MEMPOOL)
                FAILOVER_MEMPOOL.clear()
                curr_h = hashlib.sha256(f"{next_h}{time.time()}{prev_h}{SUPERNODE_ADDR}{len(txs_to_mine)}".encode()).hexdigest()
                save_blk({
                    "height": next_h,
                    "timestamp": time.strftime("%H:%M:%S"),
                    "transactions": txs_to_mine,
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
        last_b = get_last_block()
        next_h = (last_b["height"] + 1) if last_b else 0
        prev_h = last_b["current_hash"] if last_b else ("0" * 64)
        merkle = hashlib.sha256(b"supernode_failover").hexdigest()

        if method == "mining.getwork":
            res = {"jsonrpc": "2.0", "id": req_id, "result": {"height": next_h, "prev_hash": prev_h, "merkle_data": merkle, "difficulty": GPU_DIFFICULTY}}
            conn.sendall((json.dumps(res) + "\n").encode("utf-8"))
        elif method == "mining.submit":
            params = req.get("params", [])
            miner_addr, nonce = params[0], int(params[2])
            cand = bimbo_hash(next_h, prev_h, merkle, miner_addr, nonce)
            if cand.startswith("0" * GPU_DIFFICULTY) and AUTHORIZED:
                with STATE_LOCK:
                    bals = CACHED_STATE.setdefault("balances", {})
                    pool_u = int(bals.get(MINING_POOL_ADDR, 0))
                    if pool_u >= GPU_BLOCK_REWARD:
                        fee_u = (GPU_BLOCK_REWARD * 5) // 100
                        miner_u = GPU_BLOCK_REWARD - fee_u
                        bals[MINING_POOL_ADDR] = str(pool_u - GPU_BLOCK_REWARD)
                        bals[FOUNDER_ADDR] = str(int(bals.get(FOUNDER_ADDR, 0)) + fee_u)
                        pstats = CACHED_STATE.setdefault("pending_stats", {}).setdefault(miner_addr, {"pending_units": 0, "session_end": 0})
                        pstats["pending_units"] = int(pstats.get("pending_units", 0)) + miner_u
                        if int(time.time()) >= int(pstats.get("session_end", 0)):
                            pstats["session_end"] = int(time.time()) + 172800
                        save_local_state()
                conn.sendall((json.dumps({"jsonrpc": "2.0", "id": req_id, "result": {"accepted": True, "hash": cand, "mode": "supernode_failover"}}) + "\n").encode("utf-8"))
            else:
                conn.sendall((json.dumps({"jsonrpc": "2.0", "id": req_id, "error": "Hash invalid"}) + "\n").encode("utf-8"))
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
@app.route('/api/wallet/send', methods=['POST'])
def failover_send_tx():
    if PRIMARY_ONLINE:
        try:
            r = requests.post(f"{PRIMARY_HTTP}/api/wallet/send", json=request.json, timeout=6)
            return jsonify(r.json()), r.status_code
        except Exception:
            pass

    if not AUTHORIZED:
        return jsonify({"error": "Super Nod neautorizat pentru failover"}), 403

    data = request.json or {}
    sender = derive_addr(data.get("private_key", ""))
    recipient = data.get("recipient", "").strip()
    try:
        amount_units = int(round(float(data.get("amount", 0)) * DECIMALS))
    except Exception:
        return jsonify({"error": "Suma invalida"}), 400

    if not sender or not recipient.startswith("bm2c") or amount_units <= 0:
        return jsonify({"error": "Date tranzactie invalide"}), 400

    with STATE_LOCK:
        bals = CACHED_STATE.setdefault("balances", {})
        sender_u = int(bals.get(sender, 0))
        fee_u = 0 if sender in [FOUNDER_ADDR, MINING_POOL_ADDR] else TX_FEE_UNITS
        if sender_u < (amount_units + fee_u):
            return jsonify({"error": "Fonduri insuficiente (inclusiv taxa 0.0001 BMC)"}), 400

        bals[sender] = str(sender_u - amount_units - fee_u)
        bals[recipient] = str(int(bals.get(recipient, 0)) + amount_units)

        if fee_u > 0:
            founder_share = fee_u // 2
            sn_share = fee_u - founder_share
            bals[FOUNDER_ADDR] = str(int(bals.get(FOUNDER_ADDR, 0)) + founder_share)
            bals[SUPERNODE_ADDR] = str(int(bals.get(SUPERNODE_ADDR, 0)) + sn_share)

        tx_id = hashlib.sha256(f"{sender}{recipient}{amount_units}{time.time()}".encode()).hexdigest()
        tx_obj = {
            "tx_id": tx_id,
            "sender": sender,
            "recipient": recipient,
            "amount": f"{amount_units / DECIMALS:.8f}",
            "fee": f"{fee_u / DECIMALS:.8f}",
            "timestamp": time.strftime("%H:%M:%S"),
            "validator_supernode": SUPERNODE_ADDR
        }
        FAILOVER_MEMPOOL.append(tx_obj)
        FAILOVER_TXS.insert(0, tx_obj)
        save_local_state()

    return jsonify({"result": "success", "tx_id": tx_id, "mode": "supernode_failover"})

@app.route('/api/wallet/state')
def failover_wallet_state():
    if PRIMARY_ONLINE:
        try:
            r = requests.get(f"{PRIMARY_HTTP}/api/wallet/state", params=request.args, timeout=4)
            if r.status_code == 200:
                return jsonify(r.json())
        except Exception:
            pass
    addr = request.args.get("address", "").strip()
    bal_units = int(CACHED_STATE.get("balances", {}).get(addr, 0))
    pstats = CACHED_STATE.get("pending_stats", {}).get(addr, {})
    return jsonify({
        "balance": f"{bal_units / DECIMALS:.8f}",
        "pending": f"{int(pstats.get('pending_units', 0)) / DECIMALS:.8f}",
        "session_end": int(pstats.get("session_end", 0))
    })

@app.route('/api/node-status')
def node_status():
    return jsonify({
        "node_type": "Bimbo Autonomous SuperNode (Full Archive + Full TX/Mining Failover)",
        "authorized": AUTHORIZED,
        "primary_online": PRIMARY_ONLINE,
        "archived_blocks_total": get_max_h() + 1,
        "replicated_wallets": len(CACHED_STATE.get("balances", {})),
        "failover_txs_processed": len(FAILOVER_TXS)
    })

@app.route('/api/stats')
def failover_stats():
    return jsonify({
        "height": get_max_h() + 1,
        "distributed": "0.00000000 BMC",
        "remaining": f"{int(CACHED_STATE.get('balances', {}).get(MINING_POOL_ADDR, 0)) / DECIMALS:.8f} BMC",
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

@app.route('/api/failover-state', methods=['GET'])
def export_failover_state():
    return jsonify({
        "balances": CACHED_STATE.get("balances", {}),
        "pending_stats": CACHED_STATE.get("pending_stats", {}),
        "failover_txs": FAILOVER_TXS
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

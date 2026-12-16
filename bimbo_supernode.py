import os
import json
import time
import sqlite3
import hashlib
import ecdsa
import base58
import threading
import socket
import requests
from flask import Flask, jsonify, request

# ================= CONFIGURARE SUPER NOD (VALIDATOR + TAXE 50%) =================
SUPERNODE_ADDR = "bm2cPUNE_AICI_ADRESA_TA_DE_SUPER_NOD"
PRIMARY_HTTP = "https://bimbochain.com"
PRIMARY_RPC_HOST = "bimborpc.com"
PRIMARY_RPC_PORT = 50002

LOCAL_WEB_PORT = 15497
LOCAL_RPC_PORT = 50002
DB_FILE = "bimbo_supernode_unlimited.db"
PEERS_CACHE_FILE = "supernode_peers.json"
# ==============================================================================

DECIMALS_MULTIPLIER = 10**18
MINING_POOL_ADDR = "bm2c13keFG6xSyAVDCN2msttqaJa81Cbvv4UV"
MINING_POOL_SUPPLY = 13500000 * DECIMALS_MULTIPLIER
FOUNDER_ADDR = "bm2c4D1reuFZth8GKhSEMqMzYeXikdJ6kmk51"
FOUNDER_SUPPLY = 7500000 * DECIMALS_MULTIPLIER

GPU_DIFFICULTY = 5
GPU_BLOCK_REWARD = int(0.00002000 * DECIMALS_MULTIPLIER)
GPU_POOL_FEE_PERCENT = 5
MINER_COOLDOWN_SECONDS = 36000  # 10 ore intre sesiuni recompensate per adresa
LOCK_DURATION_48H = 172800      # 48 ore blocare dupa fiecare sesiune
TX_FEE_UNITS = int(0.00010000 * DECIMALS_MULTIPLIER)
SUPERNODE_MAX_DEV_POOL_UNITS = 500000 * DECIMALS_MULTIPLIER

app = Flask(__name__)

@app.after_request
def add_cors_headers(response):
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, OPTIONS'
    return response

DB_LOCK = threading.Lock()
MEMPOOL = []
AUTHORIZED = False
PRIMARY_ONLINE = True
SN_INFO = {}
KNOWN_PEERS = []

def get_db():
    conn = sqlite3.connect(DB_FILE, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with DB_LOCK:
        conn = get_db()
        conn.execute("CREATE TABLE IF NOT EXISTS blocks (height INTEGER PRIMARY KEY, timestamp TEXT, current_hash TEXT, previous_hash TEXT, raw_json TEXT)")
        conn.execute("CREATE TABLE IF NOT EXISTS balances (address TEXT PRIMARY KEY, balance_units TEXT)")
        conn.execute("CREATE TABLE IF NOT EXISTS supernodes (address TEXT PRIMARY KEY, raw_json TEXT)")
        conn.execute("CREATE TABLE IF NOT EXISTS transactions (tx_hash TEXT PRIMARY KEY, sender TEXT, recipient TEXT, amount_bmc REAL, fee_bmc REAL, timestamp INTEGER, raw_json TEXT)")
        conn.execute("CREATE TABLE IF NOT EXISTS miner_stats (address TEXT PRIMARY KEY, session_end INTEGER, pending_units TEXT, bonus_claimed INTEGER)")
        conn.execute("CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT)")
        conn.execute("CREATE TABLE IF NOT EXISTS peers (peer_id TEXT PRIMARY KEY, raw_json TEXT)")

        cur_pool = conn.execute("SELECT balance_units FROM balances WHERE address = ?", (MINING_POOL_ADDR,)).fetchone()
        if not cur_pool:
            conn.execute("INSERT INTO balances VALUES (?, ?)", (MINING_POOL_ADDR, str(MINING_POOL_SUPPLY)))
        conn.execute("INSERT OR IGNORE INTO balances VALUES (?, ?)", (FOUNDER_ADDR, str(FOUNDER_SUPPLY)))
        conn.execute("INSERT OR IGNORE INTO meta VALUES ('dev_sold_units', '0')")
        conn.commit()
        conn.close()

def db_get_balance(conn, addr):
    row = conn.execute("SELECT balance_units FROM balances WHERE address = ?", (addr,)).fetchone()
    return int(row["balance_units"]) if row else 0

def db_set_balance(conn, addr, units):
    conn.execute("INSERT OR REPLACE INTO balances VALUES (?, ?)", (addr, str(int(units))))

def db_get_block_count(conn):
    row = conn.execute("SELECT MAX(height) AS mh FROM blocks").fetchone()
    return (row["mh"] + 1) if (row and row["mh"] is not None) else 0

def db_get_last_block(conn):
    row = conn.execute("SELECT raw_json FROM blocks ORDER BY height DESC LIMIT 1").fetchone()
    return json.loads(row["raw_json"]) if row else None

def db_get_active_supernodes(conn):
    now = int(time.time())
    active = []
    for r in conn.execute("SELECT address, raw_json FROM supernodes").fetchall():
        info = json.loads(r["raw_json"])
        if info.get("status") == "ACTIVE" and now < int(info.get("unlock_timestamp", 0)):
            active.append(r["address"])
    return active

def distribute_tx_fee(conn, applied_fee):
    if applied_fee <= 0:
        return
    active_sn = db_get_active_supernodes(conn)
    if active_sn:
        founder_half = applied_fee // 2
        sn_pool = applied_fee - founder_half
        per_sn = sn_pool // len(active_sn)
        rem = sn_pool - (per_sn * len(active_sn))
        db_set_balance(conn, FOUNDER_ADDR, db_get_balance(conn, FOUNDER_ADDR) + founder_half + rem)
        for sn_addr in active_sn:
            db_set_balance(conn, sn_addr, db_get_balance(conn, sn_addr) + per_sn)
            row_sn = conn.execute("SELECT raw_json FROM supernodes WHERE address = ?", (sn_addr,)).fetchone()
            if row_sn:
                info = json.loads(row_sn["raw_json"])
                info["tx_fees_earned_units"] = int(info.get("tx_fees_earned_units", 0)) + per_sn
                conn.execute("UPDATE supernodes SET raw_json = ? WHERE address = ?", (json.dumps(info), sn_addr))
    else:
        db_set_balance(conn, FOUNDER_ADDR, db_get_balance(conn, FOUNDER_ADDR) + applied_fee)

def bimbo_algorithm_hash(height, prev_hash, merkle_data, miner_addr, nonce):
    payload = f"{height}:{prev_hash}:{merkle_data}:{miner_addr}:{nonce}".encode('utf-8')
    round1 = hashlib.sha256(payload).digest()
    mixed = bytes([b ^ 0x5A for b in round1]) + str(nonce).encode('utf-8')
    return hashlib.sha256(mixed).hexdigest()

def derive_address_from_pub_key(pub_hex):
    try:
        clean_pub = str(pub_hex).strip().lower()
        if len(clean_pub) == 128:
            pub_bytes = b'\x04' + bytes.fromhex(clean_pub)
        elif len(clean_pub) == 130 and clean_pub.startswith("04"):
            pub_bytes = bytes.fromhex(clean_pub)
        else:
            return None
        sha = hashlib.sha256(pub_bytes).digest()
        rip = hashlib.new('ripemd160', sha).digest()
        addr_version = b'\x16' + rip
        addr_b58 = base58.b58encode_check(addr_version).decode('utf-8')
        return "bm2c" + addr_b58[1:36]
    except Exception:
        return None

def verify_client_signature(pub_hex, message_str, sig_hex):
    try:
        clean_pub = str(pub_hex).strip().lower()
        if len(clean_pub) == 130 and clean_pub.startswith("04"):
            clean_pub = clean_pub[2:]
        if len(clean_pub) != 128:
            return False
        vk = ecdsa.VerifyingKey.from_string(bytes.fromhex(clean_pub), curve=ecdsa.SECP256k1)
        sig_bytes = bytes.fromhex(str(sig_hex).strip().lower())
        return vk.verify(sig_bytes, message_str.encode('utf-8'), hashfunc=hashlib.sha256)
    except Exception:
        return False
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

def process_signed_transaction(pub_hex, sig_hex, ts, to_addr, raw_amount, broadcast=True):
    try:
        amount_units = int(round(float(raw_amount) * DECIMALS_MULTIPLIER))
    except Exception:
        return False, "Suma invalida", 400

    from_addr = derive_address_from_pub_key(pub_hex)
    if not from_addr or not to_addr.startswith("bm2c") or amount_units <= 0:
        return False, "Date tranzactie invalide", 400
    if from_addr == to_addr:
        return False, "Nu poti trimite catre aceeasi adresa", 400

    if abs(int(time.time()) - ts) > 300:
        return False, "Tranzactie expirata (verifica ceasul dispozitivului)", 400

    msg_to_verify = f"SEND:{from_addr}:{to_addr}:{raw_amount}:{ts}"
    if not verify_client_signature(pub_hex, msg_to_verify, sig_hex):
        return False, "Semnatura criptografica invalida!", 403

    tx_hash = hashlib.sha256(f"{from_addr}{to_addr}{amount_units}{ts}{sig_hex}".encode()).hexdigest()
    applied_fee = 0 if from_addr == FOUNDER_ADDR else TX_FEE_UNITS
    total_required = amount_units + applied_fee

    with DB_LOCK:
        conn = get_db()
        existing_tx = conn.execute("SELECT tx_hash FROM transactions WHERE tx_hash = ?", (tx_hash,)).fetchone()
        if existing_tx:
            conn.close()
            return True, f"Tranzactie deja procesata | Hash: {tx_hash[:16]}...", 200

        sender_bal = db_get_balance(conn, from_addr)
        if sender_bal < total_required:
            conn.close()
            return False, f"Fonduri insuficiente (necesar suma + taxa {applied_fee / DECIMALS_MULTIPLIER:.4f} BMC)", 400

        db_set_balance(conn, from_addr, sender_bal - total_required)
        db_set_balance(conn, to_addr, db_get_balance(conn, to_addr) + amount_units)
        distribute_tx_fee(conn, applied_fee)

        tx_obj = {
            "tx_hash": tx_hash,
            "from": from_addr,
            "to": to_addr,
            "amount": amount_units / DECIMALS_MULTIPLIER,
            "fee": applied_fee / DECIMALS_MULTIPLIER,
            "timestamp": ts
        }
        MEMPOOL.append(tx_obj)
        conn.execute("INSERT INTO transactions VALUES (?, ?, ?, ?, ?, ?, ?)", (tx_hash, from_addr, to_addr, tx_obj["amount"], tx_obj["fee"], ts, json.dumps(tx_obj)))
        conn.commit()
        conn.close()

    if broadcast:
        broadcast_tx_parallel({
            "public_key": pub_hex,
            "signature": sig_hex,
            "timestamp": ts,
            "to": to_addr,
            "amount": raw_amount
        })

    return True, f"Tranzactie validata de Super Nod & propagata! Hash: {tx_hash[:16]}...", 200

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

                with DB_LOCK:
                    c_h = get_db()
                    curr_h = db_get_block_count(c_h)
                    c_h.close()

                fetch_from = max(0, curr_h - 1)
                rb = requests.get(f"{seed}/api/blocks?from={fetch_from}&to={curr_h + 2000}", timeout=6)
                if rb.status_code == 200:
                    new_blks = rb.json()
                    with DB_LOCK:
                        c2 = get_db()
                        for b in new_blks:
                            b_h = b.get("height")
                            local_cnt = db_get_block_count(c2)
                            if b_h == local_cnt - 1 and b_h > 0:
                                last_local = db_get_last_block(c2)
                                if (
                                    last_local
                                    and b.get("previous_hash") == last_local.get("previous_hash")
                                    and str(b.get("current_hash", "z")) < str(last_local.get("current_hash", "z"))
                                ):
                                    c2.execute("INSERT OR REPLACE INTO blocks VALUES (?, ?, ?, ?, ?)", (b_h, b["timestamp"], b["current_hash"], b["previous_hash"], json.dumps(b)))
                            elif b_h == local_cnt:
                                c2.execute("INSERT INTO blocks VALUES (?, ?, ?, ?, ?)", (b_h, b["timestamp"], b["current_hash"], b["previous_hash"], json.dumps(b)))

                        rf = requests.get(f"{seed}/api/failover-state", timeout=5)
                        if rf.status_code == 200:
                            fstate = rf.json()
                            for addr, val_str in fstate.get("balances", {}).items():
                                db_set_balance(c2, addr, int(val_str))
                            for sn_addr, sn_obj in fstate.get("supernodes", {}).items():
                                c2.execute("INSERT OR REPLACE INTO supernodes VALUES (?, ?)", (sn_addr, json.dumps(sn_obj)))
                            for pid, pinfo in fstate.get("peers", {}).items():
                                c2.execute("INSERT OR REPLACE INTO peers VALUES (?, ?)", (pid, json.dumps(pinfo)))
                            if "dev_sold_units" in fstate:
                                c2.execute("INSERT OR REPLACE INTO meta VALUES ('dev_sold_units', ?)", (str(fstate["dev_sold_units"]),))
                        c2.commit()
                        c2.close()
                    synced_this_round = True
                    break
            except Exception:
                if seed == PRIMARY_HTTP:
                    PRIMARY_ONLINE = False

        if not synced_this_round and AUTHORIZED:
            with DB_LOCK:
                conn = get_db()
                tx_to_mine = MEMPOOL.copy()
                MEMPOOL.clear()
                next_h = db_get_block_count(conn)
                last_b = db_get_last_block(conn)
                prev_h = last_b["current_hash"] if last_b else hashlib.sha256("bimbo-mainnet-genesis".encode()).hexdigest()
                curr_h = hashlib.sha256(f"{next_h}{time.time()}{json.dumps(tx_to_mine)}{prev_h}{SUPERNODE_ADDR}".encode()).hexdigest()
                new_block = {
                    "height": next_h,
                    "timestamp": time.strftime("%H:%M:%S"),
                    "transactions": tx_to_mine,
                    "previous_hash": prev_h,
                    "current_hash": curr_h,
                    "validator_supernode": SUPERNODE_ADDR
                }
                conn.execute("INSERT INTO blocks VALUES (?, ?, ?, ?, ?)", (next_h, new_block["timestamp"], curr_h, prev_h, json.dumps(new_block)))
                conn.commit()
                conn.close()
        time.sleep(2.5)
def handle_stratum_or_failover(conn):
    conn.settimeout(30.0)
    buffer = ""
    try:
        while True:
            data = conn.recv(4096).decode('utf-8')
            if not data:
                break
            buffer += data
            while "\n" in buffer:
                line, buffer = buffer.split("\n", 1)
                if not line.strip():
                    continue
                try:
                    req = json.loads(line)
                    method = req.get("method")
                    req_id = req.get("id")
                    params = req.get("params", [])
                    db = get_db()
                    if method == "server.version":
                        res = {"jsonrpc": "2.0", "result": ["BimboSuperNode 2.0", "1.4"], "id": req_id}
                    elif method == "blockchain.headers.subscribe":
                        res = {"jsonrpc": "2.0", "result": {"hex": "0" * 64, "height": db_get_block_count(db)}, "id": req_id}
                    elif method == "server.ping":
                        res = {"jsonrpc": "2.0", "result": None, "id": req_id}
                    elif method == "mining.getwork":
                        with DB_LOCK:
                            height = db_get_block_count(db)
                            last_b = db_get_last_block(db)
                            prev_hash = last_b["current_hash"] if last_b else hashlib.sha256("bimbo-mainnet-genesis".encode()).hexdigest()
                            tx_summary = hashlib.sha256(json.dumps(MEMPOOL).encode()).hexdigest()
                            res = {"jsonrpc": "2.0", "result": {"height": height, "prev_hash": prev_hash, "merkle_data": tx_summary, "difficulty": GPU_DIFFICULTY}, "id": req_id}
                    elif method == "mining.submit":
                        if not isinstance(params, list) or len(params) < 3:
                            res = {"jsonrpc": "2.0", "error": "Parametri invalizi", "id": req_id}
                        else:
                            miner_addr = str(params[0]).strip()
                            sub_height = int(params[1])
                            nonce = int(params[2])
                            with DB_LOCK:
                                current_height = db_get_block_count(db)
                                last_b = db_get_last_block(db)
                                prev_hash = last_b["current_hash"] if last_b else hashlib.sha256("bimbo-mainnet-genesis".encode()).hexdigest()
                                tx_summary = hashlib.sha256(json.dumps(MEMPOOL).encode()).hexdigest()
                                if not miner_addr.startswith("bm2c"):
                                    res = {"jsonrpc": "2.0", "result": {"accepted": False, "reason": "Adresa bm2c invalida"}, "id": req_id}
                                elif sub_height != current_height:
                                    res = {"jsonrpc": "2.0", "result": {"accepted": False, "reason": "Bloc expirat (stale)"}, "id": req_id}
                                else:
                                    candidate_hash = bimbo_algorithm_hash(current_height, prev_hash, tx_summary, miner_addr, nonce)
                                    if candidate_hash.startswith("0" * GPU_DIFFICULTY):
                                        now_ts = int(time.time())
                                        ms = db.execute("SELECT * FROM miner_stats WHERE address = ?", (miner_addr,)).fetchone()
                                        if ms and (ms["session_end"] - now_ts) > (LOCK_DURATION_48H - MINER_COOLDOWN_SECONDS):
                                            rem_h = int((ms["session_end"] - now_ts - (LOCK_DURATION_48H - MINER_COOLDOWN_SECONDS)) // 3600) + 1
                                            res = {"jsonrpc": "2.0", "result": {"accepted": False, "reason": f"Rata fixa activa: urmatoarea recompensa peste ~{rem_h}h"}, "id": req_id}
                                        else:
                                            tx_to_mine = MEMPOOL.copy()
                                            MEMPOOL.clear()
                                            reward_paid = 0
                                            pool_bal = db_get_balance(db, MINING_POOL_ADDR)
                                            if pool_bal >= GPU_BLOCK_REWARD:
                                                db_set_balance(db, MINING_POOL_ADDR, pool_bal - GPU_BLOCK_REWARD)
                                                fee_units = (GPU_BLOCK_REWARD * GPU_POOL_FEE_PERCENT) // 100
                                                miner_units = GPU_BLOCK_REWARD - fee_units
                                                db_set_balance(db, FOUNDER_ADDR, db_get_balance(db, FOUNDER_ADDR) + fee_units)

                                                pend = (int(ms["pending_units"]) if ms else 0) + miner_units
                                                b_claimed = ms["bonus_claimed"] if ms else 0
                                                db.execute("INSERT OR REPLACE INTO miner_stats VALUES (?, ?, ?, ?)", (miner_addr, now_ts + LOCK_DURATION_48H, str(pend), b_claimed))
                                                reward_paid = miner_units / DECIMALS_MULTIPLIER

                                            new_block = {
                                                "height": current_height,
                                                "timestamp": time.strftime("%H:%M:%S"),
                                                "transactions": tx_to_mine,
                                                "previous_hash": prev_hash,
                                                "current_hash": candidate_hash,
                                                "miner": miner_addr,
                                                "nonce": nonce
                                            }
                                            db.execute("INSERT INTO blocks VALUES (?, ?, ?, ?, ?)", (current_height, new_block["timestamp"], candidate_hash, prev_hash, json.dumps(new_block)))
                                            db.commit()
                                            res = {"jsonrpc": "2.0", "result": {"accepted": True, "hash": candidate_hash, "reward": reward_paid, "lock_hours": 48}, "id": req_id}
                                    else:
                                        res = {"jsonrpc": "2.0", "result": {"accepted": False, "reason": "Hash invalid"}, "id": req_id}
                    else:
                        res = {"jsonrpc": "2.0", "result": {}, "id": req_id}
                    db.close()
                    conn.sendall((json.dumps(res) + "\n").encode('utf-8'))
                except Exception:
                    pass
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
    conn = get_db()
    h = db_get_block_count(conn)
    conn.close()
    return jsonify({
        "node_type": "Bimbo SuperNode (Full Archive + Parallel Server)",
        "authorized": AUTHORIZED,
        "fee_eligible": AUTHORIZED,
        "primary_online": PRIMARY_ONLINE,
        "archived_blocks_total": h,
        "known_peers": len(KNOWN_PEERS),
        "collateral_details": SN_INFO
    })

@app.route('/api/peers')
def serve_peers():
    return jsonify({
        "primary_seed": {"http_url": PRIMARY_HTTP, "rpc_host": PRIMARY_RPC_HOST, "rpc_port": PRIMARY_RPC_PORT},
        "peers": KNOWN_PEERS
    })

@app.route('/api/stats')
def serve_stats():
    conn = get_db()
    pool_bal = db_get_balance(conn, MINING_POOL_ADDR)
    dist = (MINING_POOL_SUPPLY - pool_bal) / DECIMALS_MULTIPLIER
    rem = pool_bal / DECIMALS_MULTIPLIER
    sold_row = conn.execute("SELECT v FROM meta WHERE k = 'dev_sold_units'").fetchone()
    sold_units = int(sold_row["v"]) if sold_row else 0
    rem_sn = (SUPERNODE_MAX_DEV_POOL_UNITS - sold_units) / DECIMALS_MULTIPLIER
    height = db_get_block_count(conn)
    active_sn = len(db_get_active_supernodes(conn))
    conn.close()
    return jsonify({
        "height": height,
        "distributed": f"{dist:.8f} BMC",
        "remaining": f"{rem:.8f} BMC",
        "active_supernodes": active_sn,
        "supernode_pool_remaining": f"{rem_sn:,.0f} BMC"
    })

@app.route('/api/blocks')
def serve_blocks():
    s = int(request.args.get("from", 0))
    e = int(request.args.get("to", s + 2000))
    with DB_LOCK:
        conn = get_db()
        rows = [json.loads(r["raw_json"]) for r in conn.execute("SELECT raw_json FROM blocks WHERE height BETWEEN ? AND ? ORDER BY height ASC", (s, e)).fetchall()]
        conn.close()
    return jsonify(rows)

@app.route('/api/latest-blocks')
def serve_latest_blocks():
    with DB_LOCK:
        conn = get_db()
        rows = [json.loads(r["raw_json"]) for r in conn.execute("SELECT raw_json FROM blocks ORDER BY height DESC LIMIT 10").fetchall()]
        conn.close()
    return jsonify(rows)

@app.route('/api/wallet/derive', methods=['POST'])
def serve_derive_wallet():
    data = request.json if request.is_json else {}
    addr = derive_address_from_pub_key(data.get("public_key", ""))
    if not addr:
        return jsonify({"error": "Cheie publica invalida"}), 400
    return jsonify({"address": addr})

@app.route('/api/wallet/state')
def serve_wallet_state():
    addr = request.args.get("address", "").strip()
    with DB_LOCK:
        conn = get_db()
        bal_units = db_get_balance(conn, addr)
        ms = conn.execute("SELECT * FROM miner_stats WHERE address = ?", (addr,)).fetchone()
        conn.close()
    return jsonify({
        "balance": f"{bal_units / DECIMALS_MULTIPLIER:.8f}",
        "pending": f"{(int(ms['pending_units']) if ms else 0) / DECIMALS_MULTIPLIER:.8f}",
        "session_end": ms["session_end"] if ms else 0
    })

@app.route('/api/wallet/send', methods=['POST'])
def serve_wallet_send():
    data = request.json if request.is_json else {}
    ok, msg, code = process_signed_transaction(
        data.get("public_key", ""), data.get("signature", ""),
        int(data.get("timestamp", 0)), (data.get("to") or data.get("recipient") or "").strip(),
        data.get("amount", 0), broadcast=True
    )
    if not ok:
        return jsonify({"error": msg}), code
    return jsonify({"result": "success", "message": msg}), 200

@app.route('/api/p2p/tx', methods=['POST'])
def serve_p2p_tx():
    data = request.json if request.is_json else {}
    ok, msg, code = process_signed_transaction(
        data.get("public_key", ""), data.get("signature", ""),
        int(data.get("timestamp", 0)), (data.get("to") or data.get("recipient") or "").strip(),
        data.get("amount", 0), broadcast=False
    )
    if not ok:
        return jsonify({"error": msg}), code
    return jsonify({"result": "synced", "message": msg}), 200

@app.route('/api/state/snapshot')
@app.route('/api/failover-state')
def serve_failover_state():
    with DB_LOCK:
        conn = get_db()
        bals = {r["address"]: r["balance_units"] for r in conn.execute("SELECT address, balance_units FROM balances").fetchall()}
        sns = {r["address"]: json.loads(r["raw_json"]) for r in conn.execute("SELECT address, raw_json FROM supernodes").fetchall()}
        peers = {r["peer_id"]: json.loads(r["raw_json"]) for r in conn.execute("SELECT peer_id, raw_json FROM peers").fetchall()}
        sold_row = conn.execute("SELECT v FROM meta WHERE k = 'dev_sold_units'").fetchone()
        height = db_get_block_count(conn)
        conn.close()
    return jsonify({
        "height": height,
        "balances": bals,
        "supernodes": sns,
        "peers": peers,
        "dev_sold_units": sold_row["v"] if sold_row else "0"
    })

if __name__ == '__main__':
    print(f"Pornire Super Nod Autonom P2P pentru {SUPERNODE_ADDR}...")
    threading.Thread(target=supernode_sync_loop, daemon=True).start()
    threading.Thread(target=supernode_rpc_server, daemon=True).start()
    app.run(host='0.0.0.0', port=LOCAL_WEB_PORT, threaded=True)

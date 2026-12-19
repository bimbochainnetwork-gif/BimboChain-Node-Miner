import json
import time
import random
import hashlib
import socket
import requests

MINER_ADDR = "bm2cPUNE_AICI_ADRESA_TA"
SEED_HTTP_NODES = ["https://bimbochain.com"]
RPC_NODES = [("wss://bimborpc.com", 443), ("bimborpc.com", 50002)]
GPU_BATCH_SIZE = 2_000_000
RAM_BATCH_SIZE = 250_000

OPENCL_KERNEL = """
inline uint rotr(uint x, uint n) { return (x >> n) | (x << (32 - n)); }

void sha256_transform(uint state[8], const uchar block[64]) {
    const uint k[64] = {
        0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
        0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
        0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
        0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
        0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
        0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
        0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
        0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2
    };
    uint w[64];
    for (int i = 0; i < 16; ++i)
        w[i] = ((uint)block[i*4] << 24) | ((uint)block[i*4+1] << 16) | ((uint)block[i*4+2] << 8) | ((uint)block[i*4+3]);
    for (int i = 16; i < 64; ++i) {
        uint s0 = rotr(w[i-15], 7) ^ rotr(w[i-15], 18) ^ (w[i-15] >> 3);
        uint s1 = rotr(w[i-2], 17) ^ rotr(w[i-2], 19) ^ (w[i-2] >> 10);
        w[i] = w[i-16] + s0 + w[i-7] + s1;
    }
    uint a = state[0], b = state[1], c = state[2], d = state[3];
    uint e = state[4], f = state[5], g = state[6], h = state[7];
    for (int i = 0; i < 64; ++i) {
        uint S1 = rotr(e, 6) ^ rotr(e, 11) ^ rotr(e, 25);
        uint ch = (e & f) ^ ((~e) & g);
        uint temp1 = h + S1 + ch + k[i] + w[i];
        uint S0 = rotr(a, 2) ^ rotr(a, 13) ^ rotr(a, 22);
        uint maj = (a & b) ^ (a & c) ^ (b & c);
        uint temp2 = S0 + maj;
        h = g; g = f; f = e; e = d + temp1;
        d = c; c = b; b = a; a = temp1 + temp2;
    }
    state[0] += a; state[1] += b; state[2] += c; state[3] += d;
    state[4] += e; state[5] += f; state[6] += g; state[7] += h;
}

void sha256_bytes(const uchar *data, uint len, uchar out[32]) {
    uint state[8] = {0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19};
    uchar buf[64];
    uint i = 0;
    while (i + 64 <= len) {
        for (int j = 0; j < 64; ++j) buf[j] = data[i + j];
        sha256_transform(state, buf);
        i += 64;
    }
    uint rem = len - i;
    for (uint j = 0; j < rem; ++j) buf[j] = data[i + j];
    buf[rem++] = 0x80;
    if (rem > 56) {
        while (rem < 64) buf[rem++] = 0;
        sha256_transform(state, buf);
        rem = 0;
    }
    while (rem < 56) buf[rem++] = 0;
    ulong bit_len = (ulong)len * 8UL;
    for (int j = 0; j < 8; ++j) buf[56 + j] = (uchar)((bit_len >> ((7 - j) * 8)) & 0xFF);
    sha256_transform(state, buf);
    for (int j = 0; j < 8; ++j) {
        out[j*4] = (uchar)((state[j] >> 24) & 0xFF);
        out[j*4+1] = (uchar)((state[j] >> 16) & 0xFF);
        out[j*4+2] = (uchar)((state[j] >> 8) & 0xFF);
        out[j*4+3] = (uchar)(state[j] & 0xFF);
    }
}

uint ulong_to_ascii(ulong val, uchar *dst) {
    if (val == 0) { dst[0] = '0'; return 1; }
    uchar tmp[24];
    uint n = 0;
    while (val > 0) { tmp[n++] = (uchar)('0' + (val % 10UL)); val /= 10UL; }
    for (uint i = 0; i < n; ++i) dst[i] = tmp[n - 1 - i];
    return n;
}

__kernel void bimbo_gpu_mine(
    __global const uchar *prefix,
    const uint prefix_len,
    const ulong start_nonce,
    const uint target_zero_nibbles,
    __global ulong *found_nonce,
    __global uint *found_flag
) {
    if (*found_flag != 0 || prefix_len > 220) return;
    ulong nonce = start_nonce + get_global_id(0);
    uchar payload[256];
    for (uint i = 0; i < prefix_len; ++i) payload[i] = prefix[i];
    uchar nonce_str[24];
    uint n_len = ulong_to_ascii(nonce, nonce_str);
    for (uint i = 0; i < n_len; ++i) payload[prefix_len + i] = nonce_str[i];

    uchar round1[32];
    sha256_bytes(payload, prefix_len + n_len, round1);

    uchar mixed[64];
    for (int i = 0; i < 32; ++i) mixed[i] = round1[i] ^ 0x5A;
    for (uint i = 0; i < n_len; ++i) mixed[32 + i] = nonce_str[i];

    uchar final_hash[32];
    sha256_bytes(mixed, 32 + n_len, final_hash);

    uint full_bytes = target_zero_nibbles / 2;
    for (uint i = 0; i < full_bytes; ++i) {
        if (final_hash[i] != 0) return;
    }
    if ((target_zero_nibbles % 2) == 1 && (final_hash[full_bytes] & 0xF0) != 0) return;

    if (atomic_cmpxchg(found_flag, 0, 1) == 0) {
        *found_nonce = nonce;
    }
}
"""
def bimbo_algorithm_hash(height, prev_hash, merkle_data, miner_addr, nonce):
    payload = f"{height}:{prev_hash}:{merkle_data}:{miner_addr}:{nonce}".encode("utf-8")
    round1 = hashlib.sha256(payload).digest()
    mixed = bytes([b ^ 0x5A for b in round1]) + str(nonce).encode("utf-8")
    return hashlib.sha256(mixed).hexdigest()

def refresh_rpc_nodes():
    global RPC_NODES, SEED_HTTP_NODES
    discovered_rpc = [("wss://bimborpc.com", 443), ("bimborpc.com", 50002)]
    discovered_http = list(SEED_HTTP_NODES)

    for base_url in list(SEED_HTTP_NODES):
        try:
            r = requests.get(f"{base_url.rstrip('/')}/api/peers", timeout=4)
            if r.status_code == 200:
                data = r.json()
                for p in data.get("peers", []):
                    if p.get("role") in ("supernode", "simple"):
                        host = p.get("rpc_host")
                        port = int(p.get("rpc_port", 50002))
                        if host and (host, port) not in discovered_rpc:
                            discovered_rpc.append((host, port))
                        h_url = p.get("http_url", "").rstrip("/")
                        if h_url and h_url not in discovered_http:
                            discovered_http.append(h_url)
                if len(discovered_rpc) > 1:
                    RPC_NODES = discovered_rpc
                    SEED_HTTP_NODES = discovered_http
                    return
        except Exception:
            continue

def _send_rpc_single(host, port, payload_str):
    if host.startswith("ws://") or host.startswith("wss://"):
        import websocket
        ws = websocket.create_connection(host, timeout=6)
        try:
            ws.send_binary(payload_str.encode("utf-8"))
            resp = ws.recv()
            if isinstance(resp, bytes):
                resp = resp.decode("utf-8")
            return json.loads(resp.strip())
        finally:
            ws.close()
    else:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(5.0)
            s.connect((host, port))
            s.sendall(payload_str.encode("utf-8"))
            return json.loads(s.recv(8192).decode("utf-8").strip())

def rpc_call(method, params=None):
    payload_str = json.dumps({"jsonrpc": "2.0", "method": method, "params": params or [], "id": 1}) + "\n"
    for host, port in list(RPC_NODES):
        try:
            return _send_rpc_single(host, port, payload_str)
        except Exception:
            continue
    refresh_rpc_nodes()
    for host, port in list(RPC_NODES):
        try:
            return _send_rpc_single(host, port, payload_str)
        except Exception:
            continue
    raise ConnectionError("Niciun nod RPC disponibil momentan")

def mine_with_cpu_and_ram(h, ph, md, diff, start_nonce):
    target = "0" * diff
    prefix_bytes = f"{h}:{ph}:{md}:{MINER_ADDR}:".encode("utf-8")
    base_sha = hashlib.sha256(prefix_bytes)

    for n in range(start_nonce, start_nonce + RAM_BATCH_SIZE):
        n_bytes = str(n).encode("utf-8")
        r1_ctx = base_sha.copy()
        r1_ctx.update(n_bytes)
        round1 = r1_ctx.digest()
        mixed = bytes([b ^ 0x5A for b in round1]) + n_bytes
        if hashlib.sha256(mixed).hexdigest().startswith(target):
            return n, start_nonce + RAM_BATCH_SIZE

    return None, start_nonce + RAM_BATCH_SIZE

def mine_gpu_or_cpu_ram():
    refresh_rpc_nodes()
    last_refresh = time.time()
    try:
        import pyopencl as cl
        import numpy as np
        devs = [d for p in cl.get_platforms() for d in p.get_devices()]
        ctx = cl.Context([devs[0]])
        queue = cl.CommandQueue(ctx)
        prg = cl.Program(ctx, OPENCL_KERNEL).build()
        print(f"[GPU MINER] Placa video activa: {devs[0].name.strip()}", flush=True)

        nonce = random.randint(1, 10_000_000)
        last_height = -1
        while True:
            try:
                if time.time() - last_refresh > 60:
                    refresh_rpc_nodes()
                    last_refresh = time.time()

                work = rpc_call("mining.getwork").get("result", {})
                h, ph, md, diff = work["height"], work["prev_hash"], work["merkle_data"], int(work["difficulty"])
                if h != last_height:
                    nonce = random.randint(1, 10_000_000)
                    last_height = h

                prefix_bytes = np.frombuffer(f"{h}:{ph}:{md}:{MINER_ADDR}:".encode("utf-8"), dtype=np.uint8)
                found_nonce = np.zeros(1, dtype=np.uint64)
                found_flag = np.zeros(1, dtype=np.uint32)

                mf = cl.mem_flags
                buf_pref = cl.Buffer(ctx, mf.READ_ONLY | mf.COPY_HOST_PTR, hostbuf=prefix_bytes)
                buf_nonce = cl.Buffer(ctx, mf.READ_WRITE | mf.COPY_HOST_PTR, hostbuf=found_nonce)
                buf_flag = cl.Buffer(ctx, mf.READ_WRITE | mf.COPY_HOST_PTR, hostbuf=found_flag)

                prg.bimbo_gpu_mine(
                    queue, (GPU_BATCH_SIZE,), None,
                    buf_pref, np.uint32(len(prefix_bytes)), np.uint64(nonce), np.uint32(diff),
                    buf_nonce, buf_flag
                )
                queue.finish()
                cl.enqueue_copy(queue, found_flag, buf_flag)

                if found_flag[0] == 1:
                    cl.enqueue_copy(queue, found_nonce, buf_nonce)
                    win_nonce = int(found_nonce[0])
                    if bimbo_algorithm_hash(h, ph, md, MINER_ADDR, win_nonce).startswith("0" * diff):
                        res = rpc_call("mining.submit", [MINER_ADDR, h, win_nonce])
                        print(f"[GPU BLOC MINAT #{h}] Raspuns server: {res}", flush=True)
                        if not res.get("result", {}).get("accepted") and "Rata fixa" in str(res.get("result", {}).get("reason", "")):
                            time.sleep(60)
                    nonce = random.randint(1, 10_000_000)
                    continue
                nonce += GPU_BATCH_SIZE
            except Exception as e:
                print(f"[GPU MINER] Reconectare: {e}", flush=True)
                time.sleep(2.0)

    except Exception as gpu_err:
        print(f"[CPU + RAM FALLBACK] OpenCL indisponibil ({gpu_err}), rulez pe CPU + RAM...", flush=True)
        nonce = random.randint(1, 10_000_000)
        last_height = -1
        while True:
            try:
                if time.time() - last_refresh > 60:
                    refresh_rpc_nodes()
                    last_refresh = time.time()

                work = rpc_call("mining.getwork").get("result", {})
                h, ph, md, diff = work["height"], work["prev_hash"], work["merkle_data"], int(work["difficulty"])
                if h != last_height:
                    nonce = random.randint(1, 10_000_000)
                    last_height = h

                win_nonce, next_nonce = mine_with_cpu_and_ram(h, ph, md, diff, nonce)
                if win_nonce is not None:
                    res = rpc_call("mining.submit", [MINER_ADDR, h, win_nonce])
                    print(f"[CPU+RAM BLOC MINAT #{h}] Raspuns server: {res}", flush=True)
                    if not res.get("result", {}).get("accepted") and "Rata fixa" in str(res.get("result", {}).get("reason", "")):
                        time.sleep(60)
                    nonce = random.randint(1, 10_000_000)
                else:
                    nonce = next_nonce
            except Exception as e:
                print(f"[CPU+RAM MINER] Reconectare: {e}", flush=True)
                time.sleep(2.0)

if __name__ == "__main__":
    print(f"Pornire miner GPU/CPU/RAM Bimbo Protocol pentru {MINER_ADDR}...", flush=True)
    mine_gpu_or_cpu_ram()

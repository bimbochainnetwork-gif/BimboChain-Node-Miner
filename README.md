# Bimbo Chain (BMC) — Official GPU Miner & Network Nodes

**Network Status:** `PRE-LAUNCH — OPEN MAINNET CLIENT SUITE`  
> ⚠️ **Note:** The live server currently runs the legacy Public Testnet (Web Wallet & Mobile Miner only). GPU Mining, Simple Nodes, and SuperNodes will activate automatically on Open Mainnet Launch Day.

* **Official Web Wallet & Cloud Miner:** [https://bimbochain.com](https://bimbochain.com)
* **Official Block Explorer:** [https://bimboscan.com](https://bimboscan.com)
* **Stratum RPC Endpoint:** `bimborpc.com:50002`

---

## Network Specifications

* **Max Supply:** `21,000,000 BMC` (18 Decimals)
* **Mining Pool Allocation:** `13,500,000 BMC`
* **Developer / Ecosystem Reserve:** `7,500,000 BMC`
* **Proof-of-Work Algorithm:** `BimboHash` (`SHA-256 -> XOR 0x5A -> SHA-256`)
* **GPU Block Reward:** `0.00002000 BMC` (48h pending lock, 5% pool fee)
* **Transaction Fee:** `0.0001 BMC` (50% Founder / 50% Active SuperNodes)

---

## 1. GPU, CPU & RAM Miner (`bimbo_gpu_miner.py`)

Supports AMD, NVIDIA & Intel GPUs via OpenCL with automatic **CPU + RAM pre-allocated nonce pool fallback**, dynamic P2P peer discovery, and automatic SuperNode / Community Node RPC failover.

```bash
pip install requests numpy pyopencl
# Edit MINER_ADDR = "bm2cYOUR_WALLET_ADDRESS" inside bimbo_gpu_miner.py
python bimbo_gpu_miner.py
```

---

## 2. Simple Community Node (`bimbo_simple_node.py`)

Lightweight pruned validator and relay node (Zero Rewards / no fee eligibility) storing the latest **10,000 blocks** locally, running a Stratum RPC relay (`port 50002`) and local HTTP API (`port 15497`) with parallel transaction broadcast and autonomous local chain failover if seed nodes go offline.

```bash
pip install flask requests
python bimbo_simple_node.py
```

---

## 3. Full Archive SuperNode (`bimbo_supernode.py`)

Unlimited SQLite block archive node with automatic P2P peer discovery, balance/state snapshots, Stratum RPC failover, parallel transaction propagation, and autonomous block production if the primary seed goes offline.

* **Requirements:** `25,000 BMC` locked + `$50,000` BTC collateral locked for 3–6 years via BimboWallet.
* **Rewards:** Proportional share of 50% of all network transaction fees.

```bash
pip install flask requests
# Edit SUPERNODE_ADDR = "bm2cYOUR_SUPERNODE_ADDRESS" inside bimbo_supernode.py
python bimbo_supernode.py
```

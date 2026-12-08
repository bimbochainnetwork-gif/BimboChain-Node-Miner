# Bimbo Chain ($BMC) — Technical Whitepaper

**A Hybrid Multi-Consensus Layer 1 Blockchain Combining GPU Proof-of-Work, BTC-Backed SuperNodes, Community Validator Nodes, and Mobile Cloud Mining**

* **Official Wallet & Cloud Miner:** [https://bimbochain.com](https://bimbochain.com)
* **Block Explorer (BimboScan):** [https://bimboscan.com](https://bimboscan.com)
* **Node & Miner Source Code:** [https://github.com/bimbochainnetwork-gif/BimboChain-Node-Miner)
* **Client Wallet & Android APK:** [https://github.com/bimbochainnetwork-gif/BimboWallet-Client/releases/tag/V1.0.0)

---

## 1. Executive Summary

Bimbo Chain (`$BMC`) is an independent, non-EVM Layer 1 blockchain designed to combine the cryptographic security and fixed scarcity of Bitcoin with accessible mobile participation and autonomous multi-tier node redundancy.

Unlike projects that rely on token inflation or continuous team token sales to fund infrastructure, Bimbo Chain operates on a self-sustaining dual-engine economic model:

* **Rewarded Mobile Cloud Mining** supported by integrated digital advertising (Google AdMob / AdSense).
* **Collateralized SuperNodes** backed by verifiable on-chain Bitcoin deposits and long-term token locks (3–6 years), reinforced by permissionless Community Validator Nodes for unbroken P2P continuity.

---

## 2. Core Network Specifications & Tokenomics

* **Coin Name:** Bimbo Chain
* **Ticker:** `$BMC`
* **Network Type:** Independent Layer 1 (Non-EVM)
* **Decimals:** `18` (`1 BMC = 10^18 base units`)
* **Maximum Supply (Hard Cap):** `21,000,000 BMC` (strictly enforced at the protocol level; zero inflation).

### Supply Allocation

| Allocation Pool | Amount (BMC) | Percentage | Purpose |
| :--- | :--- | :--- | :--- |
| **Mining Pool** | `13,500,000 BMC` | `64.29%` | Exclusively distributed to GPU/CPU/RAM PoW miners and Mobile Cloud Miners. |
| **Ecosystem & Founder Reserve** | `7,500,000 BMC` | `35.71%` | Exchange liquidity, ecosystem growth, and the dedicated 20-SuperNode allocation (`500,000 BMC` max). |

### Anti-Dump Scarcity Mechanics

* **Fixed Block & Session Reward:** `0.00002000 BMC` per valid GPU/CPU block or 48-hour mobile mining session.
* **48-Hour Pending Lock:** All newly mined rewards (both Proof-of-Work and Mobile Cloud Mining) enter a `Pending` state for 48 hours before becoming transferable, preventing immediate market dumping.
* **Transaction Fee:** `0.0001 BMC` per transaction (`50%` allocated to ecosystem maintenance and `50%` distributed proportionally among active SuperNodes).

---

## 3. Hybrid Multi-Consensus Architecture (The 4 Network Pillars)

Bimbo Chain unites four distinct operational layers into a single decentralized ecosystem:

### 3.1. Hardware Proof-of-Work (`BimboHash` & Bimbo Protocol)

* **Algorithm:** `BimboHash` — a custom double-stage cryptographic mixing function (`SHA-256 -> XOR 0x5A + Nonce -> SHA-256`).
* **Protocol:** Open Stratum JSON-RPC over TCP (`Port 50002`), supporting `mining.getwork` and `mining.submit` with dynamic P2P peer discovery across both SuperNodes and Community Simple Nodes.
* **Hardware Support:** Open-source OpenCL GPU miner (`bimbo_gpu_miner.py`) compatible with NVIDIA, AMD, and Intel GPUs, featuring an automatic **CPU + RAM pre-allocated nonce pool fallback** when OpenCL hardware is unavailable.
* **Reward Split:** `95%` to the miner (`Pending 48h`) and `5%` automatic protocol fee.

### 3.2. Autonomous Archive SuperNodes (Max 20 Worldwide)

* **Software:** `bimbo_supernode.py` (Unlimited SQLite block archive + real-time state & balance snapshot replication).
* **Entry & Collateral Requirement:** Operators acquire `25,000 BMC` from the dedicated developer pool (`500,000 BMC` total cap = `20 SuperNodes` maximum) by sending a minimum of `$50,000 USD` in Bitcoin to the official BTC collateral address (`3HeXcW8THGx8E2kvNnn51pX8uT9mZRJtar`), verified automatically on-chain.
* **Contractual Lock:** The `25,000 BMC` stake is locked on-chain for 3 to 6 years.
* **Validation, Rewards & Autonomous Failover:** Active SuperNodes perform full transaction validation, parallel P2P transaction broadcasting, Stratum RPC serving, and full blockchain archiving, earning a proportional share of **50% of all network transaction fees**. If the primary seed server goes offline, authorized SuperNodes seamlessly assume block production, wallet transfer processing, and mining traffic without downtime.

### 3.3. Community Simple Nodes (Permissionless Parallel Validators)

* **Software:** `bimbo_simple_node.py` (open to anyone with zero collateral required).
* **Full Relay, Validation & Failover Role:** Community Simple Nodes operate as full-capable parallel network servers (`HTTP Port 15497` and `Stratum RPC Port 50002`) with **Zero Rewards** (no transaction fee share). They verify block hash integrity, synchronize balance snapshots (`/api/failover-state`), validate and broadcast wallet transactions in parallel across all known peers, serve Stratum RPC miners, and autonomously sustain local chain continuity in failover mode if the primary server becomes unreachable.

### 3.4. Mobile Cloud Mining (48h Sessions)

* **Software:** Integrated directly into BimboWallet (Web & Android APK).
* **Role:** Enables everyday users to mine `0.00002000 BMC` per 48-hour session (`+6-hour bonus`) without draining device battery or CPU. Each session is backed by rewarded video advertisements, generating external fiat revenue to support project liquidity and development.

---

## 4. Security & 100% Non-Custodial Cryptography

* **Private Keys Never Leave Your Device:** Private keys are generated, encrypted, and stored **exclusively on the user's local device**. A user's private key **never leaves their device** and is never transmitted to, stored on, or accessible by Bimbo Chain servers, SuperNodes, or Community Simple Nodes. Because the architecture is strictly non-custodial, neither the Bimbo Chain team nor any node operator can ever access user funds or recover a lost private key.
* **100% Local Client-Side Signing (`ECDSA secp256k1`):** All wallet transfers and SuperNode operations are cryptographically signed locally on the user's device; only the public cryptographic signature and transaction payload are broadcast to the P2P network for verification.
* **Native Address Format:** Base58Check encoded addresses prefixed with `bm2c`.
* **Open-Source Auditability:** All node, miner, and client reference implementations are publicly verifiable on GitHub.

---

## 5. Legal & Compliance

* **Terms of Service:** [https://bimbochain.com](https://bimbochain.com)
* **Privacy Policy:** [https://bimbochain.com](https://bimbochain.com)

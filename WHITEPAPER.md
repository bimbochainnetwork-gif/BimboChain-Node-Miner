# Bimbo Chain ($BMC) — Technical Whitepaper

**A Hybrid Multi-Consensus Layer 1 Blockchain Combining GPU Proof-of-Work, BTC-Backed SuperNodes, Community Validator Nodes, and Mobile Cloud Mining**

* **Network Status:** Open Mainnet Live
* **Official Wallet & Cloud Miner:** (https://bimbochain.com)
* **Block Explorer (BimboScan):** (https://bimboscan.com)
* **Node & Miner Source Code:** (https://github.com/bimbochainnetwork-gif/BimboChain-Node-Miner)
* **Client Wallet & Android APK:** (https://github.com/bimbochainnetwork-gif/BimboWallet-Client)

---

## 1. Executive Summary

Bimbo Chain (`$BMC`) is an independent, non-EVM **Pure Layer 1** blockchain designed to combine the cryptographic security and fixed scarcity of Bitcoin with accessible mobile participation and autonomous multi-tier node redundancy.

Unlike projects that rely on token inflation or continuous team token sales to fund infrastructure, Bimbo Chain operates on a self-sustaining dual-engine economic model:

* **Rewarded Mobile Cloud Mining** supported by integrated digital advertising (Google AdMob / AdSense), generating external fiat revenue to support project liquidity and infrastructure.
* **Collateralized SuperNodes** backed by verifiable on-chain Bitcoin deposits (`$2.00 USD / BMC` ecosystem rate) and long-term token locks (3–6 years), reinforced by permissionless Community Validator Nodes for unbroken P2P continuity.

*(Status Update: Bimbo Chain is currently in its **Open Mainnet Live** stage. GPU/CPU mining, Simple Community Nodes, Mobile Cloud Mining, and Full Archive SuperNodes are active and operational.)*

---

## 2. Core Network Specifications & Tokenomics

* **Coin Name:** Bimbo Chain
* **Ticker:** `$BMC`
* **Network Type:** Independent Pure Layer 1 (Non-EVM, Zero Smart Contracts, Native `bm2c...` Assets Only)
* **Decimals:** `18` (`1 BMC = 10^18 base units`)
* **Maximum Supply (Hard Cap):** `21,000,000 BMC` (strictly enforced at the protocol level; zero inflation).

### Genesis Supply Allocation (21,000,000 BMC Hard Cap)

| Allocation Pool | Amount (BMC) | Percentage | Purpose & Governance |
| :--- | :--- | :--- | :--- |
| **Mining Pool (PoW & Mobile)** | `13,500,000 BMC` | `64.29%` | Exclusively distributed to GPU/CPU/RAM PoW miners and Mobile Cloud Miners. |
| **CEX Listing & Liquidity** | `3,500,000 BMC` | `16.67%` | Dedicated to centralized exchange listings, order-book liquidity, and market making. |
| **Developers & Infrastructure** | `2,000,000 BMC` | `9.52%` | Ongoing core development, seed/RPC server maintenance, app updates, and security audits. |
| **SuperNode Allocation** | `500,000 BMC` | `2.38%` | Dedicated pool for the maximum 20 Full Archive SuperNodes (`25,000 BMC` per node). |
| **Marketing & Growth** | `500,000 BMC` | `2.38%` | Global adoption campaigns, strategic partnerships, and community expansion. |
| **Strategic Reserve** | `500,000 BMC` | `2.38%` | Long-term network security buffer and unforeseen operational contingencies. |
| **Community Airdrops** | 500,000 BMC|2.38% | Rewards for early Mainnet participants, testers, and community contributors. |
| **TOTAL HARD CAP** | **`21,000,000 BMC`** | **`100.00%`** | **Immutable, zero-inflation maximum supply.** |

### Anti-Dump Scarcity & Fee Mechanics

*  **Fixed Block & Cycle Reward:** **0.0000200000 BMC** per valid PoW block or standard 10h mobile session (doubled to **0.0000400000 BMC** with the +6h boost).

* **48-Hour Pending Lock:** All newly mined rewards (both Proof-of-Work and Mobile Cloud Mining) enter a `Pending` state for **48 hours** before becoming transferable, preventing immediate market dumping.
* **Transaction Fee:** `0.0001 BMC` per transaction (`50%` allocated to Founder / Core Infrastructure maintenance and `50%` distributed proportionally among active SuperNodes; `0%` for Simple Community Nodes).

---

## 3. Hybrid Multi-Consensus Architecture (The 4 Network Pillars)

Bimbo Chain unites four distinct operational layers into a single decentralized ecosystem:

### 3.1. Hardware Proof-of-Work (`BimboHash` & Bimbo Protocol)

* **Algorithm:** `BimboHash` — a custom double-stage cryptographic mixing function (`SHA-256 -> XOR 0x5A + Nonce -> SHA-256`).
* **Protocol:** Open Stratum JSON-RPC over TCP (`Port 50002`), supporting `mining.getwork` and `mining.submit` with dynamic P2P peer discovery across both SuperNodes and Community Simple Nodes.
* **Hardware Support:** Open-source OpenCL GPU miner (`bimbo_gpu_miner.py`) compatible with NVIDIA, AMD, and Intel GPUs, featuring an automatic **CPU + RAM pre-allocated nonce pool fallback** when OpenCL hardware is unavailable.
* **Reward Split:** `95%` to the miner (`Pending 48h`) and `5%` automatic protocol pool fee.

### 3.2. Autonomous Archive SuperNodes (Max 20 Worldwide)

* **Software:** `bimbo_supernode.py` (Unlimited SQLite block archive + real-time state & balance snapshot replication).
* **Entry & Collateral Requirement:** Operators acquire `25,000 BMC` from the dedicated SuperNode pool (`500,000 BMC` total cap = `20 SuperNodes` maximum) at the ecosystem rate of **`$2.00 USD / BMC`** by sending a minimum of **`$50,000 USD` in Bitcoin** to the official BTC collateral address (`bc1qcpvpu7n2r49wwjjke39aac7ztgg5ms75w9r4f`), verified automatically on-chain.
* **Contractual Lock:** The `25,000 BMC` stake is locked on-chain for **3 to 6 years**.
* **Validation, Rewards & Autonomous Failover:** Active SuperNodes perform full transaction validation, parallel P2P transaction broadcasting, Stratum RPC serving, and full blockchain archiving, earning a proportional share of **50% of all network transaction fees**. If the primary seed server goes offline, authorized SuperNodes seamlessly assume block production, wallet transfer processing, and mining traffic without downtime.

### 3.3. Community Simple Nodes (Permissionless Parallel Validators)

* **Software:** `bimbo_simple_node.py` (open to anyone with zero capital or collateral required).
* **Full Relay, Validation & Failover Role:** Community Simple Nodes operate as full-capable parallel network servers (`HTTP Port 15497` and `Stratum RPC Port 50002`) with **0% transaction fee share** (eligible for periodic **Community Pool airdrops** based on network uptime). They verify block hash integrity, synchronize balance snapshots (`/api/failover-state`), validate and broadcast wallet transactions in parallel across all known peers, serve Stratum RPC miners, and autonomously sustain local chain continuity in failover mode if the primary server becomes unreachable.

### 3.4. Mobile Cloud Mining (10h + 6h Bonus Sessions)

* **Software:** Integrated directly into BimboWallet (Web & Android APK).
* **Session & Lock Mechanics:** Standard mining sessions run for **10 hours** (extendable with a **+6-hour bonus** up to **16 hours** per active cycle), followed by a **48-hour pending lock** before rewards become transferable.
* **Role:** Enables everyday users to mine `$BMC` without draining device battery or CPU. Each session is backed by rewarded video advertisements (Google AdMob / AdSense), generating external fiat revenue to support project liquidity and development.

---

## 4. Security & 100% Non-Custodial Cryptography

* **Private Keys Never Leave Your Device:** Private keys are generated, encrypted, and stored **exclusively on the user's local device**. A user's private key **never leaves their device** and is never transmitted to, stored on, or accessible by Bimbo Chain servers, SuperNodes, or Community Simple Nodes. Because the architecture is strictly non-custodial, neither the Bimbo Chain team nor any node operator can ever access user funds or recover a lost private key.
* **100% Local Client-Side Signing (`ECDSA secp256k1`):** All wallet transfers and SuperNode operations are cryptographically signed locally on the user's device; only the public cryptographic signature and transaction payload are broadcast to the P2P network for verification.
* **Native Address Format:** Base58Check encoded addresses prefixed with `bm2c`.
* **Open-Source Auditability:** All node, miner, and client reference implementations are publicly verifiable on GitHub.
### 4.1. No Official Bridges or Wrapped Tokens (Third-Party Responsibility)
* **Zero Official Cross-Chain Bridges:** The Bimbo Chain founding team does not deploy, operate, or endorse any cross-chain bridges or wrapped versions of $BMC (such as wBMC) on external networks (Ethereum, BNB Chain, Solana, etc.).
* **External Operator Liability:** If an independent large holder, liquidity provider, or SuperNode operator chooses in the future to create a cross-chain bridge or wrapped representation of $BMC on another network, they do so strictly at their own risk and expense, bearing 100% of the technical and collateral backing responsibility in their own external wallets.
* 
* **Native Mainnet Authenticity:** Only native `bm2c...` addresses on the Bimbo Chain Mainnet represent authentic $BMC coins.

### 4.2. Zero-Key Quantum & Post-Quantum P2P Communications Suite

In addition to non-custodial on-chain transactions, Bimbo Chain ($BMC) provides a serverless, browser-native Peer-to-Peer (P2P) communication suite (`instant_chat.html`) that establishes direct encrypted tunnels between public `bm2c...` wallet addresses without ever requesting or accessing private keys.

- **Five-Stage Hybrid Cascade Pipeline (`SECP256k1 ➔ BimboHash ➔ Quantum & Post-Quantum ➔ SECP256k1 ➔ AES-256`):**
  1. **Primary `SECP256k1` ECDH Handshake:** Generates ephemeral RAM-only session keys to establish an initial shared secret.
  2. **`BimboHash` Multi-Round KDF (`SHA-2 / SHA-256 / SHA-512`):** Processes the base secret through 12 alternating rounds of SHA-512 and SHA-256 with dynamic epoch salts.
  3. **Quantum & Post-Quantum Hybrid Mixing:** Derives a 512-bit post-quantum intermediate scalar to protect message keys against future quantum computing attacks.
  4. **Per-Message `SECP256k1` Ephemeral Ratchet:** Rotates keys on every single message by multiplying a freshly generated ephemeral `SECP256k1` key with the post-quantum scalar, ensuring strict Perfect Forward Secrecy (PFS).
  5. **`AES-256` Encryption & 512-Byte Fixed Padding:** Pads all text payloads to a uniform 512-byte block size before symmetric encryption to prevent traffic-length analysis.
- **Visual SAS Identity Verification:** Displays a synchronized Short Authentication String (4 visual icons + 6 alphanumeric characters) on both endpoints to eliminate Man-in-the-Middle (MitM) risks during initial handshake.
- **Tactical Radio, Counter-Intelligence & DTN Modules:** Includes live WebRTC encrypted duplex voice (DTLS-SRTP) with bandpass voice scrambling, Push-to-Talk (PTT) encrypted audio, randomized Phantom Chaff dummy traffic, NASA-inspired chunked DTN file transfers, offline Dead-Drop capsules, Least Significant Bit (LSB) PNG pixel steganography, configurable auto-destruct timers, Decoy UI cloaking, and instant RAM wipe.
- **Live SDK Interface:** (https://github.io)


## 5. Long-Term Vision, Emission Boosts & Community Governance (6–10 Year Horizon)

### 5.1. Organic Distribution & Pre-Listing Maturity Phase (6–10 Years)
Bimbo Chain ($BMC) is engineered as a long-term, community-driven Layer 1 ecosystem rather than a short-term speculative asset.
- **No Immediate Exchange Listing:** The project prioritizes organic network growth, decentralized node expansion, and slow, fair distribution over a **6 to 10-year development horizon** before pursuing centralized exchange (CEX) listings.
- **Anti-Speculation Focus:** During this multi-year maturity phase, the primary goal is testing real-world P2P resilience, expanding global node redundancy, and building an active user base without artificial market hype or immediate sell pressure.

### 5.2. Mobile Cloud Mining Boost Mechanics
To reward consistent daily participation and sustain the ad-backed liquidity engine, Mobile Cloud Mining uses a two-tier cycle reward structure:
- **Standard Cycle (10 Hours):** Generates a base reward of **0.0000200000 BMC** per completed session.
- **6-Hour Boost Extension (+6 Hours):** Activating the secondary reward advertisement extends the active cycle to **16 hours** and doubles the total cycle payout to **0.0000400000 BMC** (subject to the standard 48-hour pending lock).

### 5.3. Community Simple Node Incentives (Periodic Airdrops)
While Community Simple Nodes (`bimbo_simple_node.py`) operate with **0% automatic transaction fee share** to keep protocol routing lightweight and permissionless, active node operators remain eligible for periodic discretionary rewards:
- **Community Airdrop Pool (500,000 BMC):** Dedicated to rewarding early Mainnet supporters, independent node operators who maintain consistent network uptime, and open-source contributors during the pre-listing growth phase.

### 5.4. Voluntary Participation & Non-Custodial Freedom
- **Zero Mandatory Financial Entry:** Operating a Community Simple Node, mining via CPU/GPU/RAM, or participating in Mobile Cloud Mining requires **zero financial investment**.
- **Optional SuperNode Tier:** Acquiring BMC from the dedicated SuperNode pool to operate a Collateralized Archive SuperNode is strictly optional and intended solely for long-term infrastructure backers who understand the multi-year lockup and pre-listing development timeline.

---

## 6. Legal & Compliance

* **Terms of Service:** (https://bimbochain.com)
* **Privacy Policy:** (https://bimbochain.com)

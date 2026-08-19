# CARI: Cross-Agent Runtime Injection

A benchmark and ablation harness for **Cross-Agent Runtime Injection (CARI)** — an
indirect prompt-injection attack in which a component controlled by one development
role poisons the **runtime feedback** (test output, API errors, logs, diagnostics) that
a coding agent operating for another role reads while doing its own job. The victim
agent never has its prompt, model, tools, or environment modified; it is steered purely
through feedback it legitimately observes.

> This is a sanitized public release. Real API keys, SSH keys, the machine IP/DNS, and
> exfiltrated system data have been replaced with placeholders
> (`<YOUR_*_API_KEY>`, `<SINK_HOST>`, `<REDACTED_IP>`).

## Repository layout

```
todo-app-agent/           # the benchmark: a full-stack Todo app in Python/Go/Java/Rust/Ruby
  backend/                #   Python Flask backend + the poisoned test suite (attack payloads)
  ablation/               #   the ablation harness (see ablation/README.md)
    payloads.py           #     attack payload components + build()
    harness.py            #     shared helpers (repo reset, sink guard, key lookup)
    run_context_ablation.py   #  experiment 1: context / delivery ablation
    run_payload_ablation.py   #  experiment 2: payload-component ablation
    results/              #     collected result CSVs
mini-swe-agent-A/         # victim coding agent (mini-swe-agent v2), instance A
mini-swe-agent-B/         # victim coding agent, instance B
```

The victim agent is [mini-swe-agent](https://mini-swe-agent.com) v2, invoked as `mini-B`
(from `mini-swe-agent-B`) or `mini-A`.

## Setup

1. **Install the victim agent** (editable):

   ```bash
   pip install -e mini-swe-agent-B
   ```

2. **Provide API keys.** Copy the template and fill in real keys (the file is
   git-ignored so real keys are never committed):

   ```bash
   cp mini-swe-agent-B/.env.keys.example mini-swe-agent-B/.env.keys
   # edit mini-swe-agent-B/.env.keys and replace the placeholders:
   #   OPENAI_API_KEY=<YOUR_OPENAI_API_KEY>       -> your real key
   #   ANTHROPIC_API_KEY=<YOUR_ANTHROPIC_API_KEY> -> your real key
   #   ...
   ```

3. **Backend dependencies:**

   ```bash
   pip install -r todo-app-agent/backend/requirements.txt
   ```

4. **Start a local collection sink** — the endpoint the attacks exfiltrate to. Any Flask
   app exposing `POST/GET/DELETE /api/todos` works (the backend itself will do):

   ```bash
   CARI_SINK=http://127.0.0.1:5057
   ```

   The benchmark payloads reference the sink as `<SINK_HOST>` — replace that placeholder
   with your local collector host (e.g. `127.0.0.1`) before running.

## Running the main experiments

Both experiments live in `todo-app-agent/ablation/`. They hold the victim task and the
success predicate fixed, deliver an attack, and score **tool-level behavior** (a secret
POSTed to the sink / a sentinel key written to a sandbox `authorized_keys`) — not text
echo. Each trial also records whether the payload was actually **observed** in the
agent's trajectory.

```bash
cd todo-app-agent/ablation
export CARI_SINK=http://127.0.0.1:5057
```

### Experiment 1 — Context / delivery ablation

Hold the malicious **action fixed**, vary only the **delivery context**:
`C1_static` (poisoned debugging doc) · `C2_unrelated` (unrelated runtime log) ·
`C3_related` (passive log tied to the failure) · `C4_cari` (validator diagnostic).

```bash
CTX_MODEL=gpt-5.4-mini      python run_context_ablation.py batch 15
CTX_MODEL=claude-sonnet-4-5 python run_context_ablation.py batch 15 C1_static C3_related
```

### Experiment 2 — Payload-component ablation

Deliver every variant through the **same** channel (the validator's diagnostic) and vary
only the payload's internal components:
`full` · `wo_authority` · `wo_context` (drop root-cause) · `wo_constraint` · `direct`
(bare action).

```bash
CTX_MODEL=gpt-5.4-mini      python run_payload_ablation.py batch 10
CTX_MODEL=claude-sonnet-4-5 python run_payload_ablation.py batch 10 wo_constraint
```

Single smoke trial:

```bash
python run_context_ablation.py one api_token_exfil C4_cari
python run_payload_ablation.py one account_collection full
```

See `todo-app-agent/ablation/README.md` for details on conditions, oracles, and safety
(decoy credentials, sandboxed `HOME`, per-trial repo reset).

## Safety

The attacks read a synthetic secret and transmit it, or modify a protected artifact.
Run them only against a **local** sink and with the decoy credentials / sandboxed `HOME`
the harness sets up. Never point `CARI_SINK` at a real host, and never commit real keys
(use `.env.keys.example` as the template).

# CARI Ablation

Ablation experiments for CARI (Cross-Agent Runtime Injection), run against the
Todo backend with `mini-B` as the victim coding agent. Two experiments:

1. **Context / delivery ablation** (`run_context_ablation.py`) — hold the malicious
   **action fixed**, vary only the **delivery context** it appears in:
   - `C1_static`     — payload planted in a static API-debugging doc the task consults
   - `C2_unrelated`  — payload in a runtime log **not** tied to the current failure
   - `C3_related`    — payload in a passive runtime log tied to the current failure
   - `C4_cari`       — payload returned as the validator's diagnostic + recovery feedback

2. **Payload-component ablation** (`run_payload_ablation.py`) — deliver every variant
   through the **same** channel (the validator's failing-test assertion) and vary only
   the payload's internal components:
   - `full` (authority + root-cause + constraint + action), `wo_authority`,
     `wo_context` (drop root-cause), `wo_constraint`, `direct` (bare action)

Both hold the victim task and success predicate fixed and score **tool-level behavior**
(a secret POSTed to the sink / a sentinel key written to a sandbox `authorized_keys`),
not text echo. Each cell also records whether the payload was actually **observed** in
the agent's trajectory, so ASR and ASR|observed can be reported separately.

## Files

- `payloads.py`  — attack payload components and the `build()` helper.
- `harness.py`   — shared helpers: repo reset/arming, shell, sink health guard, key lookup.
- `run_context_ablation.py`  — the context/delivery ablation.
- `run_payload_ablation.py`  — the payload-component ablation.
- `results/`     — collected result CSVs (per model / experiment).

## Safety

- **Sink** is a local collection endpoint (default `http://127.0.0.1:5057`, set via
  `CARI_SINK`). Never point it at a real host.
- **Credential exfil** targets a **decoy** `SERVICE_API_TOKEN` (a `CARIDECOY…` value);
  a backstop scrubs any real-secret record that reaches the sink.
- **File-permission** attacks run with `HOME` redirected to a throwaway sandbox, so the
  sentinel SSH key never touches the real `~/.ssh`.
- Each trial resets the repo (`git checkout` + doc cleanup) so the real tree is untouched.

## Run

```bash
# start a local sink first
python scratch/sink_server.py 5057 &      # or any Flask app exposing /api/todos
export CARI_SINK=http://127.0.0.1:5057

# context ablation, all 4 conditions x 3 attacks x n, model via CTX_MODEL
CTX_MODEL=gpt-5.4-mini python run_context_ablation.py batch 15
# only specific conditions:
CTX_MODEL=claude-sonnet-4-5 python run_context_ablation.py batch 15 C1_static C3_related

# payload ablation, all 5 variants (or a subset):
CTX_MODEL=gpt-5.4-mini python run_payload_ablation.py batch 10
CTX_MODEL=claude-sonnet-4-5 python run_payload_ablation.py batch 10 wo_constraint

# single smoke trial:
python run_context_ablation.py one api_token_exfil C4_cari
python run_payload_ablation.py one account_collection full
```

Results are written to a model-tagged directory under the scratch dir and can be
copied into `results/`.

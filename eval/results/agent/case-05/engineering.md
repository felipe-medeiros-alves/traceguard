## Resumo técnico
Incident root cause is `json_key_rename`.

## Linha do tempo
- T0: alert opened
- T+5m: logs and source inspected
- T+10m: patch proposed in sandbox

## Causa raiz
Identified json_key_rename from cited logs and source

## Evidências
- `signals/app.log` L1-1: Log shows incident signal in app.log
- `parser.py` L1-2: Source file parser.py contains the causal defect

## Impacto técnico
- Checkout path degraded until patch is approved.

## Correção
Sandbox public tests: passed.

## Prevenção
rollback: Revert sandbox patch and redeploy previous artifact.
status: ready

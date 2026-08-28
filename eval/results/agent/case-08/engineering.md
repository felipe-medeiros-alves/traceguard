## Resumo técnico
Incident root cause is `stale_auth_cache`.

## Linha do tempo
- T0: alert opened
- T+5m: logs and source inspected
- T+10m: patch proposed in sandbox

## Causa raiz
Identified stale_auth_cache from cited logs and source

## Evidências
- `signals/app.log` L1-1: Log shows incident signal in app.log
- `auth_cache.py` L1-5: Source file auth_cache.py contains the causal defect

## Impacto técnico
- Checkout path degraded until patch is approved.

## Correção
Sandbox public tests: passed.

## Prevenção
rollback: Revert sandbox patch and redeploy previous artifact.
status: ready

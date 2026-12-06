# Example runs

Reports and deliverables from real pipeline runs on the ads in `data/ads/`. Open each folder's `report.md`.

| Folder | Models | Jobs | Cost |
|---|---|---|---|
| `mistral-all-15/` | mistral-medium-latest + codestral-latest | all 15 | $0.27 |
| `openai-all-15/` | gpt-6.2-sol + gpt-6.2-astra | all 15; several jobs errored on a since-fixed parameter race | $4.56 |
| `openai-rerun-6/` | gpt-6.2-sol + gpt-6.2-astra | 01, 02, 03, 05, 06, 07 after the fix | $4.38 |

Results marked `(sample data)` ran on synthetic inputs and are demonstrations, not client deliverables.

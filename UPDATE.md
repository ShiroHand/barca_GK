# ダッシュボードの更新手順 / Refreshing the dashboard

データ（`data/`, `dashboard/data/`）は GitHub Actions が自動で更新します。ダッシュボード本体はclaude.ai上のアーティファクトなので、新しいCSVを載せるのはClaudeに頼みます。

The data is refreshed by GitHub Actions. The dashboard is a claude.ai artifact, so new CSVs are put on it by Claude.

## Claudeへの頼み方 / What to ask Claude

> Barça GK のダッシュボードを最新データに更新して（リポジトリ ShiroHand/barca_GK）

## Claude が行う手順 / Steps for Claude

1. リポジトリを取得し、`python run_update.py` を実行（新しい試合があれば取得）。出力の `validation_mismatches` を確認し、ずれがあれば報告する。
2. ダッシュボード（artifact slug `8215db49-c5df-4860-afe9-fc60034366d4`）に `dashboard/data/` の5ファイルを `upload_asset` で載せる：`shots.csv`, `gk_match.csv`, `gk_season.csv`, `conditions.csv`, `model.csv`。
3. 各データセット `datasets/<id>`（id は shots, gk_match, gk_season, conditions, model）の `source.url` を新しい `/_blob/...` に、`updated.at` を現在時刻に更新する（`db_write` の `update`、要 ifVersion）。
4. `dashboard/index.html` を変更した場合は `files/index.html` の `text` も更新する。
5. 変わった数字（GK別セーブ率など）を前回値と並べて報告し、変更をコミット・プッシュする。

Network: the session must be allowed to reach `ticker.ehfcl.com`, `ehfcl.eurohandball.com` and `asobal.es`.

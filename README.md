# Barça GK analysis 2026-27 / Barça GK セーブ分析

FC Barcelona（ハンドボール）のGKのセーブ状況を、Liga ASOBAL と EHF Champions League の公式 play-by-play から分析するリポジトリです。

Save analysis of FC Barcelona's handball goalkeepers from the official play-by-play of Liga ASOBAL and the EHF Champions League.

- 公開ページ / Public page (GitHub Pages): https://shirohand.github.io/barca_GK/ （日本語 / English / Español）
- Claude 上のダッシュボード / Dashboard in Claude: https://claude.ai/artifact/H4gc2Gb5B9i8HpRphF5wuu

## 使い方 / Usage

```bash
pip install -r requirements.txt
python run_update.py            # 新しく終わった試合を取得して全部作り直す / fetch new matches, rebuild everything
python run_update.py --no-fetch # 手元のデータだけで作り直す / rebuild from cached files only
python run_update.py --refetch  # 全試合を取り直す / download every match again
```

GitHub Actions（`.github/workflows/update.yml`）が毎週月・木に同じ処理を実行し、新しいデータがあればコミットします。Actions タブの "Run workflow" から手動でも実行できます。

GitHub Actions runs the same command every Monday and Thursday and commits any new data; it can also be started by hand from the Actions tab.

試合中に手動で実行すると、その時点までのデータを「試合中」として取り込みます。試合中の試合は試合別の表示にだけ出し、シーズン成績・条件別・回帰には試合終了後に加えます。実行のたびに取り直し、終了後の実行で確定版に置き換わります。

Run by hand during a match, the update takes in the match so far as live. A live match appears in the per-match views only and joins the season figures, conditions and model once it has finished; each run fetches it again, and the first run after the final whistle replaces it with the final version.

公開ページは `.github/workflows/pages.yml` が作ります。データ更新が成功した後と、`dashboard/`・`site/` を変更してプッシュした時に、`build_site.py` でページを組み立てて GitHub Pages に載せ直します。

The public page is built by `.github/workflows/pages.yml`: after each successful data update, and on every push that changes `dashboard/` or `site/`, `build_site.py` assembles it and republishes it to GitHub Pages.

Claude 上のダッシュボードへの反映手順は [UPDATE.md](UPDATE.md) を参照してください。 / See UPDATE.md for refreshing the dashboard in Claude.

## 構成 / Layout

| パス / Path | 内容 / Contents |
|---|---|
| `src/barca_gk/config.py` | シーズン・URL・GK名の設定（新シーズンはここを変更） / season settings |
| `src/barca_gk/fetch.py` | 試合の検出と取得。終わった試合だけ `data/raw/` に保存 / discovery and download |
| `src/barca_gk/parse.py` | 相手シュート1本1行の表を作る。ASOBALの失点GK推定を含む / shot table, ASOBAL GK inference |
| `src/barca_gk/analyze.py` | 試合別・シーズン・条件別の集計、ロジスティック回帰、公式記録との照合 / summaries, model, validation |
| `run_update.py` | 上を順に実行 / runs everything |
| `data/raw/` | 取得した生データ（試合ごと） / cached downloads |
| `data/processed/` | 分析用の表（CSV） / analysis tables |
| `dashboard/index.html` | ダッシュボードのページ / dashboard page |
| `dashboard/data/` | ダッシュボードに載せるCSV / CSVs uploaded to the dashboard |
| `site/` | 公開ページ用の枠・配色・データ読み込み・d3 / Pages shell, theme, data loader and d3 |
| `build_site.py` | `_site/` に公開ページを組み立てる / builds the public page into `_site/` |

## 方法の要点 / Method in brief

- **セーブ率 / Save %** = セーブ ÷（セーブ＋失点）。枠外・ポスト・ブロック・無人ゴールへの得点は除外（公式記録と同じ定義）。 / saves ÷ (saves + goals); off-target, blocked and empty-net shots excluded, as in the official records.
- **CL**: シュートごとにゴールにいたGKが記録されている。 / the goalkeeper is recorded on every shot.
- **ASOBAL**: 失点時のGK名が記録されないため、(1) セーブの並びに矛盾せず (2) 公式のGK別セーブ／被シュート数と一致する割り当てのうち (3) GK交代が最少のものを採用（`parse.attribute`）。 / goals conceded are assigned to goalkeepers so that the official per-goalkeeper totals are reproduced with the fewest goalkeeper changes.
- **条件別 / By condition**: Wilson 95% 信頼区間。調整なし。 / Wilson 95% intervals, unadjusted.
- **モデル / Model**: ロジスティック回帰（GK・大会・位置・時間帯・点差・数的状況・出場経過時間・直前結果・間隔・会場）、試合単位クラスタ頑健SE。7mは除外。 / logistic regression with match-clustered standard errors; 7 m throws excluded.
- 毎回 `data/processed/validation_vs_official.csv` に公式記録との照合結果を出力。 / every run writes a check against the official records.

## 出力 / Outputs (`data/processed/`)

- `shots_against_barca.csv` — 相手シュート1本1行 / one row per opponent shot
- `gk_match.csv`, `gk_season.csv`, `conditions.csv`, `model.csv`
- `matches.csv`, `validation_vs_official.csv`

## 新シーズン / New season

`src/barca_gk/config.py` の `EHF_SEASON` と URL を更新し、`data/raw/` を空にして `python run_update.py` を実行。
Update `EHF_SEASON` and the URLs in `config.py`, empty `data/raw/`, and run `python run_update.py`.

## データの出どころ / Sources

asobal.es（試合アクション・スタッツ）、ticker.ehfcl.com（play-by-play）、ehfcl.eurohandball.com（試合情報）。各サイトの利用規約に従って個人の研究目的で使用してください。 / Use within each site's terms, for research.

## 過去のシーズン / Past seasons

`python run_update.py --season 2025-26` で前のシーズンを取得・集計できます。結果は `data/2025-26/`（raw・processed・tables）に入り、今季のデータとダッシュボードには影響しません。ASOBAL の公式サイトには過去シーズンの結果一覧がないため、試合ページの番号の範囲（`config.PAST_SEASONS`）から取得します。公式サイトへの各リクエストのあとに1.5秒待ちます（`config.POLITE_DELAY`）。2025-26 の CL 9/18 Magdeburg 戦は、EHF の記録にGKの数字がなくセーブ・枠外が記録されていないため除いています。

`python run_update.py --season 2025-26` downloads and analyses the previous season into `data/2025-26/` (raw, processed, tables), leaving the current season and the dashboard untouched. ASOBAL's site has no results pages for past seasons, so its matches are found from a known range of match-page ids (`config.PAST_SEASONS`). Every request to the official sites is followed by a 1.5-second pause (`config.POLITE_DELAY`). The 2025-26 CL match against Magdeburg on 18 September is left out: EHF's record has no goalkeeper figures, and saves and misses were not logged.

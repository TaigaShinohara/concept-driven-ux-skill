# 製品の価値からUXを改善する

プロジェクトを開き、新しい会話でこう頼みます。

> このアプリをもっと良くして

誰のどんな日常が変わるのかを読み取り、製品を使う前から用事を終えた後までを調べます。すでに良いところを見つけ、その良さを伸ばす案と、迷いや手戻りを減らす案を比べます。編集可能な対象では、必要な審査を経て採用案を実装し、同じ場面で確かめます。

例えば、工房の交代ノートで一番大切なのは、朝番が伝言を書いた瞬間でしょうか。夜番が前の指示の変更に気づいて、迷わず作業を始められた瞬間かもしれません。保存の速さ、担当する作業台の情報、次の人に伝わる内容を一続きで考えます。

最初に、今回どこまで実行できるかを伝えます。姿勢、使える道具や感覚、次に受け取る人の条件を、案を選ぶときにも確かめます。例えば端末を伏せたまま台詞を練習する製品で、毎回画面を見て「次へ」を押す案は第一候補から外します。解釈が割れるときは、どちらにも効く改善を選ぶか、元に戻せる比較に限定します。

## 使い方

| 依頼 | 進める範囲 |
|---|---|
| このアプリをもっと良くして | 現状の観察、狙いの解釈、改善対象の選定、審査、実装、比較 |
| この製品の目指す体験を説明して | 使う場面、判断、感情、根拠と別の解釈を説明 |
| このサービス、なんか使いにくい。原因は？ | 詰まる場面と原因候補、見分け方を提示 |
| この画面の保存操作を気持ちよくして | 入力から確定・復帰まで、関係する部分を改善 |
| UX全体を厳しくレビューして | 接点・行動・状態を横断して影響と解消条件を整理。変更なし |
| まずは方針だけ | 比較案、優先順位、確認方法まで。変更なし |

レビュー・説明・方針・案だけなら、記録は回答内にまとめます。設計書にレビュー欄があっても書き込みません。保存先の指定や別途適用される記録ルールがある場合だけ該当箇所に保存し、実際の変更先を報告します。

アプリ、Web、AIツール、業務、機器、サービスにも使えます。資料だけなら、試せる案と人や実物で確かめる条件を示します。部品単位の修正指定を製品全体の改修に広げません。

## 導入

[ZIP](https://github.com/TaigaShinohara/concept-driven-ux-skill/archive/refs/heads/main.zip) を展開するか、このリポジトリを取得します。Python 3.9 以上の標準ライブラリだけで実行できます。Windows では `python3` を `py -3` に読み替えてください。

```sh
python3 install.py all --dry-run
python3 install.py all
python3 install.py all --check
```

`all` は共通・Claude Code・Cline・Kiro の個人用フォルダを作成し、各所に3スキルをまとめて配置します。必要な対象だけなら `python3 install.py codex claude` のように選べます。ローカルの Agent Skills 対応版を想定しています。エディタやゲーム・アプリ側の設定は変更しません。

| 対象 | 指定名 | 個人用フォルダ |
|---|---|---|
| Codex、[Cursor](https://cursor.com/docs/context/skills)、[VS Code](https://code.visualstudio.com/docs/agents/reference/agent-skills-reference)、[GitHub Copilot](https://docs.github.com/en/copilot/concepts/customizations/agent-skills) | `shared` `codex` `cursor` `vscode` `copilot` | `~/.agents/skills/` |
| [Antigravity](https://antigravity.google/docs/skills/)、[Gemini CLI](https://geminicli.com/docs/cli/skills/)、[Devin Local](https://docs.devin.ai/desktop/devin-local/customizations)、[OpenCode](https://opencode.ai/docs/skills/)、[Kilo](https://kilo.ai/docs/customize/skills)、[Roo Code](https://docs.roocode.com/features/skills) | `antigravity` `gemini` `devin` `windsurf` `opencode` `kilo` `roo` | 共通 |
| [Claude Code](https://code.claude.com/docs/en/skills) | `claude` | `~/.claude/skills/` |
| [Cline](https://docs.cline.bot/customization/skills) | `cline` | `~/.cline/skills/` |
| [Kiro](https://kiro.dev/docs/skills/) | `kiro` | `~/.kiro/skills/` |
| 旧 Cursor CLI、Antigravity 固有の配置先 | `cursor-cli` `antigravity-native` | `~/.cursor/skills/`、`~/.gemini/config/skills/` |

手動の場合は [skills](skills/) 直下の3フォルダを同じスキルディレクトリへ配置してください。リモート環境ではエージェントの動く側に導入します。

自動選択はエディタや会話に依存します。必要なら Codex で `$concept-driven-ux-improvement-skill このアプリをもっと良くして`、Claude Code で `/concept-driven-ux-improvement-skill このアプリをもっと良くして` と入力します。

### すでに導入している場合

- 指定した配置先だけを変更します。共通版を選ぶと Cursor CLI・Antigravity 固有の既存コピーは「対象外」と表示します。これらも更新するには `cursor-cli antigravity-native` を追加します。共通版を利用する複数のエディタには同じ更新が届きます。
- Codex 固有の `~/.codex/skills` に同名のコピーがあると、共通版と同じ内容でも重複を報告し、自動変更を止めます。固有版だけがある場合も、二重配置を作りません。共通版にまとめる場合は次の順で確認します。

```sh
python3 install.py codex --consolidate-codex --dry-run
python3 install.py codex --consolidate-codex
python3 install.py codex --check
```

- 自動更新は未編集の 1.0.0（`853434e`）と `ed7dd10` に対応します。以前の名前で残っている版、独自編集、配置対象のリンク、未知の版は自動で置き換えません。差分と利用先を確認してから、必要なフォルダを検索先の外へ退避してください。
- 更新前のフォルダは `skills` の一つ上の `.ux-pack-backup-*` 以下に残します。元に戻すときは現在の対象フォルダを別に保管し、退避した同名フォルダを元の `skills` に戻します。
- `--dry-run` は表示のみ。`--check` は指定先の内容一致と共通版選択時の Codex 重複なしで 0、配置・統合が必要なら 1、競合やエラーなら 2。未指定の別配置の内容は保証しません。通常実行と `--dry-run` も未解決の Codex 重複時は 1 で止まります。自動選択や体験の向上は別に確認します。

## 3スキルの役割

- [UXの設計と改善](skills/concept-driven-ux-improvement-skill/SKILL.md) が普段の入口です。[8条件](skills/concept-driven-ux-improvement-skill/references/02-principles.md)、[製品別の判断](skills/concept-driven-ux-improvement-skill/references/17-products.md)、[20の例](skills/concept-driven-ux-improvement-skill/references/examples.md)、[ひな型](skills/concept-driven-ux-improvement-skill/assets/templates/) から必要なものを選びます。
- [全体のバランス審査](skills/experience-balance-review-skill/SKILL.md) は同時の情報、時間の流れ、反復、他者への負担を調べます。
- [独立審査](skills/design-independent-review-skill/SKILL.md) は作成者と分離した入力で、設計が目的に合うかを検査します。広い改善で価値判断が採否を左右するときは、原資料に対する所見を受け取ってから候補と選定理由を示します。

UIを変更する場合も、利用者の行動と結果を先に決めます。別途導入されている場合は、meaningful-app-ui-design-skill で要素の意味、minimal-information-design-skill でノイズと負担、製品固有のデザイン原則で表現の順に確認できます。ゲームの遊び自体はゲーム改善スキルの担当です。

機械的な変更は自己確認、軽微な変更は独立審査か明示した時間差自己審査で進めます。**通常・大きな変更には独立審査が必要です。** 分離した別担当も有効な既存審査も用意できないときは、比較案、自己チェック、検証計画まで進め、該当の試作・実装は保留します。[審査環境と再利用の条件](skills/design-independent-review-skill/references/review-protocol.md) を参照してください。人が感じる使い心地は動作テストと分けて扱います。

## 検証と由来

`python3 -B -m unittest discover -s tests -v` で配布物、資料の参照、導入時の保護と復元を検査できます。Git がある場合は旧版の工房の改善差分で代理指標の限界も検査します。[回帰評価](evaluations/README.md) では回答と実際の選択、差分、検証を照合します。[1.1.0 の対照試験と限界](evaluations/results/1.1.0.md) にはスキルなし、旧版、新版の各結果も掲載しています。

[設計マニュアルの保存版](docs/manual-snapshot.md) は由来資料です。現在の手順は3スキルに収録しています。ゲーム改善スキルの初見観察、長所を伸ばす発想、比較試作を製品UXに応用しました。他のスキルパックを別途入れる必要はありません。

[変更履歴](CHANGELOG.md) · [MIT License](LICENSE)

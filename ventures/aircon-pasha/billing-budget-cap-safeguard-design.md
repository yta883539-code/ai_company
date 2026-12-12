# 実GCPプロジェクト作成の承認ハードルを下げるための請求額上限(Billing Budget)安全策

## 背景
pending-approval.md(2026-09-27 09:00 UTC・2026-09-27 10:00 UTC記載)に記録した「実Stripeアカウント
開設・LPの実装公開」「LINE公式アカウント開設・Cloud Scheduler作成(GCPプロジェクトの課金設定を
伴う)」の承認依頼は、本時刻(2026-11-13 01:00 UTC)時点で約1ヶ月半以上オーナーからの回答が
無いまま保留が続いている。line-reservation-aiはフェーズ続き386(2026-11-11 04:00 UTC)で、
「課金設定を含む」という表現が実際の想定コストに比べて重く響き承認判断を先送りさせている
可能性を踏まえ、Billing Budget(予算アラート)+自動停止による請求額上限保証策を設計し、
次回候補として他5venture(本ventureを含む)への横展開を残していた。本ドキュメントは、
その横展開を本venture向けに行うものであり、実行(アカウント作成・課金設定)そのものは
行わず、承認依頼のリスクを技術的に小さく・見積もり可能にするための設計のみを行う。

## line-reservation-aiとの前提差分(本venture固有の確認事項)
line-reservation-aiはFirestore原価・LLM API原価のいずれも無料枠内に収まる想定で、1店舗あたり
最悪ケースでも月間0.1〜2.6円程度という前提のもと、月間500円という予算額を「十分な安全マージン」
として設定した。しかし本venture(unit-economics-estimate.md)はLLM API原価がキャッシュなしで
1回あたり約6.93円と、line-reservation-aiのような無料枠内に収まる前提ではなく、プラン別の
月間LLM API原価(キャッシュなし、繁忙期単価込み)は以下の通り契約者1件あたりでも無視できない
規模になる。

| プラン | 月間利用回数 | LLM API原価(キャッシュなし) |
|---|---|---|
| スモール | 40回 | 約277.2円 |
| スタンダード | 90回 | 約623.7円 |
| 繁忙期対応(超過込み) | 150〜250回 | 約1,039.5円〜1,732.5円 |

この原価は契約業者の月額料金(2,980円〜8,980円)から支払われる正常な事業運営コストであり、
line-reservation-aiのケースと異なり「ゼロに近いはずの原価が想定外に跳ね上がった場合に検知する」
という設計意図だけでは不十分で、契約業者数が増えるほど予算額もそれに比例して増えるのが正常な
姿になる。したがって本venture向けのBilling Budgetは、line-reservation-aiの固定500円をそのまま
流用せず、想定契約業者数に応じて算出する方式とする。なお、Cloud Functions(Cloud Run functions
2nd gen)実行課金自体は既にフェーズ123(2026-08-25、unit-economics-estimate.md「Cloud Functions
実行課金の原価試算」節)で「想定事業規模(数百〜1,000業者程度)では無料枠内に収まる見込みが高い」
と確認済みのため、本ドキュメントではLLM API原価のみを可変要素として扱う。

## 提案: 想定契約業者数に応じたBilling Budget(予算アラート)+ 閾値到達時の自動停止
1. ローンチ直後の想定契約業者数(launch-readiness-checklist.md・customer-interview-design.md
   で想定している初期ヒアリング候補7〜8件規模を踏まえ、当面は最大10業者程度と仮置きする)に、
   最も原価が高い「繁忙期対応(150回、超過含め最大250回)」プランを全業者が選択した場合の
   最悪ケース(約1,732.5円/業者)を掛けた額に、想定外のバグ・無限ループ等によるLLM API
   呼び出し異常増加に対する安全マージンとして3倍を乗じた「約52,000円/月」を暫定の予算上限
   として設定する(10業者×約1,732.5円×3≒約52,000円)。これは「正常運用時の最大想定原価の
   さらに3倍」という水準であり、正常な契約業者数の増加に伴う原価増と、バグによる異常な
   コスト急増を区別できる閾値として設計した。
2. 50%・90%・100%到達時にオーナー宛メール通知を送るCloud Billing Budgets & alertsを、GCP
   プロジェクト作成・Blazeプランへのアップグレード直後に請求先アカウント単位で作成する。
3. line-reservation-aiのbilling-budget-cap-safeguard-design.mdと同様に、Google Cloud公式の
   サンプルパターン(予算アラートをPub/SubトピックへルーティングしCloud Functionで受信、
   閾値到達時に請求先アカウントをプロジェクトから自動的にデタッチ=課金を強制停止する構成)
   を参考に、`budget-cap-auto-disable`用のCloud Functionをdeployment-runbook.mdのデプロイ
   手順に追加候補として記録する。自動停止は請求先アカウントのデタッチであり、Firestoreデータ
   自体の削除は伴わない(Blaze→Spark相当への縮退に近い)ため、復旧時はオーナー確認の上で
   請求先アカウントを再アタッチするだけで済む。
4. 契約業者数が想定(当面10業者)を超えて増えた場合は、正常なコスト増であるにもかかわらず
   固定閾値のままでは誤って自動停止が作動しうるため、契約業者数が8業者(想定上限の8割)に
   達した時点で予算額の見直しをオーナーに提案するプロセスを、~~次回以降のlaunch-readiness-
   checklist.mdの運用手順候補として残す(本フェーズでは設計のみで、checklistへの反映自体は
   次回候補とする)。~~
   (フェーズ399是正: フェーズ387でlaunch-readiness-checklist.md「運用手順」節へ反映済み
   〈本ドキュメント「未確定・今後の課題」節参照〉であることを確認した。本項目は解消済みの
   陳腐化記載だった。)

## 承認依頼への反映方針
本ドキュメントは設計のみであり、実行(GCPプロジェクト作成・課金設定・Budget作成)は依然
オーナー承認が必要なアクションのため一切行わない。pending-approval.md既存エントリ
(2026-09-27 09:00 UTC・2026-09-27 10:00 UTC記載)自体の文面は履行記録としてそのまま保持し、
新規の承認依頼エントリも追加しない(承認を求めるアクションの実体は変わらないため)。ただし、
次回承認依頼の検討・提示時には、本ドキュメントが示す「想定契約業者数に応じた約52,000円上限の
Billing Budget+自動停止」を添えて提示することで、オーナーが判断しやすい形にすることを次回
候補とする。

## 未確定・今後の課題
- 想定契約業者数(当面10業者)・安全マージン(3倍)はいずれも本フェーズの暫定置きの値であり、
  実際の閾値確定・通知先メールアドレスの指定はオーナー自身の判断に委ねる。
- ~~`budget-cap-auto-disable`用Cloud Functionの実コード化は、実GCPプロジェクト作成後の課題として
  残す(現時点では構成方針のみで、line-reservation-ai向けの実装も未着手のため共通化を検討する
  余地がある)。~~
  (フェーズ433是正: Pub/Subの予算アラート通知を解析し閾値到達率100%以上でのみ請求先アカウント
  デタッチを呼ぶ判定ロジック本体(`parse_budget_alert_pubsub_message()`・`handle_budget_alert()`)
  を`prototype/budget_cap_auto_disable.py`として実コード化した。実Cloud Billing API呼び出しは
  `BillingAccountProvider`抽象を介し、本フェーズでは`InMemoryBillingAccountProvider`(デタッチ
  呼び出しを記録するのみ)を使用し、実GCPプロジェクト作成・承認後にrealクライアント実装へ
  差し替える想定(runtime-dependency-switching-design.mdと同じ切り替え方針)。line-reservation-ai
  向けの共通化は未対応のまま次回候補として残す。テスト8件追加・既存テスト含め全件パス。)
  (フェーズ434追記: フェーズ433実装時点では、Pub/Subのat-least-once配信により同一の予算アラート
  が重複配信された場合、`handle_budget_alert()`が同じ請求先アカウントに対して
  `disable_billing_account()`を複数回呼んでしまう未対応のギャップが残っていた。実Cloud Billing
  APIでは既にデタッチ済みの請求先アカウントへ再度デタッチを呼ぶとエラーになりうるため、
  `BillingAccountProvider`に`is_billing_account_disabled()`を追加し、`handle_budget_alert()`が
  デタッチ済みかどうかを先に確認してから呼ぶように是正した(テスト1件追加、既存テスト含め
  全件パス)。line-reservation-ai向けの共通化は依然未対応のまま次回候補として残す。)
  (フェーズ435追記: `parse_budget_alert_pubsub_message()`が取り出す`budget_display_name`が、
  `handle_budget_alert()`の判定で一度も参照されていない未対応のギャップを発見した。Cloud
  Billing Budgets & alertsは同一プロジェクト内の複数Budgetを同一Pub/Subトピックへルーティング
  できる構成が可能(Google公式ドキュメント記載)であり、将来的に他venture用・他用途のBudgetが
  同じトピックを共有した場合、本venture以外のBudgetのアラートでも無条件に請求先アカウントを
  デタッチしてしまう設計上の欠落があった。`handle_budget_alert()`に`expected_budget_display_name`
  引数(既定値`"aircon-pasha-budget"`)を追加し、アラートの`budget_display_name`が一致しない
  場合はデタッチを呼ばずスキップするように是正した(テスト1件追加、既存テスト含め全件パス)。
  line-reservation-ai向けの共通化は依然未対応のまま次回候補として残す。)
  (フェーズ457是正: 上記フェーズ433・434・435の「line-reservation-ai向けの共通化は未対応の
  まま/依然未対応のまま次回候補として残す」という記載は、stale-next-candidate-cross-venture-
  survey.md追記4(フェーズ456)で判明した陳腐化記載と同種であることを本フェーズで確認した。
  `ventures/line-reservation-ai/prototype/budget_cap_auto_disable.py`を確認した結果、
  フェーズ続き430〜432で本ファイルのフェーズ433・434・435と同内容(重複デタッチ防止・
  budget_display_name検証を含む)がline-reservation-ai側へ横展開済みであり、フェーズ続き442で
  Pub/Subトリガー用`main()`エントリポイントのラッパーも追加済みであった(「共通化」=共有
  モジュール化ではなく、各venture固有ファイルへの横展開という本リポジトリの既定パターンで
  解消されている)。よって上記3箇所の「未対応のまま」は陳腐化記載であり、本注記により是正
  する(過去の記載自体は履行記録としてそのまま保持し、取り消し線は付さない)。ドキュメント
  確認のみでコード変更・新規テストはなし。既存テスト890件・schema検証25件は未変更のため
  パスのまま(回帰なし)。実LLM/LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・
  送信は一切行っていない。)
  (フェーズ444追記: deployment-runbook.mdステップ4-2が未着手として挙げていた(a)Pub/Sub用
  `main(event, context)`エントリポイントのラッパーを実コード化した。背景関数の`event`引数
  (`{"data": "<base64>", "attributes": {...}}`形式)を`parse_budget_alert_pubsub_message()`が
  期待する`{"message": {...}}`envelope形式へ包み直してから委譲する。合わせて
  `get_budget_cap_auto_disable_runtime_dependencies()`ファクトリを新設し、
  `billing_account_name`を環境変数`BILLING_ACCOUNT_NAME_ENV_VAR`
  (`AIRCON_PASHA_BUDGET_CAP_BILLING_ACCOUNT_NAME`)から取得する配線とした(未設定時は
  デタッチを呼ばずログのみ出す安全側動作、実Billing Budget未作成の現状に対応)。(b)実
  Google Cloud Billing APIを呼ぶ`RealBillingAccountProvider`相当の実装は、実GCPプロジェクト
  作成(オーナー承認待ち)後の課題として引き続き未着手のまま残る。テスト5件追加、既存テスト
  含め全件パス。)
  (フェーズ450追記: 全venture共通の最頻出の次回候補であった(b)`RealBillingAccountProvider`
  相当を、`BillingAccountProvider`プロトコル準拠のI/F適合スケルトンとして実コード化した。
  `is_billing_account_disabled()`/`disable_billing_account()`をCloud Billing APIの
  `get_project_billing_info`/`update_project_billing_info`(`projects/{project_id}`形式の
  プロジェクト名、`update_project_billing_info`へは`{"billing_account_name": ""}`という
  素のdictを渡すことで`google.cloud.billing_v1`のメッセージ型importを避ける設計、proto-plus
  クライアントがdictを受け付ける仕様に基づく)に対応させた。`client`省略時のみ
  `google.cloud.billing_v1.CloudBillingClient()`を遅延import・構築するため、
  `google-cloud-billing`未インストールの本CI環境でもフェイククライアント注入により
  ユニットテストが成立する(importを伴う経路自体も、sys.modulesへフェイクモジュールを
  差し込むテストで確認済み)。`get_budget_cap_auto_disable_runtime_dependencies()`に
  `AIRCON_PASHA_BILLING_API_ENABLED`(`"1"`で有効)・`AIRCON_PASHA_GCP_PROJECT_NAME`の
  2環境変数による切り替えを追加し、runtime-dependency-switching-design.md 2節と同じ安全側
  設計(いずれか未設定時は常にInMemory実装にフォールバック)に揃えた。実GCPプロジェクト・
  実Billing Budget自体は依然未作成(オーナー承認待ち)のため、本実装はGoogle Cloud Billing API
  公開ドキュメント記載のI/F仕様に基づく実装に留まり、実APIに対しては未検証のまま残る
  (実GCPプロジェクト作成後、実クライアントに対する最終確認が必要)。テスト8件追加
  (877件、既存869件含め全件パス)、schema検証25件(変更なし)いずれもパス。)
  (フェーズ445追記: フェーズ444が実コード化した`main(event, context)`という1st gen
  〈Background Functions〉形式のシグネチャが、tech-stack.md(コンポーネント2)で確定済みの
  2nd gen(Cloud Run functions)構成と矛盾する陳腐化記載であることを発見した(forklift-pasha・
  event-komiguai-pasha側で既に発見・是正済みの同種の1st gen/2nd gen混同)。`main(cloud_event,
  *, runtime_dependencies=None)`形式(forklift-pasha版と同型)へ是正し、`cloud_event.data`
  属性からのenvelope取り出し・`BudgetAlertParseError`発生時の再配信ループ防止(例外を再スロー
  せずログのみ出力)・テスト注入用`runtime_dependencies`引数を合わせて実装した。テスト2件
  追加、既存テスト含め全869件・schema検証25件いずれもパス、回帰なし。)
- 契約業者数が想定を超えた場合の予算額見直しプロセスをlaunch-readiness-checklist.mdへ反映する
  作業は、フェーズ387(2026-11-15 14:00 UTC)で同ドキュメント「運用手順」節として反映済み。
  ただし本運用手順は実Billing Budget作成後にのみ適用される(未実行)。
- ~~他4venture(course-set-pasha・forklift-pasha・kura-pasha・oshien-pasha)についても同種の
  Billing Budget安全策設計が未着手のため、次回以降の横展開候補として残す。~~
  (フェーズ399是正: 他4venture全てに`billing-budget-cap-safeguard-design.md`自体が既に
  存在し横展開完了済み〈billing-budget-review-step-rollout-status.mdフェーズ388で確認済み〉
  であることを再確認した。本項目も解消済みの陳腐化記載だった。)

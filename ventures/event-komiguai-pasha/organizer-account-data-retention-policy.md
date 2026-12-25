# 継続課金プラン(`organizer_account`)向け 個人情報・生成履歴の保存期間・削除方針(フェーズ231)

subscription-payment-failed-and-post-cancellation-access-design.md(フェーズ230)3節が
持ち越しとした課題「`organizer_account`向けのdata-retention-policy.md相当の文書(継続課金
ユーザーの生成履歴・`customer_email`の保存期間)」に対応する。本文書も継続課金プラン
(ライト・スタンダード)自体が未着手の将来検討という位置づけのままであり、本フェーズの
作成によって実装着手が確定するものではない。コード実装・実Stripe/GCP/Firestoreへの接続は
一切行わない。

本文書は個人情報保護法の一般的な考え方を踏まえた設計方針の整理であり、法的助言そのものでは
ない。最終的な妥当性の確認は引き続き法律専門家への確認が必要な事項として残す
(data-retention-policy.md フェーズ60と同様の位置づけ)。

## 1. 既存のdata-retention-policy.md(フェーズ60)との棲み分け

既存文書(フェーズ60)は単発利用(`one_time_draft`・`inquiry`、アカウント登録なし)のみを
対象としており、1節で「本ventureはアカウント登録自体が存在しない単発決済モデル」と明記
していた。これはsubscription-plan-future-design.md(フェーズ229)で継続課金プランの設計に
着手する前の前提であり、`organizer_account`(フェーズ229で新設された識別方式)は対象外の
まま残っていた。本文書はその欠落を埋め、`organizer_account`系コレクションのみを対象とする
(既存のフェーズ60文書は`one_time_draft`・`inquiry`の対象範囲のまま変更しない)。

## 2. 対象コレクションと保存期間方針

| コレクション | 用途 | 保存期間方針 |
|---|---|---|
| `organizer_account/{internal_id}` | `accessToken`・`stripe_customer_id`・`plan_id`・`subscription_status`・`trial_start_at`・`current_period_end`(フェーズ229 2節) | 下記3節で整理 |
| `usage_counter/{internal_id}` | 月間生成回数カウント(`month`・`count`、フェーズ229 5節) | `organizer_account`と運命を共にする(aircon-pashaのdata-retention-policy.mdが`user_profile`・`usage_counter`について採った方針と同一の考え方。本コレクション単独では削除タイミングを持たない) |
| 継続課金ユーザーの生成履歴(仮称`organizer_draft`、未実装) | 生成済みコミ合い文案の内容・`internal_id`参照 | 下記4節で整理 |

## 3. `organizer_account`・`usage_counter`の保存期間

契約関係(Stripeサブスクリプションの状態)を基準に、他5venture(aircon-pasha・
course-set-pasha・kura-pasha・forklift-pasha・line-reservation-ai)共通のdata-retention-
policy.mdと同じ考え方(「契約関係が続く限りは利用目的の範囲内として保有し続けることに
合理性がある」)を踏襲する。

| `subscription_status` | 扱い |
|---|---|
| `trialing`・`active`(フェーズ230の整理により`past_due`も`active`扱いに統一) | 保有継続(現行どおり) |
| `canceled`(フェーズ230の整理により`unpaid`・`incomplete_expired`も`canceled`扱いに統一) | 即時削除しない。フェーズ230 2節で確定した「閲覧専用アクセス」を継続するため、`accessToken`・`organizer_account`ドキュメント自体は解約直後は保有を継続する |

削除候補化の起点は`customer.subscription.deleted`等のWebhook受信により`subscription_status`
が`canceled`に遷移した日時とする(他venture共通のdata-retention-policy.mdが解約日を起点と
するのと同じ考え方)。他5venture・event-komiguai-pasha自身の`inquiry`コレクション(フェーズ
60 3節)が揃って採用した暫定値に合わせ、解約から**1年**保有した後、削除候補として洗い出す
(実測データに基づくものではない暫定値である点も他venture同様)。

## 4. 継続課金ユーザーの生成履歴(仮称`organizer_draft`)の保存期間

フェーズ230 2節が明記したとおり、`organizer_account`配下の生成履歴は単発利用の
`one_time_draft`のような24時間TTL(result-page-ttl-access-design.md フェーズ14)を前提と
しない。継続課金ユーザーは月をまたいで過去分を参照する前提(pricing-plan.md フェーズ227)
であるため、生成履歴自体にも独立したTTLは設定せず、**3節で定めた`organizer_account`の
保存期間方針と運命を共にする**(`organizer_account`が削除候補化・削除される時点で、
紐づく生成履歴も同時に削除候補化する)。

これにより、フェーズ230 2節末尾が「生成履歴データ自体の保存期間ポリシーが定まった場合は、
その保存期間の終了をもって閲覧専用アクセスも自然に終了する形に揃える」としていた申し送りを
本フェーズで確定させる: 閲覧専用アクセスの終了タイミング = `organizer_account`(および
`organizer_draft`)の削除候補化タイミング、として統一する。

`organizer_draft`自体のコレクション構造(フィールド名・`internal_id`参照方式)は、継続課金
プランの実装着手自体が未確定のため本フェーズでは設計しない(上記は保存期間方針のみの先行
整理)。

## 5. 削除実行方法・開示請求対応

他venture・本venture自身の単発利用部分(フェーズ60 4節・5節)と同じ方針とする。

- 実際の削除実行には実Firestore接続・送信用メールサービスのアカウント作成(いずれもオーナー
  承認待ち)が前提となるため、MVPでは専用の削除バッチジョブは実装せず、方針決定にとどめる。
- 削除候補化後の最終確認・連絡不能時のオーナーレビュー・最終的な削除可否のオーナー個別判断
  という運用フローは、他venture共通の既存設計(deletion-candidate-final-confirmation-
  scheduler-design.md相当)をそのまま準用する想定とし、本venture固有の新規設計は不要と
  判断する。
- 開示・削除請求への対応は、`organizer_account`が`accessToken`を一意識別子として保有して
  いるため、フェーズ60 5節の`inquiry`と同様に当該`internal_id`を特定できれば足りる。

## 6. 未確定事項・次回候補

- `organizer_draft`自体のフィールド設計・実コレクション化(継続課金プランの実装着手が確定
  した時点で改めて着手)。
- 削除候補化〜削除実行バッチの実コード化・Cloud Scheduler化(他venture同様、オーナー承認後の
  結合実装フェーズに持ち越し)。
- legal-notices-draft.md・faq-draft.md Q6への反映は、継続課金プラン自体が机上段階のままで
  あるため引き続き見送る(subscription-plan-future-design.md フェーズ229 6節と同じ留保)。

最終更新: 2026-12-25 12:57 UTC(フェーズ231: 新規作成。フェーズ230 3節が持ち越した
`organizer_account`向け保存期間方針の欠落を解消し、`organizer_account`・`usage_counter`・
継続課金ユーザーの生成履歴(仮称`organizer_draft`)の保存期間方針を机上整理した。コード変更
なし、既存テスト252件・schema検証22件はいずれも対象外〈変更なし〉。実Stripe/GCP/Firestore
接続・アカウント作成・課金設定は一切行っていない)。

# 継続課金プラン: `invoice.payment_failed`猶予期間・解約後`accessToken`アクセス方針(フェーズ230)

subscription-plan-future-design.md(フェーズ229)6節の未確定事項2点に対応する。本文書も
フェーズ229と同様、継続課金プラン(ライト・スタンダード)自体が未着手の将来検討という
位置づけのままであり、本フェーズの作成によって実装着手が確定するものではない。コード実装・
実Stripe/GCP/Firestoreへの接続は一切行わない。

## 1. `invoice.payment_failed`時の猶予期間: oshien-pashaフェーズ99の整理を準用

oshien-pasha(同じくLINE公式アカウント非依存、Web単体のB2C継続課金)の
subscription-updated-past-due-grace-period-reconsideration.md(フェーズ99)が確定した
軽量化方針をそのまま採用する。

- 理由: 本venture(event-komiguai-pasha)もtech-stack.md(フェーズ7)の決定によりLINE公式
  アカウントを持たず、Push通知経路が存在しない。aircon-pasha等が採用する専用タイムスタンプ
  フィールド・日次スケジューラ・3段階通知文言(payment-failure-dunning-design.md)を
  Web単体・メール連絡のみの本venture規模に持ち込むのはオーバーエンジニアリングであり、
  oshien-pashaが同じ制約のもとで下した判断と同じ結論になる。
- Stripe側のスマートリトライ(標準設定で最大2週間・最大8回)に委ね、`past_due`である間は
  自前の猶予期間管理を持たずに`subscription_status`を`active`のまま維持する。

| Stripeステータス | subscription_plan-future-design.md(フェーズ229)旧マッピング | 本フェーズでの修正 |
|---|---|---|
| `active` | `active` | `active`(変更なし) |
| `trialing` | `trialing` | `trialing`(変更なし) |
| `past_due` | `past_due`(猶予期間未定) | **`active`扱いに統一(oshien-pashaフェーズ99と同一)** |
| `unpaid` | (未定義) | `canceled`扱い(Stripe側リトライが尽きた状態) |
| `canceled` | `canceled` | `canceled`(変更なし) |
| `incomplete_expired` | (未定義) | `canceled`扱い(初回決済が成立しなかった状態) |

本venture固有の確認事項として、月3件/10件の利用枠カウンタ(`usage_counter`)は
`subscription_status`の値そのものには連動しておらず、枠の上限判定ロジック(count比較)は
`past_due`を`active`扱いに統一しても影響を受けない(カウンタ自体は独立したドキュメントの
ため)ことを確認した。

## 2. 解約後の`accessToken`アクセス: 閲覧専用モードでの猶予期間アクセスを採用

oshien-pashaフェーズ34が「次回検討課題」として残していた論点(解約後`accessToken`に
過去生成結果の閲覧目的での猶予期間アクセスを許すか)について、本ventureでは以下のとおり
確定する。

- `customer.subscription.deleted`受信時、`accessToken`自体は即時失効させない。
- ただし解約後は**新規コミ合い文案生成の実行**および**usage_counterへの加算**を拒否する
  (`subscription_status`が`canceled`であることをチェックするガード条件を生成エンドポイント
  〈`cloud_function_handle_stripe_webhook.py`が受け取るイベント後の状態を前提とする
  `draft_generation_fn.py`相当〉に追加する想定、実装は未着手)。
- 過去に生成済みの文案の閲覧のみ許可する。この「閲覧専用アクセス」は、単発利用コース
  (`one_time_draft`)がdata-retention-policy.md(フェーズ60)2節で確定した
  result-page-ttl-access-design.md(フェーズ14)の「結果ページの閲覧可否を24時間TTLに
  委ねる」設計とは別の仕組みが必要になる点に注意する。`organizer_account`配下の生成履歴は
  単発利用の`one_time_draft`のような24時間TTLを前提としていないため(継続課金ユーザーは
  月をまたいで過去分を参照する前提、pricing-plan.mdフェーズ227)、解約後も同じ保存期間方針
  (閲覧用データそのものの削除タイミング)が適用される。
- 閲覧専用アクセスの継続期間そのものに別途の期限は設けない(暫定方針)。理由: 単発利用の
  `customer_email`正規化照合と異なり、`organizer_account`は`accessToken`という本人以外には
  実質的に推測困難な識別子を既に用いており、アクセス制御の主眼は「新規生成・課金を伴う操作の
  拒否」であって「閲覧そのものの遮断」ではないため、閲覧専用アクセスを時限で打ち切る必然性が
  薄いと判断した。ただし将来、生成履歴データ自体の保存期間ポリシー(data-retention-policy.md
  相当の文書を`organizer_account`向けに新規作成する際の課題として持ち越す)が定まった場合は、
  その保存期間の終了をもって閲覧専用アクセスも自然に終了する形に揃える。

## 3. 未確定事項・次回候補

- `organizer_account`向けのdata-retention-policy.md相当の文書(継続課金ユーザーの生成履歴・
  `customer_email`の保存期間)は本フェーズでは未作成のまま(2節末尾の課題として明記)。
- 本設計はpricing-plan.mdフェーズ227の決定どおり「将来検討」の位置づけのままであり、
  オーナー承認(実GCPプロジェクト・Firestore、実Stripeアカウント開設)が得られ、かつ単発
  利用MVPの実績を踏まえたうえで、着手要否を改めて判断する(フェーズ229と同じ留保)。

最終更新: 2026-12-25 10:57 UTC(フェーズ230: 新規作成。subscription-plan-future-design.md
〈フェーズ229〉6節の未確定事項2点〈`invoice.payment_failed`猶予期間・解約後`accessToken`
アクセス〉について、oshien-pashaフェーズ99・フェーズ34の既存整理を本venture向けに準用し
机上整理した。コード変更なし、既存テスト252件・schema検証22件はいずれも対象外(変更なし)。
実Stripe/GCP/Firestore接続・アカウント作成・課金設定は一切行っていない)。

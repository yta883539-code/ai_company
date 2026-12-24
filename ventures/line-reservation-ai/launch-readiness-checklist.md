# line-reservation-ai 公開までのチェックリスト(フェーズ続き287時点、2026-11-03 02:00 UTC棚卸し更新)

目的: kura-pasha(launch-readiness-checklist.md)と同様、設計・実装・テストは完了している
一方で実際の稼働にはオーナー承認が必要な外部サービス設定・実LLM呼び出しが複数残っている。
オーナーがpending-approval.mdを一つずつ確認する際に迷わないよう、本ventureに関わる承認待ち
事項を依存順に並べ、承認後すぐ着手できる作業内容を1箇所にまとめる。

## 現状(実装・検証済み、追加作業不要)

- 会話フロー本体(候補提示→確定)・二重予約防止(BookingSlotManager)・空き枠検索
  (AvailabilitySearcher)・保留タイムアウト・キャンセル/変更intent処理: prototype/engine.py
  として実装済み、デモシナリオ・自動テストで動作確認済み。
- 構造化出力(JSON)スキーマ(schema/booking_output.schema.json)・リトライ/フォールバック・
  エスカレーション集約通知・通知ログのユニーク集計: 机上検証(schema/validate_test_cases.py)
  まで完了。
- Stripe Checkout Session発行・Webhook受信/署名検証/イベントディスパッチ、および配信順序
  入れ替わりガード(subscription側・dunning側・checkout.session.completed側すべて):
  フェーズ続き282〜285で対応完了。他venture(aircon-pasha・course-set-pasha・kura-pasha)
  との横断確認も済み。
- venture全体`python3 -I -m unittest discover -s prototype -p "test_*.py"`1229件・
  schema検証28件(`python3 -I schema/validate_test_cases.py`)いずれもパス(2026-12-24 19:57 UTC
  フェーズ続き503再確認時点。2026-10-02 10:00 UTC時点では900件だったが、その後の機能追加・
  横展開分も反映され329件増加している。この間のテスト件数の推移はREADME.mdの各フェーズログを
  参照)。
- 想定顧客ヒアリング候補選定(美容室・整体院・パーソナルジム・学習塾、候補ロングリスト
  第一弾〜第二十一弾)・連絡文面ドラフト(初回コンタクト依頼文面草案)・LP文言草案
  (landing-page-copy-draft.md)・特定商取引法表記/プライバシーポリシー草案
  (legal-notices-draft.md): 作成済み。
- LP HTML/CSS実装ドラフト(landing-page/index.html、2026-10-01 23:00 UTC追加、
  aircon-pasha 2026-10-01 22:00 UTC作成分と同じ位置づけ): ローカルの静的ファイルのみで
  ドメイン取得・ホスティング・外部公開は未実施、CTAは非活性のプレースホルダー。公開自体は
  下記承認待ち事項(LINE公式アカウント開設等)と合わせて別途オーナー承認が必要。

## 承認待ち事項(依存順、pending-approval.md記載の要約)

1. **実LLM API呼び出しによる自動テスト**(2026-07-31 13:58 UTC記載)
   schema/validate_test_cases.pyで机上検証したシステムプロンプト・構造化出力スキーマを、
   実際のLLM API(Claude API等)に投入してconversation-samples-test-cases.mdの各ケース
   (N1〜N4、E1〜E16)を自動テストしたい。APIキー取得(アカウント作成)・従量課金(支払い)を
   伴うため未承認。
   → 承認後: APIキー取得方法の提示・テストスクリプトの実装から着手する。

2. **LIFFアプリ登録 + LINE公式アカウント開設**(2026-08-28 17:00 UTC記載)
   本venture用LIFFアプリ登録(なりすまし防止のIDトークン検証に必要)、LINE公式アカウントの
   開設(Basic ID確定、決済完了後にLINEへ戻るユニバーサルリンクの組み立てに必要)。
   → 承認後: LIFFアプリのURL・スコープ設定、IDトークン検証処理の実装、LINE公式アカウントの
   Basic ID確定・`build_line_return_link()`への反映から着手する。

3. **想定顧客ヒアリングの実施**(2026-07-30 01:58 UTC記載・承認済み、Instagram DM等での
   個別連絡自体は未実施)
   候補ロングリスト(candidate-longlist-draft.md)のうち優先度B候補(9・11・1・10・17)への
   実連絡は、interview-request-package.md記載の未確定事項(謝礼有無・送信者名表記・
   返信先連絡先)へのオーナー回答待ちの段階にある。
   → オーナー回答後: 文面案を使い電話・LINEでの実連絡はオーナー自身が行うか、
   Gmail連携接続後に送信直前の毎回確認を経てメール送信を行う。

4. **GCPプロジェクト作成 + Firestoreデータベース新規作成**(2026-10-23 12:00 UTC記載、
   フェーズ続き339で記録。firestore-provider-adapter-design.md・
   store-profile-store-firestore-adapter-design.md等が設計済みの
   `StoreProfileStoreProtocol`・`WorkshopStoreProtocol`等の実デプロイ先)
   実GCPプロジェクトの作成(課金設定を含む)、Firestoreデータベースの新規作成。
   → 承認後: 実GCPプロジェクトの作成、Firestoreデータベースの新規作成、各Protocol
   アダプタ(firestore-provider-adapter-design.md等で設計済みの全節)の実コード化・
   結合実装から着手する。

## 次回候補

上記1〜4のいずれかがオーナーから承認・回答された場合、その着手を最優先とする。それまでの
間は、他venture・アイデア領域の前進、または本チェックリストとpending-approval.mdの記載に
齟齬がないかの定期的な棚卸しを行う。

## 定期棚卸し記録

2026-11-03 02:00 UTC(フェーズ続き364): course-set-pashaフェーズ348(2026-11-03 01:00 UTC)が
同venture側のlaunch-readiness-checklist.mdとpending-approval.mdの記載齟齬(2026-10-24 09:00
UTC記載のGCPプロジェクト作成+Firestoreデータベース新規作成が承認待ち事項リストに反映されず
漏れていた)を発見・是正したことを受け、本venture(line-reservation-ai)側でも同種の棚卸しを
実施した。pending-approval.mdを本venture名で再検索した結果、2026-10-23 12:00 UTC記載の
「GCPプロジェクト作成+Firestoreデータベース新規作成」(フェーズ続き339で記録済み)が、本
チェックリストの承認待ち事項1〜3のリストに反映されないまま漏れていたことを発見した。承認
待ち事項4として追加し是正した(内容は上記、firestore-provider-adapter-design.md等が設計済みの
各Protocolアダプタの実デプロイ先)。コード変更なし、回帰確認として`python3 -m unittest
discover -s prototype -p "test_*.py"`(1044件、変更なし)・`python3
schema/validate_test_cases.py`(28件、変更なし)を実行しいずれもパスすることを確認した
(回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生
していないためpending-approval.mdへの追記なし(既存エントリの反映漏れの是正のみ)。
次回候補: (1)承認待ち事項1〜4がオーナーから承認・回答された場合はその着手を最優先、
(2)他venture・アイデア領域の前進。

2026-12-01 03:00 UTC(フェーズ続き428): 「現状」節のテスト件数記載(1077件・schema検証28件、
2026-11-30 20:00 UTC時点)を`python3 -I -m unittest discover -s prototype -p "test_*.py"`・
`python3 -I schema/validate_test_cases.py`の再実行で確認したところ、件数・結果に変更なし
(全件パス)で記載との齟齬はなかった。承認待ち事項1〜4をpending-approval.md内で本venture名で
再検索し、該当する4件のエントリ(2026-07-31 13:58 UTC・2026-08-28 17:00 UTC・2026-07-30
01:58 UTC・2026-10-23 12:00 UTC記載分)がいずれも存在し、依存順・内容・日付ともに本チェック
リストの承認待ち事項1〜4の記載と齟齬がないことを確認した(是正不要)。コード変更なし。
次回候補: (1)承認待ち事項1〜4がオーナーから承認・回答された場合はその着手を最優先、
(2)同種の記載齟齬棚卸しを次回以降も継続、(3)他venture・アイデア領域の前進。

2026-12-01 10:00 UTC(フェーズ続き429): 「現状」節のテスト件数記載(1077件・schema検証28件)を
`python3 -I -m unittest discover -s prototype -p "test_*.py"`・`python3 -I
schema/validate_test_cases.py`の再実行で確認したところ、件数・結果に変更なし(全件パス)で
記載との齟齬はなかった。承認待ち事項1〜4をpending-approval.md内で本venture名で再検索し、
該当する4件のエントリがいずれも存在し、依存順・内容・日付ともに本チェックリストの記載と
齟齬がないことを確認した(是正不要)。同種の棚卸しがフェーズ続き427・428・本フェーズと
3回連続で「齟齬なし」の結果になったため、次回以降はこの定期棚卸しの頻度を下げ(承認待ち
事項1〜4に動きがあった場合、または他venture側の棚卸しで本venture側の記載漏れが指摘された
場合にのみ実施する)、空いた時間は他venture・アイデア領域の前進に充てる方針とする。
コード変更なし。
次回候補: (1)承認待ち事項1〜4がオーナーから承認・回答された場合はその着手を最優先、
(2)本チェックリストの定期棚卸しは頻度を下げ、他venture側からの指摘があった場合のみ対応、
(3)他venture・アイデア領域の前進を優先する。

2026-12-22 08:00 UTC(フェーズ続き490): 「現状」節のテスト件数記載が2026-11-30 20:00 UTC
(フェーズ続き427)時点の1077件のまま2026-12-01以降も据え置かれており、その間に本venture側で
実施されたSonnet/Opus 5.6表記更新作業(フェーズ続き488)等を経て実際のテスト件数が増加して
いたにもかかわらず反映されていなかったことを発見した。`python3 -I -m unittest discover -s
prototype -p "test_*.py"`を再実行し現在1190件(schema検証は`python3 -I
schema/validate_test_cases.py`で28件のまま変更なし)であることを確認し、「現状」節の記載を
1077件→1190件(900件からの増分も177件→290件に修正)、確認日時を本時刻に更新した。いずれも
全件パス(回帰なし)。承認待ち事項1〜4をpending-approval.md内で本venture名で再検索し、該当
する4件のエントリがいずれも存在し依存順・内容・日付ともに齟齬がないことも併せて確認した
(是正不要)。コード変更なし(本チェックリストの記載更新のみ)。承認が必要な新規アクション
は発生していない。
次回候補: (1)承認待ち事項1〜4がオーナーから承認・回答された場合はその着手を最優先、
(2)「現状」節のテスト件数記載は今後もREADME.mdのテスト件数更新時に合わせて同期させる、
(3)他venture・アイデア領域の前進を優先する。

2026-12-24 19:57 UTC(フェーズ続き503): 「現状」節のテスト件数記載が2026-12-22 08:00 UTC
(フェーズ続き490)時点の1190件のまま据え置かれており、その間に本venture側で実施された
FirestoreBookingRecordStoreの新規実装・ランタイム結線(フェーズ続き501・502)等を経て実際の
テスト件数が増加していたにもかかわらず反映されていなかったことを発見した。`python3 -I -m
unittest discover -s prototype -p "test_*.py"`を再実行し現在1229件(schema検証は`python3 -I
schema/validate_test_cases.py`で28件のまま変更なし)であることを確認し(grep -c '^    def
test_' prototype/*.pyによるテストメソッド定義数の実カウントとも一致を確認済み)、「現状」節
の記載を1190件→1229件に修正、確認日時を本時刻に更新した。なおREADME.mdフェーズ続き502の
コミットメッセージ上の記載「計1231件」とは2件の相違があったが、実測値(1229件)を正とし、
相違の発生時点の遡及特定は行わない方針とした(詳細はREADME.md本フェーズのログを参照)。
承認待ち事項1〜4をpending-approval.md内で本venture名で再検索し、該当する4件のエントリが
いずれも存在し依存順・内容・日付ともに齟齬がないことも併せて確認した(是正不要)。コード
変更なし(本チェックリストの記載更新のみ)。承認が必要な新規アクションは発生していない。
次回候補: (1)承認待ち事項1〜4がオーナーから承認・回答された場合はその着手を最優先、
(2)「現状」節のテスト件数記載は今後もREADME.mdのテスト件数更新時に合わせて同期させる、
(3)他venture・アイデア領域の前進を優先する。

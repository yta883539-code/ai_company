# OneTimeDraftStoreProtocol・InquiryCollectionProtocolの実Firestore接続アダプタ設計

## 1. 背景

runtime-dependency-switching-design.md(フェーズ64)4節が残課題として挙げていた
「`_firestore_enabled()`・各`get_.*_runtime_dependencies()`の実コード化は、実
`google-cloud-firestore`ライブラリの導入・本venture用Firestoreアダプタ設計(kura-pashaの
workshop-store-firestore-adapter-design.mdに相当する文書が本ventureにはまだ無い、
`one_time_draft`・`inquiry`の2コレクション分が必要)とセットで行うのが安全」という指摘に
対応するもので、本venture初のFirestoreアダプタ設計文書である。

本venture(event-komiguai-pasha)は他venture群(aircon-pasha・course-set-pasha・forklift-pasha・
kura-pasha・line-reservation-ai・oshien-pasha)と異なり継続課金サブスクリプションを持たず、
`UserProfileStoreProtocol`/`WorkshopStoreProtocol`のような単一の巨大なユーザー単位Protocolも
存在しない。代わりに、単発決済フローを支える`OneTimeDraftStoreProtocol`
(stripe_webhook.py、`one_time_draft/{draft_id}`、5メソッド)と`InquiryCollectionProtocol`
(inquiry_collection_store.py、`inquiry/{inquiry_id}`、1メソッド)という2つの小規模な
Protocolのみが対象であり、他ventureのように「グループ単位に分割して複数フェーズに
わたって設計する」必要はなく、本フェーズで両Protocolを一括して設計する。

`idempotency_key_index`コレクション向けの実装(firestore_idempotency_key_index_adapter.py)は
既にフェーズ67・68で設計・フェーズ70前後でコード化済みであり、本書はこれと並ぶ3つ目・
4つ目のコレクションアダプタという位置づけになる。

## 2. OneTimeDraftStoreProtocolの実Firestore接続アダプタ設計

`one_time_draft/{draft_id}`は`draft_id`をドキュメントIDとする1ドキュメント1エントリの構造
(draft-creation-and-event-memo-storage-design.mdフェーズ102)。各フィールドは同一ドキュメント
内の独立したキーであり、`create_draft`のみ新規作成、残り3メソッド(`mark_payment_confirmed`・
`mark_expired_after_payment`・`mark_generation_result`)は`get()`→存在確認→`set(merge=True)`
という読み取り後更新のパターンを踏襲する(kura-pasha firestore-provider-adapter-design.md
確立済みの方針と同型)。

`expires_at`(Pythonのdataclassフィールド名)は、data-retention-policy.md 3節・
result-page-ttl-access-design.mdフェーズ14が確定したFirestore TTLポリシー対象フィールド名
`expireAt`にマッピングする(フィールド名の表記はdata-retention-policy.md記載のFirestore側
命名規則`expireAt`に合わせ、Python側dataclassの`expires_at`とは意図的に異なる名前とする。
`idempotency_key_index`アダプタの`expire_at`引数→`expireAt`フィールドと同じ変換パターン)。

```python
class FirestoreOneTimeDraftStore:
    """OneTimeDraftStoreProtocolの実Firestore接続実装(one_time_draft/{draft_id}を
    読み書きする)。InMemoryOneTimeDraftStore(stripe_webhook.py)と同じ契約を維持する。
    """

    def __init__(self, firestore_client) -> None:
        self._drafts = firestore_client.collection("one_time_draft")

    def _doc_ref(self, draft_id: str):
        return self._drafts.document(draft_id)

    def create_draft(
        self,
        draft_id: str,
        *,
        event_memo: dict,
        expires_at: Optional[datetime] = None,
        status: str = "awaiting_payment",
    ) -> None:
        data = {
            "status": status,
            "eventMemo": event_memo,
            "draftIdLast4": draft_id[-4:] if draft_id else None,
        }
        if expires_at is not None:
            data["expireAt"] = expires_at
        # create_draft()はCheckout Session作成直前に1回だけ呼ばれる想定(design 2-2節の
        # 前提)のため、idempotency_key_indexアダプタのような「既存ドキュメントがあれば
        # ALREADY_EXISTSで失敗する」create()ではなく、素直なset()で新規作成する
        # (InMemoryOneTimeDraftStore.create_draftも辞書への単純代入であり、同一draft_id
        # での2回目の呼び出しに対する衝突検知責務を持たない。衝突検知自体は
        # idempotency_key_index側〈idempotency-key-write-conflict-control-design.md〉が
        # 別レイヤーで担う設計のため、本メソッドで重複する防御を持たせる必要はない)。
        self._doc_ref(draft_id).set(data)

    def get(self, draft_id: str) -> Optional[OneTimeDraft]:
        snapshot = self._doc_ref(draft_id).get()
        if not snapshot.exists:
            return None
        data = snapshot.to_dict() or {}
        return OneTimeDraft(
            draft_id=draft_id,
            status=data["status"],
            expires_at=data.get("expireAt"),
            checkout_session_id=data.get("checkoutSessionId"),
            customer_email=data.get("customerEmail"),
            payment_intent_id=data.get("paymentIntentId"),
            event_memo=data.get("eventMemo"),
            draft_id_last4=data.get("draftIdLast4"),
            generated_output=data.get("generatedOutput"),
        )

    def mark_payment_confirmed(
        self,
        draft_id: str,
        *,
        checkout_session_id: str,
        customer_email: Optional[str],
        payment_intent_id: Optional[str] = None,
    ) -> None:
        # InMemory実装(stripe_webhook.py)と同じく、draft未発見時は無言で何もしない
        # (handle_checkout_session_completed()側のガードに委ねる)。
        snapshot = self._doc_ref(draft_id).get()
        if not snapshot.exists:
            return
        data = {
            "checkoutSessionId": checkout_session_id,
            "customerEmail": customer_email,
            "paymentIntentId": payment_intent_id,
            "status": "payment_confirmed",
        }
        self._doc_ref(draft_id).set(data, merge=True)

    def mark_expired_after_payment(self, draft_id: str) -> None:
        snapshot = self._doc_ref(draft_id).get()
        if not snapshot.exists:
            return
        self._doc_ref(draft_id).set({"status": "expired_after_payment"}, merge=True)

    def mark_generation_result(
        self, draft_id: str, *, status: str, output: Optional[dict] = None
    ) -> None:
        snapshot = self._doc_ref(draft_id).get()
        if not snapshot.exists:
            return
        data = {"status": status}
        if output is not None:
            data["generatedOutput"] = output
        self._doc_ref(draft_id).set(data, merge=True)
```

### 2.1. 検討事項

- **`get()`未発見時の`None`返却**: InMemory実装(`self._drafts.get(draft_id)`、辞書の
  `.get()`は未発見時`None`)と契約を合わせ、`snapshot.exists`判定で素直に`None`を返す。
  `get_result_page`(get-result-page-http-entry-point-design.md)が「ドキュメントが存在しない
  (TTL失効済み、または`draft_id`自体が無効)」を専用の案内分岐として扱う設計(同design 3節)
  と対応しており、本アダプタ側で独自の例外送出やデフォルト値補完は行わない。
- **`mark_*`系3メソッドの「未発見なら無言で何もしない」方針**: InMemory実装がいずれも
  `draft = self._drafts.get(draft_id); if draft is None: return`という安全側スキップを
  行っており、本アダプタも`snapshot.exists`チェックで同じ契約を再現した。これらのメソッドは
  いずれもStripe Webhookハンドラ・生成リトライ処理からdraft_idが既知の状態で呼ばれる想定
  (draft_creation後の後続処理)であり、未発見は「TTL失効等により既に消滅した」例外的ケース
  として、呼び出し元に例外を伝播させず静かに無視する既存方針をそのまま踏襲する。
- **フィールド名のcamelCase化**: Python側dataclass属性は全てsnake_case
  (`checkout_session_id`等)だが、Firestore側フィールド名は`idempotency_key_index`アダプタの
  `documentId`・`createdAt`と表記を揃えてcamelCase(`checkoutSessionId`・`eventMemo`等)を
  採用した。本venture内で一貫したFirestore側命名規則を持つことを優先し、Python側の
  属性名との対応関係はアダプタ内の読み書きコードに閉じ込める(呼び出し元はdataclass/
  キーワード引数のみを扱い、Firestore側のフィールド名を意識しない)。
- **一時的な接続エラー時のフォールバック方針は本書では未検討**: kura-pasha
  workshop-store-firestore-adapter-design.md 23節が確立した「読み取り系は安全側デフォルトに
  合流、書き込み系は伝播させる」という統一方針を、本venture固有の5メソッドに適用するか
  どうかの判断は次回候補とする(4節)。現時点のコード例は接続エラーを捕捉せず素通りさせる
  (InMemory実装には元々存在しない失敗モードのため、安全側デフォルトの選定には追加の
  検討が必要)。

## 3. InquiryCollectionProtocolの実Firestore接続アダプタ設計

`inquiry/{inquiry_id}`は`add(inquiry_id, document)`の1メソッドのみを持つ最小のProtocolで
あり、`firestore_idempotency_key_index_adapter.py`と同様に実SDKを直接importしない方針
(モジュールdocstring記載)を踏襲する。呼び出し元(inquiry_form_http_entry.
receive_inquiry_form_submission)は`inquiry_form_intake.handle_inquiry_form_submission()`の
戻り値が`None`でない場合のみ本メソッドを呼ぶ(重複検知時は再書き込みしない)設計のため、
衝突検知自体はアダプタ側の責務ではない。

```python
class FirestoreInquiryCollection:
    """InquiryCollectionProtocolの実Firestore接続実装(inquiry/{inquiry_id}への
    新規書き込みのみを行う)。
    """

    def __init__(self, firestore_client) -> None:
        self._inquiries = firestore_client.collection("inquiry")

    def add(self, inquiry_id: str, document: dict) -> None:
        # 呼び出し元が重複検知済み(上記docstring)のため、idempotency_key_indexアダプタの
        # ようなcreate()失敗時フォールバックは不要。素直なset()で新規作成する。
        self._inquiries.document(inquiry_id).set(document)
```

### 3.1. 検討事項

- **`document`をそのままFirestoreへ渡す設計**: `InMemoryInquiryCollection.add`
  (inquiry_collection_store.py)も`document`dictをそのまま辞書に格納するのみであり、
  `OneTimeDraftStoreProtocol`のようなフィールド単位の個別camelCase変換は行わない。
  `document`の内部構造(フィールド名・ネスト)自体はinquiry-form-http-entry-point-
  design.md 4節側の責務であり、本アダプタは「渡されたdictをそのまま1ドキュメントとして
  永続化する」橋渡しに徹する。
- **`data-retention-policy.md`の`expireAt`非設定方針との整合**: data-retention-policy.md
  86〜90行目の通り、`inquiry`側ドキュメントには`idempotency_key_index`の`expireAt`を
  設定しない(TTLポリシーの対象外)方針が既に確定している。本アダプタの`add()`も
  `document`dictにTTLフィールドを補わずそのまま書き込むため、この方針と矛盾しない。

## 5. 一時的な接続エラー時の安全側フォールバック方針の確定(フェーズ153)

### 5.1. 背景

2.1節・3.1節で「本書では未検討」として先送りしてきた論点(Firestoreの`.get()`呼び出し自体が
タイムアウト・5xx・ネットワーク断等で例外を送出する場合、各メソッドはその例外を安全側
デフォルト値に合流させるべきか、それとも呼び出し元へ伝播させるべきか)を、kura-pasha
workshop-store-firestore-adapter-design.md 23節が確立した統一方針(「読み取り系は認可・決済
ゲートに直接使われない限り安全側デフォルトへ合流〈fail-open〉、認可・決済ゲートに直接使われ
かつ既存デフォルト値側が『拒否』を意味する場合は伝播〈fail-closed〉」)を横展開して確定する。

対象は`OneTimeDraftStoreProtocol`の4メソッド(`get`・`mark_payment_confirmed`・
`mark_expired_after_payment`・`mark_generation_result`)。`create_draft`は既存ドキュメントの
読み取りを伴わないため対象外、`InquiryCollectionProtocol.add`も同様に対象外(3.1節の通り
読み取りを行わない新規書き込みのみ)。

### 5.2. `get(draft_id)`: fail-open(安全側デフォルトへ合流)

`get`は`get-result-page-http-entry-point-design.md`(3節)の結果表示エンドポイントから呼ばれ、
戻り値`None`は「draft_idが存在しない(TTL失効済み、または無効なdraft_id)」として、顧客向けに
専用の案内文言を返す分岐に使われる。本メソッドは認可・決済ゲートの判定には使われておらず、
`None`側のデフォルトも「拒否」ではなく「見つからない旨の案内表示」を意味するにとどまる。
接続エラーを`None`に合流させても、誤って決済・認可を通過させてしまうリスク(fail-openで
問題になるケース)は生じない。一時的な接続障害時に例外を伝播させて顧客を素の500エラーに
晒すより、既存の「not found」案内分岐に合流させる方が利用者体験上も安全側である。

```python
def get(self, draft_id: str) -> Optional[OneTimeDraft]:
    try:
        snapshot = self._doc_ref(draft_id).get()
    except Exception:
        return None
    if not snapshot.exists:
        return None
    ...
```

### 5.3. `mark_payment_confirmed`・`mark_expired_after_payment`・`mark_generation_result`: fail-closed(伝播)

この3メソッドはいずれも内部で`snapshot = self._doc_ref(draft_id).get()`を行い、
`snapshot.exists`が偽の場合のみ「無言で何もしない」(2.1節)という既存契約を持つ。この
`.get()`が接続エラーで例外を送出した場合に、同じ「無言で何もしない」側へ合流させてしまうと、
実際にはdraftが存在するにもかかわらず一時的な接続障害を「draft未発見」と誤認し、
Stripe Webhookが伝えた決済確定・期限切れ・生成結果の反映を静かに取り落とす
(fail-openがそのまま顧客への案件取り落としになる)リスクが生じる。

3メソッドはいずれもStripe Webhookハンドラ(`handle_checkout_session_completed`等)から
呼ばれ、Stripe側は2xx以外の応答に対して自動的にWebhookを再送する仕組みを持つ
(forklift-pasha payment-failure-dunning-design.md・course-set-pashaの既存設計が前提とする
Stripe標準動作と同じ)。したがって、`.get()`の例外をそのまま伝播させてWebhookハンドラ全体を
異常終了させる方が、Stripeの再送による後続リトライに委ねられる分、安全側(fail-closed)である。
kura-pasha 23.3節の`get_contractor_user_id`・`get_plan_id`が「安全側のデフォルト値という概念
自体が成立しない」ため伝播を選んだのと同じ理由(ここでは「存在確認の一時的な失敗を安全側に
倒す先=『成功した』と『失敗した』のどちらでもない第三の状態が存在しない」)により、3メソッド
とも`.get()`の例外は捕捉せず伝播させる(コード変更は不要、2節のコード例は元々例外を
捕捉していないため、本確定事項に忠実な実装のまま)。

### 5.4. 動作確認

本節は設計ドキュメントのみの変更であり、実コード(`stripe_webhook.py`の
`InMemoryOneTimeDraftStore`)への変更は発生していない(実Firestore接続アダプタ自体は実装
未着手、オーナー承認待ち)。`python3 -I -m unittest discover -s prototype -p "test_*.py"`
184件・`python3 -I schema/validate_test_cases.py`22件をいずれも再実行し、変更なしでパス
することを確認した。

- **承認待ちアクション**: 本フェーズは設計文書の変更のみで、支払い・アカウント作成・
  外部公開・送信等は発生していないためpending-approval.mdへの追記なし。

## 6. 残課題・次回候補(5節分)

1. ~~`OneTimeDraftStoreProtocol`の一時的な接続エラー時の安全側フォールバック方針は本節で
   確定した。次回は、承認後の結合実装フェーズに備え、本書の設計を
   runtime-dependency-switching-design.md 4節が前提としていた`_firestore_enabled()`・
   各`get_.*_runtime_dependencies()`の実コード化に反映する(同design 4節記載の「承認後の
   結合実装フェーズに持ち越す」方針どおり、実コード化自体はオーナー承認後)。~~
   2026-11-30 19:00 UTCフェーズで対応: forklift-pasha
   (firestore_fleet_operator_adapter.py)と同じ判断により、本書2節・3節のコード例自体は
   `firestore_client`に対するダックタイピング設計(実`google-cloud-firestore`を直接
   importしない)のため、実GCPプロジェクト・実Firestore接続のオーナー承認を待たずに
   実装・テスト可能と判断し、`prototype/firestore_one_time_draft_adapter.py`
   (`FirestoreOneTimeDraftStore`、5メソッド、5節のfail-open/fail-closed方針を反映)・
   `prototype/firestore_inquiry_adapter.py`(`FirestoreInquiryCollection`、1メソッド)として
   先行実装し、軽量フェイク(test_firestore_idempotency_key_index_adapter.pyと同型)による
   テスト12件を追加した(接続エラー時のfail-open/fail-closedの振る舞いを含む)。
   `_firestore_enabled()`自体の実装・`get_.*_runtime_dependencies()`への本アダプタの配線
   (実行時切り替え)は、実`google-cloud-firestore`ライブラリの導入とセットで行うのが安全
   なため、引き続き承認後の結合実装フェーズに持ち越す(本フェーズはアダプタ単体の実装・
   テストのみ、実Firestore接続・配線は行っていない)。
2. 実`google-cloud-firestore`導入・結合実装(`_firestore_enabled()`・
   `get_.*_runtime_dependencies()`への配線)自体は実GCPプロジェクト作成(オーナー承認待ち、
   pending-approval.md参照)後の課題として残る。
3. 承認待ち事項(launch-readiness-checklist.md記載の1〜3)がオーナーから承認された場合は
   その着手を最優先。
4. 他の設計ドキュメントの「今後の課題」節の陳腐化点検を次回以降も継続する。
5. 他venture・アイデア領域の前進。

最終更新: 2026-11-30 19:00 UTC(6節1番目の残課題に対応し、
`FirestoreOneTimeDraftStore`・`FirestoreInquiryCollection`を実コード化〈実SDK非依存の
ダックタイピング設計のため承認不要と判断〉。テスト12件追加、既存テスト184件・schema検証
22件と合わせて計196件・22件いずれもパス〈回帰なし〉。`_firestore_enabled()`自体の実装・
実Firestore接続・配線は引き続きオーナー承認待ちで次回以降。実LLM/Stripe/GCP API接続・
支払い・アカウント作成・外部公開・送信は一切行っていない)

---

旧最終更新: 2026-11-28 23:00 UTC(新規作成。OneTimeDraftStoreProtocol〈5メソッド〉・
InquiryCollectionProtocol〈1メソッド〉の実Firestore接続アダプタを一括設計し、本venture初の
Firestoreアダプタ設計文書とした。机上設計のみ、実コード化・実GCPプロジェクト接続は
オーナー承認待ちのため次回以降。既存テスト184件・schema検証22件に変更なし〈回帰なし、
本フェーズはドキュメントのみの追加でコード変更なし〉)

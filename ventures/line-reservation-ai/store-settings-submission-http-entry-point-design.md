# 店舗設定フォーム提出フロー: Cloud Functions HTTPエントリポイント設計

作成日: 2026-12-08(フェーズ続き446)

## 1. 背景・欠落

- `store-settings-save-flow-design.md`は`handle_store_settings_submission()`
  (`prototype/store_settings_save_flow.py`、payload・`StoreSettingsStoreProtocol`を
  直接受け取る版)の設計・実装までで止まっていた。
- course-set-pashaの`application-form-submission-http-entry-point-design.md`
  (フェーズ295)が同種の欠落(GAS Webhook POSTから設計済みハンドラ関数を呼び出す
  実HTTPエントリポイントが存在しない)を先例として是正済みであることを、7venture横断の
  cross-document parity確認で確認した。本venture側では、顧客向け予約フロー
  (`cloud_function_webhook.py`, LINE署名検証)・Stripe Webhook
  (`stripe-webhook-http-entry-point-design.md`)の両方にHTTPエントリポイント設計が
  存在する一方、オーナー向け店舗設定フォーム(Googleフォーム+GAS Webhook、
  `store-settings-save-flow-design.md`1節で第一候補と明記)側にのみ同種の設計が
  欠落していたことが本フェーズの棚卸しで判明した。本ドキュメントはこの欠落を埋める。

## 2. 認証方式(共有シークレット)

course-set-pashaの先例(`FORM_WEBHOOK_SHARED_SECRET`環境変数 + `X-Form-Webhook-Secret`
ヘッダ、`hmac.compare_digest()`による定数時間比較)をそのまま横展開する。本venture固有の
差分はヘッダ名を`X-Store-Settings-Webhook-Secret`とする点のみ(オーナー向け店舗設定と
顧客向け申込フォームが将来同一GCPプロジェクト内に併存する場合に、環境変数・ヘッダ名で
用途を区別できるようにするため)。シークレット自体の値の生成・Cloud Functions環境変数
設定・GAS `PropertiesService`設定は外部サービス側の実設定操作であり、Googleフォーム作成
+ GAS Webhook設定自体(pending-approval.md記載の承認待ち事項)と合わせてオーナー承認後に
行う。本ドキュメント・実装はロジック設計のみで新たな承認待ち事項を追加するものではない。

## 3. リクエスト・レスポンス形状

- `POST`、JSON本文。フィールドは`handle_store_settings_submission()`が検証する
  `payload`の形(`user_id`・`business_hours_raw`・`closed_weekdays`・
  `slot_interval_minutes_raw`・`concurrent_capacity_raw`・`menus`・
  `message_tone_raw`等)をそのまま使う。GAS側はGoogleフォームの各回答項目を
  この形にマッピングしてJSON化するのみで、値の正規化・検証は一切行わない
  (正規化・検証はすべてCloud Function側`handle_store_settings_submission()`の責務、
  既存方針の継続)。
  ヘッダ: `X-Store-Settings-Webhook-Secret: <共有シークレット>`
- レスポンス(`{"ok": bool, "error": str|null}`):
  - 200: `handle_store_settings_submission()`が`ok=True`を返した場合。
  - 401: シークレットヘッダ欠落または不一致。
  - 400: JSON本文が不正(パース不能)、または`handle_store_settings_submission()`が
    `ok=False`を返した場合(エラー文言はそのまま透過する)。
- GAS側は本レスポンスのHTTPステータスをログに残すのみ(course-set-pasha版と同じ割り切り)。

## 4. 薄い`main(request)`配線

```python
import hmac
import os

import functions_framework


@functions_framework.http
def main(request):
    secret = os.environ.get("STORE_SETTINGS_WEBHOOK_SHARED_SECRET", "")
    header_secret = request.headers.get("X-Store-Settings-Webhook-Secret", "")
    if not secret or not hmac.compare_digest(header_secret, secret):
        return {"ok": False, "error": "unauthorized"}, 401

    try:
        payload = request.get_json(silent=False)
    except Exception:
        return {"ok": False, "error": "invalid JSON body"}, 400
    if not isinstance(payload, dict):
        return {"ok": False, "error": "invalid JSON body"}, 400

    result = handle_store_settings_submission(
        payload,
        store=_firestore_store_settings_store(),
        payment_page_url=_payment_page_url(),
        push_client=_line_push_client(),
    )
    status = 200 if result.ok else 400
    return {"ok": result.ok, "error": result.error}, status
```

`_firestore_store_settings_store()` / `_payment_page_url()` / `_line_push_client()`は
実Firestore接続・実LINE Messaging API接続後に用意する依存組み立て関数のプレースホルダ
(他Cloud Function群と同じ構成方針、実接続自体はオーナー承認待ち)。本設計・コード断片は
机上設計のみで、実際のCloud Functionsデプロイ・環境変数設定は行っていない。

## 5. 残課題

- 他Cloud Function群と同様、実デプロイ時に`main`の実ファイル配置(関数単位の
  ソースディレクトリ分割)を決定する必要がある(デプロイ自体がオーナー承認待ちのため
  未着手)。
- Googleフォーム自体の質問項目とJSON側フィールド名の対応表(GAS側`doPost`実装)は
  Googleフォーム作成(承認待ち事項)の着手時に合わせて設計する。

# 実GCPプロジェクト作成の承認ハードルを下げるための請求額上限(Billing Budget)安全策

## 背景
line-reservation-ai(2026-11-11 04:00 UTC、フェーズ続き386)が、約19日間オーナーからの回答が
無いまま保留が続いていた実GCPプロジェクト・Firestore作成の承認依頼について、技術的に「上限が
確定額に抑えられた状態での打診」ができるよう、Cloud Billing Budgets & alertsによる月間予算上限
+閾値到達時の自動課金停止策を設計した(billing-budget-cap-safeguard-design.md)。この申し送りを
受けて、aircon-pasha・kura-pasha・oshien-pasha・course-set-pashaの4ventureが同種の安全策設計を
順次横展開してきた(course-set-pashaフェーズ、2026-11-13 22:00 UTC「残る横展開先はforklift-pasha
のみ」)。本venture(forklift-pasha)はpending-approval.md(2026-10-24 07:00 UTC記載分)で同種の
実GCPプロジェクト・Firestore作成の承認依頼を抱えており、今回この最後の横展開対象として同じ安全策
を設計する。

## 本venture固有の前提確認
- tech-stack.md(コンポーネント2)の通り、本ventureも他venture同様にGCP Cloud Run functions
  (2nd gen)を採用する設計であり、line-reservation-ai側で確認済みの「Firestore(Sparkプラン)
  自体は課金設定なしで利用開始できるが、Cloud Run functionsはCloud Build等への依存により
  Blazeプラン(課金設定)が実質必須」という切り分けはそのまま本ventureにも当てはまる(サーバー
  レス関数実行環境側の制約であり、venture固有の設計差異によらない)。
- 本ventureはCloud Storageを利用しない設計(firestore-data-model.md相当のFirestoreのみ、
  ventures/forklift-pasha/*.mdをgrepしてもCloud Storage関連の設計文書は存在しないことを
  確認済み)のため、2026年2月3日以降のCloud Storageバケット作成の課金設定必須化は無関係
  (他venture同様の結論)。hero-visual関連の素材(hero-visual-concept-draft.md等)はLP用の
  静的アセットとしてリポジトリ内・ホスティング側で扱う前提であり、Cloud Storageバケットを
  新設する設計にはなっていない。
- 想定コスト規模: llm-api-cost-estimate.md(60〜76行目)の試算によれば、Sonnet 5.5採用時の
  生成1回あたりの原価はキャッシュなしで約2.72円、プロンプトキャッシュ適用後は約1.45円。
  pricing-plan.mdの複数台プラン(10台まで、月220回まで)が本venture最大規模の単一顧客想定
  であり、この顧客が上限まで使い切った場合の月間LLM原価はキャッシュなしでも
  2.72円×220回=約598.4円(キャッシュ適用時は約319円)に留まる。他venture(line-reservation-ai
  の1店舗あたり0.1〜2.6円、kura-pashaの1工房あたり最大約101.8円)と比べ、本ventureは「保有台数
  に応じて課金単位が線形に増える」構造(aircon-pashaに近い)のため、顧客単位の絶対額はkura-pasha
  より大きい。一方でmarket-research.md・candidate-longlist-draft.mdが確認した本venture想定顧客
  (専任の安全衛生担当者を置かない個人経営・小規模の倉庫業・運送業・建設業)の構造的な母数の
  少なさ(建荷協経由の間接チャネルに依存する段階、kenkakyo-proposal-draft.md参照)を踏まえると、
  立ち上げ初期に想定される全顧客合計の月間コストは、少数の複数台プラン顧客×数百円〜数千円程度
  の水準に留まる見込み。

## 提案: Billing Budget(予算アラート)+ 閾値到達時の自動停止による上限保証
line-reservation-aiのbilling-budget-cap-safeguard-design.md(2026-11-11 04:00 UTC)と同じ構成を
本venture用に採用する。ただし上記の通り本ventureは顧客単位の最大原価(複数台プラン1件あたり
最大約598円/月)が他venture(line-reservation-ai・kura-pasha・oshien-pasha・course-set-pashaが
採用した暫定値500円)より大きいため、暫定予算額は500円ではなく、複数台プラン
顧客が数件立ち上がっても即座に閾値へ達しない水準として暫定的に月間3,000円を採用する(50%・90%・
100%到達時にオーナー宛メール通知)。(2026-12-31 21:57 UTC〈フェーズ253、event-komiguai-pasha
側セッション〉是正: 本節はaircon-pashaも500円採用venture側として挙げていたが、aircon-pashaは
1顧客あたりのLLM原価がさらに重い(契約業者の繁忙期対応プランで最大約1,732.5円/月)ことを理由に
本ventureより前のフェーズ378〈2026-11-13 01:00 UTC〉時点で既に独自の約52,000円へ変更済みで
あり、本文書作成〈2026-11-13 23:00 UTC〉より前から事実と異なっていた。aircon-pashaを比較対象
から除外し、500円を採用しているのはline-reservation-ai・kura-pasha・oshien-pasha・
course-set-pashaの4ventureのみである旨を訂正した。)

1. GCPプロジェクト作成・Blazeプランへのアップグレード直後に、請求先アカウント単位でBilling
   Budgetを作成する。暫定予算額は月間3,000円(複数台プラン顧客が最大5件程度稼働しても閾値に
   達しない水準、598.4円×5≒2,992円)とする。立ち上げ初期(建荷協・労働局経由の間接チャネルに
   よる顧客発見が中心、forklift-pasha想定顧客の構造的な少数性)を踏まえた暫定値であり、実際の
   契約件数がこれを超える見込みとなった場合は、オーナー確認の上で引き上げる前提とする。
2. 閾値到達時に請求先アカウントを自動デタッチして課金を機械的に停止する`budget-cap-
   auto-disable`用Cloud Function(予算アラート→Pub/Sub→Cloud Function)の構成も、line-
   reservation-ai側の設計をそのまま流用する候補とする。本venture側にはdeployment-runbook.md
   相当の文書が未作成のため、新規作成時にこの構成を反映する候補として残課題に記録する。
3. 自動停止は請求先アカウントのデタッチのみでFirestoreデータ自体の削除を伴わないため、復旧時は
   オーナー確認の上での再アタッチのみで済む(データ損失リスクを増やさない)。

## 承認依頼への反映方針
本ドキュメントは設計のみであり、実行(GCPプロジェクト作成・課金設定・Budget作成)は依然オーナー
承認が必要なアクションのため一切行わない。pending-approval.md既存エントリ(2026-10-24 07:00 UTC
記載)自体の文面は履行記録としてそのまま保持し、新規の承認依頼エントリも追加しない(承認を求める
アクションの実体は変わらないため)。次回承認依頼の検討・提示時には、本ドキュメントが示す「月間
3,000円上限のBilling Budget+自動停止」を添えて提示する。

## 未確定・今後の課題
- 月間3,000円という暫定閾値は、複数台プラン顧客の最大原価(約598.4円/月)×5件という粗い見積り
  による置きの値であり、本venture固有の実顧客数見込み(顧客発見チャネル自体が建荷協・労働局経由
  の間接連絡の承認待ちのため実顧客ヒアリング未実施、market-research.md参照)を踏まえた精緻化は
  今後の課題として残す。
- [解消済み] `budget-cap-auto-disable`用Cloud Functionの実コード化は、実GCPプロジェクト作成後の
  課題として残していたが、aircon-pasha・line-reservation-ai・course-set-pasha・
  event-komiguai-pashaの前例(実LLM/実Billing API接続を要さない純粋な判定ロジック・InMemory
  実装・テストは承認待ちのままでも着手可能)に基づき、本venture側でも
  `prototype/budget_cap_auto_disable.py`・`prototype/test_budget_cap_auto_disable.py`として
  実コード化した(expected_budget_display_name=`forklift-pasha-budget`、暫定予算額3,000円)。
  実Cloud Billing API呼び出し・実GCPプロジェクト作成・課金設定・Budget作成は依然未実行
  (オーナー承認待ち)。deployment-runbook.md相当文書は本venture既存のdeployment-runbook.mdに
  実デプロイ時の反映候補として追記する。
- [解消済み] 上記で残課題としていたPub/Subトリガーのエントリポイントのラッパーも、
  `prototype/budget_cap_auto_disable.py main()`として実コード化した(2026-12-05 21:00 UTC
  〈フェーズ292〉時点のdeployment-runbook.md記載は、1st gen Background Functionsの
  `main(event, context)`形式とtech-stack.md確定済みの2nd gen CloudEvent形式
  〈`main(cloud_event)`、`@functions_framework.cloud_event`想定〉を混同していたため、
  実装・deployment-runbook.md側とも是正した)。実Google Cloud Billing APIを呼ぶ
  `RealBillingAccountProvider`相当の実装のみが実GCPプロジェクト作成後の課題として残る。
- [解消済み] line-reservation-aiの元々の横展開対象リスト(aircon-pasha・course-set-pasha・
  forklift-pasha・kura-pasha・oshien-pashaの5venture)に本ventureの設計が完了したことで、当初
  リストに含まれていた5venture全ての横展開が完了した。一方、event-komiguai-pashaは当初リストに
  含まれておらず、pending-approval.md(2026-10-28 06:00 UTC記載分)で同種の実GCPプロジェクト・
  Firestore・Stripeアカウント作成の承認依頼を抱えているにもかかわらず、本安全策の横展開対象として
  一度も検討されていないことに気づいた、として次回以降の横展開検討候補として残していたが、
  本venture側のフェーズ234(2026-11-13 23:00 UTC)より後に、event-komiguai-pasha側のフェーズ118
  (2026-11-14 05:00 UTC)で既に横展開が完了していたことをフェーズ235(2026-11-14 07:00 UTC)で
  確認した。event-komiguai-pasha/billing-budget-cap-safeguard-design.mdの通り、単発生成・
  Stripe one-time payment向けの決済モデルでもBilling Budgetの前提(GCP側の月次コスト監視、顧客
  からの収益認識モデルとは独立)が揺るがないことが確認され、event-komiguai-pasha自身の暫定予算額は
  500円に設定された。これにより7venture全ての横展開が完了しており、本venture側に残る検討課題は
  ない。(2026-12-31 21:57 UTC〈フェーズ253、event-komiguai-pasha側セッション〉是正: 「暫定予算額は
  他6venture同額の月間500円に設定された」という記載は、本venture自身〈3,000円〉・aircon-pasha
  〈約52,000円〉の2ventureが実際には500円ではないため事実と異なっていた長期陳腐化〈作成当初
  2026-11-14 07:00 UTCから約48日間〉であり、「他6venture」という表現を削除し
  event-komiguai-pasha自身の値のみを指す記載に訂正した。500円を採用しているのはline-
  reservation-ai・kura-pasha・oshien-pasha・course-set-pasha・event-komiguai-pashaの5venture、
  独自の高い値を採用しているのはaircon-pasha〈約52,000円〉・本venture〈3,000円〉の2venture。)

最終更新: 2026-11-13 23:00 UTC(新規作成: line-reservation-aiのbilling-budget-cap-
safeguard-design.mdをforklift-pasha向けに横展開。当初の横展開対象5venture全ての設計が完了。
実行〈GCPプロジェクト作成・課金設定・Budget作成〉は一切行っていない。)
最終更新: 2026-11-14 07:00 UTC(フェーズ235: 上記「未確定・今後の課題」最終項目が、
event-komiguai-pasha側フェーズ118〈2026-11-14 05:00 UTC〉で既に解消済みだった陳腐化記載である
ことを発見・是正。コード変更なし、文書訂正のみ。)
最終更新: 2026-12-31 21:57 UTC(event-komiguai-pasha側フェーズ253: 本文書内の2箇所
〈「提案」節の暫定値比較、「未確定・今後の課題」節の7venture横展開完了記載〉が、いずれも
aircon-pasha〈約52,000円〉・本venture自身〈3,000円〉を誤って「500円」のグループに含めていた
長期陳腐化を発見・是正。500円採用はline-reservation-ai・kura-pasha・oshien-pasha・
course-set-pasha・event-komiguai-pashaの5ventureのみ。本venture側コード変更なし、文書訂正のみ。)

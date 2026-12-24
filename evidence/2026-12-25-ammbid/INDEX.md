# Claim index — AMMBid

Pinned postfiatd `0085a1ff885d6a446369cf73a4430f75af22be55`.
Paths: transactors `src/xrpld/app/tx/detail/`, protocol
`include/xrpl/protocol/`. AMMBid.cpp/.h and
Transactor.cpp/.h are transactor-detail files unless pathed.

| Claim | Citation; harness case | Expected | Status |
|---|---|---|---|
| ttAMM_BID=39 delegatable, Asset/Asset2 required, BidMin/BidMax/AuthAccounts optional (A1) | transactions.macro:499-509; tx_format_type39_delegatable_required_optional_fields | format | verified |
| No specific flags, universal mask only (A1) | AMMBid.h:65-85; Transactor.cpp:303-306; flags_universal_only_mask | temINVALID_FLAG | verified |
| featureAMM off (A1) | transactions.macro:501; Transactor.h:412-420; feature_amm_off_disabled | temDISABLED | verified |
| fixUniversalNumber off, checkExtraFeatures (A1) | AMMBid.cpp:33-37; AMMCore.cpp:128-132; fix_universal_number_off_disabled | temDISABLED | verified |
| Both features on reaches pair check (A1) | Transactor.h:422-431; AMMBid.cpp:42-47; both_features_on_reaches_preflight | temBAD_AMM_TOKENS | verified |
| Same issue pair (A2) | AMMBid.cpp:42-47; AMMCore.cpp:85-86; preflight_same_issue_bad_tokens | temBAD_AMM_TOKENS | verified |
| Bad currency sentinel (A2) | AMMCore.cpp:70-71; preflight_bad_currency_asset_rejected | temBAD_CURRENCY | verified |
| XRP with non-zero issuer (A2) | AMMCore.cpp:72-73; preflight_xrp_nonzero_issuer_bad_issuer | temBAD_ISSUER | verified |
| BidMin zero (A2) | AMMBid.cpp:49-56; AMMCore.cpp:102-103; preflight_bidmin_zero_bad_amount | temBAD_AMOUNT | verified |
| BidMax negative (A2) | AMMBid.cpp:58-65; AMMCore.cpp:102-103; preflight_bidmax_negative_bad_amount | temBAD_AMOUNT | verified |
| Wrong-issue bound passes preflight, deferred to preclaim (A2) | AMMBid.cpp:49-65; AMMCore.cpp:94-105; preflight_bid_amount_wrong_issue_passes_preflight | tesSUCCESS | verified |
| Five auth accounts (A2) | AMMBid.cpp:67-74; AMMCore.h:36; preflight_auth_accounts_five_malformed | temMALFORMED | verified |
| Four auth accounts (A2) | AMMBid.cpp:67-74; preflight_auth_accounts_four_ok | tesSUCCESS | verified |
| Duplicate auth account under fixAMMv1_3 (A2) | AMMBid.cpp:75-89; preflight_auth_duplicate_malformed_fixammv13 | temMALFORMED | verified |
| Auth account equals bidder under fixAMMv1_3 (A2) | AMMBid.cpp:75-89; preflight_auth_self_malformed_fixammv13 | temMALFORMED | verified |
| Duplicate auth account without fixAMMv1_3 (A2) | AMMBid.cpp:75-89; preflight_auth_duplicate_ok_without_fixammv13 | tesSUCCESS | verified |
| Missing ltAMM for pair (A3) | AMMBid.cpp:98-104; preclaim_no_amm_ter_no_amm | terNO_AMM | verified |
| LP token balance zero (A3) | AMMBid.cpp:106-108; preclaim_empty_pool_tec_amm_empty | tecAMM_EMPTY | verified |
| Auth account does not exist (A3) | AMMBid.cpp:110-120; preclaim_auth_account_missing_ter_no_account | terNO_ACCOUNT | verified |
| Bidder holds no LP tokens (A3) | AMMBid.cpp:122-129; AMMUtils.cpp:113-161; preclaim_not_lp_invalid_tokens | tecAMM_INVALID_TOKENS | verified |
| BidMin wrong issue (A3) | AMMBid.cpp:131-139; preclaim_bidmin_wrong_issue_bad_tokens | temBAD_AMM_TOKENS | verified |
| BidMax wrong issue (A3) | AMMBid.cpp:147-154; preclaim_bidmax_wrong_issue_bad_tokens | temBAD_AMM_TOKENS | verified |
| BidMin above LP holdings (A3) | AMMBid.cpp:140-144; preclaim_bidmin_above_holds_invalid | tecAMM_INVALID_TOKENS | verified |
| BidMax reaching pool LP balance (A3) | AMMBid.cpp:155-159; preclaim_bidmax_at_pool_balance_invalid | tecAMM_INVALID_TOKENS | verified |
| BidMin equal to holdings, below pool balance (A3) | AMMBid.cpp:140-144; preclaim_bidmin_equal_holds_ok | tesSUCCESS | verified |
| BidMin above BidMax (A3) | AMMBid.cpp:162-166; preclaim_bidmin_above_bidmax_invalid | tecAMM_INVALID_TOKENS | verified |
| BidMin equal BidMax (A3) | AMMBid.cpp:162-166; preclaim_bidmin_equal_bidmax_ok | tesSUCCESS | verified |
| Empty slot pays minimum price, all burnt, no refund (A4) | AMMBid.cpp:204-210,310-317; apply_empty_slot_min_price_burnt_no_refund | tesSUCCESS | verified |
| Expired slot treated empty (A4) | AMMCore.cpp:107-126; AMMBid.cpp:310-317; apply_expired_slot_treated_empty | tesSUCCESS | verified |
| Tailing interval 19 treated empty, no refund (A4) | AMMBid.cpp:212-224,310-317; apply_tailing_slot19_treated_empty_no_refund | tesSUCCESS | verified |
| Holder account missing treated empty (A4) | AMMBid.cpp:219-224,310-317; apply_owner_account_missing_treated_empty | tesSUCCESS | verified |
| BidMin above computed raises pay price (A4) | AMMBid.cpp:287-291; apply_bidmin_raises_pay_price_empty_slot | pay=BidMin | verified |
| Computed above BidMax, max only (A4) | AMMBid.cpp:292-299,303-304; apply_bidmax_below_computed_amm_failed | tecAMM_FAILED | verified |
| Both bounds pay max(computed, BidMin) (A4) | AMMBid.cpp:278-286; apply_both_bounds_pay_max_of_computed_and_min | pay=BidMin | verified |
| Both bounds, computed above BidMax (A4) | AMMBid.cpp:278-286,303-304; apply_both_bounds_computed_above_max_failed | tecAMM_FAILED | verified |
| Pay price above LP holdings (A4) | AMMBid.cpp:303-307; apply_pay_above_lp_holds_invalid_tokens | tecAMM_INVALID_TOKENS | verified |
| Interval 0 price 1.05x plus minimum, refund 95% (A5) | AMMBid.cpp:323-343; apply_slot0_price_105pct_plus_min_refund_95pct | 109/95/14 | verified |
| Interval 10 decay formula and refund (A5) | AMMBid.cpp:323-343; apply_slot10_decay_formula | formula | verified |
| Interval 18 last refunding interval (A5) | AMMBid.cpp:212-224,341-343; apply_slot18_last_refunding_interval | refund 5% | verified |
| Occupied computed above BidMax, no refund sent (A5) | AMMBid.cpp:336-339; apply_occupied_bidmax_below_computed_failed_no_refund | tecAMM_FAILED | verified |
| Refund accountSend failure discards sandbox (A5) | AMMBid.cpp:351-361,370-382; apply_refund_send_failure_passthrough_sandbox_discarded | passthrough | verified |
| Burn redeemIOU failure discards sandbox (A5) | AMMBid.cpp:257-266,370-382; apply_redeem_failure_passthrough_sandbox_discarded | passthrough | verified |
| Slot update fields, expiration +24h, discounted fee (A5) | AMMBid.cpp:226-241; apply_slot_update_fields_expiration_price_discount | fields | verified |
| Zero trading fee, discounted fee absent (A5) | AMMBid.cpp:205-210,231-234; apply_zero_trading_fee_discounted_fee_absent | absent | verified |
| No auth accounts, field absent (A5) | AMMBid.cpp:237-241; apply_no_auth_accounts_field_absent | absent | verified |
| Missing ltAMM at apply (A4) | AMMBid.cpp:179-182; apply_missing_amm_internal | tecINTERNAL | verified |
| Missing auction slot with fixInnerObjTemplate (A4) | AMMBid.cpp:191-198; apply_missing_auction_slot_internal_with_fix | tecINTERNAL | verified |
| Missing auction slot made present without fix (A4) | AMMBid.cpp:186-190; apply_missing_auction_slot_made_present_without_fix | tesSUCCESS | verified |
| Interval boundaries 0/1/19/expired/before start (A4) | AMMCore.cpp:107-126; apply_time_slot_boundaries | intervals | verified |

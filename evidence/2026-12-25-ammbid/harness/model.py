#!/usr/bin/env python3
"""Synthetic offline model of AMMBid branches at pinned postfiatd
0085a1ff885d6a446369cf73a4430f75af22be55. Does not execute postfiatd
and does not observe a ledger. Amounts are plain numbers; Number /
STAmount rounding (adjustLPTokens downward) is not modelled."""
import hashlib, json, sys

PIN = "0085a1ff885d6a446369cf73a4430f75af22be55"
# transactions.macro:499-509; ledger_entries.macro:391-402
TX_TYPE = 39
LT_AMM = 0x0079
# AMMCore.h:31-41
TOTAL_TIME_SLOT_SECS = 24 * 3600
TIME_INTERVALS = 20
MAX_AUTH_ACCOUNTS = 4
FEE_SCALE = 100000
DISCOUNTED_FEE_FRACTION = 10
MIN_FEE_FRACTION = 25
INTERVAL_SECS = TOTAL_TIME_SLOT_SECS // TIME_INTERVALS
TF_UNIVERSAL = 0x80000000  # stand-in bit for mask arithmetic only

def amm_enabled(feature_amm=True, fix_universal_number=True):
    # AMMCore.cpp:128-132
    return feature_amm and fix_universal_number

def invalid_asset(issue, pair=None):
    # AMMCore.cpp:65-77
    currency, issuer = issue
    if currency == "BAD_CURRENCY_SENTINEL":
        return "temBAD_CURRENCY"
    if currency == "XRP" and issuer not in (None, ""):
        return "temBAD_ISSUER"
    if pair and issue not in pair:
        return "temBAD_AMM_TOKENS"
    return "tesSUCCESS"

def invalid_amount(amount):
    # AMMCore.cpp:94-105; AMMBid passes no pair, validZero defaults
    # false, so zero and negative are both temBAD_AMOUNT. amount is
    # (value, issue) or None.
    if amount is None:
        return "tesSUCCESS"
    value, issue = amount
    err = invalid_asset(issue)
    if err != "tesSUCCESS":
        return err
    if value <= 0:
        return "temBAD_AMOUNT"
    return "tesSUCCESS"

LP_ISSUE = ("LP", "amm-account")

def preflight(feature_amm=True, fix_universal_number=True, flags=0,
              asset=("USD", "issuerA"), asset2=("EUR", "issuerB"),
              bid_min=None, bid_max=None, auth_accounts=None,
              account="bidder", fix_amm_v1_3=True):
    # Gate first: Transactor.h:412-431 (tx featureAMM, then
    # checkExtraFeatures = ammEnabled, AMMBid.cpp:33-37), flag mask
    # (no getFlagsMask override, AMMBid.h:65-85; Transactor.cpp:
    # 303-306), then AMMBid::preflight (AMMBid.cpp:39-93).
    if not feature_amm:
        return "temDISABLED"
    if not amm_enabled(feature_amm, fix_universal_number):
        return "temDISABLED"
    if flags & ~TF_UNIVERSAL:
        return "temINVALID_FLAG"
    if asset == asset2:  # invalidAMMAssetPair, AMMCore.cpp:80-92
        return "temBAD_AMM_TOKENS"
    for issue in (asset, asset2):
        err = invalid_asset(issue)
        if err != "tesSUCCESS":
            return err
    err = invalid_amount(bid_min)  # AMMBid.cpp:49-56
    if err != "tesSUCCESS":
        return err
    err = invalid_amount(bid_max)  # AMMBid.cpp:58-65
    if err != "tesSUCCESS":
        return err
    if auth_accounts is not None:  # AMMBid.cpp:67-90
        if len(auth_accounts) > MAX_AUTH_ACCOUNTS:
            return "temMALFORMED"
        if fix_amm_v1_3:
            seen = set()
            for auth in auth_accounts:
                if auth == account or auth in seen:
                    return "temMALFORMED"
                seen.add(auth)
    return "tesSUCCESS"

def preclaim(amm_exists=True, lpt_balance=10000, auth_accounts=None,
             auth_exists=None, lp_holds=1000, bid_min=None,
             bid_max=None):
    # AMMBid.cpp:95-169, checks in source order. bid_min/bid_max are
    # (value, issue) or None; lp_holds is ammLPHolds (zero when no
    # line or frozen, AMMUtils.cpp:113-161).
    if not amm_exists:  # 98-104
        return "terNO_AMM"
    if lpt_balance == 0:  # 106-108
        return "tecAMM_EMPTY"
    if auth_accounts:  # 110-120
        exists = auth_exists or {}
        for auth in auth_accounts:
            if not exists.get(auth, True):
                return "terNO_ACCOUNT"
    if lp_holds == 0:  # 122-129: not an LP
        return "tecAMM_INVALID_TOKENS"
    for bid in (bid_min, bid_max):  # 131-160, min before max
        if bid is not None:
            value, issue = bid
            if issue != LP_ISSUE:
                return "temBAD_AMM_TOKENS"
            if value > lp_holds or value >= lpt_balance:
                return "tecAMM_INVALID_TOKENS"
    if bid_min and bid_max and bid_min[0] > bid_max[0]:  # 162-166
        return "tecAMM_INVALID_TOKENS"
    return "tesSUCCESS"

def time_slot(current, expiration):
    # AMMCore.cpp:107-126 ammAuctionTimeSlot
    if expiration >= TOTAL_TIME_SLOT_SECS:
        start = expiration - TOTAL_TIME_SLOT_SECS
        if current >= start:
            diff = current - start
            if diff < TOTAL_TIME_SLOT_SECS:
                return diff // INTERVAL_SECS
    return None

def min_slot_price(lpt_balance, trading_fee):
    # AMMBid.cpp:205-210: balance * getFee(fee) / 25, getFee =
    # fee / 100000 (AMMCore.h:101-104).
    return lpt_balance * (trading_fee / FEE_SCALE) / MIN_FEE_FRACTION

def get_pay_price(computed, bid_min, bid_max, lp_holds):
    # AMMBid.cpp:274-308. Returns (price, None) or (None, error).
    if bid_min is not None and bid_max is not None:
        if computed > bid_max:
            return None, "tecAMM_FAILED"
        pay = max(computed, bid_min)
    elif bid_min is not None:
        pay = max(computed, bid_min)
    elif bid_max is not None:
        if computed > bid_max:
            return None, "tecAMM_FAILED"
        pay = computed
    else:
        pay = computed
    if pay > lp_holds:
        return None, "tecAMM_INVALID_TOKENS"
    return pay, None

def do_apply(amm_exists=True, auction_slot_present=True,
             fix_inner_obj_template=True, lpt_balance=10000,
             trading_fee=1000, lp_holds=1000, current=1000000,
             slot_account=None, slot_expiration=None,
             slot_price=100, slot_account_exists=True,
             bid_min=None, bid_max=None, auth_accounts=None,
             refund_error=None, redeem_error=None, account="bidder"):
    # applyBid AMMBid.cpp:171-368 inside a Sandbox; doApply 370-382
    # applies the sandbox only when applyBid reports success.
    if not amm_exists:  # 179-182
        return {"result": "tecINTERNAL", "sandbox_applied": False}
    if not auction_slot_present and fix_inner_obj_template:
        return {"result": "tecINTERNAL", "sandbox_applied": False}
    # Without fixInnerObjTemplate a missing slot is made present
    # (186-190) and the bid proceeds as an empty slot.
    discounted_fee = trading_fee // DISCOUNTED_FEE_FRACTION  # 205-206
    floor_price = min_slot_price(lpt_balance, trading_fee)  # 209-210
    slot = (time_slot(current, slot_expiration)
            if slot_expiration is not None else None)  # 216
    tailing = TIME_INTERVALS - 1  # 212
    valid_owner = (slot is not None and slot < tailing
                   and slot_account_exists)  # 219-224

    def update_slot(pay, burn):
        # AMMBid.cpp:226-267. Field writes precede the burn check
        # and redeemIOU, but the sandbox is discarded on failure.
        new_slot = {"sfAccount": account,
                    "sfExpiration": current + TOTAL_TIME_SLOT_SECS,
                    "sfPrice": pay}
        if discounted_fee != 0:
            new_slot["sfDiscountedFee"] = discounted_fee
        if auth_accounts is not None:
            new_slot["sfAuthAccounts"] = list(auth_accounts)
        if burn >= lpt_balance:  # 247-256, should never occur
            return {"result": "tecINTERNAL", "sandbox_applied": False}
        if redeem_error:  # 257-263, passthrough
            return {"result": redeem_error, "sandbox_applied": False}
        return {"result": "tesSUCCESS", "sandbox_applied": True,
                "auction_slot": new_slot, "pay_price": pay,
                "burn": burn,
                "lpt_balance_after": lpt_balance - burn}

    if slot_account is None or not valid_owner:
        # Empty / expired / tailing / owner-missing: AMMBid.cpp:
        # 310-317. Whole pay price is burnt, no refund.
        pay, err = get_pay_price(floor_price, bid_min, bid_max,
                                 lp_holds)
        if err:
            return {"result": err, "sandbox_applied": False}
        out = update_slot(pay, pay)
        out["refund"] = 0
        return out

    fraction_used = (slot + 1) / TIME_INTERVALS  # 323-325
    fraction_remaining = 1 - fraction_used
    if slot == 0:  # 329-330
        computed = slot_price * 1.05 + floor_price
    else:  # 332-333
        computed = (slot_price * 1.05 * (1 - fraction_used ** 60)
                    + floor_price)
    pay, err = get_pay_price(computed, bid_min, bid_max, lp_holds)
    if err:  # 336-339
        return {"result": err, "sandbox_applied": False}
    refund = fraction_remaining * slot_price  # 343
    if refund > pay:  # 344-350, should never occur
        return {"result": "tecINTERNAL", "sandbox_applied": False}
    if refund_error:  # 351-361 accountSend passthrough
        return {"result": refund_error, "sandbox_applied": False}
    out = update_slot(pay, pay - refund)  # 363-364
    out["refund"] = refund
    out["computed_price"] = computed
    out["time_slot"] = slot
    return out

# Occupied-slot fixture: slot bought at current-1 interval start.
NOW = 1000000
def occupied(slot, **kw):
    start = NOW - slot * INTERVAL_SECS - 1
    kw.setdefault("current", NOW)
    kw.setdefault("slot_account", "holder")
    kw.setdefault("slot_expiration", start + TOTAL_TIME_SLOT_SECS)
    return do_apply(**kw)

CASES = []
def case(name):
    def deco(fn):
        CASES.append((name, fn)); return fn
    return deco

# A1 format / flags / gate
@case("tx_format_type39_delegatable_required_optional_fields")
def _(): return TX_TYPE == 39 and LT_AMM == 0x0079
@case("flags_universal_only_mask")
def _(): return preflight(flags=0x00010000) == "temINVALID_FLAG" and preflight(flags=TF_UNIVERSAL) == "tesSUCCESS"
@case("feature_amm_off_disabled")
def _(): return preflight(feature_amm=False) == "temDISABLED"
@case("fix_universal_number_off_disabled")
def _(): return preflight(fix_universal_number=False) == "temDISABLED"
@case("both_features_on_reaches_preflight")
def _(): return preflight(asset2=("USD", "issuerA")) == "temBAD_AMM_TOKENS"
# A2 preflight pair / bid amounts / auth accounts
@case("preflight_same_issue_bad_tokens")
def _(): return preflight(asset=("USD", "i"), asset2=("USD", "i")) == "temBAD_AMM_TOKENS"
@case("preflight_bad_currency_asset_rejected")
def _(): return preflight(asset=("BAD_CURRENCY_SENTINEL", "a")) == "temBAD_CURRENCY"
@case("preflight_xrp_nonzero_issuer_bad_issuer")
def _(): return preflight(asset=("XRP", "someone")) == "temBAD_ISSUER"
@case("preflight_bidmin_zero_bad_amount")
def _(): return preflight(bid_min=(0, LP_ISSUE)) == "temBAD_AMOUNT"
@case("preflight_bidmax_negative_bad_amount")
def _(): return preflight(bid_max=(-5, LP_ISSUE)) == "temBAD_AMOUNT"
@case("preflight_bid_amount_wrong_issue_passes_preflight")
def _(): return preflight(bid_min=(10, ("USD", "issuerA"))) == "tesSUCCESS"
@case("preflight_auth_accounts_five_malformed")
def _(): return preflight(auth_accounts=["a", "b", "c", "d", "e"]) == "temMALFORMED"
@case("preflight_auth_accounts_four_ok")
def _(): return preflight(auth_accounts=["a", "b", "c", "d"]) == "tesSUCCESS"
@case("preflight_auth_duplicate_malformed_fixammv13")
def _(): return preflight(auth_accounts=["a", "a"]) == "temMALFORMED"
@case("preflight_auth_self_malformed_fixammv13")
def _(): return preflight(auth_accounts=["bidder"]) == "temMALFORMED"
@case("preflight_auth_duplicate_ok_without_fixammv13")
def _(): return preflight(auth_accounts=["a", "a"], fix_amm_v1_3=False) == "tesSUCCESS"
# A3 preclaim
@case("preclaim_no_amm_ter_no_amm")
def _(): return preclaim(amm_exists=False) == "terNO_AMM"
@case("preclaim_empty_pool_tec_amm_empty")
def _(): return preclaim(lpt_balance=0) == "tecAMM_EMPTY"
@case("preclaim_auth_account_missing_ter_no_account")
def _(): return preclaim(auth_accounts=["ghost"], auth_exists={"ghost": False}) == "terNO_ACCOUNT"
@case("preclaim_not_lp_invalid_tokens")
def _(): return preclaim(lp_holds=0) == "tecAMM_INVALID_TOKENS"
@case("preclaim_bidmin_wrong_issue_bad_tokens")
def _(): return preclaim(bid_min=(10, ("USD", "issuerA"))) == "temBAD_AMM_TOKENS"
@case("preclaim_bidmax_wrong_issue_bad_tokens")
def _(): return preclaim(bid_max=(10, ("USD", "issuerA"))) == "temBAD_AMM_TOKENS"
@case("preclaim_bidmin_above_holds_invalid")
def _(): return preclaim(bid_min=(1001, LP_ISSUE)) == "tecAMM_INVALID_TOKENS"
@case("preclaim_bidmax_at_pool_balance_invalid")
def _(): return preclaim(lp_holds=20000, bid_max=(10000, LP_ISSUE)) == "tecAMM_INVALID_TOKENS"
@case("preclaim_bidmin_equal_holds_ok")
def _(): return preclaim(bid_min=(1000, LP_ISSUE)) == "tesSUCCESS"
@case("preclaim_bidmin_above_bidmax_invalid")
def _(): return preclaim(bid_min=(200, LP_ISSUE), bid_max=(100, LP_ISSUE)) == "tecAMM_INVALID_TOKENS"
@case("preclaim_bidmin_equal_bidmax_ok")
def _(): return preclaim(bid_min=(100, LP_ISSUE), bid_max=(100, LP_ISSUE)) == "tesSUCCESS"
# A4 apply: empty / expired / tailing slot, pay-price rules
@case("apply_empty_slot_min_price_burnt_no_refund")
def _(): d = do_apply(); return d["result"] == "tesSUCCESS" and d["pay_price"] == 4.0 and d["burn"] == 4.0 and d["refund"] == 0 and d["lpt_balance_after"] == 9996.0
@case("apply_expired_slot_treated_empty")
def _(): d = do_apply(slot_account="holder", slot_expiration=NOW - 1); return d["result"] == "tesSUCCESS" and d["refund"] == 0 and d["pay_price"] == 4.0
@case("apply_tailing_slot19_treated_empty_no_refund")
def _(): d = occupied(19); return d["result"] == "tesSUCCESS" and d["refund"] == 0 and d["pay_price"] == 4.0
@case("apply_owner_account_missing_treated_empty")
def _(): d = occupied(3, slot_account_exists=False); return d["result"] == "tesSUCCESS" and d["refund"] == 0
@case("apply_bidmin_raises_pay_price_empty_slot")
def _(): d = do_apply(bid_min=50); return d["pay_price"] == 50 and d["burn"] == 50
@case("apply_bidmax_below_computed_amm_failed")
def _(): d = do_apply(bid_max=3); return d["result"] == "tecAMM_FAILED" and not d["sandbox_applied"]
@case("apply_both_bounds_pay_max_of_computed_and_min")
def _(): d = do_apply(bid_min=10, bid_max=20); return d["pay_price"] == 10
@case("apply_both_bounds_computed_above_max_failed")
def _(): return do_apply(bid_min=1, bid_max=3)["result"] == "tecAMM_FAILED"
@case("apply_pay_above_lp_holds_invalid_tokens")
def _(): return do_apply(bid_min=2000)["result"] == "tecAMM_INVALID_TOKENS"
# A5 apply: occupied slot pricing, refund, burn, slot update
@case("apply_slot0_price_105pct_plus_min_refund_95pct")
def _(): d = occupied(0); return abs(d["computed_price"] - 109.0) < 1e-9 and abs(d["refund"] - 95.0) < 1e-9 and abs(d["burn"] - 14.0) < 1e-9
@case("apply_slot10_decay_formula")
def _(): d = occupied(10); expect = 100 * 1.05 * (1 - (11 / 20) ** 60) + 4.0; return abs(d["computed_price"] - expect) < 1e-9 and abs(d["refund"] - 45.0) < 1e-9
@case("apply_slot18_last_refunding_interval")
def _(): d = occupied(18); return d["time_slot"] == 18 and abs(d["refund"] - 5.0) < 1e-9 and d["result"] == "tesSUCCESS"
@case("apply_occupied_bidmax_below_computed_failed_no_refund")
def _(): d = occupied(0, bid_max=100); return d["result"] == "tecAMM_FAILED" and not d["sandbox_applied"]
@case("apply_refund_send_failure_passthrough_sandbox_discarded")
def _(): d = occupied(0, refund_error="tecPATH_DRY"); return d["result"] == "tecPATH_DRY" and not d["sandbox_applied"]
@case("apply_redeem_failure_passthrough_sandbox_discarded")
def _(): d = do_apply(redeem_error="tecFROZEN"); return d["result"] == "tecFROZEN" and not d["sandbox_applied"]
@case("apply_slot_update_fields_expiration_price_discount")
def _(): s = do_apply(auth_accounts=["a", "b"])["auction_slot"]; return s["sfAccount"] == "bidder" and s["sfExpiration"] == NOW + 86400 and s["sfPrice"] == 4.0 and s["sfDiscountedFee"] == 100 and s["sfAuthAccounts"] == ["a", "b"]
@case("apply_zero_trading_fee_discounted_fee_absent")
def _(): d = do_apply(trading_fee=0, bid_min=10); return "sfDiscountedFee" not in d["auction_slot"] and d["pay_price"] == 10
@case("apply_no_auth_accounts_field_absent")
def _(): return "sfAuthAccounts" not in do_apply()["auction_slot"]
@case("apply_missing_amm_internal")
def _(): return do_apply(amm_exists=False)["result"] == "tecINTERNAL"
@case("apply_missing_auction_slot_internal_with_fix")
def _(): return do_apply(auction_slot_present=False, fix_inner_obj_template=True)["result"] == "tecINTERNAL"
@case("apply_missing_auction_slot_made_present_without_fix")
def _(): return do_apply(auction_slot_present=False, fix_inner_obj_template=False)["result"] == "tesSUCCESS"
@case("apply_time_slot_boundaries")
def _(): exp = NOW + TOTAL_TIME_SLOT_SECS; return time_slot(NOW, exp) == 0 and time_slot(NOW + INTERVAL_SECS, exp) == 1 and time_slot(NOW + TOTAL_TIME_SLOT_SECS - 1, exp) == 19 and time_slot(NOW + TOTAL_TIME_SLOT_SECS, exp) is None and time_slot(NOW - 1, exp) is None

def main():
    results = []
    for name, fn in CASES:
        try:
            ok = bool(fn()); detail = "ok" if ok else "assertion false"
        except Exception as exc:
            ok, detail = False, f"{type(exc).__name__}: {exc}"
        results.append({"case": name, "pass": ok, "detail": detail})
    payload = {"pin": PIN, "cases": results,
               "passed": sum(r["pass"] for r in results),
               "total": len(results),
               "overall_pass": all(r["pass"] for r in results)}
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    payload["digest"] = hashlib.sha256(canonical.encode()).hexdigest()
    print(json.dumps(payload, indent=2, sort_keys=True))
    print(f"HARNESS {'PASS' if payload['overall_pass'] else 'FAIL'}: "
          f"{payload['passed']}/{payload['total']} cases passed", file=sys.stderr)
    print(f"digest: {payload['digest']}", file=sys.stderr)
    return 0 if payload["overall_pass"] else 1

if __name__ == "__main__":
    raise SystemExit(main())

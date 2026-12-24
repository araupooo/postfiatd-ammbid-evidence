# Postfiatd AMMBid evidence pack

Pinned postfiatd `0085a1ff885d6a446369cf73a4430f75af22be55`. [FAKTA] Every source claim below
was read at that commit in a local checkout and cited by
file and line. [ANALISIS] The harness is a synthetic branch
model of those citations; it does not execute postfiatd.
[ESTIMASI] No live-network quantities are estimated; the
worked prices are exact arithmetic on the cited formulas
with synthetic inputs.

Paths: transactors `src/xrpld/app/tx/detail/`, protocol
`include/xrpl/protocol/`, misc `src/xrpld/app/misc/detail/`.
AMMBid.cpp/.h and Transactor.cpp/.h are transactor-detail
files unless pathed.

## A1. Transactor, format, flags, feature gate

[FAKTA] `ttAMM_BID` is transaction type 39, delegatable,
gated on `featureAMM`, with `sfAsset` and `sfAsset2`
required and `sfBidMin`, `sfBidMax`, `sfAuthAccounts`
optional (`include/xrpl/protocol/detail/transactions.macro:499-509`).
The class derives from `Transactor`, uses a `Normal`
consequences factory, and declares `checkExtraFeatures`,
`preflight`, `preclaim`, and `doApply` — no
`calculateBaseFee` and no `getFlagsMask` override
(`AMMBid.h:65-85`).
[FAKTA] The gate runs before the transactor's own
preflight: `invokePreflight` returns `temDISABLED` when the
transaction type's feature is not enabled, then when
`checkExtraFeatures` fails, then flag-mask preflight, then
`T::preflight` (`Transactor.h:412-431`).
`AMMBid::checkExtraFeatures` requires `ammEnabled`
(`AMMBid.cpp:33-37`), which is `featureAMM` AND
`fixUniversalNumber` (`src/libxrpl/protocol/AMMCore.cpp:128-132`).
[ANALISIS] AMMBid therefore needs both amendments; the
macro gate alone is not sufficient. `featureAMM` and
`fixUniversalNumber` are declared supported, default-yes
(`include/xrpl/protocol/detail/features.macro:85,90`); that
declaration alone does not establish enablement on any
live network.
[FAKTA] There are no AMMBid-specific flags, so the base
`Transactor::getFlagsMask` returning `tfUniversalMask`
applies (`Transactor.cpp:303-306`).
[FAKTA] Field numbers: `sfBidMin` AMOUNT 12, `sfBidMax`
AMOUNT 13, `sfPrice` AMOUNT 28, `sfDiscountedFee` UINT16
6, `sfExpiration` UINT32 10, `sfAuthAccounts` ARRAY 25,
`sfAuctionSlot` OBJECT 26
(`include/xrpl/protocol/detail/sfields.macro:55,76,263-264,283,402,442`).
[FAKTA] The header documents the mechanism: a 24-hour
auction slot at a discounted trading fee, biddable by any
holder of the pool's LP tokens, part of the proceeds
refunded pro rata to the current holder and the rest burnt
(`AMMBid.h:27-64`).

## A2. Preflight: asset pair, bid bounds, auth accounts

[FAKTA] The asset pair is validated by
`invalidAMMAssetPair` (`AMMBid.cpp:42-47`): identical
issues return `temBAD_AMM_TOKENS`, a bad-currency sentinel
`temBAD_CURRENCY`, and an XRP issue with a non-zero issuer
`temBAD_ISSUER` (`src/libxrpl/protocol/AMMCore.cpp:65-92`).
The same currency from different issuers is a different
issue and passes this check.
[FAKTA] Each present bid bound is validated by
`invalidAMMAmount` with no pair constraint and zero
invalid (`AMMBid.cpp:49-65`): a zero or negative
`sfBidMin`/`sfBidMax` returns `temBAD_AMOUNT`
(`AMMCore.cpp:94-105`).
[ANALISIS] Because no pair is passed, preflight does not
check that a bid bound is denominated in the pool's LP
token; that issue check is deferred to preclaim (A3), so a
wrong-issue bound passes preflight and fails preclaim with
`temBAD_AMM_TOKENS`.
[FAKTA] More than `AUCTION_SLOT_MAX_AUTH_ACCOUNTS` (4,
`include/xrpl/protocol/AMMCore.h:36`) auth accounts return
`temMALFORMED` (`AMMBid.cpp:67-74`). Under `fixAMMv1_3`
(supported, default-yes, `features.macro:49`) an auth
account equal to the bidder or duplicated in the array
also returns `temMALFORMED` (`AMMBid.cpp:75-89`); without
that fix neither the self nor the duplicate check is made
in preflight. Otherwise preflight returns `tesSUCCESS`
(`AMMBid.cpp:92`).

## A3. Preclaim: pool, auth accounts, LP holdings, bounds

[FAKTA] Checks run in source order. A missing ltAMM for
the pair returns retryable `terNO_AMM`
(`AMMBid.cpp:98-104`); an existing pool whose
`sfLPTokenBalance` is zero returns `tecAMM_EMPTY` (code
166, `include/xrpl/protocol/TER.h:332`)
(`AMMBid.cpp:106-108`).
[FAKTA] Each auth account must exist as an account
object, else retryable `terNO_ACCOUNT`
(`AMMBid.cpp:110-120`).
[FAKTA] The bidder must hold the pool's LP tokens:
`ammLPHolds` reads the LP trust line, returning zero when
there is no line or the currency is frozen
(`src/xrpld/app/misc/detail/AMMUtils.cpp:113-161`), and
zero holdings return `tecAMM_INVALID_TOKENS` (code 165,
`TER.h:331`) (`AMMBid.cpp:122-129`).
[ANALISIS] A frozen LP line therefore makes its holder a
non-LP for bidding, even with a positive line balance.
[FAKTA] Each present bound must be denominated in the LP
token issue, else `temBAD_AMM_TOKENS`, and must not exceed
the bidder's LP holdings nor reach the pool's total LP
balance (`>=` fails), else `tecAMM_INVALID_TOKENS`;
`sfBidMin` is checked before `sfBidMax`
(`AMMBid.cpp:131-160`). A bound equal to the bidder's
holdings passes when it is below the pool balance.
[FAKTA] `sfBidMin` above `sfBidMax` returns
`tecAMM_INVALID_TOKENS`; equal bounds pass
(`AMMBid.cpp:162-166`). Otherwise preclaim returns
`tesSUCCESS` (`AMMBid.cpp:168`).

## A4. Apply: slot state, pricing, pay-price rules

[FAKTA] `doApply` works in a `Sandbox` and applies it to
the raw view only when `applyBid` reports success, so a
failed bid discards its partial writes, including a refund
already sent inside the sandbox (`AMMBid.cpp:370-382`).
A missing ltAMM at apply is `tecINTERNAL` (code 144,
`TER.h:310`) (`AMMBid.cpp:179-182`). A missing
`sfAuctionSlot` is made present without
`fixInnerObjTemplate` (supported, default-yes,
`features.macro:79`) and is `tecINTERNAL` with it
(`AMMBid.cpp:186-198`).
[FAKTA] Constants: slot length `TOTAL_TIME_SLOT_SECS` =
24h, 20 intervals, discounted fee fraction 10, minimum
fee fraction 25 (`AMMCore.h:34-41`). The discounted fee is
the pool trading fee divided by 10 (integer division) and
the minimum slot price is
`lpTokenBalance * getFee(tradingFee) / 25`, where
`getFee` is fee / 100000 (`AMMBid.cpp:204-210`;
`AMMCore.h:101-104`). [ESTIMASI] Worked example, synthetic
inputs: balance 10000 at trading fee 1000 (1%) gives a
minimum price of 10000 * 0.01 / 25 = 4 LP tokens and a
discounted fee of 100.
[FAKTA] The current interval comes from
`ammAuctionTimeSlot`: start is expiration minus 24h, the
interval is elapsed / (24h/20) for elapsed inside the
slot, and outside that window there is no interval
(`AMMCore.cpp:107-126`). The holder counts as a valid
owner only with an interval below 19 (the tailing
interval) and an existing holder account
(`AMMBid.cpp:212-224`).
[ANALISIS] An empty, expired, tailing (interval 19), or
owner-missing slot is therefore priced identically: the
bidder pays against the minimum slot price, no refund is
paid, and the whole pay price is burnt
(`AMMBid.cpp:310-317`).
[FAKTA] Pay-price selection (`AMMBid.cpp:274-308`): with
both bounds, a computed price above `sfBidMax` fails with
`tecAMM_FAILED` (code 164, `TER.h:330`), else the bidder
pays max(computed, `sfBidMin`); with only `sfBidMin`, max
of the two; with only `sfBidMax`, the computed price if
it does not exceed the bound, else `tecAMM_FAILED`; with
neither, the computed price. A resulting pay price above
the bidder's LP holdings fails with
`tecAMM_INVALID_TOKENS` (`AMMBid.cpp:303-307`).

## A5. Apply: occupied-slot price, refund, burn, slot update

[FAKTA] Against a valid owner, the used fraction is
(interval + 1) / 20 (`AMMBid.cpp:320-325`). The computed
price in interval 0 is `price * 1.05 + minSlotPrice`; in
later intervals it is
`price * 1.05 * (1 - fractionUsed^60) + minSlotPrice`
(`AMMBid.cpp:326-334`). [ESTIMASI] Worked example,
synthetic inputs: price 100, minimum 4, interval 0 gives
computed 109; interval 10 gives
100 * 1.05 * (1 - (11/20)^60) + 4, which is 109 minus a
term below 10^-13, so the decay is negligible until the
last intervals.
[FAKTA] The previous holder is refunded
`(1 - fractionUsed) * price` — 95% of the price in
interval 0 — sent from bidder to holder with
`accountSend`, whose failure is returned unchanged
(`AMMBid.cpp:341-361`). A refund above the pay price is
`tecINTERNAL` (`AMMBid.cpp:344-350`).
[ANALISIS] There is no explicit check against the current
holder bidding again; a self-bid in an occupied interval
refunds the holder (itself) and burns only the
difference, by the same formulas.
[FAKTA] The burn is pay price minus refund (the whole
pay price on the empty-slot path) (`AMMBid.cpp:363-364`).
`updateSlot` writes the bidder as `sfAccount`, expiration
parent close + 24h, `sfDiscountedFee` only when non-zero
(absent otherwise), `sfPrice` = pay price, and
`sfAuthAccounts` copied from the transaction or made
absent (`AMMBid.cpp:226-241`). The burn amount is adjusted
by `adjustLPTokens` with downward rounding
(`src/xrpld/app/misc/detail/AMMHelpers.cpp:173-185`), a
burn reaching the pool balance is `tecINTERNAL`
(`AMMBid.cpp:242-256`), the burnt tokens are redeemed
from the bidder with `redeemIOU` (failure returned
unchanged), and `sfLPTokenBalance` is reduced by the
burn (`AMMBid.cpp:257-266`).
[ANALISIS] Slot field writes precede the burn check and
redemption inside the sandbox, but the sandbox is
discarded on any failure (A4), so no partial slot update
or refund commits. Success returns `tesSUCCESS` with the
sandbox applied (`AMMBid.cpp:367`).

## A6. Result codes and negative cases

[FAKTA] Malformed-class (preflight): `temDISABLED`
(feature gate), `temINVALID_FLAG` (non-universal flag),
`temBAD_AMM_TOKENS`, `temBAD_CURRENCY`, `temBAD_ISSUER`,
`temBAD_AMOUNT`, `temMALFORMED` (auth accounts)
(A1, A2; declarations at `TER.h:87-93,111,114,129`).
`temBAD_AMM_TOKENS` also appears in preclaim for a
wrong-issue bid bound (A3).
[FAKTA] Retryable: `terNO_AMM`, `terNO_ACCOUNT`
(`TER.h:217,227`). Claim-class (preclaim/apply):
`tecAMM_EMPTY` (166), `tecAMM_INVALID_TOKENS` (165),
`tecAMM_FAILED` (164), `tecINTERNAL` (144)
(`TER.h:310,330-332`), plus passthrough results from the
refund `accountSend` and the burn `redeemIOU`.
[ANALISIS] Negative-case summary: same-issue pair, zero
or negative bid bound, more than four auth accounts,
self/duplicate auth account under `fixAMMv1_3`, missing
or empty pool, missing auth account, non-LP or frozen-LP
bidder, wrong-issue or over-holdings or pool-reaching bid
bound, inverted bounds, computed price above `sfBidMax`,
pay price above holdings, and apply-time internal
inconsistencies all fail before any sandbox write is
committed (A2-A5).

## What this does not prove

- The harness is a synthetic branch model of the cited
  lines; it does not execute postfiatd, `accountSend`,
  `redeemIOU`, `ammLPHolds` trust-line reads, or ledger
  insertion, and does not observe a ledger.
- Amounts are plain numbers; Number/STAmount rounding,
  including `adjustLPTokens` downward adjustment and the
  `fractionUsed^60` power in Number arithmetic, is not
  computed at ledger precision.
- Amendment enablement (`featureAMM`,
  `fixUniversalNumber`, `fixAMMv1_3`,
  `fixInnerObjTemplate`) on any live network is not
  established; both branches of each gate are documented
  from source where the transactor checks them.
- Delegation permission semantics for a delegatable
  AMMBid are cited at format level only, not modelled.
- AMMCreate/Deposit/Withdraw/Vote/Delete, discounted-fee
  trading by the slot holder and auth accounts, and
  invariant checkers over AMM state are out of scope.

#!/usr/bin/env bash
# Fetch postfiatd at the pinned commit, verify HEAD, and grep anchor
# symbols as spot checks. The greps are anchors only: they do not
# verify every line cited in REPORT.md.
set -euo pipefail
PIN=0085a1ff885d6a446369cf73a4430f75af22be55
WORK="$(mktemp -d)"
git init -q "$WORK"
cd "$WORK"
git remote add origin https://github.com/postfiatorg/postfiatd.git
git fetch -q --depth 1 origin "$PIN"
git checkout -q FETCH_HEAD
HEAD_SHA="$(git rev-parse HEAD)"
echo "$HEAD_SHA"
test "$HEAD_SHA" = "$PIN"
echo "PIN VERIFIED: HEAD == $PIN"
grep -n "AMMBid::checkExtraFeatures" src/xrpld/app/tx/detail/AMMBid.cpp
grep -n "AMMBid::preflight" src/xrpld/app/tx/detail/AMMBid.cpp
grep -n "AMMBid::preclaim" src/xrpld/app/tx/detail/AMMBid.cpp
grep -n "AMMBid::doApply" src/xrpld/app/tx/detail/AMMBid.cpp
grep -n "TRANSACTION(ttAMM_BID, 39, AMMBid," include/xrpl/protocol/detail/transactions.macro
grep -n "AUCTION_SLOT_MAX_AUTH_ACCOUNTS = 4" include/xrpl/protocol/AMMCore.h
grep -n "AUCTION_SLOT_MIN_FEE_FRACTION = 25" include/xrpl/protocol/AMMCore.h
grep -n "tecAMM_FAILED = 164" include/xrpl/protocol/TER.h
grep -n "tecAMM_EMPTY = 166" include/xrpl/protocol/TER.h
grep -n "return rules.enabled(featureAMM) && rules.enabled(fixUniversalNumber);" src/libxrpl/protocol/AMMCore.cpp
grep -n "LEDGER_ENTRY(ltAMM, 0x0079, AMM, amm," include/xrpl/protocol/detail/ledger_entries.macro
echo "UPSTREAM PIN CHECK PASS"

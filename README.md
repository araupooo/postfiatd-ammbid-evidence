# Postfiatd AMMBid evidence pack

AMMBid transactor rules at a pinned commit: transaction
format and dual feature gate (featureAMM and
fixUniversalNumber), universal-only flags, preflight
asset-pair, bid-bound, and auth-account rules (at most
four, no self/duplicate under fixAMMv1_3), preclaim
pool/auth-account/LP-holdings/bound checks, apply
auction-slot state (empty, expired, tailing, occupied),
minimum and occupied-slot pricing, BidMin/BidMax
pay-price selection, pro-rata refund to the previous
holder, burn of the remainder, slot update, sandbox
commit-or-discard, and result codes.
Evidence: `evidence/2026-12-25-ammbid/` (REPORT.md,
INDEX.md, harness/model.py, scripts/verify-upstream-pin.sh,
unedited logs, MANIFEST.sha256, clean-clone transcript
archived in repo; the clean-clone check also runs in
CI). CI: harness, upstream pin, manifest, tamper
detection, clean clone; separate tamper-abort
expected-failure workflow. `ci-evidence.md` at the
repository root archives the verification evidence for
this pack: harness result and digest, manifest and
tamper checks, and clean-clone evidence.

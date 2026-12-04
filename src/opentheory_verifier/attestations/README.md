# Attestations

External cryptographic attestations verified by `ot verify`:

- `drand.py`: pinned League of Entropy chains and BLS12-381 signature verification (`py_arkworks_bls12381` or `py_ecc`).
- `rfc3161.py`: RFC 3161 timestamp token checks via `openssl ts` against trusted roots in `tsa_roots/` (or `$OT_TSA_ROOTS`).

Planned: Sigstore signing and Rekor / SCITT transparency-log inclusion proofs.

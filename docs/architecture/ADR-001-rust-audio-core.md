# ADR-001 — Rust Audio Core for FREKANSLA

- Status: Proposed
- Date: 2026-12-08
- Decision owners: FREKANSLA maintainers
- Scope: audio-processing architecture only; no production migration in this ADR

## Context (verified against `main`)

The current repository is a web prototype with:
- React 19 / JavaScript frontend (`frontend/package.json`).
- A browser-side DSP graph in `frontend/src/audio/AudioEngine.js`, built on Web Audio API nodes.
- A Python FastAPI backend (`backend/server.py`) using Motor/MongoDB.
- FREK-ID identity and Ed25519 signing in `backend/frek_crypto.py`; private key material is Fernet-encrypted at rest.
- A JSON-based .FK object model and pytest API tests.

The current browser graph includes waveshaping, filters, EQ, dynamics compression, stereo panning, convolution reverb, analysis, file decoding and WAV rendering. This is a working prototype path, not evidence of production-grade native DSP, low-latency guarantees, VST3/AU support, or measured performance.

The certification implementation explicitly marks Secure Element V3 and external anchoring as simulated. The KORA publish route currently creates a deterministic local reference and returns simulated integration status. These capabilities must not be presented as externally attested or published until independently integrated and verified.

## Decision

Adopt Rust as the **candidate implementation language for the portable DSP core**, introduced incrementally behind stable interfaces. Do not rewrite the product in Rust.

Keep:
- React/TypeScript (migration to TypeScript may be a separate decision) for product UI and workflow.
- Python/FastAPI for the current API, orchestration and certification while its boundaries are reviewed.
- The existing Web Audio engine as the compatibility path until parity and performance are demonstrated.

Build a Rust library that owns deterministic audio algorithms and reusable DSP primitives. Expose it through:
1. A WebAssembly adapter only where browser-side parity or measured performance justifies it.
2. A native adapter/host for future desktop and VST3/AU delivery, selected in a separate ADR after plugin-framework and licensing evaluation.

Do not put database access, HTTP, filesystem access, logging, allocation-heavy work, or key management in the real-time audio callback.

## Target boundaries

- `frekansla-dsp-core`: sample/block processing contracts, parameter model, state and deterministic primitives.
- `frekansla-dsp`: individual algorithms (added only when specified and validated).
- `frekansla-wasm`: optional browser bridge; no browser-specific types in the core.
- `frekansla-native`: future native integration boundary; framework choice deferred.
- Existing frontend: UI, parameter automation, file selection, transport and fallback routing.
- Existing backend: session records, .FK packaging, identity and certification; separate hardening work required.

Names are conceptual boundaries, not a requirement to create every crate immediately. Start with one small crate and one proven DSP operation.

## Real-time and quality requirements

Any real-time processing implementation must:
- Avoid heap allocation, blocking locks, I/O, network calls and unbounded work in the audio callback.
- Define sample format, channel layout, sample rate, block-size and parameter-smoothing contracts.
- Handle denormals, NaN/Inf, clipping and invalid parameters predictably.
- Avoid panics across FFI/WASM/native boundaries.
- Have deterministic offline tests and reference vectors.
- Include regression tests for audio output and parameter changes.
- Measure CPU, memory, callback duration, underruns/dropouts and latency on declared reference hardware.
- Preserve a tested fallback to the current Web Audio implementation until replacement criteria are met.

## Migration gates

No DSP feature moves from Web Audio to Rust until all gates pass:
1. Behaviour and parameter ranges are specified.
2. A JavaScript reference fixture and golden input/output vectors exist.
3. Rust output meets the agreed numerical/audio tolerance.
4. Benchmarks show a meaningful benefit or enable a required native capability.
5. Browser compatibility and fallback behaviour are tested where WASM is used.
6. CI is green and the exact reviewed commit is recorded.

No full-engine rewrite based on language preference alone.

## Explicit non-goals

- Replacing React, FastAPI or MongoDB with Rust.
- Claiming VST3/AU support before a native plugin is built and validated.
- Treating simulated hardware attestation, chain anchoring or KORA publication as real.
- Changing .FK format or cryptographic signing semantics without a separate versioned ADR.
- Merging this architecture proposal into `main` without review and green CI.

## Follow-up decisions

- ADR-002: Native plugin framework, VST3/AU scope, licensing and host compatibility.
- ADR-003: .FK schema/versioning and cryptographic trust model.
- ADR-004: Authentication, authorization, CORS and deployment security for the API.
- ADR-005: External FREKCORE/KORA/anchor integration contracts and proof semantics.

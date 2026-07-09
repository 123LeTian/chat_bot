# Future Extensions

Step 8 reserves the long-term extension boundaries for H1-H5. The current TUI
workflow remains unchanged. No Web framework, OCR/image recognition, speech
recognition, real multi-model API fan-out, or external tool execution is added.

## H1 WebUI Interface

- Target: let a future WebUI reuse the same business layer as the TUI.
- Current status: Interface Reserved.
- Completed now: `UIProtocol` defines the async UI boundary already implemented by TUI.
- Future steps: create a WebUI adapter that turns HTTP/WebSocket events into the same protocol calls.
- Relation to current layers: WebUI should depend on `src/interface/ui_protocol.py` and core managers, not on storage backends directly.
- Why not complete now: the project scope currently allows only TUI; adding a Web framework would expand deployment, testing, and security surface.

## H2 Multi-Model Comparison

- Target: compare one prompt across multiple model names and aggregate per-model results.
- Current status: Stub Tested.
- Completed now: `ModelCompareRequest`, `ModelCompareCandidateResult`, `ModelCompareResult`, `ModelCompareProtocol`, and `ModelCompareService`.
- Current behavior: mock/stub only. `ModelCompareService.compare_models()` uses `asyncio.gather` to run candidate comparisons concurrently and returns one controlled result per model.
- Failure behavior: one model failure is captured in that model's `error` field and does not block other model results.
- Relation to current layers: H2 lives in `src/core/model_compare.py` and does not affect `ChatEngine`, TUI chat flow, storage, or real LLM calls.
- Future steps: add provider adapters, rate-limit controls, cost tracking, cancellation, and opt-in real API execution.
- Why not complete now: default real multi-model API fan-out could spend money, require secrets, and make pytest unstable. Step 8 deliberately avoids real API calls.

## H3 Multimodal Image/File Upload

- Target: reserve input structures and an async processing boundary for images and files.
- Current status: Interface Reserved.
- Completed now: `AttachmentInput`, `MultimodalInput`, `MultimodalInputProcessor`, and `ReservedMultimodalInputProcessor`.
- Current behavior: the reserved processor raises a clear `MultimodalNotImplementedError`.
- Relation to current layers: future processors can parse attachments before passing safe text/metadata into core workflows.
- Future steps: add file validation, storage policy, parsing adapters, content moderation, and optional OCR/image-recognition providers.
- Why not complete now: OCR and image recognition require extra dependencies and security review for uploaded files.

## H4 Speech Input/Output

- Target: reserve speech-to-text and text-to-speech boundaries.
- Current status: Interface Reserved.
- Completed now: `AudioInput`, `SpeechToTextResult`, `TextToSpeechRequest`, `SpeechToTextProtocol`, `TextToSpeechProtocol`, and reserved stubs.
- Current behavior: stubs raise `AudioNotImplementedError`.
- Relation to current layers: future audio adapters can convert audio to text before calling core chat, or synthesize assistant text after a response.
- Future steps: add audio storage policy, codec validation, provider adapters, streaming audio support, and privacy controls.
- Why not complete now: speech processing requires additional dependencies, external services, and privacy review.

## H5 Tool Calling

- Target: reserve a safe tool-calling contract for future Agent/Tool extensions.
- Current status: Interface Reserved / Basic Registry Implemented.
- Completed now: `ToolDefinition`, `ToolCallRequest`, `ToolCallResult`, `ToolProtocol`, and `ToolRegistry`.
- Current behavior: the registry can register safe tool metadata objects and list/get them. It does not execute tools or register built-in tools.
- Safety boundary: dangerous default tools are not provided. Names such as shell execution, file deletion, and `.env` reading are rejected.
- Relation to current layers: future tool orchestration should sit behind `ToolProtocol` and be explicitly wired into core, never hidden inside TUI or storage.
- Future steps: add permissions, audit logging, timeout policy, allowlists, user confirmation, and sandboxed tool execution.
- Why not complete now: unrestricted tools can read secrets, mutate files, or execute commands, so execution is intentionally out of scope for Step 8.

## Step 9 Review Notes

- H1 remains Interface Reserved; the current project has no WebUI routes, server, or page implementation.
- H2 remains Stub Tested; it uses a mock service and does not call real multi-model APIs by default.
- H3 remains Interface Reserved; no OCR, image recognition, or file parsing dependency is included.
- H4 remains Interface Reserved; no speech-to-text or text-to-speech dependency is included.
- H5 remains Interface Reserved / Basic Registry Implemented; the registry does not execute tools and does not register shell, file deletion, sensitive-path reading, or `.env` reading tools.

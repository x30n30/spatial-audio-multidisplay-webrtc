# Short listening rehearsal

Run Start_Pilot.bat on Windows or run `python pilot/start.py` from the repository root. Python 3.11 or later is sufficient. The first launch fetches and verifies the FaceMesh model if needed. No neural model is required for playback. Open http://127.0.0.1:7377/experiment/ in Chrome or Edge. Stop the console with Ctrl+C.

Use P01 through P18. Use camera-free preview to check speech only. With the camera, check that yaw increases on a right turn, then face forward to calibrate. Each ear check is a tone. Allow pop-ups to place the three targets manually or use the single-window layout. The pilot assumes nominal angles of −45°, 0° and +45° at 0.50 m. The head estimate is horizontal rotation only. No raw camera feed is sent or saved by the pilot.

1. Rehearse with three voices. The practice scene is centred.
2. Hear the same short recording three times. The source position stays fixed for each code. Rate location, naturalness and stability immediately.
3. Listen to three short dialogues and answer two speaker questions per dialogue. Rate ease of following and distinguishing speakers.
4. Switch between three anonymous samples during one looping passage. A 45 ms gain ramp changes rendering while playback continues. Give preference, comfort and acceptance responses. Download JSON for event timing and choices, or CSV for one row per trial. Save before closing. No central upload, recovery or participant identifiers beyond rehearsal codes.

Each group of six codes uses all mode orders. The target rotates across groups and topic assignments rotate across codes. A is centred, B uses HRTF, C adds the 40 ms response at 0.05 wet gain. The comparison uses the same sample numbers as the location trials. Condition order appears in the export. Fixed voices and visual cues can assist speaker identification. Test scripts, key and counts are pilot materials. Do not mix this output with the original session data. Verify hardware, tracking, final loudness matching, intelligibility, study approvals and retention procedures before recruitment.

## Static hosting

Run `python pilot/start.py --build public` in a fresh directory context from the repository root. Publish only public/experiment/ as a separate HTTPS path ending in a slash. Serve WASM as application/wasm. The generated folder contains static code and media. Do not expose the original loopback server, data exports or source tree. Answers remain local. The scoring key is client-visible. Use a separate reviewed backend if collecting responses centrally.

## Verification and voices

Run `python pilot/test_flow.py` with Python Playwright and its Chromium installed. It exercises accelerated preview and simulated landmarks, including both downloads. No physical listening is tested.

The 22 mono WAVs use Kokoro-82M v1.0 (af_heart, am_michael and bf_emma), rendered with kokoro-onnx. See https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0 for the int8 ONNX and voices-v1.0.bin. To regenerate in a working copy install numpy and kokoro-onnx, place the two files in the working directory as model.onnx and voices.bin and run python pilot/generate.py. Regeneration replaces the pilot audio and metadata. The script trims edges and scales each clip to a common RMS subject to a peak cap. The binaural outputs still require perceptual level checks.

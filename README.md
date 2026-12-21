# Spatial audio for multi-display WebRTC meetings

Aalborg University • CE9-AVS gr. 930 • Ģirts Rutkovskis • December 2026
**v1.2.0 research candidate** — [Start here](START_HERE.md) for the Listening Room, tuning, preset transfer and engineering tests. The AAU meeting link is a separate deployment.

[Open the AAU meeting](https://es-26-ce-9-930.studentproject.aau.dk/) · [Study protocol](docs/study.md) · [Deployment](docs/deployment.md)

The browser assigns each remote speaker a position relative to the displays. Turning towards a speaker reduces the angular separation between head and source. A centred speaker should move left relative to the ears when the listener turns right.

~~~mermaid
flowchart LR
  A[Remote audio track] --> B[HRTF panner]
  C[Display position] --> B
  D[Webcam] --> E[Calibrated yaw]
  E --> F[AudioListener]
  F -. orientation .-> B
  B --> G[Direct path]
  B --> H[40 ms convolution]
  G --> I[Headphones]
  H --> I
~~~

## Local meeting

Use Python 3.11+ in a fresh virtual environment. From the repository root run

~~~sh
python -m pip install "websockets>=14,<16"
python -m server.http_server 8080
~~~

Open http://localhost:8080/ in two browser profiles. Use headphones and allow camera and microphone access. Open the same room in each profile. The live client loads MediaPipe from a CDN. Camera access on remote devices requires HTTPS. The server listens on all interfaces, so run locally on a trusted network.

## Verification

Run the following from the repository root with Python and Node.js installed.

~~~sh
python -m pip install pytest pytest-asyncio
python -m pytest -q
npm ci --prefix client
npm test --prefix client -- --runInBand
npm ci --prefix experiment/tests
npm test --prefix experiment/tests -- --runInBand
~~~

The submission preparation run passed 93 client, 61 experiment and 71 Python checks. For browser tests install Python Playwright and its Chromium build, then run `python experiment/tests/audit_direction.py`. The direction test injects landmarks. The separate `python mesh_check.py` test needs local media connectivity. Neither measures physical yaw accuracy or listener perception.

## Versions

This source snapshot derives from [1008b62](https://github.com/x30n30/webrtc-demo/tree/1008b62fce0f31ed739649702ad0760c8a8e805c) with the AAU root WebSocket path. The original development history remains there. The paper's 105 renders use the earlier research snapshot e9c625f5eb10 and its companion archive. Use that archive for exact reproduction.

## Listening experiments in v1.1.0

- **Short rehearsal with neural voices** — double-click Start_Pilot.bat or run `python pilot/start.py`. See [pilot instructions](pilot/README.md) for the camera-free preview, study flow, downloads and static hosting.
- **Original experiment** — run `experiment/start_experiment.bat` on Windows. The original speech recordings used for the technical measurements remain in experiment/app/assets/speech. Run `python experiment/tests/check_speech.py` to verify both current and cached speech URLs. The original ear-test tones are intentional.

# Proposed listening study

![Controlled playback with three display targets](figures/listening.png)

Run `python experiment/setup_assets.py` once with internet access for the local MediaPipe bundle, then `python experiment/server.py`. Open http://127.0.0.1:7373/ and /facilitator.html on the same host. The IR files and scripts are included. Keep exports local and outside version control.

In a lab, measure ear-midpoint to image geometry, check headphone orientation and calibrate forward yaw. Compare centred speech, tracked HRTF and tracked HRTF with short reflections. Pilot level matching and choose the impulse response before collecting responses. Rotate order, scripts and target positions. Record tracking loss and missed answers separately.

![Perceptual rating screen](figures/rating.png)

Ask where the voice appears and whether it stays near the image during a turn. Score speaker attribution against a fixed key. Collect willingness to use the system separately from preference, allowing no preference. The supplied synthetic stimuli support technical rehearsal. No participant outcomes are included.

![Speaker attribution screen](figures/questions.png)

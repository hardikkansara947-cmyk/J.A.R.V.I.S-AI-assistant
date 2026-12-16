# Android companion integration contract (Kotlin outline)

The PC server prints a LAN URL and a temporary six-digit pairing PIN.

Pair:
POST http://<PC-IP>:8765/pair
Content-Type: application/json
{"pin":"123456"}

Store the returned bearer token in Android Keystore (not plain preferences).

Send a command:
POST http://<PC-IP>:8765/command
Authorization: Bearer <token>
Content-Type: application/json
{"command":"JARVIS, what time is it?"}

Production requirements before release:
- Replace HTTP with TLS and certificate pinning.
- Add explicit device unpair/revoke controls.
- Use Android's normal permissions and user-mediated screen capture.
- Do not attempt hidden screen capture or unrestricted input injection.
- Never expose the PC server outside the trusted LAN.

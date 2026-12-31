# Offline runtime and editor policy

User amendment: Flightline and Unreal must not reach the internet or LAN, and recurring firewall prompts must stop. Preserve same-PC127.0.0.1 solver IPC and wired Quest Link. No global firewall disable/notification suppression and no broad allow rules.

Observed: current Unreal editor native-test log starts Unreal Trace Server and a TCP control listener on1985; default UDP/TCP messaging and editor/runtime telemetry plugins were loaded. Android file-server template settings also allowed network connections. Existing flight solver sockets already bind/validate127.0.0.1 only.

Changes prepared: disable UDP/TCP messaging, editor/runtime telemetry, Android file server, RemoteSession/RemoteControl/PixelStreaming plugins; disable HTTP/analytics/unattended crash reporting in project settings; restrict DDC graphs to a local filesystem cache. Offline editor launcher disables automatic trace-server startup. Application-specific inbound/outbound Windows rules block every non-loopback IPv4/IPv6 address for existing Flightline builds/solvers and Unreal editor/tracing/crash/Zen tools; localhost is excluded. No Meta service/global firewall changes.

Windows denied the non-admin rule installation. A concrete reviewed script is ready at Tools/enforce_offline.ps1, with an administrator installer at Tools/install_offline_admin.ps1. Windows UAC approval is pending; no claim that the blocks are installed. Verify active firewall rules and actual runtime TCP/UDP endpoints plus solver acknowledgment after approval. Rebuild/cook the configuration changes and retain joystick/VR regression evidence. Previous scenery/airport acceptance remains pending, including a failed quiet baseline retest.

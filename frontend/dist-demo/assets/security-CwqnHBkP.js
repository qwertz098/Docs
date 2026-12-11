var e=`# Security and reach

- **Sandbox (optional):** checks and reads every file from outside in its own container without internet, database or storage. If it does not answer, the file goes to quarantine.
- **Only the intake port public (optional):** from outside only the intake is reachable; the app itself stays in the home network.
- **Full app on the road:** over a VPN (Fritzbox, WireGuard, Tailscale) – then nothing else is public.
- Originals are never changed; every change is in the log (with a checksum chain).
`;export{e as default};
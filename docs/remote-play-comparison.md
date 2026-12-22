# Remote-play optimization (fork only)

Target branch: `development/remote-play-optimization`.
Baseline source: `11501c847e58c86b729b37c6e7f7c3be77898d5a`
(the fork's master). Inherited control: `659dee2f6d124a1369f7ae52af838c0c2b6a1636`
(the five original stability commits). Both are immutable comparison inputs.
No changes to master, upstream or the wire format (SFTR/SFTI).

## Changes

- TCP: bounded packet reads, missing-body detection, complete control writes,
  bounded send behavior, session teardown before accepting a new viewer,
  and exponential backoff for early refusals.
- Viewer: on reconnect join the decoder, clear encoded/decoded queues, flush
  codec references and audio, reset pacing and detach controls. An overloaded
  live network decoder can skip an obsolete GOP and request a fresh IDR;
  it does not drop arbitrary dependent P frames. Recording/replay do not
  initiate that catch-up path.
- Adaptive quality: use existing 12-frame send-busy samples; immediately
  increase QP on severe congestion, require two moderate windows to increase
  QP, five quiet windows to recover, and never exceed the existing QP bounds.
- Instrumentation: console's existing capture/VIC/NVENC/send timing and stalls
  remain intact; viewer logs header-to-ready and ready-to-decode times in
  addition to decode, presentation, audio buffers, skips, and frame gaps.
  These are stage measurements, not an end-to-end input latency measurement.
- Linux: opt-in AMD/VAAPI first, fullscreen, EGL under X11, and renewed
  zero-copy capability detection when the renderer is recreated. Software
  fallback remains available. No forced global changes to SDL, GPU or games.
- The NRO inherits the prior IPC recovery fix. This branch does not change
  firmware capture memory, encoder programming or the manager's settings
  format. New console changes are in the sysmodule.

## Bazzite / Steam Gaming Mode

Add the optimized AppImage to Steam as a non-Steam game. Launch options:
`--bazzite`. For a specific Switch IP:
`--bazzite --net 192.168.2.X`. This opens the reconnecting viewer and
pins the peer instead of probing the subnet or accepting beacons.
For testing the binary built with make, use
`SFT_PREFER_VAAPI=1 SFT_FULLSCREEN=1 SDL_VIDEO_X11_FORCE_EGL=1 ./tools/raw-recv/raw-view --app --net 192.168.2.X`.

Only enable "Controls from the viewer" in Switch Frame Tap's Beta settings
if remote controller input is desired. The virtual controller must detach on
exit, release on loss of focus and reconnect after unplug/replug.
The user-selected SDL mappings and deadzones are retained. For remote access
outside the home, use a trusted VPN/subnet router (for example VPNPi/Tailscale)
and the Switch's LAN IP; TCP 9950 is unauthenticated, **do not port-forward it**.
AppImage diagnostics: `./switch-frame-tap-0.7.26-linux-x86_64.AppImage --bazzite --check`.
If EGL/VAAPI is unstable, retry without profile or set
`SFT_PREFER_VAAPI=0`; use the viewer's Settings -> hardware decoder or
zero-copy options for comparison.

## Build and validation

The **Remote play comparison** workflow builds three clean sources, with
identical dependency recipes: original, inherited, optimized. Each artifact
contains the source SHA, and the Switch ZIP includes the manager NRO,
sysmodule NSP, donor NSP and overlay. Switch builds record Atmosphere and
devkitPro image identity. Only the branch receives changes. No release/tag
or upstream PR is created. The flatpak and other existing pipelines are not
altered. Disable auto-update in the viewer and manager while comparing,
to avoid replacing experimental files with official releases.

Run `bash tools/run_pc_tests.sh` for all host regressions. Added tests:
simulated TCP partial header/no body/reconnect; congestion response,
hysteresis and bounds. CI smoke checks each AppImage with `--check`.
The Switch toolchain requires devkitPro and Atmosphere; artifacts do not
establish runtime safety or performance until tested on real hardware.

## A/B hardware test (same game, scene, settings)

1. Back up the SD-card's current Switch Frame Tap files and config. Keep
   each ZIP separate. Install original Switch ZIP + original AppImage, reboot
   Switch, test 720p60 on Wi-Fi for 10 minutes. Repeat with optimized ZIP +
   optimized AppImage. Use inherited as a third control if needed. Keep
   screen brightness, game, selected quality and Ally refresh rate identical.
2. Repeat one 1080p60 docked session if stable, and one wired session.
3. Switch game/HOME, pause/resume; disconnect Wi-Fi for 5–10 s, reconnect;
   disconnect/reconnect integrated or Bluetooth gamepad. Verify the viewer
   does not require relaunch; controller releases when focus is lost.
4. Record `viewer.log` and console log/report for each run. Compare
   shown FPS, P95/P99 gap if available, worst gap, decode time, queue time,
   Mbps, audio underruns/resyncs per minute, session reconnect time, and
   whether the VAAPI/zero-copy route was selected. A/V sync needs a
   recorded reference or external measurement, not just queue length.
5. Verify cross-pair original viewer/optimized Switch and optimized
   viewer/original Switch, including USB, network, audio, record and controls.

Accept optimized only if no new crashes, stuck controls or corrupt recordings;
prefer stable 720p60 to a higher-resolution stream with stalling. Revert by
restoring the old same-version ZIP and matching AppImage, reboot Switch.

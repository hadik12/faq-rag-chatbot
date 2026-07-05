# Troubleshooting

## A safe file was quarantined (false positive)

If SentryShield quarantined a file you trust, open **Protection → Quarantine**,
select the item, and choose **Restore**. To stop it being flagged again, add it
to **Exclusions**. You can also click **Report to lab** so our analysts can
correct the detection for everyone. Only restore files you are certain are safe.

## A scan is stuck or very slow

Close other heavy applications and let the scan finish — the first Full Scan is
always the slowest. If a scan appears frozen for more than an hour, cancel it,
restart the device, and run it again. Persistent freezes on the same file usually
mean that file is locked by another program.

## High CPU usage during scans

Enable **Low-priority scanning** under **Scans → Settings** so scanning yields to
your active apps, and schedule Full Scans for a time your device is idle.
Real-time protection itself uses very little CPU; heavy usage is almost always a
running scan.

## Updates keep failing

Virus-definition updates need an internet connection. Check that you are online,
then click **Update now** on the dashboard. If it still fails, your firewall or
network may be blocking the update server — temporarily disable a VPN or proxy and
retry. A manual update package is also available from the Downloads page.

## Activation says the device limit is reached

Your license covers a fixed number of devices. If you hit the limit, sign in at
**account.sentryshield.com**, open **Devices**, and remove a device you no longer
use to free a slot — then activate again.

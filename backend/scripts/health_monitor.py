from __future__ import annotations

import json
import os
import shutil
import time
import urllib.error
import urllib.request


HEALTH_URL = os.getenv("HEALTH_URL", "http://api:8000/api/v1/health/ready")
ALERT_WEBHOOK_URL = os.getenv("ALERT_WEBHOOK_URL", "").strip()
INTERVAL_SECONDS = max(15, int(os.getenv("MONITOR_INTERVAL_SECONDS", "60")))
FAILURE_THRESHOLD = max(1, int(os.getenv("MONITOR_FAILURE_THRESHOLD", "3")))
ALERT_COOLDOWN_SECONDS = max(60, int(os.getenv("MONITOR_ALERT_COOLDOWN_SECONDS", "900")))
MONITOR_ONCE = os.getenv("MONITOR_ONCE", "false").lower() in {"1", "true", "yes"}
DISK_PATH = os.getenv("DISK_PATH", "").strip()
DISK_MIN_FREE_PERCENT = float(os.getenv("DISK_MIN_FREE_PERCENT", "10"))
BACKUP_MAX_AGE_SECONDS = max(
    3600,
    int(os.getenv("BACKUP_MAX_AGE_SECONDS", "172800")),
)


def send_alert(message: str) -> None:
    if not ALERT_WEBHOOK_URL:
        return
    payload = json.dumps(
        {
            "text": message,
            "content": message,
        },
        ensure_ascii=False,
    ).encode("utf-8")
    request = urllib.request.Request(
        ALERT_WEBHOOK_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        urllib.request.urlopen(request, timeout=10).close()
    except (OSError, urllib.error.URLError) as exc:
        print(f"alert_failed error={type(exc).__name__}", flush=True)


def main() -> None:
    failures = 0
    last_alert_at = 0.0
    while True:
        detail = ""
        try:
            with urllib.request.urlopen(HEALTH_URL, timeout=15) as response:
                payload = json.loads(response.read().decode("utf-8"))
                healthy = response.status == 200 and payload.get("status") == "ready"
                detail = f" database={payload.get('database')} redis={payload.get('redis')}"
        except (OSError, ValueError, urllib.error.URLError):
            healthy = False

        if healthy and DISK_PATH:
            try:
                usage = shutil.disk_usage(DISK_PATH)
                free_percent = usage.free / max(1, usage.total) * 100
                if free_percent < DISK_MIN_FREE_PERCENT:
                    healthy = False
                    detail += f" disk_free={free_percent:.1f}%"
                marker = os.path.join(DISK_PATH, ".last_success_epoch")
                with open(marker, encoding="ascii") as handle:
                    backup_age = time.time() - int(handle.read().strip())
                if backup_age > BACKUP_MAX_AGE_SECONDS:
                    healthy = False
                    detail += f" backup_age_seconds={int(backup_age)}"
            except (OSError, ValueError):
                healthy = False
                detail += " disk_or_backup_marker=unavailable"

        if healthy:
            if failures:
                print("health_recovered", flush=True)
            failures = 0
        else:
            failures += 1
            print(
                f"health_check_failed consecutive={failures}{detail}",
                flush=True,
            )
            now = time.monotonic()
            if (
                failures >= FAILURE_THRESHOLD
                and now - last_alert_at >= ALERT_COOLDOWN_SECONDS
            ):
                send_alert(
                    f"经问健康检查连续失败 {failures} 次：{HEALTH_URL}"
                )
                last_alert_at = now

        if MONITOR_ONCE:
            return
        time.sleep(INTERVAL_SECONDS)


if __name__ == "__main__":
    main()

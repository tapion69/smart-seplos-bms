"""Independent per-address retry and recovery scheduling."""
from dataclasses import dataclass

@dataclass
class Recovery:
    failures: int = 0
    last_attempt: float | None = None
    last_success: float | None = None
    missing_since: float | None = None
    missed_scans: int = 0
    last_cleanup: float | None = None

    def scan(self, seen, now):
        if seen:
            self.missing_since = None
            self.missed_scans = 0
        else:
            if self.missing_since is None:
                self.missing_since = now
            self.missed_scans += 1

    def due(self, now):
        return self.failures == 0 or self.last_attempt is None or now-self.last_attempt >= min(60,5*2**min(self.failures-1,5))

    def success(self, now):
        self.failures = 0
        self.last_success = now

    def recover(self, now, enabled, threshold):
        return (enabled and self.missed_scans >= 2 and self.missing_since is not None
                and now-self.missing_since >= threshold
                and (self.last_success is None or now-self.last_success >= threshold)
                and (self.last_cleanup is None or now-self.last_cleanup >= 3600))

def scan_due(last_scan, now, normal, missing_interval, missing):
    return last_scan is None or now-last_scan >= (missing_interval if missing else normal)

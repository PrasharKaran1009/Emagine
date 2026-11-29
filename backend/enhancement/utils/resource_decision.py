"""
Smart Resource Decision Maker for Emagine.
Dynamically inspects runtime environment (Cloud containers like Render, RAM limits, CPU cores, GPU)
and decides whether to run heavy Neural Super-Resolution or lightweight, bulletproof
Digital Image Processing (DIP) mathematics.
"""

import os
import sys

def get_system_ram_mb() -> float:
    """
    Returns total system or cgroup RAM limit in Megabytes using stdlib only.
    Accurately detects Docker / Render / Railway cgroup container limits (e.g. 512MB).
    """
    # 1. Linux cgroup v2 memory limit (Render, modern container runtimes)
    if os.path.exists("/sys/fs/cgroup/memory.max"):
        try:
            with open("/sys/fs/cgroup/memory.max", "r") as f:
                val = f.read().strip()
                if val != "max" and val.isdigit():
                    return int(val) / (1024 * 1024)
        except Exception:
            pass

    # 2. Linux cgroup v1 memory limit
    if os.path.exists("/sys/fs/cgroup/memory/memory.limit_in_bytes"):
        try:
            with open("/sys/fs/cgroup/memory/memory.limit_in_bytes", "r") as f:
                val = f.read().strip()
                if val.isdigit():
                    limit_mb = int(val) / (1024 * 1024)
                    # cgroup unconstrained default is huge (e.g. > 100,000 GB)
                    if limit_mb < 65536:
                        return limit_mb
        except Exception:
            pass

    # 3. Linux /proc/meminfo
    if os.path.exists("/proc/meminfo"):
        try:
            with open("/proc/meminfo", "r") as f:
                for line in f:
                    if line.startswith("MemTotal:"):
                        parts = line.split()
                        return int(parts[1]) / 1024
        except Exception:
            pass

    # 4. Unix sysconf
    if hasattr(os, "sysconf"):
        try:
            pages = os.sysconf("SC_PHYS_PAGES")
            page_size = os.sysconf("SC_PAGE_SIZE")
            return (pages * page_size) / (1024 * 1024)
        except Exception:
            pass

    # 5. Windows ctypes GlobalMemoryStatusEx
    if os.name == "nt":
        try:
            import ctypes
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]
            stat = MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
            return stat.ullTotalPhys / (1024 * 1024)
        except Exception:
            pass

    return 2048.0


def is_cloud_environment() -> bool:
    """
    Detects if the application is running inside a cloud deployment (Render, Vercel, Railway, etc.).
    """
    cloud_indicators = [
        "RENDER",               # Render.com always sets RENDER=true
        "IS_RENDER",
        "RENDER_SERVICE_ID",
        "RENDER_INSTANCE_ID",
        "VERCEL",
        "RAILWAY_ENVIRONMENT",
        "FLY_ALLOC_ID",
        "DYNO",                 # Heroku
        "K_SERVICE",            # Google Cloud Run
    ]
    for key in cloud_indicators:
        if os.environ.get(key):
            return True
    return False


class ResourceDecisionMaker:
    """
    Intelligent supervisor that profiles system limits and assigns the optimal
    enhancement engine.
    """
    def __init__(self):
        self._profile = None
        self._refresh_profile()

    def _refresh_profile(self):
        ram_mb = get_system_ram_mb()
        cloud = is_cloud_environment()
        explicit_low = os.environ.get("EMAGINE_LOW_RESOURCE_MODE", "0").lower() in ("1", "true", "yes")
        explicit_force_ai = os.environ.get("EMAGINE_FORCE_AI", "0").lower() in ("1", "true", "yes")
        explicit_force_dip = os.environ.get("EMAGINE_FORCE_DIP", "0").lower() in ("1", "true", "yes")

        # Decision Logic:
        # If explicitly forced to DIP -> DIP
        # If in cloud and NOT explicitly forced to AI -> DIP (Render 512MB RAM cannot handle 100MB+ models)
        # If total RAM <= 1500MB -> DIP
        # Otherwise -> FULL AI / NEURAL
        if explicit_force_dip:
            mode = "LIGHTWEIGHT_DIP"
            reason = "Forced DIP via EMAGINE_FORCE_DIP"
        elif explicit_force_ai:
            mode = "HIGH_PERFORMANCE_NEURAL"
            reason = "Forced AI via EMAGINE_FORCE_AI"
        elif explicit_low:
            mode = "LIGHTWEIGHT_DIP"
            reason = "Explicit low-resource flag enabled"
        elif cloud:
            mode = "LIGHTWEIGHT_DIP"
            reason = f"Cloud environment detected (RAM: {ram_mb:.0f}MB) -> Using fast, crash-proof DIP maths"
        elif ram_mb <= 1500:
            mode = "LIGHTWEIGHT_DIP"
            reason = f"System RAM constrained ({ram_mb:.0f}MB <= 1500MB)"
        else:
            mode = "HIGH_PERFORMANCE_NEURAL"
            reason = f"High-spec environment available ({ram_mb:.0f}MB RAM)"

        self._profile = {
            "mode": mode,
            "reason": reason,
            "ram_mb": ram_mb,
            "is_cloud": cloud,
            "use_neural": (mode == "HIGH_PERFORMANCE_NEURAL"),
        }
        print(f"[ResourceDecisionMaker] Initialized: Mode={mode} | Reason={reason}")

    def get_profile(self) -> dict:
        if self._profile is None:
            self._refresh_profile()
        return self._profile

    def should_use_neural_upscale(self, image=None) -> bool:
        """
        Determines whether neural upscaling should be executed for the given image.
        """
        profile = self.get_profile()
        if not profile["use_neural"]:
            return False

        if image is not None:
            h, w = image.shape[:2]
            pixels = h * w
            # If image is very large (> 600,000 pixels) on CPU, avoid memory pressure
            if pixels > 600000:
                print(f"[ResourceDecisionMaker] Image size {w}x{h} ({pixels} px) exceeds safe neural threshold -> Falling back to DIP maths")
                return False

        return True


# Global singleton instance
decision_maker = ResourceDecisionMaker()

"""Measure RAM usage of emotion ML models."""
import os
import ctypes
import ctypes.wintypes as wt

os.environ["DJANGO_SETTINGS_MODULE"] = "daily_tracker.settings.dev"

import django
django.setup()


class PMC(ctypes.Structure):
    _fields_ = [
        ("cb", wt.DWORD),
        ("PageFaultCount", wt.DWORD),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
    ]


def get_mem():
    pmc = PMC()
    pmc.cb = ctypes.sizeof(pmc)
    h = ctypes.windll.kernel32.OpenProcess(0x1000, False, os.getpid())
    ctypes.windll.psapi.GetProcessMemoryInfo(h, ctypes.byref(pmc), pmc.cb)
    ctypes.windll.kernel32.CloseHandle(h)
    return pmc


print("=" * 50)
print("BEFORE model load:")
m = get_mem()
print(f"  Working Set (Physical RAM): {m.WorkingSetSize / 1024**2:.1f} MB")
print(f"  Private (Committed):        {m.PagefileUsage / 1024**2:.1f} MB")

print("\nLoading emotion models...")
from journal.emotion_service import _get_engine
engine = _get_engine()
engine._load_models()

print("\nAFTER model load:")
m = get_mem()
print(f"  Working Set (Physical RAM): {m.WorkingSetSize / 1024**2:.1f} MB")
print(f"  Peak Working Set:           {m.PeakWorkingSetSize / 1024**2:.1f} MB")
print(f"  Private (Committed):        {m.PagefileUsage / 1024**2:.1f} MB")
print(f"  Peak Private:               {m.PeakPagefileUsage / 1024**2:.1f} MB")

print("\nRunning inference on sample text...")
result = engine.analyze(
    "I felt stressed in the morning but now I feel calm and grateful. "
    "I am hopeful about tomorrow and excited to learn new things.",
    top_k=5,
    threshold=0.08,
)

print("\nAFTER inference:")
m = get_mem()
print(f"  Working Set (Physical RAM): {m.WorkingSetSize / 1024**2:.1f} MB")
print(f"  Peak Working Set:           {m.PeakWorkingSetSize / 1024**2:.1f} MB")
print(f"  Private (Committed):        {m.PagefileUsage / 1024**2:.1f} MB")
print(f"  Peak Private:               {m.PeakPagefileUsage / 1024**2:.1f} MB")

print("\nEmotion results:", result)
print("=" * 50)

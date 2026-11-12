"""Per-process Windows verification limits; no persistent system changes.

Win32 Job Objects limit committed process memory, not just the working set.
These helpers are verification tooling and are not imported by CryptoCore.
"""
import ctypes as C
from ctypes import wintypes as W


class BasicLimits(C.Structure):
    _fields_ = [("PerProcessUserTimeLimit", C.c_longlong),
                ("PerJobUserTimeLimit", C.c_longlong), ("LimitFlags", W.DWORD),
                ("MinimumWorkingSetSize", C.c_size_t), ("MaximumWorkingSetSize", C.c_size_t),
                ("ActiveProcessLimit", W.DWORD), ("Affinity", C.c_size_t),
                ("PriorityClass", W.DWORD), ("SchedulingClass", W.DWORD)]


class IOCounters(C.Structure):
    _fields_ = [(name, C.c_ulonglong) for name in
                ("ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
                 "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]


class ExtendedLimits(C.Structure):
    _fields_ = [("BasicLimitInformation", BasicLimits), ("IoInfo", IOCounters),
                ("ProcessMemoryLimit", C.c_size_t), ("JobMemoryLimit", C.c_size_t),
                ("PeakProcessMemoryUsed", C.c_size_t), ("PeakJobMemoryUsed", C.c_size_t)]


class ProcessMemory(C.Structure):
    _fields_ = [("cb", W.DWORD), ("PageFaultCount", W.DWORD)] + [
        (name, C.c_size_t) for name in
        ("PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage", "QuotaPagedPoolUsage",
         "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage")]


kernel = C.WinDLL("kernel32", use_last_error=True)
kernel.CreateJobObjectW.argtypes = [C.c_void_p, W.LPCWSTR]
kernel.CreateJobObjectW.restype = W.HANDLE
kernel.SetInformationJobObject.argtypes = [W.HANDLE, C.c_int, C.c_void_p, W.DWORD]
kernel.SetInformationJobObject.restype = W.BOOL
kernel.QueryInformationJobObject.argtypes = [W.HANDLE, C.c_int, C.c_void_p, W.DWORD, C.c_void_p]
kernel.QueryInformationJobObject.restype = W.BOOL
kernel.AssignProcessToJobObject.argtypes = [W.HANDLE, W.HANDLE]
kernel.AssignProcessToJobObject.restype = W.BOOL
kernel.CloseHandle.argtypes = [W.HANDLE]
kernel.CloseHandle.restype = W.BOOL
kernel.SetThreadExecutionState.argtypes = [W.DWORD]
kernel.SetThreadExecutionState.restype = W.DWORD
psapi = C.WinDLL("psapi", use_last_error=True)
psapi.GetProcessMemoryInfo.argtypes = [W.HANDLE, C.POINTER(ProcessMemory), W.DWORD]
psapi.GetProcessMemoryInfo.restype = W.BOOL


class MemoryJob:
    def __init__(self, limit):
        self.handle = kernel.CreateJobObjectW(None, None)
        if not self.handle:
            raise C.WinError(C.get_last_error())
        info = ExtendedLimits()
        # PROCESS_MEMORY (0x100) and KILL_ON_JOB_CLOSE (0x2000).
        info.BasicLimitInformation.LimitFlags = 0x100 | 0x2000
        info.ProcessMemoryLimit = limit
        if not kernel.SetInformationJobObject(self.handle, 9, C.byref(info), C.sizeof(info)):
            error = C.WinError(C.get_last_error())
            self.close()
            raise error

    def assign(self, process):
        if not kernel.AssignProcessToJobObject(self.handle, int(process._handle)):
            raise C.WinError(C.get_last_error())

    def query(self):
        info = ExtendedLimits()
        if not kernel.QueryInformationJobObject(self.handle, 9, C.byref(info), C.sizeof(info), None):
            raise C.WinError(C.get_last_error())
        return {"process_memory_limit": info.ProcessMemoryLimit,
                "peak_process_commit_bytes": info.PeakProcessMemoryUsed,
                "flags": info.BasicLimitInformation.LimitFlags}

    def close(self):
        if self.handle:
            kernel.CloseHandle(self.handle)
            self.handle = None


def memory_info(process):
    info = ProcessMemory()
    info.cb = C.sizeof(info)
    if not psapi.GetProcessMemoryInfo(int(process._handle), C.byref(info), info.cb):
        raise C.WinError(C.get_last_error())
    return {"peak_working_set_bytes": info.PeakWorkingSetSize,
            "working_set_bytes": info.WorkingSetSize,
            "peak_pagefile_bytes": info.PeakPagefileUsage}


def prevent_sleep(enable):
    result = kernel.SetThreadExecutionState(0x80000001 if enable else 0x80000000)
    if not result:
        raise C.WinError(C.get_last_error())
    return result

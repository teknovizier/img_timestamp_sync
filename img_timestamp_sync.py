import os
import re
import time
from datetime import datetime

# Define patterns to match filenames with embedded timestamps
patterns = [
    r'(\d{8})_(\d{6})',                            # 20161124_183412
    r'IMG_(\d{8})_(\d{6})',                        # IMG_20201025_151655
    r'VID_(\d{8})_(\d{6})',                        # VID_20230618_213324
    r'PXL_(\d{8})_(\d{6})',                        # PXL_20241209_160701
    r'Screenshot_(\d{8})-(\d{6})',                 # Screenshot_20251022-151611
    r'Screenshot_(\d{4})-(\d{2})-(\d{2})-(\d{2})-(\d{2})-(\d{2})'  # Screenshot_2024-10-13-16-24-31-532
]

# Root directory to scan
ROOT_DIR = "."

def extract_datetime(filename):
    for pattern in patterns:
        match = re.search(pattern, filename)
        if match:
            try:
                if len(match.groups()) == 2:
                    # Patterns with YYYYMMDD and HHMMSS
                    date_str = match.group(1)
                    time_str = match.group(2)
                    return datetime.strptime(date_str + time_str, "%Y%m%d%H%M%S")
                elif len(match.groups()) == 6:
                    # Screenshot_YYYY-MM-DD-HH-MM-SS
                    date_parts = [match.group(i) for i in range(1, 7)]
                    return datetime.strptime("".join(date_parts), "%Y%m%d%H%M%S")
            except ValueError:
                continue
    return None

def update_file_timestamp(filepath, dt):
    timestamp = time.mktime(dt.timetuple())
    try:
        os.utime(filepath, (timestamp, timestamp))  # Access and modification time
        if os.name == 'nt':
            import ctypes
            from ctypes import wintypes

            FILE_WRITE_ATTRIBUTES = 0x100
            OPEN_EXISTING = 3
            FILE_FLAG_BACKUP_SEMANTICS = 0x02000000

            kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)

            CreateFile = kernel32.CreateFileW
            CreateFile.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                                   wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD,
                                   wintypes.HANDLE]
            CreateFile.restype = wintypes.HANDLE

            SetFileTime = kernel32.SetFileTime
            SetFileTime.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.FILETIME),
                                    ctypes.POINTER(wintypes.FILETIME),
                                    ctypes.POINTER(wintypes.FILETIME)]
            SetFileTime.restype = wintypes.BOOL

            handle = CreateFile(filepath, FILE_WRITE_ATTRIBUTES, 0, None,
                                OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS, None)
            if handle != -1:
                ft = wintypes.FILETIME()
                t = int(timestamp * 10000000 + 116444736000000000)
                ft.dwLowDateTime = t & 0xFFFFFFFF
                ft.dwHighDateTime = t >> 32
                SetFileTime(handle, ctypes.byref(ft), ctypes.byref(ft), ctypes.byref(ft))
                kernel32.CloseHandle(handle)
    except Exception as e:
        print(f"❌ Failed to update {filepath}: {e}")

def process_directory(root_dir):
    for dirpath, _, filenames in os.walk(root_dir):
        for filename in filenames:
            filepath = os.path.join(dirpath, filename)
            dt = extract_datetime(filename)
            if dt:
                update_file_timestamp(filepath, dt)
                print(f"✅ {filepath} → {dt.strftime('%Y-%m-%d %H:%M:%S')}")
            else:
                print(f"⏭️ Skipped {filepath} (no timestamp found)")

if __name__ == "__main__":
    process_directory(ROOT_DIR)

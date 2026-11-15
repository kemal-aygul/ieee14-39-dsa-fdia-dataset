"""Z1-d A6 koşu eki yardımcısı: verilen Python betiğini aynı süreçte (runpy) koşar ve bitince sürecin
Windows tepe çalışma kümesini (PeakWorkingSetSize, bayt) stderr'e yazar. Sınır aşılırsa çıkış kodu 7.
Kullanım: python -B z1d_peak_run.py --limit-bytes N -- <betik.py> [argümanlar...]
Betiğin kendi çıkış kodu korunur (sınır aşımı yoksa)."""
import sys, runpy, ctypes, ctypes.wintypes as wt


class PMC(ctypes.Structure):
    _fields_ = [('cb', wt.DWORD), ('PageFaultCount', wt.DWORD), ('PeakWorkingSetSize', ctypes.c_size_t),
                ('WorkingSetSize', ctypes.c_size_t), ('QuotaPeakPagedPoolUsage', ctypes.c_size_t),
                ('QuotaPagedPoolUsage', ctypes.c_size_t), ('QuotaPeakNonPagedPoolUsage', ctypes.c_size_t),
                ('QuotaNonPagedPoolUsage', ctypes.c_size_t), ('PagefileUsage', ctypes.c_size_t),
                ('PeakPagefileUsage', ctypes.c_size_t)]


def peak():
    c = PMC(); c.cb = ctypes.sizeof(PMC)
    k32 = ctypes.WinDLL('kernel32'); ps = ctypes.WinDLL('psapi')
    k32.GetCurrentProcess.restype = wt.HANDLE
    ps.GetProcessMemoryInfo.argtypes = [wt.HANDLE, ctypes.POINTER(PMC), wt.DWORD]
    if not ps.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(c), c.cb):
        return -1
    return int(c.PeakWorkingSetSize)


def main():
    a = sys.argv[1:]
    if len(a) < 4 or a[0] != '--limit-bytes' or a[2] != '--':
        sys.stderr.write(__doc__); sys.exit(2)
    limit = int(a[1]); script = a[3]
    sys.argv = [script] + a[4:]
    rc = 0
    try:
        runpy.run_path(script, run_name='__main__')
    except SystemExit as e:
        rc = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
    p = peak()
    sys.stderr.write(f'\nPEAK_WORKING_SET_BYTES {p}\n')
    if p > limit:
        sys.stderr.write(f'BELLEK SINIRI ASILDI {p} > {limit}\n'); sys.exit(7)
    sys.exit(rc)


if __name__ == '__main__':
    main()

"""Per-user Windows DPAPI protection for local pilot integration keys."""
import ctypes
import os
from ctypes import wintypes


class DATA_BLOB(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_ubyte))]


def _input_blob(value):
    buffer = (ctypes.c_ubyte * len(value)).from_buffer_copy(value)
    return DATA_BLOB(len(value), buffer), buffer


def _protect(value, decrypt=False):
    if os.name != "nt":
        raise RuntimeError("Dla środowiska produkcyjnego skonfiguruj magazyn sekretów; pilot używa Windows DPAPI.")
    crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    crypt32.CryptProtectData.argtypes = [
        ctypes.POINTER(DATA_BLOB), wintypes.LPCWSTR, ctypes.POINTER(DATA_BLOB),
        ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(DATA_BLOB),
    ]
    crypt32.CryptProtectData.restype = wintypes.BOOL
    crypt32.CryptUnprotectData.argtypes = [
        ctypes.POINTER(DATA_BLOB), ctypes.POINTER(wintypes.LPWSTR),
        ctypes.POINTER(DATA_BLOB), ctypes.c_void_p, ctypes.c_void_p,
        wintypes.DWORD, ctypes.POINTER(DATA_BLOB),
    ]
    crypt32.CryptUnprotectData.restype = wintypes.BOOL
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    kernel32.LocalFree.restype = ctypes.c_void_p
    source, source_buffer = _input_blob(value)
    output = DATA_BLOB()
    flags = 0x1  # CRYPTPROTECT_UI_FORBIDDEN
    if decrypt:
        ok = crypt32.CryptUnprotectData(ctypes.byref(source), None, None, None, None, flags, ctypes.byref(output))
    else:
        ok = crypt32.CryptProtectData(ctypes.byref(source), "4IMPORT GPSR integration key", None, None, None, flags, ctypes.byref(output))
    if not ok:
        raise OSError(ctypes.get_last_error(), "Nie udało się zabezpieczyć klucza integracji.")
    try:
        return ctypes.string_at(output.pbData, output.cbData)
    finally:
        kernel32.LocalFree(output.pbData)


def protect(value):
    return _protect(value.encode("utf-8"))


def reveal(value):
    return _protect(value, decrypt=True).decode("utf-8")

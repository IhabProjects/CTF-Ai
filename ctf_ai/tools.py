"""Security tool wrappers and OpenAI-format JSON schemas for litellm."""
import base64
import binascii
import codecs
import math
import re
import subprocess
import urllib.parse
from pathlib import Path
from typing import Any

# ---- First 3 tools: implementations ----

def _hex_dump(data: bytes, max_bytes: int = 32) -> str:
    """First max_bytes as hex (xxd-style), using pure Python so xxd is optional."""
    chunk = data[:max_bytes]
    if not chunk:
        return "(empty)"
    return binascii.hexlify(chunk).decode("ascii")


def file_info(path: str) -> str:
    """Run file, first 32 bytes hex, and file size. Works without xxd (uses Python fallback)."""
    try:
        path_obj = Path(path).resolve()
        if not path_obj.is_file():
            return f"ERROR: not a file or not found: {path}"
        size = path_obj.stat().st_size
        out_parts = []
        # file type
        try:
            r = subprocess.run(
                ["file", "--", path],
                capture_output=True,
                text=True,
                timeout=10,
            )
            out_parts.append(r.stdout.strip() or r.stderr.strip() or "(no output)")
        except FileNotFoundError:
            out_parts.append("(file command not installed)")
        # first 32 bytes: xxd if available, else Python hex
        try:
            r2 = subprocess.run(
                ["xxd", "-l", "32", "--", path],
                capture_output=True,
                text=True,
                timeout=10,
            )
            out_parts.append(r2.stdout.strip() or r2.stderr.strip() or "(no output)")
        except FileNotFoundError:
            data = path_obj.read_bytes()
            out_parts.append("First 32 bytes (hex): " + _hex_dump(data))
        out_parts.append(f"Size: {size} bytes")
        return "\n".join(out_parts)
    except subprocess.TimeoutExpired:
        return "ERROR: command timed out"
    except Exception as e:
        return f"ERROR: {e}"


def checksec(path: str) -> str:
    """Run checksec --file=<path>. Returns stdout/stderr or ERROR if checksec not found."""
    try:
        # checksec is often from pwntools or standalone script; try common forms
        for cmd in [["checksec", "--file", path], ["checksec", f"--file={path}"]]:
            r = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=15,
            )
            if r.returncode == 0 or r.stdout.strip():
                return (r.stdout or r.stderr or "").strip() or f"(exit {r.returncode})"
        return "ERROR: checksec not found or failed. Install with: pip install pwntools, or use checksec from pwntools."
    except FileNotFoundError:
        return "ERROR: checksec not found. Install pwntools: pip install pwntools"
    except subprocess.TimeoutExpired:
        return "ERROR: checksec timed out"
    except Exception as e:
        return f"ERROR: {e}"


def run_shell(cmd: str) -> str:
    """Run shell command (sh -c). Caller must handle confirmation when auto_confirm is false."""
    try:
        r = subprocess.run(
            ["sh", "-c", cmd],
            capture_output=True,
            text=True,
            timeout=60,
        )
        out = r.stdout or ""
        err = r.stderr or ""
        if err:
            out = f"{out}\n(stderr)\n{err}" if out else err
        if r.returncode != 0:
            out = f"(exit code {r.returncode})\n{out}"
        return out.strip() or "(no output)"
    except subprocess.TimeoutExpired:
        return "ERROR: command timed out (60s)"
    except Exception as e:
        return f"ERROR: {e}"


def strings_analysis(path: str) -> str:
    """Run strings -n 8 and optionally filter for interesting hits (URLs, flag-like)."""
    try:
        path_obj = Path(path).resolve()
        if not path_obj.is_file():
            return f"ERROR: not a file or not found: {path}"
        r = subprocess.run(
            ["strings", "-n", "8", "--", path],
            capture_output=True,
            text=True,
            timeout=30,
        )
        out = (r.stdout or r.stderr or "").strip()
        if not out:
            return "(no strings of length >= 8)"
        lines = out.splitlines()
        interesting = []
        url_re = re.compile(r"https?://[^\s]+")
        flag_re = re.compile(r"(flag|ctf|CTF|key|pass|secret)[{\[\=:\s][^\s]{4,}")
        for line in lines:
            if url_re.search(line) or flag_re.search(line):
                interesting.append(line)
        if interesting:
            return "Interesting hits:\n" + "\n".join(interesting[:50]) + "\n\nAll strings (first 100):\n" + "\n".join(lines[:100])
        return "\n".join(lines[:150])
    except FileNotFoundError as e:
        return f"ERROR: command not found: {e.filename}"
    except subprocess.TimeoutExpired:
        return "ERROR: strings timed out"
    except Exception as e:
        return f"ERROR: {e}"


def entropy_check(path: str) -> str:
    """Compute byte entropy; high entropy suggests encryption/packing."""
    try:
        path_obj = Path(path).resolve()
        if not path_obj.is_file():
            return f"ERROR: not a file or not found: {path}"
        data = path_obj.read_bytes()
        if not data:
            return "Empty file (entropy 0)."
        freq: dict[int, int] = {}
        for b in data:
            freq[b] = freq.get(b, 0) + 1
        n = len(data)
        entropy = 0.0
        for c in freq.values():
            p = c / n
            if p > 0:
                entropy -= p * math.log2(p)
        if entropy >= 7.5:
            return f"Entropy: {entropy:.2f} (high) — possible encryption or packing."
        if entropy >= 6.0:
            return f"Entropy: {entropy:.2f} (medium-high)."
        return f"Entropy: {entropy:.2f} (low/medium) — likely plaintext or weakly compressed."
    except Exception as e:
        return f"ERROR: {e}"


def binwalk_scan(path: str) -> str:
    """Run binwalk to find embedded files and signatures."""
    try:
        path_obj = Path(path).resolve()
        if not path_obj.is_file():
            return f"ERROR: not a file or not found: {path}"
        r = subprocess.run(
            ["binwalk", "--", path],
            capture_output=True,
            text=True,
            timeout=30,
        )
        out = (r.stdout or r.stderr or "").strip()
        return out or "ERROR: binwalk not found. Install: pip install binwalk or system binwalk."
    except FileNotFoundError:
        return "ERROR: binwalk not found. Install binwalk (e.g. pip install binwalk)."
    except subprocess.TimeoutExpired:
        return "ERROR: binwalk timed out"
    except Exception as e:
        return f"ERROR: {e}"


def exiftool_meta(path: str) -> str:
    """Extract metadata with exiftool."""
    try:
        path_obj = Path(path).resolve()
        if not path_obj.is_file():
            return f"ERROR: not a file or not found: {path}"
        r = subprocess.run(
            ["exiftool", "--", path],
            capture_output=True,
            text=True,
            timeout=15,
        )
        out = (r.stdout or r.stderr or "").strip()
        return out or "ERROR: exiftool not found. Install exiftool (e.g. libimage-exiftool-perl)."
    except FileNotFoundError:
        return "ERROR: exiftool not found."
    except subprocess.TimeoutExpired:
        return "ERROR: exiftool timed out"
    except Exception as e:
        return f"ERROR: {e}"


def decode(data: str, encoding: str) -> str:
    """Decode data with encoding: hex, base64, rot13, url, binary (binary = raw bytes as string)."""
    enc = (encoding or "").strip().lower()
    try:
        if enc == "hex":
            raw = binascii.unhexlify(data.replace(" ", "").replace("\n", ""))
            return raw.decode("utf-8", errors="replace")
        if enc == "base64" or enc == "b64":
            raw = base64.b64decode(data, validate=True)
            return raw.decode("utf-8", errors="replace")
        if enc == "rot13":
            return codecs.decode(data, "rot_13")
        if enc == "url" or enc == "urlencode":
            return urllib.parse.unquote(data)
        if enc == "binary":
            # treat data as hex or base64; try hex first
            data_clean = data.replace(" ", "").replace("\n", "")
            try:
                raw = binascii.unhexlify(data_clean)
            except Exception:
                raw = base64.b64decode(data_clean)
            return raw.decode("utf-8", errors="replace")
        return f"ERROR: unknown encoding. Use: hex, base64, rot13, url, binary"
    except Exception as e:
        return f"ERROR: {e}"


def hash_identify(hash_str: str) -> str:
    """Identify hash type via hashid or pattern matching."""
    hash_str = (hash_str or "").strip()
    if not hash_str:
        return "ERROR: empty hash."
    try:
        r = subprocess.run(
            ["hashid", hash_str],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.strip()
    except FileNotFoundError:
        pass
    length = len(hash_str)
    if length == 32 and re.match(r"^[a-fA-F0-9]+$", hash_str):
        return "Likely MD5 (32 hex chars)."
    if length == 40 and re.match(r"^[a-fA-F0-9]+$", hash_str):
        return "Likely SHA1 (40 hex chars)."
    if length == 64 and re.match(r"^[a-fA-F0-9]+$", hash_str):
        return "Likely SHA256 (64 hex chars)."
    if hash_str.startswith("$2") and len(hash_str) > 50:
        return "Likely bcrypt."
    if hash_str.startswith("$6$") or hash_str.startswith("$5$"):
        return "Likely crypt (SHA-512 or SHA-256)."
    return "Unknown. Install hashid for better detection: pip install hashid"


def steg_check(path: str) -> str:
    """Run steghide info, zsteg if available, and note LSB possibilities."""
    try:
        path_obj = Path(path).resolve()
        if not path_obj.is_file():
            return f"ERROR: not a file or not found: {path}"
        out_parts = []
        r = subprocess.run(
            ["steghide", "info", "--", path],
            capture_output=True,
            text=True,
            timeout=10,
        )
        out_parts.append("steghide:\n" + (r.stdout or r.stderr or "(no output)").strip())
        try:
            r2 = subprocess.run(
                ["zsteg", "--", path],
                capture_output=True,
                text=True,
                timeout=15,
            )
            out_parts.append("zsteg:\n" + (r2.stdout or r2.stderr or "(no output)").strip())
        except FileNotFoundError:
            out_parts.append("zsteg: not installed (optional).")
        out_parts.append("Note: LSB steganography possible in images; use zsteg or stegsolve for analysis.")
        return "\n\n".join(out_parts)
    except FileNotFoundError:
        return "ERROR: steghide not found. Install steghide for JPEG/BMP stego."
    except subprocess.TimeoutExpired:
        return "ERROR: steg check timed out"
    except Exception as e:
        return f"ERROR: {e}"


# ---- Tool registry for the agent (name -> callable) ----
TOOL_IMPLS: dict[str, Any] = {
    "file_info": file_info,
    "checksec": checksec,
    "run_shell": run_shell,
    "strings_analysis": strings_analysis,
    "entropy_check": entropy_check,
    "binwalk_scan": binwalk_scan,
    "exiftool_meta": exiftool_meta,
    "decode": decode,
    "hash_identify": hash_identify,
    "steg_check": steg_check,
}


# ---- OpenAI-format tool definitions ----
TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "file_info",
            "description": "Get file type, first 32 bytes hex, and size. Call only when the user gave a real file path to analyze (e.g. ./challenge). Do not call for greetings or identity questions.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Path to the file"},
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "checksec",
            "description": "Run checksec on a binary to report NX, canary, PIE, RELRO protections.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Path to the binary"},
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_shell",
            "description": "Run a shell command. Use for one-off commands when no dedicated tool exists. User may be asked to confirm unless auto_confirm is enabled.",
            "parameters": {
                "type": "object",
                "properties": {
                    "cmd": {"type": "string", "description": "Shell command to run (sh -c)"},
                },
                "required": ["cmd"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "strings_analysis",
            "description": "Run strings -n 8 on a file and filter for interesting hits (URLs, flag-like patterns).",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string", "description": "Path to the file"}},
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "entropy_check",
            "description": "Compute byte entropy of a file; high entropy suggests encryption or packing.",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string", "description": "Path to the file"}},
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "binwalk_scan",
            "description": "Run binwalk to find embedded files and signatures in a binary.",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string", "description": "Path to the file"}},
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "exiftool_meta",
            "description": "Extract metadata (EXIF, etc.) with exiftool.",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string", "description": "Path to the file"}},
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "decode",
            "description": "Decode data with encoding: hex, base64, rot13, url, binary.",
            "parameters": {
                "type": "object",
                "properties": {
                    "data": {"type": "string", "description": "Data to decode"},
                    "encoding": {"type": "string", "description": "Encoding: hex, base64, rot13, url, binary"},
                },
                "required": ["data", "encoding"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "hash_identify",
            "description": "Identify hash type (MD5, SHA1, bcrypt, etc.) via hashid or pattern.",
            "parameters": {
                "type": "object",
                "properties": {"hash_str": {"type": "string", "description": "Hash string to identify"}},
                "required": ["hash_str"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "steg_check",
            "description": "Run steghide info and zsteg if available; check for LSB steganography.",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string", "description": "Path to image/file"}},
                "required": ["path"],
            },
        },
    },
]


def get_tool_definitions() -> list[dict[str, Any]]:
    """Return OpenAI-format tool list for litellm (all tools; extend TOOL_SCHEMAS as you add more)."""
    return list(TOOL_SCHEMAS)


def run_tool(name: str, arguments: dict[str, Any]) -> str:
    """Resolve tool by name, run with given arguments, return result string."""
    impl = TOOL_IMPLS.get(name)
    if not impl:
        return f"ERROR: unknown tool: {name}"
    try:
        return impl(**arguments)
    except TypeError as e:
        return f"ERROR: bad arguments: {e}"
    except Exception as e:
        return f"ERROR: {e}"

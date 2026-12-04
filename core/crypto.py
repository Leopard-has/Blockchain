"""
core/crypto.py - Fungsi hashing SHA-256 deterministik dan tanda tangan ECDSA.

Dibangun from scratch dengan pustaka standar Python (hashlib, json)
ditambah pustaka kriptografi umum 'ecdsa' (bukan pustaka blockchain).
"""
import hashlib
import json

from ecdsa import BadSignatureError, SECP256k1, SigningKey, VerifyingKey


def canonical(obj):
    """Serialisasi JSON deterministik (urutan key tetap, tanpa spasi) -> bytes."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")


# ----------------------------------------------------------------------
# HASHING SHA-256 (STRING, OBJEK JSON, DAN FILE OFF-CHAIN)
# ----------------------------------------------------------------------
def sha256_str(teks):
    """Hitung hash SHA-256 dari string UTF-8 -> hex 64 karakter."""
    return hashlib.sha256(teks.encode("utf-8")).hexdigest()


def sha256_obj(obj):
    """Hitung hash SHA-256 dari objek Python memakai JSON kanonik."""
    return hashlib.sha256(canonical(obj)).hexdigest()


def sha256_file(path):
    """Hitung hash SHA-256 dari isi file bukti off-chain (foto/nota/PDF)."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            potongan = f.read(65536)
            if not potongan:
                break
            h.update(potongan)
    return h.hexdigest()


# ----------------------------------------------------------------------
# KRIPTOGRAFI ASIMETRIS ECDSA (SECP256k1)
# ----------------------------------------------------------------------
def buat_keypair():
    """Generate pasangan kunci ECDSA baru -> (private_hex, public_hex)."""
    sk = SigningKey.generate(curve=SECP256k1)
    vk = sk.get_verifying_key()
    return sk.to_string().hex(), vk.to_string().hex()


def buat_keypair_dari_seed(seed_teks):
    """Generate pasangan kunci ECDSA deterministik dari teks seed (untuk simulasi node)."""
    secret_bytes = hashlib.sha256(seed_teks.encode("utf-8")).digest()
    sk = SigningKey.from_string(secret_bytes, curve=SECP256k1)
    vk = sk.get_verifying_key()
    return sk.to_string().hex(), vk.to_string().hex()


def alamat_dari_public_key(public_hex):
    """Bentuk alamat aktor MBG: 'MBG-' + 16 hex pertama dari SHA-256(public_key)."""
    return "MBG-" + hashlib.sha256(public_hex.encode("utf-8")).hexdigest()[:16]


def sign_data(private_hex, data_bytes):
    """Tandatangani bytes dengan private key ECDSA -> signature hex."""
    sk = SigningKey.from_string(bytes.fromhex(private_hex), curve=SECP256k1)
    sig = sk.sign_deterministic(data_bytes, hashfunc=hashlib.sha256)
    return sig.hex()


def verify_signature(public_hex, data_bytes, signature_hex):
    """Verifikasi signature ECDSA atas data_bytes -> True/False."""
    try:
        vk = VerifyingKey.from_string(bytes.fromhex(public_hex), curve=SECP256k1)
        return vk.verify(bytes.fromhex(signature_hex), data_bytes, hashfunc=hashlib.sha256)
    except (BadSignatureError, ValueError, TypeError):
        return False


# ----------------------------------------------------------------------
# TANDA TANGAN TRANSAKSI MBG
# ----------------------------------------------------------------------
def payload_transaksi(tx):
    """Ambil payload transaksi tanpa 'signature' dan 'status_flag' untuk hashing/signing."""
    return {k: v for k, v in tx.items() if k not in ("signature", "status_flag")}


def sign_transaksi(private_hex, tx):
    """Buat signature ECDSA atas payload transaksi (tanpa signature & status_flag)."""
    return sign_data(private_hex, canonical(payload_transaksi(tx)))


def verifikasi_signature_transaksi(tx):
    """Verifikasi kecocokan alamat dan signature ECDSA transaksi -> (ok, alasan)."""
    wajib = ["sender_address", "public_key", "signature"]
    if not isinstance(tx, dict) or any(k not in tx for k in wajib):
        return False, "field kriptografi transaksi tidak lengkap"
    if alamat_dari_public_key(tx["public_key"]) != tx["sender_address"]:
        return False, "sender_address tidak cocok dengan public_key"
    data = canonical(payload_transaksi(tx))
    if not verify_signature(tx["public_key"], data, tx["signature"]):
        return False, "INVALID SIGNATURE: data diubah atau kunci tidak cocok"
    return True, "signature valid"

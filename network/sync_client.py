"""
network/sync_client.py - Helper HTTP client untuk komunikasi antar-node & lintas laptop.
"""
import requests


def kirim_post(url, payload=None, timeout=10):
    """Kirim HTTP POST JSON -> (status_code atau None, dict respons)."""
    try:
        resp = requests.post(url, json=payload or {}, timeout=timeout)
        try:
            return resp.status_code, resp.json()
        except ValueError:
            return resp.status_code, {"message": resp.text}
    except requests.RequestException as exc:
        return None, {"error": str(exc)}


def kirim_get(url, timeout=10):
    """Kirim HTTP GET JSON -> (status_code atau None, dict respons)."""
    try:
        resp = requests.get(url, timeout=timeout)
        try:
            return resp.status_code, resp.json()
        except ValueError:
            return resp.status_code, {"message": resp.text}
    except requests.RequestException as exc:
        return None, {"error": str(exc)}


def daftarkan_identitas(node_url, info_publik):
    return kirim_post(f"{node_url.rstrip('/')}/identities/register", info_publik)


def daftarkan_peer(node_url, peer_urls):
    return kirim_post(f"{node_url.rstrip('/')}/nodes/register", {"nodes": list(peer_urls)})


def kirim_transaksi(node_url, tx, broadcast=True):
    return kirim_post(
        f"{node_url.rstrip('/')}/transactions/new",
        {"transaction": tx, "broadcast": broadcast},
    )


def broadcast_transaksi_ke_peers(peers, tx):
    """Teruskan transaksi ke seluruh peer dengan broadcast=False agar tidak loop."""
    hasil = {}
    for peer in sorted(peers):
        status, body = kirim_transaksi(peer, tx, broadcast=False)
        hasil[peer] = (status, body)
    return hasil


def broadcast_blok_ke_peers(peers, blok, sender_url):
    """Siarkan blok baru hasil mining ke seluruh peer melalui /blocks/receive."""
    hasil = {}
    for peer in sorted(peers):
        status, body = kirim_post(
            f"{peer.rstrip('/')}/blocks/receive",
            {"block": blok, "sender": sender_url},
        )
        hasil[peer] = (status, body)
    return hasil


def ambil_rantai_peers(peers):
    """Ambil rantai dari seluruh peer yang terjangkau -> list of (peer, chain)."""
    hasil = []
    for peer in sorted(peers):
        status, body = kirim_get(f"{peer.rstrip('/')}/chain", timeout=5)
        if status == 200 and isinstance(body.get("chain"), list):
            hasil.append((peer, body["chain"]))
    return hasil

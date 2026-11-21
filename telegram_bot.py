#!/usr/bin/env python3
"""Raksana AI — Telegram Bot Mandiri (Anti-Scam & Risk Advisor).

Standalone Telegram Bot service for Raksana AI Fraud Detection Engine.
Operates using pure Python standard library (urllib.request) with zero external
dependencies, making it portable and easy to run on any environment.

Usage:
    # 1. Normal Live Mode (with BotFather Token):
    export TELEGRAM_BOT_TOKEN="your_bot_token_here"
    python3 telegram_bot.py

    # 2. Interactive Terminal Demo / Smoke Test Mode (No Token Needed):
    python3 telegram_bot.py --demo
"""

import os
import sys
import json
import time
import logging
import urllib.request
import urllib.parse
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

# Set up logging
logging.basicConfig(
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    level=logging.INFO
)
logger = logging.getLogger("raksana_telegram_bot")

# Ensure fraud-detection module directory is in sys.path
BASE_DIR = Path(__file__).resolve().parent
FRAUD_DETECTION_DIR = BASE_DIR
if str(FRAUD_DETECTION_DIR) not in sys.path:
    sys.path.insert(0, str(FRAUD_DETECTION_DIR))

# Import analyze from fraud-detection engine
try:
    from analyze import analyze, BRAND_DOMAINS
except ImportError as err:
    logger.error("Failed to import analyze engine from %s: %s", FRAUD_DETECTION_DIR, err)
    raise

# Configuration
TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_API_URL = f"https://api.telegram.org/bot{TOKEN}" if TOKEN else ""


# ---------------------------------------------------------------------------
# Message Formatting & Logic
# ---------------------------------------------------------------------------

WELCOME_MESSAGE = (
    "🛡️ *Selamat Datang di Raksana AI (Anti-Scam & Risk Advisor)*\n\n"
    "Saya adalah asisten keamanan digital otomatis untuk melindungi Anda dari "
    "kejahatan siber, phishing perbankan, penipuan lowongan kerja, file APK berbahaya, "
    "dan bukti transfer palsu.\n\n"
    "📌 *Cara Penggunaan:*\n"
    "Cukup teruskan (*forward*) atau salin-tempel pesan, SMS, atau tautan mencurigakan "
    "langsung ke ruang obrolan ini. Saya akan menganalisisnya dalam hitungan detik!\n\n"
    "Ketik /help untuk panduan lengkap atau /status untuk memeriksa status sistem."
)

HELP_MESSAGE = (
    "📖 *Panduan Penggunaan Raksana AI Bot*\n\n"
    "1. *Kirim Pesan Mencurigakan*:\n"
    "   Kirimkan teks SMS undian, tawaran kerja freelance, klaim hadiah, atau tautan URL.\n\n"
    "2. *Mesin Analisis Deterministik (Max Skor 20)*:\n"
    "   • 🔑 *Kredensial Sensitif* (+5): Permintaan kode OTP, PIN, password.\n"
    "   • 🔗 *Domain Mismatch* (+5): Tautan tidak sesuai brand resmi.\n"
    "   • 🌐 *Domain Mencurigakan* (+3): TLD berisiko (.info, .xyz, .site, .top, dll).\n"
    "   • ⏳ *Tekanan Waktu* (+2): Desakan segera atau ancaman pemblokiran.\n"
    "   • ⚡ *Manipulasi Urgensi* (+2): Eksploitasi rasa panik atau darurat.\n\n"
    "3. *Tingkat Risiko:*\n"
    "   • 🟢 *RENDAH (0-3)*: Pesan terlihat wajar/aman.\n"
    "   • 🟡 *SEDANG (4-10)*: Waspada, lakukan verifikasi mandiri.\n"
    "   • 🔴 *TINGGI (11-20)*: Bahaya penipuan! Jangan ikuti instruksi.\n\n"
    "🔒 *Jaminan Privasi UU PDP:*\n"
    "Seluruh nomor rekening, nomor ponsel, dan kode OTP disanitasi otomatis sebelum diproses."
)

SAFE_EXPLANATION_MESSAGE = (
    "🤖 *Hasil Analisis: Tidak Ditemukan Indikasi Bahaya (Aman)*\n\n"
    "Pesan yang Anda kirimkan tidak memicu indikator risiko penipuan umum "
    "(Skor Risiko: *0 / 20* — Level *RENDAH*).\n\n"
    "💡 *Catatan Penggunaan:*\n"
    "Raksana AI difokuskan secara khusus untuk mendeteksi *kejahatan siber dan penipuan digital*. "
    "Bot ini tidak melayani obrolan umum di luar analisis keamanan.\n\n"
    "Jika Anda memiliki pesan lain yang mencurigakan, silakan kirimkan kembali ke sini!"
)


def format_analysis_response(result: dict) -> str:
    """Format dictionary result from analyze.py into Telegram Markdown."""
    level = result["risk_level"]
    score = result["risk_score"]
    masked = result.get("masked_message", "")
    indicators = result.get("indicators", [])
    recommendations = result.get("recommendations", [])

    # If score is 0, provide friendly safe guidance
    if score == 0:
        return SAFE_EXPLANATION_MESSAGE

    if level == "TINGGI":
        header_icon = "🚨"
        level_label = "TINGGI (BERBAHAYA)"
        desc = "Peringatan! Pesan ini memiliki indikasi kuat penipuan digital atau phishing."
    elif level == "SEDANG":
        header_icon = "⚠️"
        level_label = "SEDANG (WASPADA)"
        desc = "Hati-hati! Pesan mengandung taktik manipulasi urgensi atau tautan tidak resmi."
    else:
        header_icon = "🛡️"
        level_label = "RENDAH (AMAN)"
        desc = "Pesan ini relatif aman dari pola penipuan umum."

    # Build response message
    lines = [
        f"{header_icon} *HASIL EVALUASI RISIKO: {level_label}*",
        f"📊 *Skor Risiko:* `{score} / 20`\n",
        f"_{desc}_\n",
        "🔒 *Teks Tersanitasi (PII Masked):*",
        f"```\n{masked}\n```\n",
        "🎯 *Indikator Terdeteksi:*"
    ]

    for ind in indicators:
        lines.append(f"• *{ind['name']}* (+{ind['weight']} poin)")
        if ind.get("description"):
            lines.append(f"  _{ind['description']}_")

    lines.append("\n🛡️ *Rekomendasi Tindakan Keamanan:*")
    for rec in recommendations:
        lines.append(f"👉 {rec}")

    lines.append("\n_Kepatuhan UU PDP No. 27/2022 — Sistem Tidak Menyimpan Data Pribadi_")

    return "\n".join(lines)


def process_message(text: str) -> str:
    """Process incoming text message and return markdown formatted reply."""
    stripped = text.strip()

    if not stripped:
        return "⚠️ Pesan tidak boleh kosong. Silakan kirimkan teks yang ingin dianalisis."

    if stripped == "/start":
        return WELCOME_MESSAGE

    if stripped == "/help":
        return HELP_MESSAGE

    if stripped == "/status":
        brand_count = len(BRAND_DOMAINS)
        return (
            "✅ *Raksana AI Service Status: ONLINE*\n\n"
            "• Engine: *Deterministic Pattern Matching*\n"
            "• Max Score: *20 Poin*\n"
            f"• Kamus Brand Resmi: *{brand_count} Brand Terdaftar*\n"
            "• Standar Privasi: *UU No. 27 Tahun 2022 (UU PDP)*"
        )

    # Perform fraud risk analysis
    analysis_result = analyze(stripped)
    return format_analysis_response(analysis_result)


# ---------------------------------------------------------------------------
# Telegram API Client via urllib.request (Zero External Dependencies)
# ---------------------------------------------------------------------------

def send_telegram_request(method: str, payload: dict) -> dict:
    """Send JSON request to Telegram Bot API."""
    if not TOKEN:
        raise ValueError("TELEGRAM_BOT_TOKEN is not configured.")

    url = f"{TELEGRAM_API_URL}/{method}"
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"}
    )

    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def send_message(chat_id: int, text: str):
    """Send text message to a specific Telegram chat with Markdown support."""
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "Markdown",
        "disable_web_page_preview": True
    }
    try:
        send_telegram_request("sendMessage", payload)
    except Exception as exc:
        # Fallback to plain text if Markdown parsing fails
        logger.warning("Markdown send failed (%s), falling back to plain text", exc)
        payload.pop("parse_mode", None)
        send_telegram_request("sendMessage", payload)


def run_bot():
    """Run long-polling event loop for Telegram Bot."""
    if not TOKEN:
        print("\n" + "=" * 70)
        print("❌ ERROR: TELEGRAM_BOT_TOKEN BELUM DIKONFIGURASI")
        print("=" * 70)
        print("Untuk menjalankan bot Telegram secara langsung, atur environment variable:")
        print("  macOS / Linux : export TELEGRAM_BOT_TOKEN=\"token_anda\"")
        print("  Windows (CMD) : set TELEGRAM_BOT_TOKEN=\"token_anda\"")
        print("  Windows (PS)  : $env:TELEGRAM_BOT_TOKEN=\"token_anda\"")
        print("  python telegram_bot.py\n")
        print("Atau untuk menguji logika bot di terminal tanpa token:")
        print("  python telegram_bot.py --demo")
        print("=" * 70 + "\n")
        sys.exit(1)

    logger.info("Verifying Telegram bot token...")
    try:
        me = send_telegram_request("getMe", {})
        bot_user = me.get("result", {}).get("username", "Unknown")
        logger.info("Bot connected successfully as @%s", bot_user)
        print(f"\n🚀 Raksana AI Telegram Bot is ACTIVE as @{bot_user}!")
        print("Mendengarkan pesan baru dari pengguna (Tekan Ctrl+C untuk berhenti)...\n")
    except Exception as err:
        logger.error("Failed to connect to Telegram API: %s", err)
        sys.exit(1)

    offset = 0
    while True:
        try:
            updates = send_telegram_request("getUpdates", {
                "offset": offset,
                "timeout": 20
            })

            for update in updates.get("result", []):
                offset = update["update_id"] + 1
                msg = update.get("message")
                if not msg:
                    continue

                text = msg.get("text")
                chat_id = msg.get("chat", {}).get("id")

                if text and chat_id:
                    user_name = msg.get("from", {}).get("first_name", "User")
                    logger.info("Received message from %s (Chat ID %s)", user_name, chat_id)
                    reply = process_message(text)
                    send_message(chat_id, reply)

        except KeyboardInterrupt:
            print("\nStopping Raksana AI Telegram Bot. Sampai jumpa!")
            break
        except Exception as exc:
            logger.error("Polling loop error: %s. Retrying in 5s...", exc)
            time.sleep(5)


def run_terminal_demo():
    """Interactive demo mode for presentations and testing without Telegram token."""
    print("=" * 75)
    print("RAKSANA AI TELEGRAM BOT — INTERACTIVE TERMINAL SIMULATION MODE")
    print("=" * 75)
    print("Mode ini mensimulasikan pesan chat Telegram tanpa koneksi BotFather.")
    print("Ketik pesan yang ingin diuji, atau ketik /start, /help, /status, atau 'exit'.\n")

    demo_cases = [
        ("Akun Tokopedia Anda akan diblokir. Klik https://tokopedia-verifikasi.info dan kirim OTP.", "Phishing Bank/OTP"),
        ("Customer kirim screenshot bukti transfer. Segera kirim barang tanpa menunggu saldo masuk.", "Bukti Transfer Mendesak"),
        ("Halo apa kabar kawan? Mau ngopi bareng nanti sore?", "Pesan Obrolan Biasa")
    ]

    print("Contoh uji coba cepat:")
    for idx, (msg, label) in enumerate(demo_cases, 1):
        print(f"  [{idx}] {label}")

    while True:
        try:
            user_input = input("\n[Pengguna Telegram] > ").strip()
            if not user_input:
                continue
            if user_input.lower() in ["exit", "quit", "q"]:
                print("Simulasi selesai.")
                break
            if user_input in ["1", "2", "3"]:
                user_input = demo_cases[int(user_input) - 1][0]
                print(f"Memilih kasus: \"{user_input}\"")

            response = process_message(user_input)
            print("\n[Raksana AI Bot Balasan]:")
            print("-" * 50)
            print(response)
            print("-" * 50)
        except (KeyboardInterrupt, EOFError):
            print("\nKeluar dari mode demo.")
            break


if __name__ == "__main__":
    if "--demo" in sys.argv or "--test" in sys.argv:
        run_terminal_demo()
    else:
        run_bot()

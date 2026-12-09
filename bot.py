
import os
import logging
import sqlite3
from io import BytesIO

from PIL import (
    Image,
    ImageDraw,
    ImageFont,
    ImageOps,
    ImageEnhance
)

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)


# =====================================================
# 1. CONFIGURATION
# =====================================================

BOT_TOKEN = os.environ.get("BOT_TOKEN")
WEBHOOK_URL = os.environ.get("WEBHOOK_URL")
PORT = int(os.environ.get("PORT", 8080))

ADMIN_ID = 6120164042

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

AMHARIC_FONT_PATH = os.path.join(BASE_DIR, "amharic.ttf")
ENGLISH_FONT_PATH = AMHARIC_FONT_PATH

# Set DATABASE_PATH=/var/data/durh_stats.db on Render
DB_PATH = os.environ.get(
    "DATABASE_PATH",
    os.path.join(BASE_DIR, "durh_stats.db")
)


# =====================================================
# 2. LOGGING
# =====================================================

logging.basicConfig(
    format="%(asctime)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

logger = logging.getLogger(__name__)


# =====================================================
# 3. DATABASE AND STATISTICS
# =====================================================

def get_db_connection():

    folder = os.path.dirname(DB_PATH)

    if folder:
        os.makedirs(folder, exist_ok=True)

    return sqlite3.connect(DB_PATH)


def init_database():

    with get_db_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                first_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                generations INTEGER DEFAULT 0
            )
        """)

    logger.info("Statistics database initialized.")


def record_user(user):

    if not user:
        return

    with get_db_connection() as conn:

        conn.execute("""
            INSERT INTO users (
                user_id,
                username,
                first_name
            )
            VALUES (?, ?, ?)

            ON CONFLICT(user_id)
            DO UPDATE SET
                username = excluded.username,
                first_name = excluded.first_name,
                last_seen = CURRENT_TIMESTAMP
        """, (
            user.id,
            user.username,
            user.first_name
        ))


def record_generation(user):

    if not user:
        return

    with get_db_connection() as conn:

        conn.execute("""
            INSERT INTO users (
                user_id,
                username,
                first_name,
                generations
            )
            VALUES (?, ?, ?, 1)

            ON CONFLICT(user_id)
            DO UPDATE SET
                username = excluded.username,
                first_name = excluded.first_name,
                last_seen = CURRENT_TIMESTAMP,
                generations = generations + 1
        """, (
            user.id,
            user.username,
            user.first_name
        ))


# =====================================================
# 4. ADMIN STATISTICS COMMAND
# =====================================================

async def stats_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    user = update.effective_user

    # Only the administrator can access statistics
    if not user or user.id != ADMIN_ID:

        await update.message.reply_text(
            "⛔ Access denied.\n"
            "This command is restricted to the administrator."
        )

        return

    with get_db_connection() as conn:

        cursor = conn.cursor()

        cursor.execute(
            "SELECT COUNT(*) FROM users"
        )
        total_users = cursor.fetchone()[0]

        cursor.execute(
            "SELECT COALESCE(SUM(generations), 0) FROM users"
        )
        total_posters = cursor.fetchone()[0]

        cursor.execute("""
            SELECT COUNT(*)
            FROM users
            WHERE generations > 0
        """)
        active_creators = cursor.fetchone()[0]

        cursor.execute("""
            SELECT user_id, username, first_name, generations
            FROM users
            ORDER BY generations DESC
            LIMIT 10
        """)
        top_users = cursor.fetchall()

    message = (
        "📊 DURH FELLOWSHIP BOT\n"
        "━━━━━━━━━━━━━━━━━━\n\n"
        f"👥 Total Users: {total_users}\n"
        f"🎨 Total Posters Generated: {total_posters}\n"
        f"✅ Active Creators: {active_creators}\n\n"
        "🏆 TOP 10 POSTER CREATORS\n"
        "━━━━━━━━━━━━━━━━━━\n"
    )

    if top_users:

        for index, row in enumerate(top_users, start=1):

            user_id, username, first_name, generations = row

            display_name = first_name or username or str(user_id)

            message += (
                f"\n{index}. {display_name}"
                f"\n   🎨 Posters: {generations}"
            )

    else:

        message += "\nNo posters generated yet."

    message += (
        "\n\n━━━━━━━━━━━━━━━━━━\n"
        "⚙️ Powered by Halaale Tech"
    )

    await update.message.reply_text(message)


# =====================================================
# 5. POSTER DESIGN FUNCTION
# =====================================================

def add_text_to_image(image_bytes: bytes) -> BytesIO:

    W = 1080
    H = 1350

    original = Image.open(BytesIO(image_bytes))

    original = ImageOps.exif_transpose(original)
    original = original.convert("RGB")

    img = ImageOps.fit(
        original,
        (W, H),
        method=Image.Resampling.LANCZOS,
        centering=(0.5, 0.38)
    )

    img = ImageOps.grayscale(img).convert("RGB")

    img = ImageEnhance.Contrast(img).enhance(1.15)

    img = ImageEnhance.Brightness(img).enhance(0.96)

    gradient = Image.new(
        "RGBA",
        (W, H),
        (0, 0, 0, 0)
    )

    gradient_draw = ImageDraw.Draw(gradient)

    gradient_start = int(H * 0.43)

    for y in range(gradient_start, H):

        progress = (
            (y - gradient_start) /
            (H - gradient_start)
        )

        alpha = int(235 * (progress ** 1.25))

        gradient_draw.line(
            (0, y, W, y),
            fill=(220, 0, 25, alpha)
        )

    img = Image.alpha_composite(
        img.convert("RGBA"),
        gradient
    )

    draw = ImageDraw.Draw(img)

    text_brand = "DURH FELLOWSHIP"
    text_title = "ቅድስና"
    text_subtitle = "ለእግዚአብሔር"
    text_reference = "ዘጸአት 28:36"

    def load_font(path, size):

        if not os.path.exists(path):

            raise FileNotFoundError(
                f"Font file missing: {path}"
            )

        return ImageFont.truetype(path, size)

    font_brand = load_font(ENGLISH_FONT_PATH, 35)
    font_title = load_font(AMHARIC_FONT_PATH, 180)
    font_subtitle = load_font(AMHARIC_FONT_PATH, 100)
    font_reference = load_font(AMHARIC_FONT_PATH, 30)

    def centered_text(
        text,
        y,
        font,
        fill,
        stroke_width=2,
        stroke_fill=(60, 0, 0)
    ):

        draw.text(
            (W // 2, y),
            text,
            font=font,
            fill=fill,
            anchor="mm",
            stroke_width=stroke_width,
            stroke_fill=stroke_fill
        )

    # Main Amharic title
    centered_text(
        text_title,
        790,
        font_title,
        (255, 255, 255),
        4
    )

    # Amharic subtitle
    centered_text(
        text_subtitle,
        950,
        font_subtitle,
        (255, 220, 140),
        3
    )

    # Decorative separator
    draw.line(
        (300, 1050, 780, 1050),
        fill=(255, 220, 140),
        width=3
    )

    # Bible reference
    centered_text(
        text_reference,
        1170,
        font_reference,
        (255, 255, 255),
        1
    )

    # Fellowship branding
    centered_text(
        text_brand,
        1280,
        font_brand,
        (255, 255, 255),
        2
    )

    output = BytesIO()

    output.name = "DURH_Fellowship_Poster.jpg"

    img.convert("RGB").save(
        output,
        format="JPEG",
        quality=95,
        optimize=True
    )

    output.seek(0)

    return output


# =====================================================
# 6. START COMMAND
# =====================================================

async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    user = update.effective_user

    record_user(user)

    await update.message.reply_text(

        "🙏 Welcome to DURH Fellowship!\n\n"

        "✝️ HOLINESS TO THE LORD\n\n"

        "📸 Send me your photograph.\n\n"

        "I will automatically transform it "
        "into a beautiful DURH Fellowship poster.\n\n"

        "📖 Exodus 28:36\n\n"

        "May everything be for the glory of God!"
    )


# =====================================================
# 7. PHOTO PROCESSING
# =====================================================

async def handle_photo(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    msg = update.message
    user = update.effective_user

    try:

        record_user(user)

        photo = msg.photo[-1]

        telegram_file = await photo.get_file()

        image_data = await telegram_file.download_as_bytearray()

        status = await msg.reply_text(
            "⏳ Creating your DURH Fellowship poster..."
        )

        result = add_text_to_image(
            bytes(image_data)
        )

        # Send final poster
        await msg.reply_photo(
            photo=result,
            caption=(
                "🙏 ቅድስና ለእግዚአብሔር\n\n"
                "HOLINESS TO THE LORD\n"
                "📖 Exodus 28:36\n\n"
                "✝️ DURH Fellowship"
            )
        )

        # Count only after successful delivery
        record_generation(user)

        await status.delete()

        logger.info(
            "Poster successfully created and sent for user %s",
            user.id
        )

    except Exception as e:

        logger.exception(
            "Photo processing failed: %s", e
        )

        await msg.reply_text(
            "❌ Something went wrong while creating "
            "your poster.\n\n"
            "Please try again or contact the bot administrator."
        )


# =====================================================
# 8. HANDLE NON-PHOTO MESSAGES
# =====================================================

async def handle_other_messages(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    user = update.effective_user

    if user:
        record_user(user)

    await update.message.reply_text(
        "📸 Please upload a photograph to create "
        "your DURH Fellowship poster.\n\n"
        "🙏 HOLINESS TO THE LORD"
    )


# =====================================================
# 9. MAIN BOT APPLICATION
# =====================================================

def main():

    if not BOT_TOKEN:

        raise ValueError(
            "BOT_TOKEN environment variable is missing!"
        )

    if not WEBHOOK_URL:

        raise ValueError(
            "WEBHOOK_URL environment variable is missing!"
        )

    # Initialize statistics database
    init_database()

    app = (
        Application.builder()
        .token(BOT_TOKEN)
        .build()
    )

    # Register handlers
    app.add_handler(
        CommandHandler("start", start)
    )

    app.add_handler(
        CommandHandler("stats", stats_command)
    )

    app.add_handler(
        MessageHandler(
            filters.PHOTO,
            handle_photo
        )
    )

    app.add_handler(
        MessageHandler(
            filters.ALL & ~filters.COMMAND,
            handle_other_messages
        )
    )

    logger.info(
        "DURH Fellowship Bot is starting..."
    )

    app.run_webhook(

        listen="0.0.0.0",

        port=PORT,

        url_path=BOT_TOKEN,

        webhook_url=(
            f"{WEBHOOK_URL.rstrip('/')}/{BOT_TOKEN}"
        ),

        drop_pending_updates=True
    )


# =====================================================
# 10. RUN BOT
# =====================================================

if __name__ == "__main__":

    main()

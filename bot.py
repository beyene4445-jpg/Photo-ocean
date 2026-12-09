
import os
import logging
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

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

AMHARIC_FONT_PATH = os.path.join(BASE_DIR, "amharic.ttf")
ENGLISH_FONT_PATH = os.path.join(BASE_DIR, "arialbd.ttf")


# =====================================================
# 2. LOGGING
# =====================================================

logging.basicConfig(
    format="%(asctime)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

logger = logging.getLogger(__name__)


# =====================================================
# 3. POSTER DESIGN FUNCTION
# =====================================================

def add_text_to_image(image_bytes: bytes) -> BytesIO:

    # Poster dimensions
    W = 1080
    H = 1350

    # -------------------------------------------------
    # A. OPEN ORIGINAL PHOTO
    # -------------------------------------------------

    original = Image.open(
        BytesIO(image_bytes)
    )

    original = ImageOps.exif_transpose(original)
    original = original.convert("RGB")

    # Resize and crop photograph
    img = ImageOps.fit(
        original,
        (W, H),
        method=Image.Resampling.LANCZOS,
        centering=(0.5, 0.38)
    )

    # -------------------------------------------------
    # B. BLACK AND WHITE EFFECT
    # -------------------------------------------------

    img = ImageOps.grayscale(img).convert("RGB")

    img = ImageEnhance.Contrast(img).enhance(1.15)

    img = ImageEnhance.Brightness(img).enhance(0.96)

    # -------------------------------------------------
    # C. CREATE RED GRADIENT
    # -------------------------------------------------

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

    # Combine gradient with photograph
    img = Image.alpha_composite(
        img.convert("RGBA"),
        gradient
    )

    draw = ImageDraw.Draw(img)

    # -------------------------------------------------
    # D. TEXT CONTENT
    # -------------------------------------------------

    text_brand = "DURH FELLOWSHIP"

    text_title = "ቅድስና"

    text_subtitle = "ለእግዚአብሔር"

    text_reference = "FROM EXODUS 28:36"

    text_english = "HOLINESS TO THE LORD"

    # -------------------------------------------------
    # E. FONT LOADING
    # -------------------------------------------------

    def load_font(path, size):

        if not os.path.exists(path):

            raise FileNotFoundError(
                f"Font file missing: {path}"
            )

        return ImageFont.truetype(
            path,
            size
        )

    font_brand = load_font(
        ENGLISH_FONT_PATH, 43
    )

    font_title = load_font(
        AMHARIC_FONT_PATH, 180
    )

    font_subtitle = load_font(
        AMHARIC_FONT_PATH, 100
    )

    font_reference = load_font(
        ENGLISH_FONT_PATH, 37
    )

    font_english = load_font(
        ENGLISH_FONT_PATH, 28
    )

    # -------------------------------------------------
    # F. CENTERED TEXT FUNCTION
    # -------------------------------------------------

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

    # -------------------------------------------------
    # G. FELLOWSHIP BRANDING
    # -------------------------------------------------

    centered_text(
        text_brand,
        720,
        font_brand,
        (255, 255, 255),
        2
    )

    # Decorative line
    draw.line(
        (350, 760, 730, 760),
        fill=(255, 215, 150),
        width=3
    )

    # -------------------------------------------------
    # H. MAIN AMHARIC TITLE
    # -------------------------------------------------

    centered_text(
        text_title,
        865,
        font_title,
        (255, 255, 255),
        4
    )

    # -------------------------------------------------
    # I. AMHARIC SUBTITLE
    # -------------------------------------------------

    centered_text(
        text_subtitle,
        1020,
        font_subtitle,
        (255, 220, 140),
        3
    )

    # -------------------------------------------------
    # J. DECORATIVE SEPARATOR
    # -------------------------------------------------

    draw.line(
        (300, 1110, 780, 1110),
        fill=(255, 220, 140),
        width=3
    )

    # -------------------------------------------------
    # K. BIBLE REFERENCE
    # -------------------------------------------------

    centered_text(
        text_reference,
        1160,
        font_reference,
        (255, 255, 255),
        1
    )

    # -------------------------------------------------
    # L. ENGLISH TRANSLATION
    # -------------------------------------------------

    centered_text(
        text_english,
        1215,
        font_english,
        (255, 255, 255),
        1
    )

    # -------------------------------------------------
    # M. EXPORT FINAL POSTER
    # -------------------------------------------------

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
# 4. START COMMAND
# =====================================================

async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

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
# 5. PHOTO PROCESSING
# =====================================================

async def handle_photo(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    msg = update.message

    try:

        # Get highest-resolution photo
        photo = msg.photo[-1]

        # Download photograph
        telegram_file = await photo.get_file()

        image_data = await telegram_file.download_as_bytearray()

        # Inform user
        status = await msg.reply_text(
            "⏳ Creating your DURH Fellowship poster..."
        )

        # Generate poster
        result = add_text_to_image(
            bytes(image_data)
        )

        # Send final poster
        await msg.reply_photo(
            photo=result,
            caption=(
                "🙏 ቅድስና ለእግዚአብሔር\n\n"
                "📖 Exodus 28:36\n"
                "✝️ DURH Fellowship\n\n"
                "HOLINESS TO THE LORD"
            )
        )

        # Remove processing message
        await status.delete()

        logger.info(
            "Poster successfully created and sent."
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
# 6. HANDLE NON-PHOTO MESSAGES
# =====================================================

async def handle_other_messages(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    await update.message.reply_text(
        "📸 Please upload a photograph to create "
        "your DURH Fellowship poster.\n\n"
        "🙏 HOLINESS TO THE LORD"
    )


# =====================================================
# 7. MAIN BOT APPLICATION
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

    # Create Telegram application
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

    # Start webhook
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
# 8. RUN BOT
# =====================================================

if __name__ == "__main__":

    main()

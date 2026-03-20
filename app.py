from flask import Flask, request, jsonify
from PIL import Image, ImageDraw, ImageFont
import numpy as np
import imageio
import requests
import os
import uuid
import io

app = Flask(__name__)

# ── CONFIG ──────────────────────────────────────────────
FONT_BOLD  = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
FPS        = 30
W, H       = 1080, 1920
OUTPUT_DIR = "/tmp/videos"
os.makedirs(OUTPUT_DIR, exist_ok=True)
# ────────────────────────────────────────────────────────

def ease_out(t):    return 1 - (1 - t) ** 3
def ease_in_out(t): return t * t * (3 - 2 * t)

def download_image(url):
    """Télécharge une image depuis une URL."""
    r = requests.get(url, timeout=15)
    r.raise_for_status()
    img = Image.open(io.BytesIO(r.content)).convert("RGB")
    return img

def load_product(img):
    """Redimensionne l'image + crop label couleur en haut."""
    crop_top = int(img.height * 0.08)
    img = img.crop((0, crop_top, img.width, img.height))
    max_w = W - 40
    max_h = int(H * 0.64)
    ratio = min(max_w / img.width, max_h / img.height)
    nw, nh = int(img.width * ratio), int(img.height * ratio)
    return img.resize((nw, nh), Image.LANCZOS), nw, nh

def shadow_text(draw, text, x, y, font, color=(255,255,255)):
    for dx, dy in [(3,3),(-3,3),(3,-3),(-3,-3)]:
        draw.text((x+dx, y+dy), text, font=font, fill=(0,0,0))
    draw.text((x, y), text, font=font, fill=color)

def cx(text, font, draw):
    bb = draw.textbbox((0,0), text, font=font)
    return (W - (bb[2]-bb[0])) // 2

def draw_bottom_line(frame, ph, img_y, font_bt):
    draw = ImageDraw.Draw(frame)
    try:
        emoji_font = ImageFont.truetype(FONT_EMOJI, 109)
    except:
        emoji_font = font_bt

    text_part = "Fast Shipping • Worldwide Delivery "
    emoji     = "🌍"

    tb = draw.textbbox((0,0), text_part, font=font_bt)
    text_w = tb[2] - tb[0]
    eb = draw.textbbox((0,0), emoji, font=emoji_font)
    emoji_w = eb[2] - eb[0]
    total_w = text_w + emoji_w
    start_x = (W - total_w) // 2
    bottom_y = img_y + ph + 30

    for dx, dy in [(2,2),(-2,2),(2,-2),(-2,-2)]:
        draw.text((start_x+dx, bottom_y+dy), text_part, font=font_bt, fill=(0,0,0))
    draw.text((start_x, bottom_y), text_part, font=font_bt, fill=(255,255,255))

    text_h  = tb[3] - tb[1]
    emoji_h = eb[3] - eb[1]
    ey = bottom_y + (text_h - emoji_h) // 2 - 8
    draw.text((start_x + text_w, ey), emoji, font=emoji_font, embedded_color=True)

def make_base_frame(product_img, pw, ph, shop_url, zoom=1.0):
    frame = Image.new("RGB", (W, H), (0, 0, 0))
    draw  = ImageDraw.Draw(frame)

    try:
        font_sm = ImageFont.truetype(FONT_BOLD, 50)
        font_lg = ImageFont.truetype(FONT_BOLD, 66)
        font_bt = ImageFont.truetype(FONT_BOLD, 46)
    except:
        font_sm = font_lg = font_bt = ImageFont.load_default()

    # Texte haut
    shadow_text(draw, "Shop now at", cx("Shop now at", font_sm, draw), 55,  font_sm)
    shadow_text(draw, shop_url,      cx(shop_url,      font_lg, draw), 112, font_lg)

    # Image centrée verticalement
    bas_reserve = 120
    zone_top    = 220
    zone_bot    = H - bas_reserve
    zone_h      = zone_bot - zone_top
    img_y       = zone_top + (zone_h - ph) // 2

    zw, zh = int(pw * zoom), int(ph * zoom)
    zoomed = product_img.resize((zw, zh), Image.BILINEAR)
    cx_c   = (zw - pw) // 2
    cy_c   = (zh - ph) // 2
    zoomed = zoomed.crop((cx_c, cy_c, cx_c + pw, cy_c + ph))
    frame.paste(zoomed, ((W - pw) // 2, img_y))

    # Texte bas
    draw_bottom_line(frame, ph, img_y, font_bt)

    return frame, img_y

def generate_video(image_urls, shop_url, output_path):
    """Génère la vidéo TikTok à partir des URLs d'images."""

    # Télécharger la première image (principale)
    raw_img = download_image(image_urls[0])
    product_img, pw, ph = load_product(raw_img)

    INTRO = int(FPS * 0.8)
    ZOOM  = int(FPS * 3.5)
    HOLD  = int(FPS * 2.0)
    OUTRO = int(FPS * 0.7)
    total = INTRO + ZOOM + HOLD + OUTRO

    writer = imageio.get_writer(
        output_path, fps=FPS, codec='libx264', quality=9,
        output_params=['-pix_fmt', 'yuv420p']
    )

    for f in range(total):
        # PHASE 1 : Flash + slide in
        if f < INTRO:
            p = f / INTRO
            if p < 0.25:
                flash = 1.0 - (p / 0.25)
                base, _ = make_base_frame(product_img, pw, ph, shop_url, 1.0)
                white   = Image.new("RGB", (W, H), (255,255,255))
                frame   = Image.blend(base, white, flash * 0.9)
            else:
                slide  = ease_out((p - 0.25) / 0.75)
                offset = int((1.0 - slide) * int(H * 0.30))
                frame  = Image.new("RGB", (W, H), (0,0,0))
                base, _ = make_base_frame(product_img, pw, ph, shop_url, 1.0)
                frame.paste(base.crop((0, 0, W, H - offset)), (0, offset))

        # PHASE 2 : Zoom Ken Burns
        elif f < INTRO + ZOOM:
            p    = (f - INTRO) / ZOOM
            zoom = 1.0 + 0.08 * ease_in_out(p)
            frame, _ = make_base_frame(product_img, pw, ph, shop_url, zoom)

        # PHASE 3 : Hold
        elif f < INTRO + ZOOM + HOLD:
            frame, _ = make_base_frame(product_img, pw, ph, shop_url, 1.08)

        # PHASE 4 : Fade out
        else:
            p     = (f - INTRO - ZOOM - HOLD) / OUTRO
            base, _ = make_base_frame(product_img, pw, ph, shop_url, 1.08)
            black = Image.new("RGB", (W, H), (0,0,0))
            frame = Image.blend(base, black, ease_in_out(p))

        writer.append_data(np.array(frame))

    writer.close()


# ── ROUTES ──────────────────────────────────────────────

@app.route('/health', methods=['GET'])
def health():
    return jsonify({"status": "ok", "service": "TikTok Video Generator"})

@app.route('/generate-video', methods=['POST'])
def generate_video_route():
    try:
        data       = request.get_json()
        image_urls = data.get('image_urls', [])
        shop_url   = data.get('shop_url', 'TheMemeMania.etsy.com')
        listing_id = data.get('listing_id', str(uuid.uuid4()))

        if not image_urls:
            return jsonify({"error": "image_urls is required"}), 400

        # Générer la vidéo
        filename    = f"{listing_id}_{uuid.uuid4().hex[:8]}.mp4"
        output_path = os.path.join(OUTPUT_DIR, filename)

        generate_video(image_urls, shop_url, output_path)

        # Retourner l'URL publique du fichier
        base_url  = os.environ.get('BASE_URL', request.host_url.rstrip('/'))
        video_url = f"{base_url}/video/{filename}"

        return jsonify({
            "success": True,
            "video_url": video_url,
            "listing_id": listing_id,
            "filename": filename
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/video/<filename>', methods=['GET'])
def serve_video(filename):
    from flask import send_file
    path = os.path.join(OUTPUT_DIR, filename)
    if not os.path.exists(path):
        return jsonify({"error": "Video not found"}), 404
    return send_file(path, mimetype='video/mp4')

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)

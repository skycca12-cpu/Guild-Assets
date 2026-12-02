from pathlib import Path

from PIL import Image, ImageDraw

art = Path(__file__).resolve().parent / "art"
nearest = Image.Resampling.NEAREST
master = Image.open(art / "04-front-192x80.png")
high = master.crop((0, 5, 192, 80)).resize((96, 32), nearest)
low = high.resize((48, 16), nearest)
for size, board in [(48, low), (96, high)]:
    board.save(art / f"layout-{board.width}x{board.height}.png")
    stored = board.resize((size, size), nearest)
    assert stored.resize(board.size, nearest).tobytes() == board.tobytes()
    stored.save(art / f"{'06' if size == 48 else '07'}-game-{size}x{size}.png")

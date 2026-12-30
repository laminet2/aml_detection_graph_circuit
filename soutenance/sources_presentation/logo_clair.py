import sys
from PIL import Image
im = Image.open(sys.argv[1]).convert("RGBA")
bg = im.getpixel((2, 2))
print("fond", bg, im.size)
px = im.load()
W, H = im.size
for y in range(H):
    for x in range(W):
        r, g, b, a = px[x, y]
        d = abs(r-bg[0]) + abs(g-bg[1]) + abs(b-bg[2])
        if d < 60:
            px[x, y] = (r, g, b, int(255 * d / 60))
im = im.crop((0, 0, W, H-5)).resize((W*3, (H-5)*3), Image.LANCZOS)
im.save(sys.argv[2])

import json
w = json.load(open("reels/49/_build/words.json"))["words"]
print(" ".join(f"{x['w']}@{x['s']:.2f}" for x in w))
t = json.load(open("reels/49/_build/timing.json"))
print(t["caption_band_px"], t["title_band_px"], t["title_until_s"])

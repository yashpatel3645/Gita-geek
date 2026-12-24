"""Create background scenes with Google's image model (about 3p each). Run from the Make art workflow."""
import base64, json, os, urllib.error, urllib.request

STYLE = (" Vertical 9:16 devotional digital painting, highly detailed, cinematic golden light, rich colours. Shri Krishna has "
         "blue skin, a peacock feather crown, yellow dhoti and flower garland, with a kind face. Faces and main figures in the "
         "upper two thirds, calm uncluttered lower third. Correct hands with five fingers. Absolutely no text, letters, "
         "symbols of writing, borders, logos or watermarks.")
SCENES = {
    "01_portrait": "Close portrait of Shri Krishna smiling gently, sunrise sky behind him.",
    "02_flute": "Shri Krishna playing the flute under a kadamba tree beside the Yamuna river at dusk.",
    "03_chariot": "Shri Krishna driving Arjuna's chariot with four white horses across the battlefield of Kurukshetra.",
    "04_teaching": "Shri Krishna standing, raising one hand in blessing as he teaches Arjuna, who kneels with folded hands.",
    "05_arjuna_grief": "Arjuna sitting troubled in his chariot, his bow lowered, while Shri Krishna looks at him with compassion.",
    "06_arjuna_rises": "Arjuna standing tall and drawing his Gandiva bow with fresh courage, Shri Krishna beside him.",
    "07_storm": "Shri Krishna standing calm and serene while a dramatic dark storm and lightning swirl around.",
    "08_vishvarupa": "Majestic radiant cosmic form of Shri Krishna filling the starry sky, small Arjuna bowing below.",
}
os.makedirs("art/scenes", exist_ok=True)


def find(node):
    if isinstance(node, dict):
        if node.get("type") == "image" and node.get("data"):
            return node["data"]
        node = list(node.values())
    if isinstance(node, list):
        for child in node:
            found = find(child)
            if found:
                return found


for name, scene in SCENES.items():
    path = f"art/scenes/{name}.jpg"
    if os.path.exists(path):
        continue
    body = {"model": "gemini-nano-banana-2.1", "input": scene + STYLE,
            "response_format": {"type": "image", "mime_type": "image/jpeg", "aspect_ratio": "9:16", "image_size": "1K"}}
    req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/interactions", json.dumps(body).encode(),
                                 {"x-goog-api-key": os.environ["GEMINI_API_KEY"], "Content-Type": "application/json"})
    try:
        data = find(json.load(urllib.request.urlopen(req, timeout=300)))
    except urllib.error.HTTPError as e:
        raise SystemExit(f"Image request failed ({e.code}): {e.read().decode(errors='replace')[:500]}")
    if not data:
        print(f"No image returned for {name}", flush=True)
        continue
    open(path, "wb").write(base64.b64decode(data))
    print(f"Saved {path}", flush=True)

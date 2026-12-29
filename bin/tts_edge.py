"""Run: uv run --with edge-tts python tts_edge.py '<json [{"text","out"}]>' <voice> <rate>
Writes each mp3 and prints JSON [{"out", "words": [[start_s, end_s, word], ...]}]."""
import asyncio, json, sys
import edge_tts


async def one(text, out, voice, rate):
    words = []
    with open(out, "wb") as f:
        async for ch in edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary").stream():
            if ch["type"] == "audio":
                f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                s = ch["offset"] / 1e7
                words.append([round(s, 3), round(s + ch["duration"] / 1e7, 3), ch["text"]])
    return {"out": out, "words": words}


async def main():
    jobs, voice, rate = json.loads(sys.argv[1]), sys.argv[2], sys.argv[3]
    res = await asyncio.gather(*(one(j["text"], j["out"], voice, rate) for j in jobs))
    print(json.dumps(res))

asyncio.run(main())

import asyncio
import httpx
import time
import json

BASE_URL = "https://www.auto-doc.fr"

HEADERS_BROWSER = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/143.0.0.0 Safari/537.36",
    "Accept-Language": "fr-FR,fr;q=0.9",
}


async def init_session(client: httpx.AsyncClient) -> bool:
    """
    Creates a trusted session and fetches XSRF token.
    Returns True if XSRF token exists.
    """

    # STEP 1 — Homepage (Cloudflare trust)
    await client.get(
        BASE_URL,
        headers={
            **HEADERS_BROWSER,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Upgrade-Insecure-Requests": "1",
            "Referer": "https://www.google.com/",
        },
    )

    await asyncio.sleep(1)

    # STEP 2 — Genesys (sets XSRF-TOKEN)
    t = int(time.time() * 1000)
    await client.get(
        f"{BASE_URL}/ajax/genesys/personal-data-info?t={t}",
        headers={
            **HEADERS_BROWSER,
            "Accept": "*/*",
            "X-Requested-With": "XMLHttpRequest",
            "Referer": BASE_URL,
        },
    )

    xsrf = client.cookies.get("XSRF-TOKEN")
    return bool(xsrf)


async def resolve_plate(client: httpx.AsyncClient, plate: str) -> dict:
    xsrf = client.cookies.get("XSRF-TOKEN")
    if not xsrf:
        raise RuntimeError("Missing XSRF token")

    response = await client.post(
        f"{BASE_URL}/ajax/selector/vehicle/search-number",
        headers={
            **HEADERS_BROWSER,
            "Accept": "*/*",
            "X-Requested-With": "XMLHttpRequest",
            "X-XSRF-TOKEN": xsrf,
            "Referer": BASE_URL,
        },
        data={"kba[]": plate},
        timeout=20,
    )

    response.raise_for_status()
    return response.json()


async def main():

    plates = [
        "AA-001-DS",
        "AA-001-DT",
        "AA-001-DU",
    ]

    async with httpx.AsyncClient(
        follow_redirects=True,
        timeout=30,
        http2=True,  # VERY IMPORTANT
    ) as client:

        # Retry session init (Cloudflare can be flaky)
        for attempt in range(3):
            ok = await init_session(client)
            if ok:
                break
            print("⚠️ XSRF not issued, retrying session...")
            await asyncio.sleep(2)

        if not client.cookies.get("XSRF-TOKEN"):
            print("❌ FAILED: Cloudflare did not issue XSRF token")
            print("Cookies:", client.cookies)
            return

        print("✅ XSRF token obtained")

        for plate in plates:
            try:
                data = await resolve_plate(client, plate)
                print(f"\n✅ {plate}")
                print(json.dumps(data, indent=2, ensure_ascii=False))

                await asyncio.sleep(3)  # DO NOT REMOVE

            except Exception as e:
                print(f"\n❌ {plate} failed:", e)
                break


if __name__ == "__main__":
    asyncio.run(main())

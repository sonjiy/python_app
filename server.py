
import os
import httpx

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

app = FastAPI(title="Music API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://legendary-caramel-459c46.netlify.app"
    ],
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["*"],
)

YOUTUBE_API_KEY = os.getenv("AIzaSyAVj80ImggzDSwUhSHLX15IhpHnToGbOzc")

YOUTUBE_SEARCH_URL = (
    "https://www.googleapis.com/youtube/v3/search"
)


@app.get("/")
async def home():
    return {
        "app": "Duu Music API",
        "status": "running",
        "youtube_api": "configured" if YOUTUBE_API_KEY else "missing_api_key"
    }


@app.get("/api/youtube-search")
async def youtube_search(
    q: str = Query(..., min_length=1, max_length=150),
    max_results: int = Query(10, ge=1, le=25)
):
    if not YOUTUBE_API_KEY:
        raise HTTPException(
            status_code=500,
            detail="YouTube API key тохируулаагүй байна."
        )

    params = {
        "part": "snippet",
        "q": q,
        "type": "video",
        "videoCategoryId": "10",
        "maxResults": max_results,
        "key": YOUTUBE_API_KEY
    }

    try:
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.get(
                YOUTUBE_SEARCH_URL,
                params=params
            )

        if response.status_code != 200:
            error_data = response.json()
            message = (
                error_data.get("error", {})
                .get("message", "YouTube API error")
            )
            raise HTTPException(
                status_code=response.status_code,
                detail=message
            )

        data = response.json()

        results = []

        for item in data.get("items", []):
            video_id = item.get("id", {}).get("videoId")
            snippet = item.get("snippet", {})

            if not video_id:
                continue

            thumbnails = snippet.get("thumbnails", {})

            thumbnail = (
                thumbnails.get("high", {}).get("url")
                or thumbnails.get("medium", {}).get("url")
                or thumbnails.get("default", {}).get("url")
            )

            results.append({
                "videoId": video_id,
                "title": snippet.get("title"),
                "channel": snippet.get("channelTitle"),
                "description": snippet.get("description"),
                "thumbnail": thumbnail,
                "url": f"https://www.youtube.com/watch?v={video_id}"
            })

        return {
            "success": True,
            "total": len(results),
            "results": results
        }

    except httpx.TimeoutException:
        raise HTTPException(
            status_code=504,
            detail="YouTube API хариу өгөх хугацаа хэтэрлээ."
        )

    except httpx.RequestError:
        raise HTTPException(
            status_code=502,
            detail="YouTube сервертэй холбогдож чадсангүй."
        )


@app.get("/health")
async def health():
    return {"status": "ok"}

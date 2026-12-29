"""Part 7. Collects public YouTube data with the official Data API v3, scores sentiment, keeps dated snapshots.
export YOUTUBE_API_KEY=...   python src/api/youtube_collect.py --query "Peshawar BRT" --videos 10 --comments 100"""
import argparse, os, sys
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[2]; OUT = ROOT / "data/raw/external_api"

def label(p): return "positive" if p > .05 else "negative" if p < -.05 else "neutral"
def score(df):
    from textblob import TextBlob
    s = df.text.fillna("").map(lambda t: TextBlob(t).sentiment); return df.assign(polarity=[x.polarity for x in s], subjectivity=[x.subjectivity for x in s], sentiment=[label(x.polarity) for x in s])
def parse_comments(items): return [dict(comment_id=i["id"], video_id=(c := i["snippet"]["topLevelComment"]["snippet"])["videoId"], published=c["publishedAt"], likes=c["likeCount"], text=c["textDisplay"]) for i in items]   # author names are not stored
def label_sheet(df, n=25): return df.sample(min(n, len(df)), random_state=7)[["comment_id", "text"]].assign(manual_label="")
def agreement(sheet, scored):
    m = sheet[sheet.manual_label.isin(["positive", "neutral", "negative"])].merge(scored[["comment_id", "sentiment"]], on="comment_id")
    if len(m) < 20: raise ValueError(f"Label at least 20 comments first ({len(m)} done).")
    return (m.manual_label == m.sentiment).mean(), pd.crosstab(m.manual_label, m.sentiment)

def main():
    a = argparse.ArgumentParser(); a.add_argument("--query", default="Peshawar BRT"); a.add_argument("--videos", type=int, default=10); a.add_argument("--comments", type=int, default=100); a.add_argument("--evaluate", help="path to a completed label sheet"); a = a.parse_args()
    if a.evaluate: acc, t = agreement(pd.read_csv(a.evaluate), pd.concat(map(pd.read_csv, OUT.glob("comments_*.csv")))); print(f"agreement {acc:.1%}\n{t}"); return
    if not (key := os.environ.get("YOUTUBE_API_KEY")): sys.exit("YOUTUBE_API_KEY is not set. Create a key in Google Cloud Console with YouTube Data API v3 enabled.")
    from googleapiclient.discovery import build; from googleapiclient.errors import HttpError
    yt = build("youtube", "v3", developerKey=key); OUT.mkdir(parents=True, exist_ok=True); stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    ids = [i["id"]["videoId"] for i in yt.search().list(q=a.query, type="video", part="id", maxResults=min(a.videos, 50)).execute()["items"]]
    vs = yt.videos().list(id=",".join(ids), part="snippet,statistics").execute()["items"]
    V = pd.DataFrame([dict(video_id=v["id"], channel_id=v["snippet"]["channelId"], channel=v["snippet"]["channelTitle"], title=v["snippet"]["title"], published=v["snippet"]["publishedAt"], **{k: int(v["statistics"].get(k, 0)) for k in ("viewCount", "likeCount", "commentCount")}) for v in vs])
    ch = yt.channels().list(id=",".join(V.channel_id.unique()[:50]), part="snippet,statistics").execute()["items"]; pd.DataFrame([dict(channel_id=c["id"], channel=c["snippet"]["title"], **{k: int(c["statistics"].get(k, 0)) for k in ("subscriberCount", "viewCount", "videoCount")}) for c in ch]).to_csv(OUT / f"channels_{stamp}.csv", index=False)
    rows = []
    for v in ids:
        try:
            r = yt.commentThreads().list(videoId=v, part="snippet", maxResults=100, textFormat="plainText"); got = 0
            while r is not None and got < a.comments: x = r.execute(); rows += parse_comments(x["items"]); got += len(x["items"]); r = yt.commentThreads().list_next(r, x)
        except HttpError as e: print(f"{v}: comments unavailable ({e.resp.status})")
    V.to_csv(OUT / f"videos_{stamp}.csv", index=False)
    if not rows: sys.exit("No comments returned.")
    C = score(pd.DataFrame(rows).drop_duplicates("comment_id")); C.to_csv(OUT / f"comments_{stamp}.csv", index=False); label_sheet(C).to_csv(OUT / "manual_labels_TODO.csv", index=False)
    snap = C.sentiment.value_counts().rename_axis("sentiment").reset_index(name="comments").assign(snapshot=stamp); f = OUT / "sentiment_snapshots.csv"; snap.to_csv(f, mode="a", header=not f.exists(), index=False); print(snap)
if __name__ == "__main__": main()

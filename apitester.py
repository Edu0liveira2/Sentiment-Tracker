import requests
import pandas as pd
import time

def fetch_posts(subreddit, limit=10, pages=1, sort="new", delay=1.0):
    headers = {"User-Agent": "Mozilla/5.0 (by u/seu_usuario)"}
    posts = []
    after = None

    for _ in range(pages):
        url = f"https://www.reddit.com/r/{subreddit}/{sort}.json"
        params = {"limit": limit}
        if after:
            params["after"] = after

        r = requests.get(url, headers=headers, params=params, timeout=15)
        if r.status_code != 200:
            print(f"Erro {r.status_code} na requisição")
            break

        data = r.json()
        for child in data.get("data", {}).get("children", []):
            d = child["data"]
            posts.append({
                "id": d.get("id"),
                "title": d.get("title"),
                "selftext": d.get("selftext", "")
            })

        after = data.get("data", {}).get("after")
        if not after:
            break
        time.sleep(delay)

    return posts


def fetch_comments(subreddit, post_id, delay=0.8):
    headers = {"User-Agent": "Mozilla/5.0 (by u/seu_usuario)"}
    url = f"https://www.reddit.com/r/{subreddit}/comments/{post_id}.json"
    r = requests.get(url, headers=headers, timeout=15)
    if r.status_code != 200:
        return []

    try:
        data = r.json()
    except Exception:
        return []

    comments = []

    def parse_comment_tree(tree):
        for item in tree:
            if item.get("kind") == "t1":
                cdata = item.get("data", {})
                comments.append(cdata.get("body", ""))
                replies = cdata.get("replies")
                if isinstance(replies, dict):
                    parse_comment_tree(replies.get("data", {}).get("children", []))

    if isinstance(data, list) and len(data) > 1:
        comment_tree = data[1].get("data", {}).get("children", [])
        parse_comment_tree(comment_tree)

    time.sleep(delay)
    return comments


def save_posts_with_comments(subreddit, posts, filename):
    rows = []
    total_comments = 0

    for post in posts:
        comments = fetch_comments(subreddit, post["id"])
        total_comments += len(comments)

        all_comments = " ||| ".join(comments) if comments else ""
        rows.append({
            "post": f'{post["title"]} {post["selftext"]}',
            "comments": all_comments
        })

    df = pd.DataFrame(rows, columns=["post", "comments"])
    df.to_csv(filename, index=False, encoding="utf-8")
    print(f"✅ CSV salvo: {filename} ({len(df)} posts, {total_comments} comentários)")


if __name__ == "__main__":
    subreddit_name = input("Digite o nome do subreddit: ").strip()
    posts_data = fetch_posts(subreddit_name, limit=10, pages=2, sort="new")  # exemplo: 20 posts
    save_posts_with_comments(subreddit_name, posts_data, f"dados.csv")

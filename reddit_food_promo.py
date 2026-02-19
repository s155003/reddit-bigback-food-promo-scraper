import praw
import re
import json
import os
from datetime import datetime, timezone
from collections import defaultdict
import time

CLIENT_ID     = "YOUR_CLIENT_ID"
CLIENT_SECRET = "YOUR_CLIENT_SECRET"
USER_AGENT    = "FoodPromoScraper/1.0 by YourUsername"

SUBREDDITS = [
    "deals", "coupons", "frugal", "fastfood", "doordash",
    "ubereats", "grubhub", "chipotle", "dominos", "pizzahut",
    "starbucks", "McDonalds", "tacobell", "wendys", "subway",
    "couponscom", "foodhacks", "GasBuddy", "beermoney",
]

FOOD_BRANDS = [
    "doordash", "uber eats", "ubereats", "grubhub", "instacart",
    "chipotle", "dominos", "pizza hut", "mcdonalds", "taco bell",
    "wendys", "subway", "chick-fil-a", "chickfila", "popeyes",
    "burger king", "five guys", "panda express", "starbucks",
    "dunkin", "krispy kreme", "papa johns", "little caesars",
    "sonic", "dairy queen", "dq", "jimmy johns", "jersey mikes",
    "firehouse subs", "potbelly", "wingstop", "buffalo wild wings",
    "applebees", "olive garden", "red lobster", "panera", "sweetgreen",
    "shake shack", "in-n-out", "whataburger", "cook out", "zaxbys",
    "raising canes", "culvers", "hardees", "carl's jr", "jack in the box",
]

CODE_PATTERNS = [
    r'\b[A-Z0-9]{4,20}\b',
    r'code[:\s]+([A-Z0-9]{4,20})',
    r'promo[:\s]+([A-Z0-9]{4,20})',
    r'coupon[:\s]+([A-Z0-9]{4,20})',
    r'use[:\s]+([A-Z0-9]{4,20})',
    r'discount[:\s]+([A-Z0-9]{4,20})',
    r'\[([A-Z0-9]{4,20})\]',
]

EXCLUDE_WORDS = {
    "EDIT", "UPDATE", "TLDR", "FWIW", "IIRC", "IMHO", "AFAIK",
    "YMMV", "YOLO", "NSFW", "AFAICT", "IIUC", "AFAIK", "IMO",
    "USA", "PSA", "FYI", "ETA", "FAQ", "URL", "HTTP", "HTTPS",
    "LMAO", "LMFAO", "ROFL", "OMFG", "WTAF", "OMFG", "IDK",
    "ASAP", "RSVP", "DIY", "ETC", "IRL", "DM", "PM", "OP",
    "OC", "TIL", "AMA", "CMV", "ELI5", "TIFU", "DAE", "LPT",
}

DISCOUNT_PATTERNS = [
    r'\$\d+(?:\.\d{2})?\s*off',
    r'\d+%\s*off',
    r'free\s+\w+',
    r'bogo',
    r'buy\s+one\s+get\s+one',
    r'half\s+off',
    r'50%\s+off',
    r'\$\d+(?:\.\d{2})?\s*discount',
    r'save\s+\$\d+',
    r'first\s+order',
    r'new\s+user',
    r'signup\s+bonus',
]


def init_reddit():
    return praw.Reddit(
        client_id=CLIENT_ID,
        client_secret=CLIENT_SECRET,
        user_agent=USER_AGENT,
    )


def extract_codes(text):
    codes = set()
    text_upper = text.upper()
    for pattern in CODE_PATTERNS:
        matches = re.findall(pattern, text_upper, re.IGNORECASE)
        for match in matches:
            if isinstance(match, tuple):
                match = match[0]
            code = match.strip().upper()
            if (len(code) >= 4 and
                code not in EXCLUDE_WORDS and
                not code.isdigit() and
                not re.match(r'^https?', code, re.IGNORECASE)):
                codes.add(code)
    return codes


def extract_discount(text):
    text_lower = text.lower()
    for pattern in DISCOUNT_PATTERNS:
        match = re.search(pattern, text_lower)
        if match:
            return match.group(0).strip()
    return None


def detect_brand(text):
    text_lower = text.lower()
    found = []
    for brand in FOOD_BRANDS:
        if brand in text_lower:
            found.append(brand.title())
    return found if found else ["General"]


def is_food_related(text):
    text_lower = text.lower()
    food_keywords = [
        "food", "eat", "restaurant", "delivery", "pizza", "burger",
        "order", "meal", "dinner", "lunch", "breakfast", "coffee",
        "drink", "dessert", "snack", "promo", "deal", "discount",
        "coupon", "code", "off", "free", "save", "offer",
    ] + FOOD_BRANDS
    return any(kw in text_lower for kw in food_keywords)


def score_post(post, codes):
    score = 0
    score += min(post.score, 500) / 10
    score += len(codes) * 15
    age_hours = (datetime.now(timezone.utc) - datetime.fromtimestamp(post.created_utc, timezone.utc)).total_seconds() / 3600
    if age_hours < 24:
        score += 30
    elif age_hours < 72:
        score += 15
    elif age_hours < 168:
        score += 5
    score += min(post.num_comments, 50)
    if post.upvote_ratio and post.upvote_ratio > 0.9:
        score += 20
    return round(score, 1)


def scrape_subreddit(reddit, subreddit_name, limit=50, sort="hot"):
    results = []
    try:
        sub = reddit.subreddit(subreddit_name)
        if sort == "hot":
            posts = sub.hot(limit=limit)
        elif sort == "new":
            posts = sub.new(limit=limit)
        else:
            posts = sub.top(time_filter="week", limit=limit)

        for post in posts:
            text = f"{post.title} {post.selftext}"
            if not is_food_related(text):
                continue
            codes    = extract_codes(text)
            discount = extract_discount(text)
            brands   = detect_brand(text)
            if not codes and not discount:
                continue
            age_hours = (datetime.now(timezone.utc) - datetime.fromtimestamp(post.created_utc, timezone.utc)).total_seconds() / 3600
            results.append({
                "title":      post.title,
                "subreddit":  subreddit_name,
                "codes":      list(codes),
                "discount":   discount,
                "brands":     brands,
                "score":      post.score,
                "comments":   post.num_comments,
                "upvote_ratio": round(post.upvote_ratio or 0, 2),
                "url":        f"https://reddit.com{post.permalink}",
                "age_hours":  round(age_hours, 1),
                "relevance":  score_post(post, codes),
                "posted_at":  datetime.fromtimestamp(post.created_utc).strftime("%Y-%m-%d %H:%M"),
            })

    except Exception as e:
        print(f"  Error scraping r/{subreddit_name}: {e}")

    return results


def deduplicate(results):
    seen_codes = defaultdict(list)
    seen_urls  = set()
    unique     = []

    for r in results:
        if r["url"] in seen_urls:
            continue
        seen_urls.add(r["url"])
        for code in r["codes"]:
            seen_codes[code].append(r)
        unique.append(r)

    return unique, seen_codes


def print_results(results, code_map):
    print("\n" + "="*70)
    print(f"  REDDIT FOOD PROMO CODE SCANNER")
    print(f"  {datetime.now().strftime('%B %d, %Y  %H:%M:%S')}")
    print("="*70)
    print(f"\n  Found {len(results)} posts with {len(code_map)} unique codes\n")

    sorted_results = sorted(results, key=lambda x: x["relevance"], reverse=True)

    print("-"*70)
    print(f"  {'TITLE':<38} {'BRANDS':<18} {'CODES'}")
    print("-"*70)

    for r in sorted_results[:25]:
        title    = r["title"][:36] + ".." if len(r["title"]) > 36 else r["title"]
        brands   = ", ".join(r["brands"][:2])[:16]
        codes    = ", ".join(r["codes"][:3]) if r["codes"] else r["discount"] or "—"
        age      = f"{r['age_hours']:.0f}h ago"
        print(f"  {title:<38} {brands:<18} {codes}")
        print(f"  {'':38} Score:{r['score']:>5}  {age:>8}  {r['url']}")
        print()

    if code_map:
        print("="*70)
        print("  UNIQUE PROMO CODES FOUND")
        print("="*70)
        sorted_codes = sorted(code_map.items(), key=lambda x: max(p["relevance"] for p in x[1]), reverse=True)
        for code, posts in sorted_codes[:30]:
            best     = max(posts, key=lambda p: p["relevance"])
            brands   = ", ".join(set(b for p in posts for b in p["brands"]))[:30]
            discount = best.get("discount") or ""
            print(f"\n  CODE: {code}")
            print(f"  Brand(s): {brands}")
            if discount:
                print(f"  Discount: {discount}")
            print(f"  Seen in {len(posts)} post(s)  |  Best relevance score: {best['relevance']}")
            print(f"  Source: {best['url']}")


def save_results(results, code_map, filename="food_promo_codes.json"):
    output = {
        "scraped_at": datetime.now().isoformat(),
        "total_posts": len(results),
        "total_codes": len(code_map),
        "posts": sorted(results, key=lambda x: x["relevance"], reverse=True),
        "codes": {
            code: {
                "seen_in":  len(posts),
                "brands":   list(set(b for p in posts for b in p["brands"])),
                "discount": next((p.get("discount") for p in posts if p.get("discount")), None),
                "best_url": max(posts, key=lambda p: p["relevance"])["url"],
                "best_score": max(p["relevance"] for p in posts),
            }
            for code, posts in code_map.items()
        },
    }
    with open(filename, "w") as f:
        json.dump(output, f, indent=2)
    print(f"\n  Results saved to {filename}")


def run_scraper(subreddits=None, limit=40, sorts=("hot", "new")):
    reddit  = init_reddit()
    all_results = []

    subs = subreddits or SUBREDDITS
    print(f"\nScanning {len(subs)} subreddits...")

    for sub in subs:
        for sort in sorts:
            print(f"  r/{sub} [{sort}]...")
            results = scrape_subreddit(reddit, sub, limit=limit, sort=sort)
            all_results.extend(results)
            time.sleep(0.5)

    unique, code_map = deduplicate(all_results)
    print_results(unique, code_map)
    save_results(unique, code_map)
    return unique, code_map


def search_brand(brand_name, limit=50):
    reddit  = init_reddit()
    results = []
    query   = f"{brand_name} promo code OR coupon OR discount"

    print(f"\nSearching Reddit for '{brand_name}' promo codes...")

    for sort in ["relevance", "new"]:
        try:
            for post in reddit.subreddit("all").search(query, sort=sort, limit=limit, time_filter="month"):
                text     = f"{post.title} {post.selftext}"
                codes    = extract_codes(text)
                discount = extract_discount(text)
                brands   = detect_brand(text)
                if not codes and not discount:
                    continue
                age_hours = (datetime.now(timezone.utc) - datetime.fromtimestamp(post.created_utc, timezone.utc)).total_seconds() / 3600
                results.append({
                    "title":    post.title,
                    "subreddit": post.subreddit.display_name,
                    "codes":    list(codes),
                    "discount": discount,
                    "brands":   brands,
                    "score":    post.score,
                    "comments": post.num_comments,
                    "url":      f"https://reddit.com{post.permalink}",
                    "age_hours": round(age_hours, 1),
                    "relevance": score_post(post, codes),
                    "posted_at": datetime.fromtimestamp(post.created_utc).strftime("%Y-%m-%d %H:%M"),
                })
            time.sleep(1)
        except Exception as e:
            print(f"  Search error: {e}")

    unique, code_map = deduplicate(results)
    print_results(unique, code_map)
    save_results(unique, code_map, filename=f"{brand_name.lower().replace(' ', '_')}_codes.json")
    return unique, code_map


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        brand = " ".join(sys.argv[1:])
        search_brand(brand)
    else:
        run_scraper()

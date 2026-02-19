Reddit Food Promo Code Scraper

A Python scraper that scans Reddit for food delivery and restaurant promo codes. It monitors 19 subreddits including r/deals, r/coupons, r/doordash, r/chipotle, and r/fastfood — extracting promo codes, discount amounts, and brand mentions from posts. Results are ranked by relevance, deduplicated, and saved to a JSON file. You can scan all subreddits at once or search Reddit-wide for a specific brand.

What It Does

Scans 19 food and deals subreddits simultaneously
Extracts promo codes using 7 regex patterns
Detects discount types — percentage off, dollar off, BOGO, free items, new user offers
Identifies which brand each code belongs to across 50 major food chains
Scores each post by upvotes, recency, comment count, and number of codes found
Deduplicates codes that appear across multiple posts
Supports targeted brand-specific searches across all of Reddit
Saves all results to a structured JSON file


Supported Brands
The scraper recognizes and tags codes for 50+ brands including:
DoorDash, Uber Eats, Grubhub, Instacart, Chipotle, Dominos, Pizza Hut, McDonald's, Taco Bell, Wendy's, Subway, Chick-fil-A, Popeyes, Burger King, Five Guys, Panda Express, Starbucks, Dunkin, Krispy Kreme, Papa Johns, Little Caesars, Sonic, Dairy Queen, Jimmy Johns, Jersey Mikes, Firehouse Subs, Wingstop, Buffalo Wild Wings, Applebee's, Olive Garden, Panera, Sweetgreen, Shake Shack, Whataburger, Raising Cane's, Culvers, and more.

Subreddits Monitored
r/deals          r/coupons        r/frugal
r/fastfood       r/doordash       r/ubereats
r/grubhub        r/chipotle       r/dominos
r/pizzahut       r/starbucks      r/McDonalds
r/tacobell       r/wendys         r/subway
r/couponscom     r/foodhacks      r/GasBuddy
r/beermoney

Setup
1. Install dependencies
bashpip install praw
2. Get Reddit API credentials
Reddit's API is free. Setup takes about 2 minutes:

Go to reddit.com/prefs/apps
Scroll to the bottom and click Create App
Select script as the app type
Enter any name and set redirect URI to http://localhost:8080
Click Create app
Your client_id is the string shown directly under your app name
Your client_secret is labeled secret

3. Add your credentials
Open reddit_food_promo.py and fill in the top three lines:
pythonCLIENT_ID     = "your_client_id_here"
CLIENT_SECRET = "your_client_secret_here"
USER_AGENT    = "FoodPromoScraper/1.0 by YourRedditUsername"

Usage
Scan all subreddits
bashpython reddit_food_promo.py
Scans all 19 subreddits across both hot and new sorted feeds.
Search for a specific brand
bashpython reddit_food_promo.py doordash
python reddit_food_promo.py chipotle
python reddit_food_promo.py starbucks
python reddit_food_promo.py "pizza hut"
Searches all of Reddit for recent posts matching the brand name with promo-related keywords.

Output
Terminal
Scanning 19 subreddits...
  r/deals [hot]...
  r/deals [new]...
  r/doordash [hot]...
  ...

======================================================================
  REDDIT FOOD PROMO CODE SCANNER
  February 19, 2026  14:32:10
======================================================================

  Found 47 posts with 23 unique codes

----------------------------------------------------------------------
  TITLE                                  BRANDS             CODES
----------------------------------------------------------------------
  DoorDash $5 off first 3 orders code    Doordash           SAVE5NOW
  Score:  842   2h ago   reddit.com/...

  Chipotle BOGO entree promo running      Chipotle           CHIPBOGO
  Score:  631   5h ago   reddit.com/...
  ...

======================================================================
  UNIQUE PROMO CODES FOUND
======================================================================

  CODE: SAVE5NOW
  Brand(s): Doordash
  Discount: $5 off
  Seen in 3 post(s)  |  Best relevance score: 94.2
  Source: reddit.com/r/deals/...
JSON file
Results are saved to food_promo_codes.json (or brandname_codes.json for brand searches):
json{
  "scraped_at": "2026-02-19T14:32:10",
  "total_posts": 47,
  "total_codes": 23,
  "posts": [...],
  "codes": {
    "SAVE5NOW": {
      "seen_in": 3,
      "brands": ["Doordash"],
      "discount": "$5 off",
      "best_url": "https://reddit.com/r/deals/...",
      "best_score": 94.2
    }
  }
}

Relevance Scoring
Each post is scored out of ~100 based on:
SignalPointsReddit upvotesUp to 50 ptsNumber of codes found15 pts per codePosted within 24 hours+30 ptsPosted within 72 hours+15 ptsPosted within 7 days+5 ptsHigh upvote ratio (>90%)+20 ptsComment countUp to 50 pts
Higher scores mean the post is more likely to contain a valid, recently verified promo code.

Rate Limits
Reddit's free API allows 60 requests per minute. The scraper includes time.sleep(0.5) delays between requests to stay well under this limit. For very large scans, the scraper may take a few minutes to complete.

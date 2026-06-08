"""Generate synthetic feed data for testing the pipeline without API access.

Produces a CSV with realistic patterns: multiple platforms, varied domains,
discernible loops (productivity guilt, body optimisation, outrage),
and a mix of passive/active consumption.
"""

import csv
import random
from datetime import datetime, timedelta

random.seed(42)

# ── Configuration ─────────────────────────────────────────────────────────

PLATFORMS = ["tiktok", "youtube", "instagram", "x", "reddit", "substack"]
ACTIONS = ["watched", "liked", "saved", "shared", "searched", "ignored", "manually_logged"]
SOURCE_MODES = ["passive_feed", "active_search", "subscription", "friend_share", "external_link"]

# Weighted source modes: bias toward passive_feed (~60%)
SOURCE_WEIGHTS = [0.58, 0.18, 0.12, 0.07, 0.05]

# Synthetic feed templates — each is (title, platform_hint, action_hint, source_hint)
# Grouped by domain to ensure cluster structure
TEMPLATES = [
    # ── Career / productivity / ambition ────────────────────────────
    ("How I 10x my productivity with this morning routine", "youtube", "watched", "passive_feed"),
    ("Why hustle culture is burning out an entire generation", "substack", "saved", "subscription"),
    ("The 5am club: what the science actually says", "youtube", "watched", "passive_feed"),
    ("Atomic productivity: systems > goals", "substack", "saved", "active_search"),
    ("How to negotiate a 30% raise in 2025", "x", "saved", "passive_feed"),
    ("I quit my FAANG job — here's what nobody tells you", "youtube", "watched", "passive_feed"),
    ("Deep work vs shallow work: a neurodivergent perspective", "substack", "saved", "subscription"),
    ("Monday motivation: you're not behind, you're just early", "instagram", "liked", "passive_feed"),
    ("The toxic side of 'crushing it' that nobody talks about", "x", "shared", "passive_feed"),
    ("Solo founder update: 6 months of building in public", "x", "saved", "active_search"),
    ("Calendar blocking changed my life (but not how you think)", "youtube", "watched", "passive_feed"),
    ("Remote work is ending — how to prepare", "reddit", "ignored", "passive_feed"),

    # ── Money / trading / business ───────────────────────────────────
    ("My crypto portfolio after 3 years of DCA", "youtube", "watched", "passive_feed"),
    ("This stock is about to explode (technical analysis)", "youtube", "ignored", "passive_feed"),
    ("Side hustle ideas that actually made money in 2024", "tiktok", "watched", "passive_feed"),
    ("Why I stopped day trading and started sleeping", "reddit", "saved", "active_search"),
    ("The FIRE movement is a trap for anxious millennials", "substack", "shared", "subscription"),
    ("NFTs are back? A skeptical analysis", "youtube", "watched", "passive_feed"),

    # ── Health / fitness / body optimisation ─────────────────────────
    ("My 90-day body transformation (no supplements)", "youtube", "watched", "passive_feed"),
    ("The science of hypertrophy: volume vs intensity", "youtube", "saved", "active_search"),
    ("What I eat in a day as a fitness model", "tiktok", "watched", "passive_feed"),
    ("Why lifting weights won't make you bulky (women's edition)", "instagram", "liked", "passive_feed"),
    ("Biohacking my sleep: 30 days of tracking", "youtube", "watched", "passive_feed"),
    ("Intermittent fasting: 3-year update and blood work results", "youtube", "saved", "active_search"),
    ("Stop doing crunches — try these 3 moves instead", "tiktok", "watched", "passive_feed"),
    ("The dark side of fitness influencers no one talks about", "youtube", "watched", "passive_feed"),
    ("Cold plunges, sauna, and longevity: what actually works", "substack", "saved", "subscription"),
    ("Running changed my mental health more than therapy", "reddit", "saved", "active_search"),
    ("How to get visible abs without obsessive dieting", "tiktok", "watched", "passive_feed"),
    ("Why BMI is garbage and what to use instead", "instagram", "liked", "passive_feed"),

    # ── Romance / attachment / sexuality ─────────────────────────────
    ("Are attachment styles actually real? A therapist weighs in", "youtube", "watched", "active_search"),
    ("Why modern dating feels broken", "x", "shared", "passive_feed"),
    ("Signs you're in a situationship (and how to leave)", "tiktok", "watched", "passive_feed"),
    ("The anxious-avoidant trap explained in 5 minutes", "youtube", "watched", "passive_feed"),
    ("My partner and I tried couples therapy — here's what happened", "substack", "saved", "subscription"),
    ("Why 'the one' is a harmful myth", "instagram", "liked", "passive_feed"),
    ("Dating apps are designed to keep you single", "youtube", "watched", "passive_feed"),
    ("Solo polyamory: my experience after 2 years", "reddit", "ignored", "passive_feed"),

    # ── Social comparison / status ───────────────────────────────────
    ("Day in the life of a 23-year-old making 400k in tech", "tiktok", "watched", "passive_feed"),
    ("My apartment tour: NYC edition (rent: $4800)", "youtube", "watched", "passive_feed"),
    ("What normal people's finances ACTUALLY look like at 30", "x", "saved", "active_search"),
    ("Comparison is the thief of joy — but the algorithm doesn't care", "substack", "saved", "subscription"),
    ("Luxury hauls are back — and they're worse than ever", "youtube", "watched", "passive_feed"),

    # ── Politics / geopolitics / conflict ────────────────────────────
    ("BREAKING: latest on the trade war escalation", "x", "shared", "passive_feed"),
    ("Why this election could reshape the global order", "youtube", "watched", "passive_feed"),
    ("Ukraine update: what the mainstream media isn't covering", "x", "shared", "passive_feed"),
    ("The real reason food prices keep going up", "tiktok", "watched", "passive_feed"),
    ("This policy proposal is worse than you think (deep dive)", "youtube", "watched", "active_search"),
    ("Geopolitical risk analysis: Q2 2025 outlook", "substack", "saved", "subscription"),
    ("Why I'm deleting X next month", "reddit", "saved", "active_search"),
    ("How propaganda works in the age of short video", "youtube", "saved", "active_search"),
    ("The protest that wasn't covered — citizen journalism", "x", "shared", "passive_feed"),

    # ── Technology / AI / future ─────────────────────────────────────
    ("GPT-5 is coming: what we know so far", "youtube", "watched", "passive_feed"),
    ("I built a SaaS in 7 days using AI — honest review", "x", "saved", "active_search"),
    ("AGI by 2027? Why the timelines keep moving up", "reddit", "ignored", "passive_feed"),
    ("The end of junior developers? AI coding agents explained", "youtube", "watched", "passive_feed"),
    ("Why I'm optimistic about AI (a contrarian take)", "substack", "saved", "subscription"),
    ("New M4 MacBook Pro review: worth the upgrade?", "youtube", "watched", "active_search"),
    ("Linux on a 2012 ThinkPad: still amazing in 2025", "reddit", "saved", "active_search"),

    # ── Entertainment / humour / low-stakes leisure ──────────────────
    ("This cat compilation cured my anxiety for 3 minutes", "tiktok", "watched", "passive_feed"),
    ("The funniest movie scenes of all time (my list)", "youtube", "watched", "passive_feed"),
    ("My favourite cozy Switch games for bad mental health days", "reddit", "saved", "active_search"),
    ("Ranking every Pixar movie from worst to best", "youtube", "watched", "passive_feed"),
    ("This creator made me actually laugh out loud", "tiktok", "shared", "friend_share"),
    ("The best TV show you missed in 2024", "instagram", "liked", "passive_feed"),
    ("Unpopular opinion: this popular show is overrated", "reddit", "ignored", "passive_feed"),

    # ── Learning / long-form knowledge ───────────────────────────────
    ("The history of money: from shells to bitcoin", "youtube", "saved", "active_search"),
    ("How to read 50 books a year (without speed reading)", "substack", "saved", "subscription"),
    ("This philosophy paper changed how I think about free will", "substack", "saved", "subscription"),
    ("Learn SQL in 30 minutes (actually useful tutorial)", "youtube", "saved", "active_search"),
    ("The rise and fall of the Roman Republic — in 90 minutes", "youtube", "watched", "active_search"),
    ("Why math education is broken and how to fix it", "x", "saved", "active_search"),
    ("Spaced repetition and the forgetting curve: a deep dive", "substack", "saved", "subscription"),
    ("I learned Japanese in a year — here's my exact method", "youtube", "saved", "active_search"),

    # ── Consumption / lifestyle / products ───────────────────────────
    ("Minimalist desk setup tour 2025", "youtube", "watched", "passive_feed"),
    ("The best noise-cancelling headphones compared", "youtube", "watched", "active_search"),
    ("My skincare routine that finally cleared my acne", "tiktok", "watched", "passive_feed"),
    ("Why I stopped buying clothes for a year", "instagram", "liked", "passive_feed"),
    ("Prime Day deals: what's actually worth buying", "x", "ignored", "passive_feed"),
    ("This $20 kitchen gadget changed my cooking", "tiktok", "watched", "passive_feed"),
    ("Is the Dyson Airwrap worth $600? 1 year honest review", "youtube", "watched", "active_search"),

    # ── Identity / values / worldview ────────────────────────────────
    ("Why I left the religion I grew up in", "youtube", "watched", "passive_feed"),
    ("Third culture kids: belonging everywhere and nowhere", "substack", "saved", "subscription"),
    ("What 'home' means when you've lived in 5 countries", "x", "shared", "passive_feed"),
    ("Reclaiming ambition after burnout: a personal essay", "substack", "saved", "active_search"),
    ("Gender isn't binary — and the science agrees", "youtube", "watched", "active_search"),
    ("How to build genuine community in a hyper-individualist world", "substack", "saved", "subscription"),

    # ── Anxiety / threat / doomscrolling ─────────────────────────────
    ("Climate anxiety is ruining my sleep — here's how I cope", "reddit", "saved", "active_search"),
    ("The economic indicators nobody is watching (and should be)", "youtube", "watched", "passive_feed"),
    ("New study: microplastics found in 95% of samples", "x", "shared", "passive_feed"),
    ("If you're feeling existential dread right now, read this", "substack", "saved", "subscription"),
    ("Why everyone seems so angry online (social media psychology)", "youtube", "watched", "active_search"),
    ("Layoffs tracker: Q1 2025 was brutal", "x", "ignored", "passive_feed"),
    ("Bird flu update: should we be worried?", "youtube", "watched", "passive_feed"),
    ("This is your brain on doomscrolling (fMRI study)", "youtube", "saved", "active_search"),
]

# ── Mood tags ─────────────────────────────────────────────────────────────
MOODS = [
    "calm", "curious", "anxious", "bored", "motivated", "tired",
    "inspired", "guilty", "hopeful", "angry", "neutral", "restless",
]

# ── Generate ──────────────────────────────────────────────────────────────

def generate_csv(path: str = "sample_feed.csv", n_rows: int = 130):
    """Generate a synthetic feed CSV with structured variation."""

    base_date = datetime(2025, 1, 20)
    rows = []

    # Use templates cyclically with variation
    for i in range(n_rows):
        t = TEMPLATES[i % len(TEMPLATES)]
        title = t[0]
        platform = t[1]

        # 70% keep template action, 30% random
        if random.random() < 0.7:
            action = t[3] if t[3] in ACTIONS else random.choice(ACTIONS)
        else:
            action = random.choice(ACTIONS)

        # 70% keep template source, 30% random (keeping passive bias)
        if random.random() < 0.7:
            source_mode = t[3] if t[3] in SOURCE_MODES else random.choices(SOURCE_MODES, weights=SOURCE_WEIGHTS, k=1)[0]
        else:
            source_mode = random.choices(SOURCE_MODES, weights=SOURCE_WEIGHTS, k=1)[0]

        # Time: sprinkle across 14 days, with more items in evenings
        day_offset = random.randint(0, 13)
        hour = random.choices(
            list(range(24)),
            weights=[1, 0.5, 0.3, 0.2, 0.2, 0.5, 1, 2, 3, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 4, 3, 2],
            k=1,
        )[0]
        minute = random.randint(0, 59)
        ts = base_date + timedelta(days=day_offset, hours=hour, minutes=minute)

        # Duration: correlate with depth
        if source_mode in ("active_search", "subscription"):
            duration = random.randint(120, 1800)  # 2-30 min
        else:
            duration = random.randint(15, 300)  # 15 sec - 5 min

        # Mood: sometimes set, sometimes empty
        mood = random.choice(MOODS) if random.random() < 0.4 else ""

        # User note: sparse
        note = ""
        if random.random() < 0.1:
            notes_pool = [
                "This actually helped me reframe things.",
                "I fell for the clickbait again.",
                "Sent this to a friend — they needed it.",
                "Not sure why the algorithm showed me this.",
                "Watched the whole thing without realising.",
                "Bookmarking for later reference.",
                "This made me feel worse, not better.",
                "Surprisingly nuanced take.",
            ]
            note = random.choice(notes_pool)

        # URL: sparse
        url = f"https://{platform}.com/watch?id={i:04d}" if random.random() < 0.3 else ""

        # Creator: sparse per platform
        creators = {
            "youtube": ["Ali Abdaal", "Kurzgesagt", "Johnny Harris", "Tina Huang", "Fireship"],
            "tiktok": ["@thejackedvegan", "@dr.karanr", "@lifeofriza", "@yourmompodcast"],
            "instagram": ["@jaytheauthor", "@lizmoody", "@the.holistic.psychologist"],
            "x": ["@paulg", "@visakanv", "@stillgray", "@sama"],
            "reddit": ["u/compiledexplanation", "u/ramblingdude", "u/data_driven_"],
            "substack": ["The Marginalian", "Astral Codex Ten", "Noahpinion", "Charlemagne"],
        }
        creator = random.choice(creators.get(platform, ["unknown"])) if random.random() < 0.4 else ""

        rows.append({
            "id": f"item_{i + 1:04d}",
            "platform": platform,
            "timestamp": ts.isoformat(),
            "title": title,
            "url": url,
            "creator": creator,
            "user_action": action,
            "source_mode": source_mode,
            "user_note": note,
            "user_mood": mood,
            "watch_or_read_duration": duration,
        })

    # Write CSV
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "id", "platform", "timestamp", "title", "url", "creator",
            "user_action", "source_mode", "user_note", "user_mood", "watch_or_read_duration",
        ])
        writer.writeheader()
        writer.writerows(rows)

    print(f"Generated {len(rows)} rows → {path}")
    return rows


if __name__ == "__main__":
    generate_csv()

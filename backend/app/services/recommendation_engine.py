"""Content-based recommendation engine. Pure Python and scikit-learn, with no database access.

Method (a classical recommender, not deep learning):
  1. Every product becomes a vector: weighted one-hot attributes plus TF-IDF over its text.
  2. Product similarity is the cosine between two vectors, blended with price closeness.
  3. A shopper is the decayed, weighted average of products they viewed, saved, carted or bought.
  4. The final score blends behaviour, stated preferences and popularity. Signals that are
     missing are dropped and the remaining weights rescaled, so an empty profile still works.
"""

from __future__ import annotations

import colorsys
import math
import uuid
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field

import numpy as np
from scipy.sparse import csr_matrix, hstack
from sklearn.feature_extraction import DictVectorizer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

ATTRIBUTE_WEIGHTS = {"type": 2.0, "area": 0.8, "audience": 1.0, "style": 0.9, "brand": 0.6, "colour": 0.5, "fit": 0.4}
ATTRIBUTE_SHARE, TEXT_SHARE = 0.75, 0.25
SCORE_WEIGHTS = {"behaviour": 0.5, "preference": 0.4, "popularity": 0.1}
FEATURED_BONUS = 0.03  # a tie-breaker, so a brand-new visitor sees the shop's own picks first
PREFERENCE_WEIGHTS = {"category": 0.3, "style": 0.25, "brand": 0.2, "colour": 0.15, "size": 0.1}


@dataclass(frozen=True, slots=True)
class Item:
    id: uuid.UUID
    name: str
    category: str  # leaf slug, for example "men-t-shirts"
    category_name: str
    audience: str
    brand: str
    brand_name: str
    colour: str
    colour_hex: str
    fit: str
    area: str
    styles: tuple[str, ...]
    text: str
    price: float
    style_code: str | None
    sizes_in_stock: frozenset[str]
    featured: bool = False


@dataclass(slots=True)
class Shopper:
    styles: set[str] = field(default_factory=set)
    colours: set[str] = field(default_factory=set)
    brands: set[str] = field(default_factory=set)
    categories: set[str] = field(default_factory=set)
    size: str | None = None
    audience: str | None = None
    signals: dict[uuid.UUID, float] = field(default_factory=dict)  # product id -> interest
    exclude: set[uuid.UUID] = field(default_factory=set)

    @property
    def has_preferences(self) -> bool:
        return bool(self.styles or self.colours or self.brands or self.categories or self.size)


@dataclass(frozen=True, slots=True)
class Scored:
    item: Item
    score: float
    reason: str


class RecommendationEngine:
    def __init__(self, items: list[Item]) -> None:
        self.items = items
        self.index = {item.id: i for i, item in enumerate(items)}
        self.matrix = self._vectorise(items) if items else csr_matrix((0, 0))

    @staticmethod
    def _vectorise(items: list[Item]) -> csr_matrix:
        def attributes(item: Item) -> dict[str, float]:
            kind = item.category.removeprefix(f"{item.audience}-")  # men's and unisex tees share a type
            values = {
                f"type={kind}": ATTRIBUTE_WEIGHTS["type"],
                f"area={item.area}": ATTRIBUTE_WEIGHTS["area"],
                f"audience={item.audience}": ATTRIBUTE_WEIGHTS["audience"],
                f"brand={item.brand}": ATTRIBUTE_WEIGHTS["brand"],
                f"colour={item.colour}": ATTRIBUTE_WEIGHTS["colour"],
                f"fit={item.fit}": ATTRIBUTE_WEIGHTS["fit"],
            }
            return values | {f"style={s}": ATTRIBUTE_WEIGHTS["style"] for s in item.styles}

        structured = normalize(DictVectorizer().fit_transform(attributes(i) for i in items))
        text = TfidfVectorizer(stop_words="english", sublinear_tf=True).fit_transform(i.text for i in items)
        # Scaling by the square root makes the shares add up inside a cosine.
        return hstack([structured * math.sqrt(ATTRIBUTE_SHARE), text * math.sqrt(TEXT_SHARE)]).tocsr()

    # ------------------------------------------------------------ similar products

    def similar(self, product_id: uuid.UUID, limit: int = 8) -> list[Scored]:
        if product_id not in self.index:
            return []
        row = self.index[product_id]
        source = self.items[row]
        cosine = (self.matrix @ self.matrix[row].T).toarray().ravel()
        scored = []
        for i, item in enumerate(self.items):
            if i == row or not item.sizes_in_stock or (source.style_code and item.style_code == source.style_code):
                continue
            if "unisex" not in (item.audience, source.audience) and item.audience != source.audience:
                continue
            closeness = math.exp(-abs(math.log(item.price / source.price)))
            shared = [s for s in source.styles if s in item.styles]
            reason = (
                f"Another {item.brand_name} piece"
                if item.brand == source.brand
                else f"Same {shared[0]} style"
                if shared
                else f"More in {item.category_name}"
            )
            scored.append(Scored(item, 0.9 * cosine[i] + 0.1 * closeness, reason))
        return self._diverse(scored, limit, per_category=limit)

    # ------------------------------------------------------------ personal ranking

    def recommend(self, shopper: Shopper, popularity: dict[uuid.UUID, float], limit: int = 12) -> list[Scored]:
        if not self.items:
            return []
        behaviour, nearest = self._behaviour(shopper)
        top = max(popularity.values(), default=0.0)
        parts = {"behaviour": behaviour is not None, "preference": shopper.has_preferences, "popularity": top > 0}
        total = sum(SCORE_WEIGHTS[k] for k, active in parts.items() if active)
        scored = []
        for i, item in enumerate(self.items):
            if item.id in shopper.exclude or not item.sizes_in_stock or not _suits(item, shopper.audience):
                continue
            liked = float(behaviour[i]) if behaviour is not None else 0.0
            matched, why = self._preference(item, shopper)
            popular = popularity.get(item.id, 0.0) / top if top else 0.0
            score = (
                (
                    SCORE_WEIGHTS["behaviour"] * liked * parts["behaviour"]
                    + SCORE_WEIGHTS["preference"] * matched * parts["preference"]
                    + SCORE_WEIGHTS["popularity"] * popular * parts["popularity"]
                )
                / total
                if total
                else 0.0
            )
            score += FEATURED_BONUS * item.featured
            if why and matched * SCORE_WEIGHTS["preference"] >= liked * SCORE_WEIGHTS["behaviour"]:
                reason = why
            elif liked > 0.25 and nearest is not None:
                reason = f"Similar to {self.items[nearest[i]].name}"
            else:
                reason = why or ("Popular this month" if popular > 0.3 else f"New in {item.category_name}")
            scored.append(Scored(item, score, reason))
        return self._diverse(scored, limit, per_category=2)

    def _behaviour(self, shopper: Shopper) -> tuple[np.ndarray | None, np.ndarray | None]:
        known = [
            (self.index[pid], weight) for pid, weight in shopper.signals.items() if pid in self.index and weight > 0
        ]
        if not known:
            return None, None
        rows = [row for row, _ in known]
        weights = np.array([weight for _, weight in known])
        similarity = (self.matrix @ self.matrix[rows].T).toarray()  # products x signals
        taste = normalize(csr_matrix(weights @ self.matrix[rows].toarray()))
        scores = (self.matrix @ taste.T).toarray().ravel()
        scores[rows] *= 0.6  # they have already seen these
        return scores, np.array(rows)[np.argmax(similarity * weights, axis=1)]

    @staticmethod
    def _preference(item: Item, shopper: Shopper) -> tuple[float, str]:
        """Share of the stated preferences this item meets, and the strongest match in words."""
        checks = {
            "category": (
                shopper.categories,
                item.category in shopper.categories,
                f"You like {item.category_name.lower()}",
            ),
            "style": (
                shopper.styles,
                any(s in shopper.styles for s in item.styles),
                f"Matches your {next((s for s in item.styles if s in shopper.styles), '')} style",
            ),
            "brand": (shopper.brands, item.brand in shopper.brands, f"From {item.brand_name}, one of your brands"),
            "colour": (shopper.colours, item.colour in shopper.colours, f"In {item.colour.lower()}, a colour you like"),
            "size": (shopper.size, shopper.size in item.sizes_in_stock, f"In stock in your size, {shopper.size}"),
        }
        stated = sum(PREFERENCE_WEIGHTS[k] for k, (wanted, _, _) in checks.items() if wanted)
        hits = {k: text for k, (wanted, hit, text) in checks.items() if wanted and hit}
        if not stated or not hits:
            return 0.0, ""
        best = max(hits, key=lambda k: PREFERENCE_WEIGHTS[k])
        return sum(PREFERENCE_WEIGHTS[k] for k in hits) / stated, hits[best]

    @staticmethod
    def _diverse(scored: Iterable[Scored], limit: int, per_category: int) -> list[Scored]:
        """Best first, with one colour per style and a cap per category until the list would run short."""
        ranked = sorted(scored, key=lambda s: (-s.score, s.item.name, str(s.item.id)))
        chosen, held, categories, styles = [], [], Counter(), set()
        for entry in ranked:
            if entry.item.style_code and entry.item.style_code in styles:
                continue
            if entry.item.style_code:
                styles.add(entry.item.style_code)
            if categories[entry.item.category] >= per_category:
                held.append(entry)
                continue
            categories[entry.item.category] += 1
            chosen.append(entry)
        return (chosen + held)[:limit]


def _suits(item: Item, audience: str | None) -> bool:
    return audience in (None, "unisex") or item.audience in (audience, "unisex")


# ---------------------------------------------------------------- outfits


@dataclass(frozen=True, slots=True)
class Outfit:
    title: str
    reason: str
    items: tuple[Item, ...]


OCCASIONS = (
    ("Campus day", {"casual", "street"}),
    ("Office ready", {"smart"}),
    ("Festive evening", {"festive", "party"}),
    ("Training session", {"sport"}),
)
LAYERS = {"jackets", "hoodies"}


def _hsv(hex_colour: str) -> tuple[float, float, float]:
    r, g, b = (int(hex_colour[i : i + 2], 16) / 255 for i in (1, 3, 5))
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    return h * 360, s, v


def is_neutral(hex_colour: str) -> bool:
    """Black, white, grey, navy, denim, sand: colours that sit with anything."""
    hue, saturation, value = _hsv(hex_colour)
    return (
        saturation < 0.28
        or value < 0.28
        or (200 <= hue <= 240 and value < 0.55)
        or (20 <= hue <= 50 and saturation < 0.4)
    )


def colours_match(a: str, b: str) -> bool:
    if is_neutral(a) or is_neutral(b):
        return True
    gap = abs(_hsv(a)[0] - _hsv(b)[0])
    gap = min(gap, 360 - gap)
    return gap <= 35 or gap >= 150


def build_outfits(ranked: list[Scored], audience: str | None, limit: int = 3) -> list[Outfit]:
    """Pair ranked items by occasion using simple styling rules: one base, one bottom, an optional layer."""
    audiences = [audience] if audience in ("men", "women") else ["women", "men"]
    outfits, used = [], set()
    for position, (title, styles) in enumerate(OCCASIONS):
        who = audiences[position % len(audiences)]
        pool = [s.item for s in ranked if _suits(s.item, who) and s.item.id not in used]

        def fits(item: Item, wanted: set[str] = styles) -> bool:
            return bool(wanted & set(item.styles))

        def kind(item: Item) -> str:
            return item.category.removeprefix(f"{item.audience}-")

        chosen: list[Item] = []
        full = next((i for i in pool if i.area == "full_body" and fits(i)), None)
        top = next((i for i in pool if i.area == "upper_body" and kind(i) not in LAYERS and fits(i)), None)
        if full and (top is None or pool.index(full) < pool.index(top) or "festive" in styles):
            chosen = [full]
        elif top:
            bottom = next(
                (i for i in pool if i.area == "lower_body" and fits(i) and colours_match(top.colour_hex, i.colour_hex)),
                None,
            ) or next(
                (i for i in pool if i.area == "lower_body" and is_neutral(i.colour_hex) and "sport" not in i.styles),
                None,
            )
            if bottom:
                chosen = [top, bottom]
        if not chosen:
            continue
        if kind(chosen[0]) != "sarees" and not (kind(chosen[0]) == "sportswear" and len(chosen) == 1):
            layer = next(
                (
                    i
                    for i in pool
                    if kind(i) in LAYERS and fits(i) and all(colours_match(i.colour_hex, c.colour_hex) for c in chosen)
                ),
                None,
            )
            if layer:
                chosen.append(layer)
        used |= {i.id for i in chosen}
        neutral = next((i for i in chosen if is_neutral(i.colour_hex)), None)
        reason = (
            f"{neutral.colour} keeps the other colours easy to wear."
            if neutral and len(chosen) > 1
            else "A complete look in one piece."
            if len(chosen) == 1
            else "Colours close enough to read as one look."
        )
        outfits.append(Outfit(title, reason, tuple(chosen)))
        if len(outfits) == limit:
            break
    return outfits

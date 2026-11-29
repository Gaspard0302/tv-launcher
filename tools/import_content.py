#!/usr/bin/env python3
"""Build a private, offline Home catalog. Never contacts or changes the TV."""
import argparse
import csv
from datetime import date
import gzip
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
GENRES = {"sci-fi": "Sci-Fi", "thriller": "Thriller", "comedy": "Comedy"}
TYPES = {"movie": "movie", "tvMovie": "movie", "Movie": "movie", "TV Movie": "movie",
         "tvSeries": "series", "tvMiniSeries": "series", "TV Series": "series",
         "TV Mini Series": "series", "series": "series"}


def title(identifier, name, year, kind, rating):
    if not re.fullmatch(r"tt[0-9]{7,10}", identifier or ""):
        raise ValueError("Invalid IMDb title ID")
    if not name or len(name) > 200 or any(ord(c) < 32 for c in name):
        raise ValueError("Invalid title name")
    if kind not in TYPES:
        raise ValueError("Unsupported title type: " + str(kind))
    year = int(year)
    rating = float(rating) if rating not in (None, "", "\\N") else 0.0
    if not 1870 <= year <= 2100 or not 0 <= rating <= 10:
        raise ValueError("Invalid year or rating")
    return dict(Id=identifier, Name=name, Year=year, Type=TYPES[kind], Rating=rating, Poster="")


def unique(items, limit):
    if len(items) > limit:
        raise ValueError(f"Collection exceeds {limit} titles")
    if len({item["Id"] for item in items}) != len(items):
        raise ValueError("Duplicate IMDb title in collection")
    return items


def watchlist_json(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    rows = data["Items"] if isinstance(data, dict) else data
    return unique([title(r["Id"], r["Name"], r["Year"], r["Type"], r.get("Rating"))
                   for r in rows], 500)


def watchlist_csv(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream)
        # IMDb's list/ratings exports share these metadata columns.
        required = {"Const", "Title", "Year", "Title Type", "IMDb Rating"}
        if not required.issubset(rows.fieldnames or []):
            raise ValueError("Expected an IMDb CSV export with title metadata")
        return unique([title(r["Const"], r["Title"], r["Year"], r["Title Type"], r["IMDb Rating"])
                       for r in rows], 500)


def rows_tsv(path):
    path = Path(path)
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8", newline="") as stream:
        yield from csv.DictReader(stream, delimiter="\t")


def rank_datasets(basics, ratings, minimum_votes=25000):
    """Rank IMDb movie records, rating then votes then ID; preserve vote evidence."""
    if minimum_votes < 1:
        raise ValueError("Minimum votes must be positive")
    eligible = {}
    for row in rows_tsv(ratings):
        votes, score = int(row["numVotes"]), float(row["averageRating"])
        if votes >= minimum_votes:
            eligible[row["tconst"]] = (score, votes)
    groups = {key: [] for key in GENRES}
    for row in rows_tsv(basics):
        identifier = row["tconst"]
        if row["titleType"] != "movie" or row["isAdult"] != "0" or identifier not in eligible:
            continue
        genres = row["genres"].split(",")
        score, votes = eligible[identifier]
        keys = [key for key, label in GENRES.items() if label in genres]
        if not keys:
            continue
        item = title(identifier, row["primaryTitle"], row["startYear"], "movie", score)
        item["Votes"] = votes
        for key in keys:
            groups[key].append(item)
    return {key: sorted(items, key=lambda item: (-item["Rating"], -item["Votes"], item["Id"]))[:50]
            for key, items in groups.items()}


def ranked_snapshot(path):
    """Import a verified four-column ID/name/year/rating snapshot in source order."""
    with Path(path).open(encoding="utf-8", newline="") as stream:
        items = [title(i, n, y, "movie", r) for i, n, y, r in csv.reader(stream, delimiter="\t")]
    unique(items, 50)
    if len(items) != 50:
        raise ValueError("A top-50 snapshot must contain exactly 50 unique titles")
    if any(a["Rating"] < b["Rating"] for a, b in zip(items, items[1:])):
        raise ValueError("Ranked snapshot is not in descending rating order")
    return items


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    watch = parser.add_mutually_exclusive_group(required=True)
    watch.add_argument("--watchlist-json", type=Path)
    watch.add_argument("--watchlist-csv", type=Path)
    parser.add_argument("--date", required=True, help="Source retrieval date, YYYY-MM-DD")
    parser.add_argument("--basics", type=Path)
    parser.add_argument("--ratings", type=Path)
    parser.add_argument("--min-votes", type=int, default=25000)
    parser.add_argument("--ranking-snapshot", action="append", default=[], metavar="GENRE=TSV")
    parser.add_argument("--output", type=Path, default=ROOT / ".local/content/catalog.json")
    args = parser.parse_args()
    try:
        date.fromisoformat(args.date)
        # Personal lists must never accidentally be generated into public assets.
        output = args.output.resolve()
        if not output.is_relative_to((ROOT / ".local").resolve()):
            raise ValueError("Output must stay under this project's ignored .local directory")
        if bool(args.basics) != bool(args.ratings):
            raise ValueError("Provide both --basics and --ratings")
        if args.basics and args.ranking_snapshot:
            raise ValueError("Choose datasets or ranked snapshots, not both")
        items = watchlist_json(args.watchlist_json) if args.watchlist_json else watchlist_csv(args.watchlist_csv)
        collections = [dict(Id="watchlist", Name="Your watchlist", Kind="watchlist",
                            Description="IMDb watchlist · snapshot " + args.date, Items=items)]
        groups = {}
        if args.basics:
            groups = rank_datasets(args.basics, args.ratings, args.min_votes)
            rule = f"IMDb datasets · films · {args.min_votes:,}+ votes · rating/votes/ID"
        else:
            rule = f"IMDb search snapshot · films · {args.min_votes:,}+ votes · source rating order"
            for spec in args.ranking_snapshot:
                key, path = spec.split("=", 1)
                if key not in GENRES or key in groups:
                    raise ValueError("Unknown or duplicate ranking genre")
                groups[key] = ranked_snapshot(path)
        for key, label in GENRES.items():
            if key in groups:
                collections.append(dict(Id=key, Name=label + " · Top " + str(len(groups[key])),
                                        Kind="ranking", Description=rule + " · " + args.date,
                                        Items=groups[key]))
        result = dict(Version=1, Updated=args.date, Collections=collections)
        output.parent.mkdir(parents=True, exist_ok=True)
        temporary = output.with_suffix(".tmp")
        temporary.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        temporary.replace(output)
        print("Saved private catalog: " + ", ".join(f'{c["Name"]}: {len(c["Items"])}' for c in collections))
    except (ValueError, KeyError, TypeError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()

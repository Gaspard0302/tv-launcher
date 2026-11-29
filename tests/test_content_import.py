import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

SPEC = importlib.util.spec_from_file_location("content_import", Path(__file__).resolve().parents[1] / "tools/import_content.py")
content = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(content)


class ContentImportTests(unittest.TestCase):
    def test_dataset_filters_and_ties(self):
        with tempfile.TemporaryDirectory() as tmp:
            basics, ratings = Path(tmp) / "basics.tsv", Path(tmp) / "ratings.tsv"
            basics.write_text("tconst\ttitleType\tprimaryTitle\tisAdult\tstartYear\tgenres\n"
                              "tt0000001\tmovie\tOne\t0\t2000\tSci-Fi,Thriller\n"
                              "tt0000002\tmovie\tTwo\t0\t2001\tSci-Fi\n"
                              "tt0000003\ttvSeries\tSeries\t0\t2001\tSci-Fi\n"
                              "tt0000004\tmovie\tLow votes\t0\t2001\tSci-Fi\n"
                              "tt0000005\tmovie\tAdult\t1\t2001\tSci-Fi\n"
                              "tt0000006\tmovie\tSix\t0\t2001\tSci-Fi\n")
            ratings.write_text("tconst\taverageRating\tnumVotes\n"
                               "tt0000001\t8.5\t30000\n"
                               "tt0000002\t8.5\t40000\n"
                               "tt0000003\t9.5\t50000\n"
                               "tt0000004\t9.5\t24\n"
                               "tt0000005\t9.5\t50000\n"
                               "tt0000006\t8.5\t40000\n")
            groups = content.rank_datasets(basics, ratings)
            self.assertEqual([r["Id"] for r in groups["sci-fi"]], ["tt0000002", "tt0000006", "tt0000001"])
            self.assertEqual([r["Id"] for r in groups["thriller"]], ["tt0000001"])
            self.assertEqual(groups["comedy"], [])

    def test_csv_bom_quoting_and_missing_rating(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "watch.csv"
            path.write_text('\ufeffConst,Title,Year,Title Type,IMDb Rating\ntt0000001,"A, Title",2020,TV Mini Series,\n', encoding="utf-8")
            self.assertEqual(content.watchlist_csv(path), [dict(Id="tt0000001", Name="A, Title", Year=2020,
                                                               Type="series", Rating=0, Poster="")])

    def test_invalid_source_rejected(self):
        for identifier, year, kind, rating in [("tt1", 2000, "movie", 8), ("tt0000001", 20, "movie", 8),
                                                ("tt0000001", 2000, "episode", 8), ("tt0000001", 2000, "movie", float("nan"))]:
            with self.assertRaises(ValueError):
                content.title(identifier, "Title", year, kind, rating)

    def test_watchlist_limit_is_not_ranking_limit(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "watch.json"
            rows = [dict(Id=f"tt{i:07d}", Name="Title", Year=2000, Type="movie", Rating=8) for i in range(165)]
            path.write_text(json.dumps({"Items": rows}))
            self.assertEqual(len(content.watchlist_json(path)), 165)
            rows.append(rows[0])
            path.write_text(json.dumps(rows))
            with self.assertRaises(ValueError):
                content.watchlist_json(path)

    def test_partial_ranking_is_not_labeled_top50(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ranking.tsv"
            path.write_text("tt0000001\tOne\t2000\t8.5\n")
            with self.assertRaises(ValueError):
                content.ranked_snapshot(path)

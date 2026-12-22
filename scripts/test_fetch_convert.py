"""Unit tests for the four corpus-hygiene fixes in fetch_convert.py and catalog.py."""
from datetime import date
import unittest

import fetch_convert as fc


class TestFetchConvertFixes(unittest.TestCase):
    def test_assign_owners_deduplicates_arrete_loi_and_codes(self):
        owners = fc.assign_owners({
            "LOI": ["1944122850", "2010009589", "2024000001"],
            "ARRETE-LOI": ["1944122850"],
            "CODE PENAL": ["2010009589"],
            "CODE PENAL SOCIAL": ["2010009589"],
        })
        self.assertEqual(owners["1944122850"], "ARRETE-LOI")
        self.assertEqual(owners["2010009589"], "CODE PENAL SOCIAL")
        self.assertEqual(owners["2024000001"], "LOI")

    def test_last_amended_picks_latest_banner_date(self):
        parsed = {
            "notes": [
                "Consultation des versions antérieures à partir du 23-10-2000 et mise à jour au 16-06-2008",
                "Raadpleging van vroegere versies vanaf 28-12-2006 en tekstbijwerking tot 27-02-2026",
            ]
        }
        self.assertEqual(fc.last_amended(parsed), date(2026, 2, 27))

    def test_regional_code_sets_region_without_changing_directory(self):
        cat, region = fc.cat_of("CODE WALLON DU DEVELOPPEMENT TERRITORIAL")
        self.assertEqual((cat, region), ("code", "wallonie"))
        self.assertEqual(fc.cat_of("CODE BRUXELLOIS DU LOGEMENT"), ("code", "bruxelles"))
        self.assertEqual(fc.cat_of("CODE FLAMAND DE LA FISCALITE"), ("code", "flandre"))
        self.assertEqual(fc.cat_of("CODE CIVIL"), ("code", None))

        item = {"numac": "2016A05561", "dt": "CODE WALLON DU DEVELOPPEMENT TERRITORIAL"}
        parsed = {"title": "Code wallon du Développement territorial"}
        code_dirs = {"fr": "code-wallon-du-developpement-territorial", "nl": "waals-wetboek-van-ruimtelijke-ontwikkeling"}
        self.assertTrue(
            fc.rel_path("nl", item, parsed, date(2016, 7, 20), code_dirs).startswith(
                "nl/wetboeken/waals-wetboek-van-ruimtelijke-ontwikkeling/"
            )
        )

    def test_status_of_detects_body_only_repeal_placeholders(self):
        base = {"fields": {}, "notes": [], "full_title": "Décret Climat"}
        # Past repeal placeholder (body-only) -> repealed
        st, fin = fc.status_of({
            **base,
            "text_html": "<p>[Abrogé par] &lt;DRW 2023-11-16/25, art. 47, 005; En vigueur : 01-01-2024&gt;</p>",
        })
        self.assertEqual(st, "repealed")
        self.assertEqual(fin, date(2024, 1, 1))

        # Dutch placeholder -> repealed
        st_nl, fin_nl = fc.status_of({
            **base,
            "text_html": "<p>[Opgeheven] &lt;ORD 2023-07-20/10, art. 119, 011; Inwerkingtreding : 24-08-2023&gt;</p>",
        })
        self.assertEqual(st_nl, "repealed")
        self.assertEqual(fin_nl, date(2023, 8, 24))

        # Future-dated repeal -> still in_force
        st_fut, _ = fc.status_of({
            **base,
            "text_html": "<p>[Abrogé par] &lt;L 2026-01-01/01, art. 1; En vigueur : 01-01-2099&gt;</p>",
        })
        self.assertEqual(st_fut, "in_force")

        # Live statute with an article anchor -> still in_force
        st_live, _ = fc.status_of({
            **base,
            "text_html": "<A NAME='Art.1'>Article 1er.</A> [Abrogé] &lt;L 2020-01-01/01&gt;",
        })
        self.assertEqual(st_live, "in_force")


if __name__ == "__main__":
    unittest.main()

"""Tests for bounded local and live federated discovery."""

import json
import os
import subprocess
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import atlas, discover  # noqa: E402


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        content_type = "application/json"
        if self.path.startswith("/w/api.php"):
            payload = json.dumps({
                "query": {
                    "search": [
                        {"title": "Stonehenge", "snippet": "A <b>Neolithic</b> stone circle."}
                    ]
                }
            }).encode("utf-8")
        elif self.path.startswith("/search.json"):
            payload = json.dumps({
                "docs": [
                    {
                        "title": "Stonehenge",
                        "author_name": ["Test Author"],
                        "first_publish_year": 2000,
                        "key": "/works/OL1W",
                    }
                ]
            }).encode("utf-8")
        elif self.path.startswith("/periodictable/JSON"):
            payload = json.dumps({
                "Table": {
                    "Columns": {
                        "Column": [
                            "AtomicNumber", "Symbol", "Name", "AtomicWeight",
                            "ElectronConfiguration", "GroupBlock",
                        ]
                    },
                    "Row": [
                        {"Cell": ["11", "Na", "Sodium", "22.98976928", "[Ne] 3s1", "Alkali Metal"]},
                        {"Cell": ["1", "H", "Hydrogen", "1.0080", "1s1", "Nonmetal"]},
                        {"Cell": ["2", "He", "Helium", "4.002602", "1s2", "Noble Gas"]},
                    ],
                }
            }).encode("utf-8")
        elif self.path.startswith("/ws/query"):
            content_type = "application/xml"
            payload = (
                b'<nlmSearchResult><list><document rank="0" '
                b'url="https://medlineplus.gov/diabetes.html">'
                b'<content name="title">Diabetes</content>'
                b'<content name="altTitle">Diabetes Mellitus</content>'
                b'<content name="organizationName">National Library of Medicine</content>'
                b"</document></list></nlmSearchResult>"
            )
        elif self.path.startswith("/uniprotkb/search"):
            payload = json.dumps({
                "results": [{
                    "primaryAccession": "P38398",
                    "proteinDescription": {
                        "recommendedName": {
                            "fullName": {
                                "value": "Breast cancer type 1 susceptibility protein"
                            }
                        }
                    },
                    "organism": {"scientificName": "Homo sapiens"},
                }]
            }).encode("utf-8")
        elif self.path.startswith("/entrez/eutils/esearch.fcgi"):
            payload = json.dumps({
                "esearchresult": {"idlist": ["12345"]}
            }).encode("utf-8")
        elif self.path.startswith("/api/v2/studies"):
            payload = json.dumps({
                "studies": [{
                    "protocolSection": {
                        "identificationModule": {
                            "nctId": "NCT00000001",
                            "briefTitle": "A Study of Diabetes",
                        },
                        "statusModule": {"overallStatus": "Recruiting"},
                    }
                }]
            }).encode("utf-8")
        elif self.path.startswith("/rest/pug/compound/name/"):
            payload = json.dumps({
                "PropertyTable": {
                    "Properties": [{
                        "CID": 2244,
                        "MolecularFormula": "C9H8O4",
                        "MolecularWeight": "180.16",
                        "IUPACName": "2-acetoxybenzoic acid",
                    }]
                }
            }).encode("utf-8")
        elif self.path.startswith("/lookup/symbol/homo_sapiens/"):
            payload = json.dumps({
                "id": "ENSG00000012048",
                "display_name": "BRCA1",
                "description": "BRCA1 DNA repair associated",
                "biotype": "protein_coding",
            }).encode("utf-8")
        else:
            self.send_response(404)
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *args):
        pass


class DiscoverTests(unittest.TestCase):
    def test_local_catalog_finds_magic_entries(self):
        result = discover.search("magic", limit=40, live=False)
        self.assertTrue(result["ok"])
        titles = {item["title"] for item in result["results"]}
        self.assertIn("The Golden Bough", titles)
        self.assertIn("Alchemy", titles)
        self.assertIn("Harry Houdini", titles)

    def test_live_connectors_use_real_http(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            port = server.server_address[1]
            result = discover.search(
                "zzz-live-test",
                limit=10,
                live=True,
                sources=["wikipedia", "openlibrary"],
                endpoints={
                    "wikipedia": "http://127.0.0.1:%d/w/api.php" % port,
                    "openlibrary": "http://127.0.0.1:%d/search.json" % port,
                },
            )
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)
        self.assertTrue(result["ok"])
        self.assertEqual(result["errors"], {})
        sources = {item["source"] for item in result["results"]}
        self.assertIn("wikipedia", sources)
        self.assertIn("openlibrary", sources)

    def test_remote_plain_http_is_rejected(self):
        with self.assertRaises(ValueError):
            discover._fetch_json("http://en.wikipedia.org/w/api.php")

    def test_limit_bounds_results(self):
        result = discover.search("magic", limit=3, live=False)
        self.assertLessEqual(len(result["results"]), 3)

    def test_pubchem_atomic_rings_and_encyclopedia(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            port = server.server_address[1]
            endpoints = {"pubchem": "http://127.0.0.1:%d/periodictable/JSON" % port}
            sodium = discover.search(
                "sodium", limit=5, live=True, sources=["pubchem"], endpoints=endpoints,
            )
            rings = discover.search(
                "atomic rings", limit=6, live=True, sources=["pubchem"], endpoints=endpoints,
            )
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)
        self.assertTrue(sodium["ok"])
        row = sodium["results"][0]
        self.assertEqual(row["source"], "pubchem")
        self.assertEqual(row["atomic_number"], 11)
        self.assertEqual(row["shells"], [2, 8, 1])
        self.assertIn("shells 2, 8, 1", row["summary"])
        pubchem_rows = [item for item in rings["results"] if item["source"] == "pubchem"]
        self.assertGreaterEqual(len(pubchem_rows), 2)

    def test_medlineplus_medical_encyclopedia(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            port = server.server_address[1]
            result = discover.search(
                "diabetes",
                limit=5,
                live=True,
                sources=["medlineplus"],
                endpoints={"medlineplus": "http://127.0.0.1:%d/ws/query" % port},
            )
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)
        self.assertTrue(result["ok"])
        rows = [item for item in result["results"] if item["source"] == "medlineplus"]
        self.assertTrue(rows)
        row = rows[0]
        self.assertEqual(row["source"], "medlineplus")
        self.assertIn("Diabetes", row["title"])
        self.assertIn("medlineplus.gov", row["url"])

    def test_science_connectors_use_real_http(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            port = server.server_address[1]
            base = "http://127.0.0.1:%d" % port
            endpoints = {
                "uniprot": base + "/uniprotkb/search",
                "ncbi": base + "/entrez/eutils/esearch.fcgi",
                "clinicaltrials": base + "/api/v2/studies",
                "pubchem_compound": base + "/rest/pug/compound/name",
                "ensembl": base + "/lookup/symbol/homo_sapiens",
            }
            cases = (
                ("uniprot", "BRCA1", "P38398"),
                ("ncbi", "BRCA1", "NCBI nuccore 12345"),
                ("clinicaltrials", "diabetes", "NCT00000001"),
                ("pubchem_compound", "aspirin", "CID 2244"),
                ("ensembl", "BRCA2", "ENSG00000012048"),
            )
            results = {
                source: discover.search(
                    query, limit=3, live=True, sources=[source], endpoints=endpoints,
                )
                for source, query, _ in cases
            }
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)
        for source, _, marker in cases:
            rows = [item for item in results[source]["results"] if item["source"] == source]
            self.assertTrue(rows, (source, results[source]))
            self.assertIn(marker, rows[0]["title"])

    def test_indexes_cover_kpi_geometry_temples_keys_atoms_and_quantum(self):
        data = discover.indexes()
        names = {item["name"] for item in data["indexes"]}
        required = {
            "kpi", "geometry", "metrics", "chronovisor", "temples",
            "keys", "atoms", "medical", "biology", "chemistry", "genome",
            "proteins", "clinical", "states_of_matter", "isotopes",
            "curevax", "quantum", "consciousness", "atlas", "universe",
        }
        self.assertEqual(required - names, set())
        by_name = {item["name"]: item for item in data["indexes"]}
        self.assertEqual(by_name["kpi"]["configs"], 81)
        self.assertEqual(by_name["kpi"]["passing"], 27)
        self.assertEqual(by_name["geometry"]["count"], 24)
        self.assertEqual(by_name["geometry"]["scans"], 18)
        self.assertEqual(
            by_name["geometry"]["schumann_hz"],
            [7.83, 14.3, 20.8, 27.3, 33.8],
        )
        self.assertEqual(by_name["metrics"]["keys"], 39)
        self.assertGreaterEqual(by_name["temples"]["maya_matches"], 3)
        self.assertGreaterEqual(by_name["temples"]["inca_matches"], 1)
        self.assertEqual(by_name["temples"]["verified_temple_keys"], 0)
        self.assertEqual(by_name["keys"]["unlock_claims"], 0)
        self.assertGreaterEqual(by_name["atoms"]["physics_formulas"], 20)
        self.assertEqual(by_name["atoms"]["elements"], 118)
        self.assertIn("rings", by_name["atoms"])
        self.assertIn("not every atom in existence", by_name["atoms"]["boundary"])
        self.assertIn("MedlinePlus", by_name["medical"]["source"])
        self.assertIn("uniprot", by_name["biology"]["sources"])
        self.assertIn("pubchem_compound", by_name["chemistry"]["source"])
        self.assertIn("ncbi", by_name["genome"]["sources"])
        self.assertGreaterEqual(by_name["states_of_matter"]["count"], 20)
        self.assertGreaterEqual(by_name["isotopes"]["count"], 10)
        self.assertEqual(by_name["isotopes"]["tritium"], "3H")
        self.assertEqual(by_name["curevax"]["status"], "not-found")
        self.assertEqual(by_name["curevax"]["hashes"], [])
        self.assertGreaterEqual(by_name["quantum"]["max_qubits"], 1)
        self.assertEqual(
            by_name["quantum"]["symbolic_axes"],
            ["curiosity", "focus", "openness", "rigor", "creativity"],
        )
        self.assertEqual(by_name["atlas"]["entries"], len(atlas.ENTRIES))
        self.assertEqual(by_name["universe"]["entries"], atlas.universe_stats()["entries"])
        self.assertEqual(by_name["universe"]["pack_entries"], 1357)
        self.assertGreater(by_name["universe"]["word_keys"], 7000)

    def test_state_reports_requested_state_quantities(self):
        data = discover.state()
        live = data["state"]
        for key in (
            "coherence", "voxel_limit", "voxels", "active_voxels",
            "mean_voxel_energy", "energy_threshold", "veil_threshold",
            "temporal_decay", "detrium_decay", "resonance", "resonance_band",
            "geometry_count", "scan_geometries", "vitruvian_k_index",
            "symmetry", "shadow_triangle", "light_ratio", "light_ratio_decay",
        ):
            self.assertIn(key, live)
        self.assertEqual(live["voxel_limit"], 3)
        self.assertEqual(live["energy_threshold"], 0.34)
        self.assertEqual(live["temporal_decay"], 0.82)
        self.assertEqual(live["detrium_decay"], 0.82)
        self.assertEqual(data["persistence"]["mean_layer_amplitude"], live["coherence"])
        self.assertEqual(data["geometry"]["count"], 24)
        self.assertEqual(data["geometry"]["scans"], 18)
        self.assertEqual(
            data["geometry"]["schumann_hz"],
            [7.83, 14.3, 20.8, 27.3, 33.8],
        )
        self.assertEqual(data["kpi"]["configs"], 81)
        self.assertEqual(data["keys"]["unlock_claims"], 0)
        self.assertIn("symbolic", data["disclosure"].lower())
        self.assertIn("not omniscience", data["disclosure"].lower())

    def test_full_report_covers_geometry_phb_vortex_energy_veil_voxels_keys_atlas(self):
        data = discover.full()
        self.assertEqual(data["geometry"]["count"], 24)
        self.assertEqual(len(data["geometry"]["geometries"]), 24)
        self.assertEqual(len(data["geometry"]["scan_sections"]), 18)
        self.assertEqual(data["geometry"]["schumann"]["modes"][0]["hz"], 7.83)
        self.assertEqual(
            data["phb"]["layers"],
            ["coherence", "reflex", "working", "circuit", "intent", "narrative"],
        )
        self.assertGreaterEqual(len(data["phb"]["modes"]), 11)
        self.assertEqual(data["phb"]["mode_circuits"]["fast"], ["curiosity", "openness"])
        self.assertIn("phase", data["vortex"]["veil"])
        self.assertIn("band", data["vortex"]["energy"])
        self.assertGreaterEqual(len(data["vortex"]["voxels"]), 1)
        self.assertEqual(data["engine"]["thresholds"]["energy_threshold"], 0.34)
        self.assertEqual(data["engine"]["thresholds"]["voxel_limit"], 3)
        self.assertEqual(data["engine"]["thresholds"]["worker_temporal_decay"], 0.82)
        self.assertEqual(
            data["engine"]["thresholds"]["worker_temporal_decay"],
            data["engine"]["thresholds"]["python_temporal_decay"],
        )
        self.assertEqual(data["engine"]["decay"]["worker_per_tick"], 0.82)
        self.assertIn("phase", data["engine"]["veil"])
        self.assertIn("band", data["engine"]["energy"])
        self.assertEqual(data["metrics"]["keys"], 39)
        self.assertEqual(data["atoms"]["elements"], 118)
        self.assertIn("MedlinePlus", data["medical"]["source"])
        self.assertGreaterEqual(data["states_of_matter"]["count"], 20)
        self.assertGreaterEqual(data["isotopes"]["count"], 10)
        self.assertEqual(data["science_indexes"]["curevax"]["hashes"], [])
        self.assertEqual(data["keys"]["unlock_claims"], [])
        self.assertEqual(data["atlas"]["entries"], len(atlas.ENTRIES))
        self.assertIn("geometry", data["atlas"]["categories"])
        self.assertEqual(data["universe"]["entries"], atlas.universe_stats()["entries"])
        self.assertEqual(data["universe"]["pack_entries"], 1357)

    def test_cli_index_and_state(self):
        env = os.environ.copy()
        env["PYTHONPATH"] = os.path.join(ROOT, "python-src")
        for flag, marker in (
            ("--index", "DISCOVER INDEXES"),
            ("--state", "DISCOVER STATE"),
            ("--all", "DISCOVER ALL"),
        ):
            result = subprocess.run(
                [sys.executable, "-m", "voidai", "discover", flag],
                cwd=ROOT, env=env, capture_output=True, text=True, timeout=120,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn(marker, result.stdout)


if __name__ == "__main__":
    unittest.main()

"""Run from EU_Dashboard with python -m unittest test_linked_views."""
import unittest

import main


class LinkedViews(unittest.TestCase):
    years = [2015, 2025]

    def event(self, trigger, value):
        key = "..countries.value...years.value.."
        inputs = []
        for item in main.app.callback_map[key]["inputs"]:
            prop = item["id"] + "." + item["property"]
            inputs.append(dict(item, value=value if prop == trigger else None))
        response = main.app.server.test_client().post("/_dash-update-component", json={
            "output": key,
            "outputs": [{"id": name, "property": "value"} for name in ("countries", "years")],
            "inputs": inputs, "changedPropIds": [trigger], "state": []
        })
        self.assertIn(response.status_code, (200, 204))
        return response.get_json()["response"] if response.data else {}

    def test_country_clicks(self):
        geo, rank, _ = main.country_shares(self.years, [], "Renewables")
        change = main.overview(self.years, [], "Renewables")[2]
        for name, figure in (("map", geo), ("rank", rank), ("change", change)):
            trace = figure.data[0]
            country = trace.customdata[0][0]
            if name != "map":
                self.assertEqual(country, trace.y[0])
            event = {"points": [{"customdata": [country]}]}
            result = self.event(name + ".clickData", event)
            self.assertEqual(result, {"countries": {"value": [country]}})
            self.assertEqual(main.clustering(self.years, [country], 2, country)[1], {"display": "none"})

    def test_brush_and_reset(self):
        scatter = main.relationship(self.years, [], 2025)[1]
        self.assertEqual(scatter.layout.dragmode, "select")
        points = [{"customdata": list(row)} for row in scatter.data[0].customdata[:3]]
        result = self.event("scatter.selectedData", {"points": points + points})
        selected = result["countries"]["value"]
        self.assertEqual(len(selected), 3)
        self.assertEqual(len(main.country_shares(self.years, selected, "Renewables")[0].data[0].locations), 3)
        self.assertEqual(len(main.overview(self.years, selected, "Renewables")[2].data[0].y), 3)
        self.assertEqual(len(main.relationship(self.years, selected, 2025)[1].data[0].x), 3)
        _, k, disabled = main.cluster_limit(selected, 4)
        self.assertTrue(disabled)
        self.assertEqual(k, 2)
        self.assertEqual(main.clustering(self.years, selected, k, selected[0])[1], {})
        for empty in (None, {"points": []}):
            self.assertEqual(self.event("scatter.selectedData", empty), {})
        self.assertEqual(self.event("reset.n_clicks", 1),
                         {"countries": {"value": []}, "years": {"value": self.years}})

    def test_visual_encodings(self):
        for fig in main.country_shares(self.years, [], "Renewables")[:2]:
            axis = fig.layout.coloraxis
            self.assertEqual((axis.cmin, axis.cmax), (0, 100))
        lines = main.overview(self.years, [], "Renewables")[1].data
        self.assertEqual(len({t.line.dash for t in lines}), 2)
        self.assertEqual(len({t.marker.symbol for t in lines}), 2)
        profiles = main.clustering(self.years, [], 6, "Denmark")[2]
        self.assertEqual(len({t.marker.symbol for t in profiles.data}), 6)
